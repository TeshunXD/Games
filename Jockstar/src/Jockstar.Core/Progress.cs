using System.Diagnostics;
using System.Net;
using System.Text;
using System.Text.Json;
using Microsoft.Data.Sqlite;
using Microsoft.Extensions.Logging;

namespace Jockstar.Core;

public sealed record LocalSave(byte[] Data, string Sha256, DateTimeOffset ModifiedAt, int BaseVersion, string? BaseSha, DateTimeOffset? LastSyncAt, SaveSlotMeta? Cloud, bool Conflict)
{
    public bool Dirty => Sha256 != BaseSha;
}

/// <summary>Achievements, saves, and play sessions in SQLite. The player writes here directly, so progress survives a closed launcher.</summary>
public sealed class ProgressStore(Db db, JockstarPaths paths)
{
    public const int SaveLimit = 512 * 1024;
    const int HistoryFiles = 10;

    // ---- achievements ----

    /// <summary>Merges progress: highest value, earliest unlock. Returns the stored row and whether this call unlocked it.</summary>
    public (AchievementProgress Row, bool UnlockedNow, bool Changed) Report(string userId, string gameId, AchievementDef def, int progress, bool unlock)
    {
        var goal = Math.Max(1, def.MaxProgress);
        return db.Write(c =>
        {
            var old = ReadRow(c, userId, gameId, def.Id);
            var value = Math.Clamp(unlock ? goal : Math.Max(progress, old?.Progress ?? 0), 0, goal);
            var row = new AchievementProgress(gameId, def.Id, value, old?.UnlockedAt ?? (value >= goal ? DateTimeOffset.UtcNow : null));
            var changed = old == null ? value > 0 : old.Progress != value || old.UnlockedAt != row.UnlockedAt;
            if (changed) WriteRow(c, userId, row, dirty: true);
            return (row, old?.UnlockedAt == null && row.UnlockedAt != null, changed);
        });
    }

    static AchievementProgress Map(SqliteDataReader r) => new(r.GetString(0), r.GetString(1), r.GetInt32(2), r.TimeOrNull(3));

    static AchievementProgress? ReadRow(SqliteConnection c, string userId, string gameId, string id)
    {
        using var r = Db.Command(c, "SELECT gameId, id, progress, unlockedAt FROM achievements WHERE userId = ?1 AND gameId = ?2 AND id = ?3", userId, gameId, id).ExecuteReader();
        return r.Read() ? Map(r) : null;
    }

    static void WriteRow(SqliteConnection c, string userId, AchievementProgress a, bool dirty) => Db.Command(c,
        "INSERT INTO achievements VALUES (?1, ?2, ?3, ?4, ?5, ?6) ON CONFLICT (userId, gameId, id) DO UPDATE SET progress = ?4, unlockedAt = ?5, dirty = ?6",
        userId, a.GameId, a.Id, a.Progress, a.UnlockedAt, dirty).ExecuteNonQuery();

    public List<AchievementProgress> Achievements(string userId, string? gameId = null) =>
        db.Query("SELECT gameId, id, progress, unlockedAt FROM achievements WHERE userId = ?1 AND (?2 IS NULL OR gameId = ?2)", Map, userId, gameId);

    public List<AchievementProgress> DirtyAchievements(string userId) =>
        db.Query("SELECT gameId, id, progress, unlockedAt FROM achievements WHERE userId = ?1 AND dirty = 1", Map, userId);

    /// <summary>Merges the server's rows. A row stays marked for upload while this PC knows more than the server.</summary>
    public bool MergeFromServer(string userId, IEnumerable<AchievementProgress> items) => db.Write(c =>
    {
        var changed = false;
        foreach (var remote in items)
        {
            if (!Ids.IsGame(remote.GameId) || !Ids.IsAchievement(remote.Id)) continue;
            var local = ReadRow(c, userId, remote.GameId, remote.Id);
            var merged = remote with
            {
                Progress = Math.Max(remote.Progress, local?.Progress ?? 0),
                UnlockedAt = remote.UnlockedAt is { } a && local?.UnlockedAt is { } b ? (a < b ? a : b) : remote.UnlockedAt ?? local?.UnlockedAt
            };
            var ahead = merged.Progress > remote.Progress || Db.Text(merged.UnlockedAt ?? default) != Db.Text(remote.UnlockedAt ?? default);
            changed |= local != merged;
            WriteRow(c, userId, merged, ahead);
        }
        return changed;
    });

