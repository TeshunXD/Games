using System.Buffers.Binary;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.Win32.SafeHandles;

namespace Jockstar.Core;

public sealed record JgameHeader(int Format, string GameId, string BuildId, string Version, string KeyId, string NoncePrefix, int ChunkSize, int ChunkCount, int IndexLen);
public sealed record JgameFile(string Path, long Size, string Sha256, string Compression, int FirstChunk, int ChunkCount, long StoredSize);

/// <summary>Random access to an encrypted .jgame package (docs/CONTRACTS.md section 2). Safe to use from several threads.</summary>
public sealed class JgameReader : IDisposable
{
    public const int HeaderLimit = 65536, ChunkSizeLimit = 8 * 1024 * 1024, TagSize = 16;
    const int IndexLimit = 64 * 1024 * 1024, CachedChunks = 4;
    static ReadOnlySpan<byte> Magic => "JGAME\0\0\u0001"u8;

    sealed record Index(IReadOnlyList<JgameFile>? Files, IReadOnlyList<int>? Chunks);

    readonly SafeFileHandle file;
    readonly AesGcm aes;
    readonly byte[] headerHash, noncePrefix;
    readonly int[] chunkLengths;
    readonly long[] chunkOffsets;
    readonly Dictionary<string, JgameFile> files = new(StringComparer.Ordinal);
    readonly LinkedList<(int Chunk, byte[] Data)> cache = [];
    readonly Lock gate = new();

    public JgameHeader Header { get; }
    public IReadOnlyCollection<JgameFile> Files => files.Values;

