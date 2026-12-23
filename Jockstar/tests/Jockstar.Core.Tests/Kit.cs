using System.Buffers.Binary;
using System.Diagnostics;
using System.IO.Compression;
using System.IO.Pipes;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.DependencyInjection;

namespace Jockstar.Core.Tests;

/// <summary>Signing keys for one test run.</summary>
static class Keys
{
    public sealed record Signer(string Id, ECDsa Key, string[] Usage)
    {
        public Envelope Sign(object payload)
        {
            var bytes = JsonSerializer.SerializeToUtf8Bytes(payload, payload.GetType(), Json.Options);
            lock (Key) return new(Id, "ES256", Convert.ToBase64String(bytes), Convert.ToBase64String(Key.SignData(bytes, HashAlgorithmName.SHA256)));
        }
    }

    static Signer New(string usage) => new("k-" + usage, ECDsa.Create(ECCurve.NamedCurves.nistP256), [usage]);
    public static readonly Signer Release = New(KeyUsage.Release), License = New(KeyUsage.License), Update = New(KeyUsage.LauncherUpdate), Stranger = New(KeyUsage.Release) with { Id = "stranger" };

    public static readonly string TrustJson = Json.Write(new { keys = new[] { Release, License, Update }.Select(k => new { keyId = k.Id, usage = k.Usage, spki = Convert.ToBase64String(k.Key.ExportSubjectPublicKeyInfo()) }) });
    public static readonly TrustStore Trust = new(Json.Read<JsonElement>(TrustJson).GetProperty("keys").Deserialize<TrustKey[]>(Json.Options)!);
}

sealed record Build(string GameId, string BuildId, string Version, byte[] Package, byte[] Key, ReleasePayload Payload, Envelope Release);

/// <summary>A small .jgame writer. The hooks make packages that a real writer never would.</summary>
static class Writer
{
    public const int BlockSize = 4096;

    public sealed class Entry
    {
        public string path { get; set; } = "";
        public long size { get; set; }
        public string sha256 { get; set; } = "";
        public string compression { get; set; } = "none";
        public int firstChunk { get; set; }
        public int chunkCount { get; set; }
        public long storedSize { get; set; }
    }

    public static (byte[] Package, byte[] Key) Package(string gameId, string buildId, string version, IEnumerable<(string Path, byte[] Data)> files, int chunkSize = 1500,
        Action<List<Entry>, List<int>>? index = null, Func<object, object>? header = null)
    {
        var key = RandomNumberGenerator.GetBytes(32);
        var prefix = RandomNumberGenerator.GetBytes(4);
        var entries = new List<Entry>();
        var chunks = new List<byte[]>();
        foreach (var (path, data) in files)
        {
            var packed = Brotli(data);
            var stored = packed.Length < data.Length ? packed : data;
            var parts = stored.Chunk(chunkSize).ToList();
            entries.Add(new() { path = path, size = data.Length, sha256 = Hex.Sha256(data), compression = stored == packed ? "br" : "none", firstChunk = chunks.Count, chunkCount = parts.Count, storedSize = stored.Length });
            chunks.AddRange(parts);
        }
        var lengths = chunks.Select(c => c.Length).ToList();
        index?.Invoke(entries, lengths);
        var plainIndex = Brotli(JsonSerializer.SerializeToUtf8Bytes(new { files = entries, chunks = lengths }));
        object h = new { format = 1, gameId, buildId, version, keyId = buildId, noncePrefix = Convert.ToBase64String(prefix), chunkSize, chunkCount = chunks.Count, indexLen = plainIndex.Length + 16 };
        var headerBytes = JsonSerializer.SerializeToUtf8Bytes(header?.Invoke(h) ?? h);
        var output = new MemoryStream();
        output.Write("JGAME\0\0\u0001"u8);
        output.Write(BitConverter.GetBytes((uint)headerBytes.Length));
        output.Write(headerBytes);
        var hash = SHA256.HashData(output.ToArray());
        using var aes = new AesGcm(key, 16);
        ulong counter = 0;
        foreach (var plain in chunks.Prepend(plainIndex))
        {
            byte[] nonce = new byte[12], aad = new byte[40], cipher = new byte[plain.Length], tag = new byte[16];
            prefix.CopyTo(nonce, 0);
            BinaryPrimitives.WriteUInt64BigEndian(nonce.AsSpan(4), counter);
            hash.CopyTo(aad, 0);
            BinaryPrimitives.WriteUInt64BigEndian(aad.AsSpan(32), counter++);
            aes.Encrypt(nonce, plain, cipher, tag, aad);
            output.Write(cipher);
            output.Write(tag);
        }
        return (output.ToArray(), key);
    }