    // ---- play sessions ----

    public string BeginSession(string userId, string gameId, int pid)
    {
        var id = Guid.NewGuid().ToString();
        var now = DateTimeOffset.UtcNow;
        db.Exec("INSERT INTO play_sessions VALUES (?1, ?2, ?3, ?4, ?4, 0, ?5, 0)", id, userId, gameId, now, pid);
        return id;
    }

    /// <summary>Called every few seconds, so a crash or power cut loses almost no play time.</summary>
    public void TouchSession(string id, TimeSpan played, bool end = false) =>
        db.Exec("UPDATE play_sessions SET endedAt = ?2, seconds = ?3, pid = CASE WHEN ?4 THEN NULL ELSE pid END WHERE id = ?1", id, DateTimeOffset.UtcNow, (long)played.TotalSeconds, end);

    public sealed record PlaySession(string Id, string GameId, DateTimeOffset StartedAt, DateTimeOffset EndedAt, long Seconds);

    /// <summary>A player process that still runs from before the launcher was closed.</summary>
    public (string GameId, int Pid)? RunningPlayer(Func<int, bool> alive)
    {
        foreach (var (id, game, pid) in db.Query("SELECT id, gameId, pid FROM play_sessions WHERE pid IS NOT NULL ORDER BY startedAt DESC", r => (r.GetString(0), r.GetString(1), r.GetInt32(2))))
        {
            if (alive(pid)) return (game, pid);
            db.Exec("UPDATE play_sessions SET pid = NULL WHERE id = ?1", id);
        }
        return null;
    }

    public List<PlaySession> FinishedSessions(string userId) => db.Query(
        "SELECT id, gameId, startedAt, endedAt, seconds FROM play_sessions WHERE userId = ?1 AND synced = 0 AND pid IS NULL ORDER BY startedAt",
        r => new PlaySession(r.GetString(0), r.GetString(1), r.Time(2), r.Time(3), r.GetInt64(4)), userId);

    /// <summary>Counts the session into the cached server total in the same step, so the shown play time never drops.</summary>
    public void MarkSynced(string userId, PlaySession s) => db.Write(c =>
    {
        if (Db.Command(c, "UPDATE play_sessions SET synced = 1 WHERE id = ?1 AND synced = 0", s.Id).ExecuteNonQuery() == 1)
            Db.Command(c, "INSERT INTO playtime VALUES (?1, ?2, ?3, ?4) ON CONFLICT (userId, gameId) DO UPDATE SET seconds = seconds + ?3, lastPlayedAt = max(coalesce(lastPlayedAt, ''), ?4)",
                userId, s.GameId, s.Seconds, s.EndedAt).ExecuteNonQuery();
    });

    public void SetServerPlaytime(string userId, IEnumerable<PlaytimeEntry> items) => db.Write(c =>
    {
        foreach (var i in items)
            Db.Command(c, "INSERT INTO playtime VALUES (?1, ?2, ?3, ?4) ON CONFLICT (userId, gameId) DO UPDATE SET seconds = ?3, lastPlayedAt = ?4", userId, i.GameId, i.Seconds, i.LastPlayedAt).ExecuteNonQuery();
    });

    public Dictionary<string, (long Seconds, DateTimeOffset? Last)> Playtime(string userId) => db.Query(
        """
        SELECT gameId, sum(seconds), max(last) FROM (
            SELECT gameId, seconds, lastPlayedAt AS last FROM playtime WHERE userId = ?1
            UNION ALL SELECT gameId, seconds, endedAt FROM play_sessions WHERE userId = ?1 AND synced = 0)
        GROUP BY gameId
        """, r => (r.GetString(0), r.GetInt64(1), r.TimeOrNull(2)), userId).ToDictionary(x => x.Item1, x => (x.Item2, x.Item3));

