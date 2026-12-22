using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Jockstar.Core;

// Linked into Jockstar.Updater, so this file may only depend on Contracts.cs and the base library.

public static class Json
{
    public static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Web)
    {
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
        MaxDepth = 32
    };

    public static string Write<T>(T value) => JsonSerializer.Serialize(value, Options);
    public static T? Read<T>(string text) => JsonSerializer.Deserialize<T>(text, Options);
    public static T? Read<T>(ReadOnlySpan<byte> utf8) => JsonSerializer.Deserialize<T>(utf8, Options);
}

public static class KeyUsage
{
    public const string Release = "release", License = "license", LauncherUpdate = "launcher-update";
}

public sealed record Envelope(string KeyId, string Alg, string Payload, string Signature);
public sealed record TrustKey(string KeyId, IReadOnlyList<string> Usage, string Spki);

public sealed record PackageInfo(string? FileName, long Size, string Sha256, int BlockSize, IReadOnlyList<string> Blocks)
{
    public int BlockLength(int index) => (int)Math.Min(BlockSize, Size - (long)index * BlockSize);
}
public sealed record GameRuntime(int StageWidth, int StageHeight, int Framerate, bool Interpolation, bool Turbo, bool HighQualityPen,
    string? ResizeMode, bool FullscreenDefault, string? StartMode, bool MouseLock, bool Gamepad, bool AllowNetwork, IReadOnlyList<string>? Permissions);
public sealed record ReleasePayload(string Type, string GameId, string BuildId, string Version, string? Channel, DateTimeOffset ReleasedAt,
    string? Notes, PackageInfo Package, GameRuntime Runtime, IReadOnlyList<AchievementDef>? Achievements);
public sealed record LicensePayload(string Type, string LicenseId, string UserId, string DeviceId, string GameId, string BuildId, string KeyId,
    string ContentKeySha256, DateTimeOffset IssuedAt, DateTimeOffset OfflineUntil);
public sealed record LauncherUpdatePayload(string Type, string Version, string? Channel, DateTimeOffset ReleasedAt, string? Notes, string Url,
    string FileName, long Size, string Sha256);

/// <summary>What the launcher hands to the updater, written to a local temp folder.</summary>
public sealed record UpdateJob(Envelope Update, string InstallerPath, string TrustPath, string CurrentVersion, string LauncherPath, int LauncherPid);

public sealed class TrustStore
{
    const string P256 = "1.2.840.10045.3.1.7";
    readonly Dictionary<string, (HashSet<string> Usages, byte[] Spki)> keys = [];

    public TrustStore(IEnumerable<TrustKey> source)
    {
        foreach (var key in source)
            if (!keys.TryAdd(key.KeyId, ([.. key.Usage], Convert.FromBase64String(key.Spki))))
                throw new JockstarException("bad_trust", $"The trust file lists key {key.KeyId} twice.");
    }

    sealed record TrustFile(IReadOnlyList<TrustKey>? Keys);

    public static TrustStore Load(string path) => new(Json.Read<TrustFile>(File.ReadAllText(path))?.Keys ?? []);

    /// <summary>Checks the key, its usage, the signature, and the payload type, and only then parses the payload.</summary>
    public T Verify<T>(Envelope? envelope, string usage) where T : class
    {
        try
        {
            if (envelope is null || envelope.Alg != "ES256") throw Bad("The signature format is not supported.");
            if (envelope.KeyId is null || !keys.TryGetValue(envelope.KeyId, out var key)) throw Bad("The signing key is not trusted.");
            if (!key.Usages.Contains(usage)) throw Bad("The signing key is not allowed for this use.");
            var payload = Convert.FromBase64String(envelope.Payload);
            var signature = Convert.FromBase64String(envelope.Signature);
            using var ecdsa = ECDsa.Create();
            ecdsa.ImportSubjectPublicKeyInfo(key.Spki, out _);
            if (ecdsa.ExportParameters(false).Curve.Oid.Value != P256) throw Bad("The signing key is not a P-256 key.");
            if (signature.Length != 64 || !ecdsa.VerifyData(payload, signature, HashAlgorithmName.SHA256, DSASignatureFormat.IeeeP1363FixedFieldConcatenation))
                throw Bad("The signature is not valid.");
            using var doc = JsonDocument.Parse(payload);
            if (doc.RootElement.GetProperty("type").GetString() != usage) throw Bad("The signed data is of the wrong type.");
            return doc.RootElement.Deserialize<T>(Json.Options) ?? throw Bad("The signed data is empty.");
        }
        catch (Exception e) when (e is FormatException or JsonException or CryptographicException or KeyNotFoundException or ArgumentNullException or InvalidOperationException)
        {
            throw Bad("The signed data is damaged.", e);
        }
    }

