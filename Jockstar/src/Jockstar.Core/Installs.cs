using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.Extensions.Logging;

namespace Jockstar.Core;

/// <summary>install.json, beside the package. It lets another launcher database find the install again.</summary>
public sealed record InstallInfo(string GameId, string BuildId, string Version, DateTimeOffset InstalledAt, bool Launched);

public sealed record Install(string GameId, string Folder, InstallInfo Info, Envelope ReleaseEnvelope, ReleasePayload Release, bool NeedsRepair, bool CanRollback)
{
    public string PackagePath => Path.Combine(Folder, Installs.Package);
    public string BuildId => Release.BuildId;
}

/// <summary>
/// The installed games on disk. New files are renamed into place in an order that <see cref="Recover"/> can finish
/// after a crash at any point, and the previous build stays beside the new one until the new one has run.
/// </summary>
public sealed class Installs(Db db, TrustStore trust, SettingsService settings, ILogger<Installs> log)
{
    public const string Package = "package.jgame", Release = "release.json", InfoFile = "install.json",
        PrevPackage = "package.prev.jgame", PrevRelease = "release.prev.json", NewPackage = "package.new.jgame", NewRelease = "release.new.json";
    static readonly string[] Managed = [Package, Release, InfoFile, PrevPackage, PrevRelease, NewPackage, NewRelease];

    readonly Lock gate = new();
    readonly Dictionary<string, Install> installs = [];
    bool loaded;

    /// <summary>The game id whose install changed.</summary>
    public event Action<string>? Changed;

    /// <summary>One change to the files of installed games at a time.</summary>
    public SemaphoreSlim Mutation { get; } = new(1, 1);

    public IReadOnlyList<Install> All { get { lock (gate) { Load(); return [.. installs.Values]; } } }
    public Install? Find(string gameId) { lock (gate) { Load(); return installs.GetValueOrDefault(gameId); } }

    void Load()
    {
        if (loaded) return;
        loaded = true;
        foreach (var (id, folder, repair) in db.Query("SELECT gameId, folder, needsRepair FROM installs", r => (r.GetString(0), r.GetString(1), r.GetBoolean(2))))
            if (TryRead(id, folder, repair, out var install) && install != null) installs[id] = install;
    }

    /// <summary>False when the folder could not be read right now, for example because a file is locked.</summary>
    bool TryRead(string gameId, string folder, bool needsRepair, out Install? install)
    {
        install = null;
        try
        {
            Recover(folder);
            var releasePath = Path.Combine(folder, Release);
            if (!File.Exists(releasePath)) return true;
            var envelope = Json.Read<Envelope>(File.ReadAllText(releasePath));
            var release = trust.VerifyRelease(envelope);
            if (release.GameId != gameId) return true;
            var package = new FileInfo(Path.Combine(folder, Package));
            var info = ReadInfo(folder);
            if (info?.BuildId != release.BuildId)
                Disk.WriteAtomic(Path.Combine(folder, InfoFile), JsonSerializer.SerializeToUtf8Bytes(info = new(gameId, release.BuildId, release.Version, DateTimeOffset.UtcNow, false), Json.Options));
            install = new(gameId, folder, info, envelope!, release, needsRepair || !package.Exists || package.Length != release.Package.Size,
                File.Exists(Path.Combine(folder, PrevPackage)) && File.Exists(Path.Combine(folder, PrevRelease)));
            return true;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or JsonException or JockstarException)
        {
            log.LogWarning("The install of {Game} could not be read: {Message}", gameId, e.Message);
            return e is JsonException or JockstarException;
        }
    }

    static InstallInfo? ReadInfo(string folder)
    {
        try { return Json.Read<InstallInfo>(File.ReadAllText(Path.Combine(folder, InfoFile))); }
        catch (Exception e) when (e is IOException or JsonException) { return null; }
    }

    void Reload(string gameId, string folder, bool needsRepair)
    {
        lock (gate)
        {
            Load();
            if (!TryRead(gameId, folder, needsRepair, out var install)) return;
            if (install != null)
            {
                db.Exec("INSERT INTO installs VALUES (?1, ?2, ?3) ON CONFLICT (gameId) DO UPDATE SET folder = ?2, needsRepair = ?3", gameId, folder, needsRepair);
                installs[gameId] = install;
            }
            else
            {
                db.Exec("DELETE FROM installs WHERE gameId = ?1", gameId);
                installs.Remove(gameId);
            }
        }
        Changed?.Invoke(gameId);
    }

    public void SetNeedsRepair(string gameId, bool value)
    {
        if (Find(gameId) is { } i) Reload(gameId, i.Folder, value);
    }