    // ---- saves ----
    // A game's saves are one JSON object {key: value}. It is the single cloud slot "main".

    public LocalSave? Save(string userId, string gameId) => db.One(
        "SELECT data, sha256, modifiedAt, baseVersion, baseSha, lastSyncAt, cloud, conflict FROM saves WHERE userId = ?1 AND gameId = ?2",
        r => new LocalSave(r.GetFieldValue<byte[]>(0), r.GetString(1), r.Time(2), r.GetInt32(3), r.Str(4), r.TimeOrNull(5), r.Str(6) is { } j ? Json.Read<SaveSlotMeta>(j) : null, r.GetBoolean(7)),
        userId, gameId);

    public Dictionary<string, string> SaveValues(string userId, string gameId) =>
        Save(userId, gameId) is { } s ? Json.Read<Dictionary<string, string>>(s.Data) ?? [] : [];

    /// <summary>Sets one key, or removes it when value is null.</summary>
    public void SetSaveValue(string userId, string gameId, string key, string? value) => db.Write(c =>
    {
        var row = Db.Command(c, "SELECT data FROM saves WHERE userId = ?1 AND gameId = ?2", userId, gameId).ExecuteScalar() as byte[];
        var values = row == null ? [] : Json.Read<SortedDictionary<string, string>>(row) ?? [];
        if (value == null ? !values.Remove(key) : values.TryGetValue(key, out var old) && old == value) return;
        if (value != null) values[key] = value;
        var data = JsonSerializer.SerializeToUtf8Bytes(values, SaveJson);
        if (data.Length > SaveLimit) throw new JockstarException("save_full", "The save is over the limit of 512 KB.");
        Db.Command(c, "INSERT INTO saves (userId, gameId, data, sha256, modifiedAt) VALUES (?1, ?2, ?3, ?4, ?5) ON CONFLICT (userId, gameId) DO UPDATE SET data = ?3, sha256 = ?4, modifiedAt = ?5",
            userId, gameId, data, Hex.Sha256(data), DateTimeOffset.UtcNow).ExecuteNonQuery();
    });

    // Without this, every character outside ASCII would take six bytes of the limit.
    static readonly JsonSerializerOptions SaveJson = new() { Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping };

    public static bool IsValidSave(byte[] data)
    {
        try { return data.Length <= SaveLimit && Json.Read<Dictionary<string, string>>(data) != null; }
        catch (JsonException) { return false; }
    }

    /// <summary>Replaces the local save with the cloud copy, unless the game changed it since it was read.</summary>
    public bool Pull(string userId, string gameId, string? expectedSha, byte[] data, SaveSlotMeta cloud) => db.Write(c =>
    {
        var now = Db.Command(c, "SELECT sha256 FROM saves WHERE userId = ?1 AND gameId = ?2", userId, gameId).ExecuteScalar() as string;
        if (now != expectedSha) return false;
        Db.Command(c, """
            INSERT INTO saves VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?4, ?7, ?8, 0)
            ON CONFLICT (userId, gameId) DO UPDATE SET data = ?3, sha256 = ?4, modifiedAt = ?5, baseVersion = ?6, baseSha = ?4, lastSyncAt = ?7, cloud = ?8, conflict = 0
            """, userId, gameId, data, cloud.Sha256.ToLowerInvariant(), cloud.ModifiedAt, cloud.Version, DateTimeOffset.UtcNow, Json.Write(cloud)).ExecuteNonQuery();
        return true;
    });

    /// <summary>The server holds the copy with cloud.Sha256. A newer local change stays marked for upload.</summary>
    public void SetSynced(string userId, string gameId, SaveSlotMeta cloud) => db.Exec(
        "UPDATE saves SET baseVersion = ?3, baseSha = ?4, lastSyncAt = ?5, cloud = ?6, conflict = 0 WHERE userId = ?1 AND gameId = ?2",
        userId, gameId, cloud.Version, cloud.Sha256.ToLowerInvariant(), DateTimeOffset.UtcNow, Json.Write(cloud));