    public ReleasePayload VerifyRelease(Envelope? envelope)
    {
        var r = Verify<ReleasePayload>(envelope, KeyUsage.Release);
        var p = r.Package;
        if (!Ids.IsGame(r.GameId) || !Guid.TryParseExact(r.BuildId, "D", out _) || string.IsNullOrEmpty(r.Version) || r.Runtime is null
            || p is null || p.Size <= 0 || p.BlockSize is < 1024 or > 64 * 1024 * 1024 || p.Blocks is null || !Hex.IsSha256(p.Sha256)
            || p.Blocks.Count != (p.Size + p.BlockSize - 1) / p.BlockSize || !p.Blocks.All(Hex.IsSha256))
            throw Bad("The release description is not valid.");
        return r;
    }

    static JockstarException Bad(string message, Exception? inner = null) => new("bad_signature", message, inner);
}

public static class Hex
{
    public static bool IsSha256(string? s) => s is { Length: 64 } && s.All(char.IsAsciiHexDigit);
    public static string Sha256(ReadOnlySpan<byte> data) => Convert.ToHexStringLower(SHA256.HashData(data));
    public static bool Same(string a, string b) => string.Equals(a, b, StringComparison.OrdinalIgnoreCase);

    public static async Task<string> Sha256FileAsync(string path, CancellationToken ct = default)
    {
        await using var s = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20, FileOptions.Asynchronous | FileOptions.SequentialScan);
        return Convert.ToHexStringLower(await SHA256.HashDataAsync(s, ct));
    }
}

public static class Ids
{
    /// <summary>Game ids become folder names, so everything read from outside passes through here.</summary>
    public static bool IsGame(string? id) => id is { Length: >= 3 and <= 40 } && id.All(c => c is >= 'a' and <= 'z' or >= '0' and <= '9' or '-');
    public static bool IsAchievement(string? id) => id is { Length: >= 1 and <= 48 } && id.All(c => c is >= 'a' and <= 'z' or >= '0' and <= '9' or '-' or '_');
}

public static class SemVer
{
    /// <summary>Semantic Versioning 2.0 order. Build metadata is ignored. Text that is not a version sorts first.</summary>
    public static int Compare(string? a, string? b)
    {
        var (na, pa) = Split(a);
        var (nb, pb) = Split(b);
        for (var i = 0; i < 3; i++)
            if (na[i] != nb[i]) return na[i].CompareTo(nb[i]);
        if (pa.Length == 0 || pb.Length == 0) return pb.Length.CompareTo(pa.Length);
        for (var i = 0; i < Math.Min(pa.Length, pb.Length); i++)
        {
            bool ia = long.TryParse(pa[i], out var x), ib = long.TryParse(pb[i], out var y);
            var c = ia && ib ? x.CompareTo(y) : ia ? -1 : ib ? 1 : string.CompareOrdinal(pa[i], pb[i]);
            if (c != 0) return c;
        }
        return pa.Length.CompareTo(pb.Length);
    }

    static (long[] Numbers, string[] Pre) Split(string? v)
    {
        v = (v ?? "").Trim().TrimStart('v').Split('+')[0];
        var dash = v.IndexOf('-');
        var parts = (dash < 0 ? v : v[..dash]).Split('.');
        var numbers = new long[3];
        for (var i = 0; i < 3; i++)
            numbers[i] = i < parts.Length && long.TryParse(parts[i], out var n) ? n : i == 0 ? -1 : 0;
        return (numbers, dash < 0 ? [] : v[(dash + 1)..].Split('.'));
    }
}