    static byte[] Brotli(byte[] data)
    {
        var o = new MemoryStream();
        using (var b = new BrotliStream(o, CompressionLevel.Optimal, true)) b.Write(data);
        return o.ToArray();
    }

    public static readonly AchievementDef[] Achievements = [new("first-win", "First Win", "Win once", "icons/a.png", null, false, 1), new("walker", "Walker", "Walk", null, null, false, 100)];

    public static Build Build(string gameId = "test-game", string version = "1.0.0", int size = 40_000, string? buildId = null)
    {
        buildId ??= Guid.NewGuid().ToString();
        var (package, key) = Package(gameId, buildId, version, [("index.html", Encoding.UTF8.GetBytes($"<!doctype html>{version}")), ("data.bin", RandomNumberGenerator.GetBytes(size)), ("text.js", Encoding.UTF8.GetBytes(new string('x', 9000)))]);
        var payload = new ReleasePayload("release", gameId, buildId, version, "stable", DateTimeOffset.UtcNow, "notes",
            new("p.jgame", package.Length, Hex.Sha256(package), BlockSize, [.. package.Chunk(BlockSize).Select(b => Hex.Sha256(b))]),
            new(480, 360, 30, true, false, false, "preserve-ratio", false, "auto", false, true, false, ["achievements", "saves", "profile", "presence"]), Achievements);
        return new(gameId, buildId, version, package, key, payload, Keys.Release.Sign(payload));
    }
}

sealed class TempFolder : IDisposable
{
    public string Path { get; } = Directory.CreateTempSubdirectory("jockstar-test-").FullName;
    public string this[string name] => System.IO.Path.Combine(Path, name);
    public void Dispose() { try { Directory.Delete(Path, true); } catch (IOException) { } }
}

/// <summary>A launcher core with its own data folder, connected to a fake server.</summary>
sealed class Core : IDisposable
{
    readonly bool ownsFolder;
    ServiceProvider services;
    readonly CoreTuning tuning;
    public TempFolder Folder { get; }
    public FakePlayer Player { get; } = new();

    public Core(FakeServer? server, TempFolder? folder = null, Func<string, long>? freeSpace = null, Action<string, string>? startUpdater = null, bool background = false, string? serverUrl = null, string? trust = null)
    {
        ownsFolder = folder == null;
        Folder = folder ?? new();
        Directory.CreateDirectory(Folder["app"]);
        File.WriteAllText(Folder["app/launcher.json"], Json.Write(new { serverUrl = serverUrl ?? server!.Url, channel = "stable" }));
        File.WriteAllText(Folder["app/trust.json"], trust ?? Keys.TrustJson);
        tuning = new()
        {
            RetryBase = TimeSpan.FromMilliseconds(10), RetryMax = TimeSpan.FromMilliseconds(100), MaxRetries = 4, Background = background, PasswordIterations = 1000, WindowsOnlyUpdates = false,
            OfflineProbe = TimeSpan.FromMilliseconds(100), FreeSpace = freeSpace ?? (_ => long.MaxValue), StartPlayer = Player.Start, StartUpdater = startUpdater ?? ((_, _) => { }),
            PlayerConnect = TimeSpan.FromSeconds(10), PlayerStop = TimeSpan.FromSeconds(1), Version = "1.0.0"
        };
        services = Provide();
    }

    ServiceProvider Provide() => new ServiceCollection().AddSingleton(tuning).AddJockstarCore(new(Folder["app"], Folder["data"])).BuildServiceProvider();