    public void SetConflict(string userId, string gameId, SaveSlotMeta cloud) =>
        db.Exec("UPDATE saves SET conflict = 1, cloud = ?3 WHERE userId = ?1 AND gameId = ?2", userId, gameId, Json.Write(cloud));

    /// <summary>Keeps a copy that is about to be replaced as a plain file.</summary>
    public void KeepInHistory(string userId, string gameId, string origin, byte[] data)
    {
        var folder = paths.Saves(userId, gameId);
        Disk.WriteAtomic(Path.Combine(folder, $"{DateTime.UtcNow:yyyyMMdd-HHmmss-fff}-{origin}.json"), data);
        foreach (var old in Directory.GetFiles(folder, "*.json").Order(StringComparer.Ordinal).SkipLast(HistoryFiles)) File.Delete(old);
    }

    public void DeleteSaves(string gameId)
    {
        var users = db.Query("SELECT userId FROM saves WHERE gameId = ?1", r => r.GetString(0), gameId);
        db.Exec("DELETE FROM saves WHERE gameId = ?1", gameId);
        foreach (var user in users) Disk.DeleteFolder(paths.Saves(user, gameId));
    }

    public void DeleteUser(string userId)
    {
        var games = db.Query("SELECT gameId FROM saves WHERE userId = ?1", r => r.GetString(0), userId);
        db.Write(c =>
        {
            foreach (var table in (string[])["saves", "achievements", "play_sessions", "playtime", "licenses"])
                Db.Command(c, $"DELETE FROM {table} WHERE userId = ?1", userId).ExecuteNonQuery();
        });
        foreach (var game in games) Disk.DeleteFolder(paths.Saves(userId, game));
    }
}

public sealed class AchievementService(ProgressStore store, ApiClient api, Catalog catalog, Installs installs, Db db) : IAchievementService
{
    readonly SemaphoreSlim syncing = new(1, 1);
    /// <summary>Achievements or play time changed for the signed-in user.</summary>
    public event Action? Changed;

    public async Task<IReadOnlyList<AchievementStatus>> GetAsync(string gameId, CancellationToken ct = default)
    {
        // The installed build knows its own achievements, also when the game was removed from the catalog.
        var defs = catalog.Find(gameId)?.Achievements is { Count: > 0 } listed ? listed : installs.Find(gameId)?.Release.Achievements ?? [];
        if (defs.Count == 0) return [];
        AchievementStats? stats = null;
        var key = "stats:" + gameId;
        if (api.SignedIn)
            try { db.SetJson(key, stats = await api.GetAsync<AchievementStats>($"games/{gameId}/achievement-stats", ct)); }
            catch (JockstarException) { }
        stats ??= db.GetJson<AchievementStats>(key);
        var percent = (stats?.Items ?? []).ToDictionary(i => i.Id, i => i.Percent);
        var mine = api.UserId is { } user ? store.Achievements(user, gameId).ToDictionary(a => a.Id) : [];
        return [.. defs.Select(d =>
        {
            var p = mine.GetValueOrDefault(d.Id);
            return new AchievementStatus(d, p?.Progress ?? 0, p?.UnlockedAt, percent.TryGetValue(d.Id, out var g) ? g : null);
        })];
    }

    public async Task<IReadOnlyList<AchievementProgress>> GetForUserAsync(string username, string? gameId = null, CancellationToken ct = default)
    {
        if (api.UserId is { } me && string.Equals(username, api.Username, StringComparison.OrdinalIgnoreCase)) return store.Achievements(me, gameId);
        try { return await api.ListAsync<AchievementProgress>($"users/{Uri.EscapeDataString(username)}/achievements" + (gameId == null ? "" : "?gameId=" + Uri.EscapeDataString(gameId)), ct); }
        catch (JockstarException e) when (e.InnerException is ApiFailure { Status: HttpStatusCode.Forbidden }) { return []; } // this player keeps them private
    }