    /// <summary>Puts a verified package into use. Both source files must be on the same drive as the install.</summary>
    public void Activate(string gameId, string folder, string packagePath, string releasePath, bool keepPrevious)
    {
        Directory.CreateDirectory(folder);
        Disk.Move(releasePath, Path.Combine(folder, NewRelease));
        Disk.Move(packagePath, Path.Combine(folder, NewPackage));
        if (!keepPrevious && File.Exists(Path.Combine(folder, Package)))
        {
            // The replaced package is damaged or unwanted. The new one is already in the folder, so nothing playable is lost.
            Disk.Delete(Path.Combine(folder, Package));
            Disk.Delete(Path.Combine(folder, Release));
        }
        Recover(folder);
        Reload(gameId, folder, false);
    }

    /// <summary>Finishes an activation that stopped halfway, or drops it when the new package never arrived.</summary>
    static void Recover(string folder)
    {
        string P(string name) => Path.Combine(folder, name);
        if (File.Exists(P(NewPackage)) && !File.Exists(P(NewRelease))) Disk.Delete(P(NewPackage)); // never made by Activate, which moves the release first
        if (File.Exists(P(NewPackage)))
        {
            if (File.Exists(P(Package))) Disk.Move(P(Package), P(PrevPackage));
            if (File.Exists(P(Release))) Disk.Move(P(Release), P(PrevRelease));
            Disk.Move(P(NewPackage), P(Package));
        }
        if (!File.Exists(P(NewRelease))) return;
        if (File.Exists(P(Package)) && !File.Exists(P(Release))) Disk.Move(P(NewRelease), P(Release));
        else Disk.Delete(P(NewRelease));
    }

    /// <summary>Called after the first good run of a build. Its predecessor is not needed any more.</summary>
    public void MarkLaunched(string gameId)
    {
        if (Find(gameId) is not { Info.Launched: false } i) return;
        Disk.WriteAtomic(Path.Combine(i.Folder, InfoFile), JsonSerializer.SerializeToUtf8Bytes(i.Info with { Launched = true }, Json.Options));
        Disk.Delete(Path.Combine(i.Folder, PrevPackage));
        Disk.Delete(Path.Combine(i.Folder, PrevRelease));
        Reload(gameId, i.Folder, i.NeedsRepair);
    }

    public async Task RollbackAsync(string gameId, CancellationToken ct)
    {
        var i = Find(gameId) is { CanRollback: true } found ? found : throw new JockstarException("no_rollback", "There is no earlier version to go back to.");
        string prevPackage = Path.Combine(i.Folder, PrevPackage), prevRelease = Path.Combine(i.Folder, PrevRelease);
        var release = trust.VerifyRelease(Json.Read<Envelope>(await File.ReadAllTextAsync(prevRelease, ct)));
        if (release.GameId != gameId || (await FindBadBlocksAsync(prevPackage, release.Package, null, ct)).Count > 0)
            throw new JockstarException("package_damaged", "The earlier version is damaged, so the present version stays.");
        Activate(gameId, i.Folder, prevPackage, prevRelease, keepPrevious: false);
    }

    /// <summary>Removes the files that Jockstar made. Anything else in the folder stays.</summary>
    public void Remove(string gameId)
    {
        if (Find(gameId) is not { } i) return;
        foreach (var name in Managed) Disk.Delete(Path.Combine(i.Folder, name));
        if (!Directory.EnumerateFileSystemEntries(i.Folder).Any()) Directory.Delete(i.Folder);
        Reload(gameId, i.Folder, false);
    }

    public int Discover()
    {
        var added = 0;
        foreach (var library in settings.Current.LibraryFolders)
        {
            if (!Directory.Exists(library)) continue;
            foreach (var folder in Directory.EnumerateDirectories(library))
            {
                var id = Path.GetFileName(folder);
                if (!Ids.IsGame(id) || Find(id) != null || !File.Exists(Path.Combine(folder, Release))) continue;
                Reload(id, folder, false);
                if (Find(id) != null) added++;
            }
        }
        return added;
    }

    /// <summary>Returns the blocks that are missing or differ from the signed release.</summary>
    public static async Task<List<int>> FindBadBlocksAsync(string path, PackageInfo package, IProgress<double>? progress, CancellationToken ct)
    {
        var bad = new List<int>();
        if (!File.Exists(path)) return [.. Enumerable.Range(0, package.Blocks.Count)];
        await using var file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read | FileShare.Delete, 1, FileOptions.Asynchronous | FileOptions.SequentialScan);
        var buffer = new byte[Math.Min(package.BlockSize, package.Size)];
        for (var i = 0; i < package.Blocks.Count; i++)
        {
            file.Position = (long)i * package.BlockSize;
            var block = buffer.AsMemory(0, package.BlockLength(i));
            var read = file.Position < file.Length ? await file.ReadAtLeastAsync(block, block.Length, throwOnEndOfStream: false, ct) : 0;
            if (read != block.Length || !Hex.Same(Hex.Sha256(block.Span), package.Blocks[i])) bad.Add(i);
            progress?.Report((i + 1.0) / package.Blocks.Count);
        }
        return bad;
    }
}