    public static JgameReader Open(string path, ReadOnlySpan<byte> key)
    {
        if (key.Length != 32) throw Bad("The content key has the wrong length.");
        SafeFileHandle handle;
        try { handle = File.OpenHandle(path, FileMode.Open, FileAccess.Read, FileShare.Read | FileShare.Delete, FileOptions.RandomAccess); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { throw new JockstarException("package_unreadable", "The game package is missing or cannot be read.", e); }
        try
        {
            return new JgameReader(handle, key);
        }
        catch (Exception e)
        {
            handle.Dispose();
            if (e is JsonException or FormatException or InvalidDataException or OverflowException) throw Bad("The game package is damaged.", e);
            throw;
        }
    }

    /// <summary>Reads only the plaintext header. It is authenticated when the package is opened with its key.</summary>
    public static JgameHeader ReadHeader(string path)
    {
        using var handle = File.OpenHandle(path, FileMode.Open, FileAccess.Read, FileShare.Read | FileShare.Delete);
        try { return ReadHeader(handle).Header; }
        catch (JsonException e) { throw Bad("The game package is damaged.", e); }
    }

    static (JgameHeader Header, byte[] Raw) ReadHeader(SafeFileHandle handle)
    {
        var start = ReadExact(handle, 0, 12);
        if (!start.AsSpan(0, 8).SequenceEqual(Magic)) throw Bad("This is not a Jockstar game package.");
        var length = BinaryPrimitives.ReadUInt32LittleEndian(start.AsSpan(8));
        if (length is 0 or > HeaderLimit) throw Bad("The package header is too large.");
        var raw = ReadExact(handle, 0, 12 + (int)length);
        var header = Json.Read<JgameHeader>(raw.AsSpan(12)) ?? throw Bad("The package header is empty.");
        if (header.Format != 1) throw Bad("This package needs a newer version of the launcher.");
        if (header.ChunkSize is < 1 or > ChunkSizeLimit || header.ChunkCount < 0 || header.IndexLen is <= TagSize or > IndexLimit
            || !Ids.IsGame(header.GameId) || header.BuildId is null || header.NoncePrefix is null)
            throw Bad("The package header is not valid.");
        return (header, raw);
    }

    JgameReader(SafeFileHandle handle, ReadOnlySpan<byte> key)
    {
        file = handle;
        var length = RandomAccess.GetLength(handle);
        (Header, var raw) = ReadHeader(handle);
        noncePrefix = Convert.FromBase64String(Header.NoncePrefix);
        if (noncePrefix.Length != 4) throw Bad("The package header is not valid.");
        headerHash = SHA256.HashData(raw);

        long offset = raw.Length;
        if (offset + Header.IndexLen > length) throw Bad("The game package is cut off.");
        aes = new AesGcm(key, TagSize);
        try
        {
            var index = Json.Read<Index>(Inflate(Decrypt(offset, Header.IndexLen - TagSize, 0), IndexLimit)) ?? throw Bad("The package index is empty.");
            offset += Header.IndexLen;
            if (index.Files is null || index.Chunks is null || index.Chunks.Count != Header.ChunkCount) throw Bad("The package index does not match its header.");
            chunkLengths = [.. index.Chunks];
            chunkOffsets = new long[chunkLengths.Length];
            for (var i = 0; i < chunkLengths.Length; i++)
            {
                if (chunkLengths[i] < 1 || chunkLengths[i] > Header.ChunkSize) throw Bad("The package index holds a chunk of the wrong size.");
                chunkOffsets[i] = offset;
                offset += chunkLengths[i] + TagSize;
            }
            if (offset != length) throw Bad("The game package has the wrong length.");
            AddFiles(index.Files);
        }
        catch
        {
            aes.Dispose();
            throw;
        }
    }

    void AddFiles(IReadOnlyList<JgameFile> source)
    {
        var next = 0;
        foreach (var f in source.OrderBy(f => f.FirstChunk).ThenBy(f => f.ChunkCount))
        {
            if (!SafePath(f.Path)) throw Bad("The package holds a file with an unsafe path.");
            if (!files.TryAdd(f.Path, f)) throw Bad("The package holds the same file twice.");
            if (f.Size < 0 || f.Size > Array.MaxLength || f.StoredSize < 0 || !Hex.IsSha256(f.Sha256) || f.Compression is not ("br" or "none")
                || (f.Compression == "none" && f.Size != f.StoredSize))
                throw Bad("The package index is not valid.");
            // Files must cover the chunks in order without gaps or overlap. Empty files own no chunk, whatever their firstChunk says.
            if (f.ChunkCount < 0 || f.ChunkCount > chunkLengths.Length - next || (f.ChunkCount > 0 && f.FirstChunk != next)) throw Bad("The package index does not add up.");
            long stored = 0;
            for (var i = 0; i < f.ChunkCount; i++) stored += chunkLengths[next + i];
            if (stored != f.StoredSize) throw Bad("The package index does not add up.");
            next += f.ChunkCount;
        }
        if (next != chunkLengths.Length) throw Bad("The package holds data that belongs to no file.");
        if (!files.ContainsKey("index.html")) throw Bad("The package has no start page.");
    }

    static bool SafePath(string? path) =>
        path is { Length: > 0 and <= 1024 } && !path.Any(c => c is '\\' or ':' or < ' ' or '\u007f')
        && path.Split('/').All(part => part is not ("" or "." or ".."));

    public bool Contains(string path) => files.ContainsKey(path);

    /// <summary>Reads one whole file and checks its hash.</summary>
    public byte[] ReadFile(string path)
    {
        if (!files.TryGetValue(path, out var f)) throw new FileNotFoundException("The file is not in the package.", path);
        var data = new byte[f.Size];
        using Stream stored = f.Compression == "br" ? new BrotliStream(new StoredStream(this, f), CompressionMode.Decompress) : new StoredStream(this, f);
        try
        {
            if (stored.ReadAtLeast(data, data.Length, throwOnEndOfStream: false) != data.Length || stored.ReadByte() != -1) throw Bad("A file in the package has the wrong size.");
        }
        catch (Exception e) when (e is InvalidOperationException or InvalidDataException)
        {
            throw Bad("A file in the package is damaged.", e);
        }
        if (!Hex.Same(Hex.Sha256(data), f.Sha256)) throw Bad("A file in the package is damaged.");
        return data;
    }

    /// <summary>Decrypts and checks every file.</summary>
    public void VerifyAll(IProgress<double>? progress = null, CancellationToken ct = default)
    {
        long done = 0, total = Math.Max(1, files.Values.Sum(f => f.StoredSize));
        foreach (var f in files.Values.OrderBy(f => f.FirstChunk))
        {
            ct.ThrowIfCancellationRequested();
            ReadFile(f.Path);
            progress?.Report((double)(done += f.StoredSize) / total);
        }
    }

    byte[] Chunk(int i)
    {
        lock (gate)
        {
            for (var node = cache.First; node != null; node = node.Next)
                if (node.Value.Chunk == i)
                {
                    cache.Remove(node);
                    cache.AddFirst(node);
                    return node.Value.Data;
                }
            var data = Decrypt(chunkOffsets[i], chunkLengths[i], (ulong)i + 1);
            cache.AddFirst((i, data));
            if (cache.Count > CachedChunks) cache.RemoveLast();
            return data;
        }
    }

    byte[] Decrypt(long offset, int length, ulong counter)
    {
        var sealedData = ReadExact(file, offset, length + TagSize);
        Span<byte> nonce = stackalloc byte[12], aad = stackalloc byte[40];
        noncePrefix.CopyTo(nonce);
        BinaryPrimitives.WriteUInt64BigEndian(nonce[4..], counter);
        headerHash.CopyTo(aad);
        BinaryPrimitives.WriteUInt64BigEndian(aad[32..], counter);
        var plain = new byte[length];
        try { aes.Decrypt(nonce, sealedData.AsSpan(0, length), sealedData.AsSpan(length), plain, aad); }
        catch (AuthenticationTagMismatchException e) { throw Bad("The game package was changed or the key is wrong.", e); }
        return plain;
    }

    static byte[] ReadExact(SafeFileHandle handle, long offset, int count)
    {
        var buffer = new byte[count];
        for (var done = 0; done < count;)
        {
            var n = RandomAccess.Read(handle, buffer.AsSpan(done), offset + done);
            if (n == 0) throw Bad("The game package is cut off.");
            done += n;
        }
        return buffer;
    }

    static byte[] Inflate(byte[] data, int limit)
    {
        using var brotli = new BrotliStream(new MemoryStream(data), CompressionMode.Decompress);
        using var output = new MemoryStream();
        var buffer = new byte[81920];
        try
        {
            for (int n; (n = brotli.Read(buffer)) > 0;)
            {
                if (output.Length + n > limit) throw Bad("The package index is too large.");
                output.Write(buffer, 0, n);
            }
        }
        catch (InvalidOperationException e) { throw Bad("The package index is damaged.", e); }
        return output.ToArray();
    }

    static JockstarException Bad(string message, Exception? inner = null) => new("package_damaged", message, inner);

    public void Dispose()
    {
        lock (gate)
        {
            aes.Dispose();
            file.Dispose();
            cache.Clear();
        }
    }

    /// <summary>The stored (still compressed) bytes of one file, read a chunk at a time.</summary>
    sealed class StoredStream(JgameReader owner, JgameFile f) : Stream
    {
        int chunk, position;

        public override int Read(Span<byte> buffer)
        {
            if (chunk >= f.ChunkCount || buffer.IsEmpty) return 0;
            var data = owner.Chunk(f.FirstChunk + chunk);
            var n = Math.Min(buffer.Length, data.Length - position);
            data.AsSpan(position, n).CopyTo(buffer);
            position += n;
            if (position == data.Length) (chunk, position) = (chunk + 1, 0);
            return n;
        }

        public override int Read(byte[] buffer, int offset, int count) => Read(buffer.AsSpan(offset, count));
        public override bool CanRead => true;
        public override bool CanSeek => false;
        public override bool CanWrite => false;
        public override long Length => f.StoredSize;
        public override long Position { get => throw new NotSupportedException(); set => throw new NotSupportedException(); }
        public override void Flush() { }
        public override long Seek(long offset, SeekOrigin origin) => throw new NotSupportedException();
        public override void SetLength(long value) => throw new NotSupportedException();
        public override void Write(byte[] buffer, int offset, int count) => throw new NotSupportedException();
    }
}