    /// <summary>Sends achievements and play sessions that were made offline, then merges what the server knows.</summary>
    public async Task SyncAsync(CancellationToken ct = default)
    {
        if (api.UserId is not { } user) return;
        await syncing.WaitAsync(ct);
        try
        {
            foreach (var batch in store.DirtyAchievements(user).Chunk(200))
                store.MergeFromServer(user, (await api.SendAsync<Page<AchievementProgress>>(HttpMethod.Put, "me/achievements", new { items = batch }, ct)).Items ?? []);
            store.MergeFromServer(user, await api.ListAsync<AchievementProgress>("me/achievements", ct));
            foreach (var s in store.FinishedSessions(user))
            {
                try { await api.SendAsync(HttpMethod.Post, "me/play-sessions", s, ct); }
                catch (JockstarException e) when (e.InnerException is ApiFailure { Status: HttpStatusCode.BadRequest or HttpStatusCode.Forbidden or HttpStatusCode.NotFound }) { } // refused for good, so the time counts on this PC only
                store.MarkSynced(user, s);
            }
            store.SetServerPlaytime(user, await api.ListAsync<PlaytimeEntry>("me/playtime", ct));
        }
        finally { syncing.Release(); }
        Changed?.Invoke();
    }
}

public sealed class SaveService(ProgressStore store, ApiClient api, Catalog catalog, SettingsService settings, Activity activity, ILogger<SaveService> log) : ISaveService
{
    const string Slot = "main";
    readonly KeyedLock locks = new();
    readonly System.Collections.Concurrent.ConcurrentDictionary<string, (bool Syncing, string? Error)> live = new();

    public event Action<string>? Changed;

    bool CloudOn(string gameId) => settings.Current.CloudSync && settings.GetGameOptions(gameId).CloudSync;

    public SaveStatus GetStatus(string gameId)
    {
        var save = api.UserId is { } user ? store.Save(user, gameId) : null;
        var (syncing, error) = live.GetValueOrDefault(gameId);
        var state = catalog.Find(gameId)?.CloudSaves == false ? SaveSyncState.NotSupported
            : !CloudOn(gameId) ? SaveSyncState.LocalOnly
            : syncing ? SaveSyncState.Syncing
            : save?.Conflict == true ? SaveSyncState.Conflict
            : !api.Online ? SaveSyncState.Offline
            : error != null ? SaveSyncState.Error
            : save?.Dirty == true ? SaveSyncState.Pending
            : SaveSyncState.Synced;
        var local = save == null ? null : new SaveSlotMeta(Slot, save.BaseVersion, save.Data.Length, save.Sha256, save.ModifiedAt, api.DeviceName, null);
        return new(gameId, state, local, save?.Cloud, save?.LastSyncAt, error);
    }

    internal void LocalChanged(string gameId) => Changed?.Invoke(gameId);

    public Task SyncAsync(string gameId, CancellationToken ct = default) => SyncAsync(gameId, beforeStart: false, ct);

    internal async Task SyncAsync(string gameId, bool beforeStart, CancellationToken ct)
    {
        if (api.UserId is not { } user || !CloudOn(gameId) || catalog.Find(gameId)?.CloudSaves == false) return;
        using var _ = await locks.EnterAsync(gameId, ct);
        await RunAsync(gameId, () => SyncCoreAsync(user, gameId, mayPull: () => beforeStart || activity.GameId != gameId, ct));
    }

    async Task RunAsync(string gameId, Func<Task> work)
    {
        live[gameId] = (true, null);
        Changed?.Invoke(gameId);
        try
        {
            await work();
            live[gameId] = default;
        }
        catch (Exception e)
        {
            live[gameId] = (false, e is JockstarException { Code: not "offline" } j ? j.Message : null);
            if (e is not OperationCanceledException) log.LogWarning("Save sync for {Game} failed: {Message}", gameId, e.Message);
            throw;
        }
        finally { Changed?.Invoke(gameId); }
    }