public sealed record License(Envelope Envelope, LicensePayload Payload, byte[] ContentKey);

/// <summary>Gets, checks, and keeps play licenses. Content keys are encrypted for this Windows user and never logged.</summary>
public sealed class Licenses(Db db, ApiClient api, TrustStore trust, ISecretProtector protector, TimeProvider clock, ILogger<Licenses> log)
{
    static readonly TimeSpan RenewUnder = TimeSpan.FromDays(20);

    /// <summary>Everything that must hold before a content key may be used. The player runs the same check.</summary>
    public static LicensePayload Check(TrustStore trust, Envelope? envelope, byte[] contentKey, string gameId, string buildId, string userId, DateTimeOffset now)
    {
        var p = trust.Verify<LicensePayload>(envelope, KeyUsage.License);
        if (p.GameId != gameId || p.BuildId != buildId || p.UserId != userId) throw new JockstarException("bad_license", "The license is for another game or account.");
        if (!Hex.IsSha256(p.ContentKeySha256) || !CryptographicOperations.FixedTimeEquals(SHA256.HashData(contentKey), Convert.FromHexString(p.ContentKeySha256)))
            throw new JockstarException("bad_license", "The license does not match its key.");
        if (now < p.IssuedAt - TimeSpan.FromDays(1)) throw new JockstarException("clock", "The clock of this PC is wrong. Set the right date and time, then try again.");
        if (now > p.OfflineUntil) throw new JockstarException("license_expired", "The offline time for this game is over. Connect to the internet once to renew it.");
        return p;
    }

    /// <summary>The stored license, or null when it is missing or not valid now.</summary>
    public License? Find(string gameId, string buildId)
    {
        if (api.UserId is not { } user) return null;
        var row = db.One("SELECT license, contentKey FROM licenses WHERE userId = ?1 AND buildId = ?2", r => new { License = r.GetString(0), Key = r.GetFieldValue<byte[]>(1) }, user, buildId);
        if (row == null) return null;
        try
        {
            var envelope = Json.Read<Envelope>(row.License)!;
            var key = protector.Unprotect(row.Key);
            var payload = Check(trust, envelope, key, gameId, buildId, user, clock.GetUtcNow());
            return payload.DeviceId == api.DeviceId ? new(envelope, payload, key) : null;
        }
        catch (Exception e) when (e is JockstarException or CryptographicException or JsonException)
        {
            log.LogInformation("The stored license for {Game} cannot be used: {Message}", gameId, e.Message);
            return null;
        }
    }

    public async Task<License> FetchAsync(string gameId, string buildId, CancellationToken ct)
    {
        var grant = await api.SendAsync<LicenseGrant>(HttpMethod.Post, $"games/{gameId}/builds/{buildId}/license", new { deviceId = api.DeviceId }, ct);
        var user = api.UserId ?? throw Failures.SignIn();
        byte[] key;
        try { key = Convert.FromBase64String(grant.ContentKey); }
        catch (FormatException e) { throw new JockstarException("bad_license", "The server sent a damaged license.", e); }
        var payload = Check(trust, grant.License, key, gameId, buildId, user, clock.GetUtcNow());
        if (payload.DeviceId != api.DeviceId) throw new JockstarException("bad_license", "The license is for another PC.");
        db.Exec("INSERT INTO licenses VALUES (?1, ?2, ?3, ?4, ?5) ON CONFLICT (userId, buildId) DO UPDATE SET license = ?4, contentKey = ?5",
            user, gameId, buildId, Json.Write(grant.License), protector.Protect(key));
        return new(grant.License, payload, key);
    }

    /// <summary>The stored license when it is good, otherwise a new one from the server.</summary>
    public async Task<License> GetAsync(string gameId, string buildId, CancellationToken ct)
    {
        if (Find(gameId, buildId) is { } stored) return stored;
        try { return await FetchAsync(gameId, buildId, ct); }
        catch (JockstarException e) when (e.Code == "offline")
        {
            throw new JockstarException("license_required", "This game needs a license check. Connect to the internet once, then you can play offline again.", e);
        }
    }

    public async Task RenewAsync(IEnumerable<Install> installs, CancellationToken ct)
    {
        foreach (var i in installs)
        {
            if (Find(i.GameId, i.BuildId) is { } l && l.Payload.OfflineUntil - clock.GetUtcNow() > RenewUnder) continue;
            try { await FetchAsync(i.GameId, i.BuildId, ct); }
            catch (JockstarException e) when (e.Code is not ("offline" or "sign_in")) { log.LogWarning("The license for {Game} was not renewed: {Message}", i.GameId, e.Message); }
        }
    }

    public void Forget(string gameId) => db.Exec("DELETE FROM licenses WHERE gameId = ?1", gameId);
}