    /// <summary>Closes everything and starts again on the same data, like closing and opening the launcher.</summary>
    public void Restart()
    {
        services.Dispose();
        services = Provide();
    }

    public T Get<T>() where T : notnull => services.GetRequiredService<T>();
    public IDownloadService Downloads => Get<IDownloadService>();
    public ILibraryService Library => Get<ILibraryService>();
    public ProgressStore Store => Get<ProgressStore>();
    public string UserId => Get<ApiClient>().UserId!;
    public string GameFolder => Folder["data/Games/test-game"];

    public async Task<Core> SignInAsync(string name = "player_one")
    {
        await Get<IAccountService>().LoginAsync(name, "password1");
        await Library.RefreshAsync();
        return this;
    }

    public LibraryEntry Entry(string id = "test-game") => Library.Entries.Single(e => e.Game.Id == id);
    public DownloadItem? Item(string id = "test-game") => Downloads.Items.FirstOrDefault(i => i.GameId == id);

    public async Task<Core> InstallAsync(string id = "test-game")
    {
        await Downloads.EnqueueAsync(id);
        await Wait.For(() => Item(id)?.State is DownloadState.Completed or DownloadState.Failed, () => Item(id)?.ToString());
        Assert.True(Item(id)!.State == DownloadState.Completed, Item(id)!.Error);
        return this;
    }

    public void Dispose()
    {
        services.Dispose();
        if (ownsFolder) Folder.Dispose();
    }
}

static class Wait
{
    public static async Task For(Func<bool> condition, Func<string?>? describe = null, int seconds = 15)
    {
        var clock = Stopwatch.StartNew();
        while (!condition())
        {
            if (clock.Elapsed.TotalSeconds > seconds) Assert.Fail("Timed out. " + describe?.Invoke());
            await Task.Delay(5);
        }
    }
}

/// <summary>Speaks the pipe protocol in place of JockstarPlayer.exe.</summary>
sealed class FakePlayer
{
    static int nextPid = 1_000_000_000; // far above real process ids
    public Func<PipeChannel, PlayerStart, Task<int>> Script { get; set; } = (_, _) => Task.FromResult(0);
    public int? WrongPid { get; set; }
    public bool Killed { get; private set; }
    public int LastPid { get; private set; }

    public IPlayerProcess Start(string appDir, string pipeName) => new Handle(this, pipeName);

    public static async Task RunUntilStopped(PipeChannel pipe)
    {
        await pipe.SendAsync(new { t = "state", state = "running" });
        while (await pipe.ReadLineAsync() is { } line && !line.Contains("\"stop\"")) { }
    }

    sealed class Handle : IPlayerProcess
    {
        readonly FakePlayer owner;
        readonly TaskCompletionSource<int> exit = new(TaskCreationOptions.RunContinuationsAsynchronously);
        NamedPipeClientStream? pipe;
        public int Id { get; } = Interlocked.Increment(ref nextPid);
        public Task<int> Exited => exit.Task;

        public Handle(FakePlayer owner, string name)
        {
            this.owner = owner;
            owner.LastPid = Id;
            _ = RunAsync(name);
        }

        async Task RunAsync(string name)
        {
            var code = 99;
            try
            {
                pipe = new NamedPipeClientStream(".", name, PipeDirection.InOut, PipeOptions.Asynchronous | PipeOptions.CurrentUserOnly);
                await pipe.ConnectAsync(5000);
                using var channel = new PipeChannel(pipe);
                await channel.SendAsync(new { t = "hello", pid = owner.WrongPid ?? Id });
                var start = Json.Read<PlayerStart>((await channel.ReadLineAsync())!)!;
                code = await owner.Script(channel, start);
            }
            catch (Exception e) when (e is IOException or ArgumentNullException or ObjectDisposedException) { }
            exit.TrySetResult(code);
        }

        public void Close() => Kill();
        public void Kill()
        {
            owner.Killed = true;
            pipe?.Dispose();
            exit.TrySetResult(-1);
        }
        public void Dispose() { }
    }
}