    async Task SyncCoreAsync(string user, string gameId, Func<bool> mayPull, CancellationToken ct)
    {
        for (var attempt = 0; attempt < 3; attempt++)
        {
            var cloud = (await api.ListAsync<SaveSlotMeta>("saves/" + gameId, ct)).FirstOrDefault(s => s.Slot == Slot);
            var local = store.Save(user, gameId);
            if (local == null && cloud == null) return;
            if (cloud != null && local != null && Hex.Same(local.Sha256, cloud.Sha256)) { store.SetSynced(user, gameId, cloud); return; }

            var cloudMoved = cloud != null && cloud.Version != local?.BaseVersion;
            if (local is { Dirty: true } && cloudMoved) { store.SetConflict(user, gameId, cloud!); return; }
            if (local is { Dirty: true } || cloud == null)
            {
                try { store.SetSynced(user, gameId, await UploadAsync(gameId, local!, cloud?.Version ?? 0, ct)); return; }
                catch (JockstarException e) when (e.Code == "save_conflict") { continue; } // another PC was faster, so compare again
            }
            // The running game holds its own copy and would write over a new one.
            if (!mayPull()) return;
            var data = await DownloadAsync(gameId, cloud!, ct);
            if (store.Pull(user, gameId, local?.Sha256, data, cloud!)) return;
        }
        throw new JockstarException("busy", "The save keeps changing. Try again in a moment.");
    }

    Task<SaveSlotMeta> UploadAsync(string gameId, LocalSave local, int baseVersion, CancellationToken ct) => api.SendAsync<SaveSlotMeta>(HttpMethod.Put, $"saves/{gameId}/{Slot}",
        new { baseVersion, data = Convert.ToBase64String(local.Data), sha256 = local.Sha256, modifiedAt = local.ModifiedAt, deviceName = api.DeviceName }, ct);

    async Task<byte[]> DownloadAsync(string gameId, SaveSlotMeta meta, CancellationToken ct)
    {
        var d = await api.GetAsync<SaveDownload>($"saves/{gameId}/{Slot}?version={meta.Version}", ct);
        byte[] data;
        try { data = Convert.FromBase64String(d.Data); }
        catch (FormatException) { data = []; }
        if (!Hex.Same(Hex.Sha256(data), meta.Sha256) || !ProgressStore.IsValidSave(data)) throw new JockstarException("bad_save", "The cloud save is damaged. Your save on this PC was not changed.");
        return data;
    }

    public async Task ResolveAsync(string gameId, bool keepLocal, CancellationToken ct = default)
    {
        var user = api.UserId ?? throw Failures.SignIn();
        if (activity.GameId == gameId) throw new JockstarException("game_running", "Close the game first.");
        using var _ = await locks.EnterAsync(gameId, ct);
        await RunAsync(gameId, async () =>
        {
            var cloud = (await api.ListAsync<SaveSlotMeta>("saves/" + gameId, ct)).FirstOrDefault(s => s.Slot == Slot);
            var local = store.Save(user, gameId);
            if (cloud == null || local == null) { await SyncCoreAsync(user, gameId, () => true, ct); return; }
            var data = await DownloadAsync(gameId, cloud, ct);
            if (keepLocal)
            {
                store.KeepInHistory(user, gameId, "cloud", data);
                store.SetSynced(user, gameId, await UploadAsync(gameId, local, cloud.Version, ct));
            }
            else
            {
                store.KeepInHistory(user, gameId, "local", local.Data);
                if (!store.Pull(user, gameId, local.Sha256, data, cloud)) throw new JockstarException("busy", "The save changed in the meantime. Try again.");
            }
        });
    }

    public async Task ExportAsync(string gameId, string filePath, CancellationToken ct = default)
    {
        if (api.UserId is not { } user || store.Save(user, gameId) is not { } save) throw new JockstarException("no_save", "There is no save for this game yet.");
        await File.WriteAllBytesAsync(filePath, save.Data, ct);
    }
}

sealed class KeyedLock
{
    readonly System.Collections.Concurrent.ConcurrentDictionary<string, SemaphoreSlim> locks = new();

    public async Task<IDisposable> EnterAsync(string key, CancellationToken ct)
    {
        var s = locks.GetOrAdd(key, _ => new(1, 1));
        await s.WaitAsync(ct);
        return new Exit(s);
    }

    sealed class Exit(SemaphoreSlim s) : IDisposable
    {
        public void Dispose() => s.Release();
    }
}
