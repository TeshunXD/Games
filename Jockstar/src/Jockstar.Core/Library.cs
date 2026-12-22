using System.Collections.Concurrent;
using System.Text.Json;
using Microsoft.Extensions.Logging;

namespace Jockstar.Core;

/// <summary>The games of the server, cached so the library also works offline.</summary>
public sealed class Catalog(Db db, ApiClient api)
{
    readonly Lock gate = new();
    List<(Game Game, bool Listed)>? games;

    static readonly GameArt NoArt = new(null, null, null, null, null);

    static Game Normalize(Game g) => g with
    {
        Title = g.Title ?? g.Id, Tagline = g.Tagline ?? "", Description = g.Description ?? "", Slug = g.Slug ?? g.Id, Status = g.Status ?? "released",
        Art = g.Art ?? NoArt, Screenshots = g.Screenshots ?? [], Genres = g.Genres ?? [], Input = g.Input ?? [], Achievements = g.Achievements ?? []
    };

    List<(Game Game, bool Listed)> Load()
    {
        lock (gate)
            return games ??= db.Query("SELECT json, listed FROM games ORDER BY position", r => (Normalize(Json.Read<Game>(r.GetString(0))!), r.GetBoolean(1)));
    }

    /// <summary>Every known game. Listed is false when the server no longer offers it.</summary>
    public IReadOnlyList<(Game Game, bool Listed)> All { get { lock (gate) return [.. Load()]; } }
    public Game? Find(string gameId) => All.FirstOrDefault(g => g.Game.Id == gameId).Game;

    public async Task RefreshAsync(CancellationToken ct)
    {
        var fresh = (await api.ListAsync<Game>("games", ct)).Where(g => Ids.IsGame(g.Id)).DistinctBy(g => g.Id).Select(Normalize).ToList();
        lock (gate)
        {
            var gone = Load().Where(g => fresh.All(f => f.Id != g.Game.Id)).Select(g => g.Game);
            Store([.. fresh.Select(g => (g, true)), .. gone.Select(g => (g, false))]);
        }
    }

    public void SetOwned(string gameId) => Edit(gameId, g => g with { Owned = true });

    /// <summary>Gives an install a library entry when its game is not in the cache.</summary>
    public void AddFromInstall(Install i)
    {
        lock (gate)
            if (Load().All(g => g.Game.Id != i.GameId))
                Store([.. Load(), (Normalize(new Game(i.GameId, i.GameId, i.GameId, "", "", "released", null, true, true, NoArt, [], [], [], null, true, null, i.Release.Achievements ?? [])), false)]);
    }

    void Edit(string gameId, Func<Game, Game> change)
    {
        lock (gate) Store([.. Load().Select(g => g.Game.Id == gameId ? (change(g.Game), g.Listed) : g)]);
    }

    void Store(List<(Game Game, bool Listed)> next)
    {
        db.Write(c =>
        {
            Db.Command(c, "DELETE FROM games").ExecuteNonQuery();
            for (var i = 0; i < next.Count; i++)
                Db.Command(c, "INSERT INTO games VALUES (?1, ?2, ?3, ?4)", next[i].Game.Id, i, next[i].Listed, Json.Write(next[i].Game)).ExecuteNonQuery();
        });
        games = next;
    }
}

public sealed class LibraryService : ILibraryService, IDisposable
{
    sealed record Row(bool Favorite, string Channel, LatestBuild? Latest, string? HeldBuild);

    readonly Db db;
    readonly ApiClient api;
    readonly Catalog catalog;
    readonly Installs installs;
    readonly Licenses licenses;
    readonly DownloadService downloads;
    readonly ProgressStore progress;
    readonly SettingsService settings;
    readonly Activity activity;
    readonly JockstarPaths paths;
    readonly ILogger<LibraryService> log;
    readonly KeyedLock artLocks = new();
    readonly SemaphoreSlim artSlots = new(6, 6);
    readonly ConcurrentDictionary<string, long> missingArt = new();
    readonly Lock gate = new();
    volatile IReadOnlyList<LibraryEntry>? entries;
    int version;
    Dictionary<string, DownloadState> downloadStates = [];
    (string? Game, bool Launching) lastActivity;

    public event Action<string?>? Changed;

    public LibraryService(Db db, ApiClient api, Catalog catalog, Installs installs, Licenses licenses, DownloadService downloads, ProgressStore progress,
        AchievementService achievements, SettingsService settings, Activity activity, JockstarPaths paths, ILogger<LibraryService> log)
    {
        (this.db, this.api, this.catalog, this.installs, this.licenses, this.downloads, this.progress, this.settings, this.activity, this.paths, this.log) =
            (db, api, catalog, installs, licenses, downloads, progress, settings, activity, paths, log);
        downloadStates = downloads.Items.ToDictionary(i => i.GameId, i => i.State);
        installs.Changed += Raise;
        achievements.Changed += RaiseAll;
        api.OnlineChanged += RaiseAll;
        downloads.Changed += OnDownloads;
        activity.Changed += OnActivity;
    }

    public void Dispose()
    {
        installs.Changed -= Raise;
        api.OnlineChanged -= RaiseAll;
        downloads.Changed -= OnDownloads;
        activity.Changed -= OnActivity;
    }

    void Raise(string? gameId)
    {
        lock (gate) (entries, version) = (null, version + 1);
        Changed?.Invoke(gameId);
    }
    void RaiseAll() => Raise(null);
    /// <summary>Play time or achievements of the game changed.</summary>
    internal void Touch(string gameId) => Raise(gameId);

    void OnActivity()
    {
        var before = lastActivity;
        lastActivity = (activity.GameId, activity.Launching);
        if (before.Game != null && before.Game != lastActivity.Game) Raise(before.Game);
        if (lastActivity.Game != null) Raise(lastActivity.Game);
    }

    // Progress ticks every second. Only a new state matters for the library.
    void OnDownloads()
    {
        var now = downloads.Items.ToDictionary(i => i.GameId, i => i.State);
        var before = Interlocked.Exchange(ref downloadStates, now);
        foreach (var id in now.Keys.Union(before.Keys))
            if (now.TryGetValue(id, out var a) != before.TryGetValue(id, out var b) || a != b) Raise(id);
    }

    public IReadOnlyList<LibraryEntry> Entries
    {
        get
        {
            if (entries is { } ready) return ready;
            var at = Volatile.Read(ref version);
            var built = Build();
            lock (gate) if (at == version) entries = built; // a change during the build makes the result old
            return built;
        }
    }
    public IReadOnlyList<string> Collections => db.Query("SELECT name FROM collections ORDER BY name", r => r.GetString(0));

    Dictionary<string, Row> Rows() => db.Query("SELECT gameId, favorite, channel, latest, heldBuild FROM library", r => (Id: r.GetString(0),
        Row: new Row(r.GetBoolean(1), r.Str(2) ?? api.Channel, r.Str(3) is { } j ? Json.Read<LatestBuild>(j) : null, r.Str(4)))).ToDictionary(x => x.Id, x => x.Row);

    LatestBuild? Latest(Game game, Row? row) => row == null || row.Channel == api.Channel ? game.Latest : row.Latest;

    IReadOnlyList<LibraryEntry> Build()
    {
        foreach (var i in installs.All) catalog.AddFromInstall(i);
        var rows = Rows();
        var collections = db.Query("SELECT gameId, name FROM collection_games ORDER BY name", r => (r.GetString(0), r.GetString(1))).ToLookup(x => x.Item1, x => x.Item2);
        var playtime = api.UserId is { } user ? progress.Playtime(user) : [];
        var unlocked = api.UserId is { } u ? progress.Achievements(u).Where(a => a.UnlockedAt != null).CountBy(a => a.GameId).ToDictionary() : [];
        var active = downloads.Items.ToDictionary(i => i.GameId);
        var list = new List<LibraryEntry>();
        foreach (var (game, listed) in catalog.All)
        {
            var install = installs.Find(game.Id);
            if (!listed && install == null && !game.Owned) continue;
            var row = rows.GetValueOrDefault(game.Id);
            var (seconds, last) = playtime.GetValueOrDefault(game.Id);
            list.Add(new(game, State(game, row, install, active.GetValueOrDefault(game.Id)), install?.Release.Version, install?.BuildId, install?.Folder, install?.Release.Package.Size ?? 0,
                install?.Info.InstalledAt, row?.Favorite ?? false, [.. collections[game.Id]], seconds, last, unlocked.GetValueOrDefault(game.Id), install?.CanRollback ?? false, row?.Channel ?? api.Channel));
        }
        return list;
    }

    GameState State(Game game, Row? row, Install? install, DownloadItem? download)
    {
        if (activity.GameId == game.Id) return activity.Launching ? GameState.Launching : GameState.Running;
        switch (download?.State)
        {
            case DownloadState.Queued: return GameState.Queued;
            case DownloadState.Preparing: return GameState.Preparing;
            case DownloadState.Downloading: return GameState.Downloading;
            case DownloadState.Paused: return GameState.Paused;
            case DownloadState.Verifying: return GameState.Verifying;
            case DownloadState.Installing: return GameState.Installing;
        }
        var latest = Latest(game, row);
        if (install != null)
        {
            if (install.NeedsRepair) return GameState.NeedsRepair;
            if (api.Online && latest != null && latest.BuildId != install.BuildId) return GameState.UpdateAvailable;
            // Online, a missing license is fetched when the game starts.
            return api.Online || licenses.Find(game.Id, install.BuildId) != null ? GameState.Ready : GameState.LicenseRequired;
        }
        if (game.Status == "comingSoon" || latest == null) return GameState.ComingSoon;
        return api.Online ? GameState.NotInstalled : GameState.Offline;
    }

    public async Task RefreshAsync(CancellationToken ct = default)
    {
        await catalog.RefreshAsync(ct);
        foreach (var (id, row) in Rows())
            if (row.Channel != api.Channel && catalog.Find(id) != null)
                try { await LoadChannelAsync(id, row.Channel, ct); }
                catch (JockstarException e) when (e.Code != "offline") { log.LogInformation("Channel {Channel} of {Game}: {Message}", row.Channel, id, e.Message); }
        RaiseAll();
        await AutoUpdateAsync(ct);
    }

    async Task AutoUpdateAsync(CancellationToken ct)
    {
        if (!settings.Current.AutoUpdateGames) return;
        var rows = Rows();
        foreach (var e in Entries.Where(e => e.State == GameState.UpdateAvailable).ToList())
        {
            var row = rows.GetValueOrDefault(e.Game.Id);
            if (!settings.GetGameOptions(e.Game.Id).AutoUpdate || Latest(e.Game, row)?.BuildId == row?.HeldBuild) continue;
            await downloads.EnqueueAsync(e.Game.Id, null, ct);
        }
    }

    void SetColumn(string gameId, string column, object? value) =>
        db.Exec($"INSERT INTO library (gameId, {column}) VALUES (?1, ?2) ON CONFLICT (gameId) DO UPDATE SET {column} = ?2", gameId, value);

    public async Task ClaimAsync(string gameId, CancellationToken ct = default)
    {
        await api.SendAsync(HttpMethod.Post, $"games/{Uri.EscapeDataString(gameId)}/claim", null, ct);
        catalog.SetOwned(gameId);
        Raise(gameId);
    }

    sealed record Redeemed(string GameId);
    public async Task<string> RedeemAsync(string code, CancellationToken ct = default)
    {
        var id = (await api.SendAsync<Redeemed>(HttpMethod.Post, "redeem", new { code = code.Trim() }, ct)).GameId;
        await catalog.RefreshAsync(ct);
        RaiseAll();
        return id;
    }

    public void SetFavorite(string gameId, bool favorite)
    {
        SetColumn(gameId, "favorite", favorite);
        Raise(gameId);
    }

    public void CreateCollection(string name)
    {
        name = name.Trim();
        if (name.Length is 0 or > 60) throw new JockstarException("bad_name", "A collection name has 1 to 60 characters.");
        if (db.Exec("INSERT INTO collections VALUES (?1) ON CONFLICT DO NOTHING", name) == 0) throw new JockstarException("exists", "There is already a collection with that name.");
        RaiseAll();
    }

    public void DeleteCollection(string name)
    {
        db.Exec("DELETE FROM collections WHERE name = ?1", name);
        RaiseAll();
    }

    public void SetInCollection(string gameId, string collection, bool member)
    {
        if (member) db.Exec("INSERT INTO collection_games SELECT name, ?2 FROM collections WHERE name = ?1 ON CONFLICT DO NOTHING", collection, gameId);
        else db.Exec("DELETE FROM collection_games WHERE name = ?1 AND gameId = ?2", collection, gameId);
        Raise(gameId);
    }

    async Task LoadChannelAsync(string gameId, string channel, CancellationToken ct)
    {
        var release = await downloads.LatestReleaseAsync(gameId, channel, ct);
        SetColumn(gameId, "latest", Json.Write(new LatestBuild(release.Payload.BuildId, release.Payload.Version, release.Payload.Package.Size, release.Payload.ReleasedAt)));
    }

    public async Task SetChannelAsync(string gameId, string channel, CancellationToken ct = default)
    {
        if (channel != api.Channel) await LoadChannelAsync(gameId, channel, ct); // fails here when the channel has no build
        SetColumn(gameId, "channel", channel == api.Channel ? null : channel);
        SetColumn(gameId, "heldBuild", null);
        Raise(gameId);
    }

    Install Installed(string gameId) => installs.Find(gameId) ?? throw new JockstarException("not_installed", "This game is not installed.");
    void NotRunning(string gameId)
    {
        if (activity.GameId == gameId) throw new JockstarException("game_running", "Close the game first.");
    }

    public async Task<bool> VerifyAsync(string gameId, IProgress<double>? progress = null, CancellationToken ct = default)
    {
        var i = Installed(gameId);
        await installs.Mutation.WaitAsync(ct);
        try
        {
            var good = (await Installs.FindBadBlocksAsync(i.PackagePath, i.Release.Package, progress, ct)).Count == 0;
            installs.SetNeedsRepair(gameId, !good);
            return good;
        }
        finally { installs.Mutation.Release(); }
    }

    public async Task RollbackAsync(string gameId, CancellationToken ct = default)
    {
        NotRunning(gameId);
        await installs.Mutation.WaitAsync(ct);
        try
        {
            var from = Installed(gameId).BuildId;
            await installs.RollbackAsync(gameId, ct);
            SetColumn(gameId, "heldBuild", from); // otherwise the next check would install it again at once
        }
        finally { installs.Mutation.Release(); }
        Raise(gameId);
    }

    public async Task UninstallAsync(string gameId, bool keepSaves, CancellationToken ct = default)
    {
        NotRunning(gameId);
        await downloads.CancelAndWaitAsync(gameId, ct);
        await installs.Mutation.WaitAsync(ct);
        try
        {
            installs.Remove(gameId);
            licenses.Forget(gameId);
            if (!keepSaves)
            {
                // Games without the SDK keep their progress in the browser profile, so it goes with the saves.
                progress.DeleteSaves(gameId);
                Disk.DeleteFolder(paths.WebView(gameId));
            }
        }
        finally { installs.Mutation.Release(); }
        Raise(gameId);
    }

    public async Task<int> DiscoverAsync(CancellationToken ct = default)
    {
        var added = await Task.Run(installs.Discover, ct);
        if (added > 0) RaiseAll();
        return added;
    }

    public async Task<string?> GetArtAsync(string? url, CancellationToken ct = default)
    {
        if (string.IsNullOrWhiteSpace(url) || !Uri.TryCreate(api.Server, url, out var uri)) return null;
        var file = paths.ArtFile(uri);
        if (File.Exists(file)) return file;
        if (missingArt.TryGetValue(file, out var until) && Environment.TickCount64 < until) return null;
        using var _ = await artLocks.EnterAsync(file, ct);
        if (File.Exists(file)) return file;
        await artSlots.WaitAsync(ct);
        try
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct);
            timeout.CancelAfter(TimeSpan.FromSeconds(30));
            using var response = await api.OpenFileAsync(uri, 0, null, null, authorize: false, timeout.Token);
            if (response.Content.Headers.ContentType?.MediaType?.StartsWith("image/") != true) throw new JockstarException("bad_art", "The art is not an image.");
            const int limit = 24 * 1024 * 1024;
            using var data = new MemoryStream();
            await using var body = await response.Content.ReadAsStreamAsync(timeout.Token);
            var buffer = new byte[65536];
            for (int n; (n = await body.ReadAsync(buffer, timeout.Token)) > 0;)
            {
                if (data.Length + n > limit) throw new JockstarException("bad_art", "The art is too large.");
                data.Write(buffer, 0, n);
            }
            Disk.WriteAtomic(file, data.GetBuffer().AsSpan(0, (int)data.Length));
            return file;
        }
        catch (Exception e) when (e is JockstarException or IOException or HttpRequestException || e is OperationCanceledException && !ct.IsCancellationRequested)
        {
            missingArt[file] = Environment.TickCount64 + 60_000;
            return null;
        }
        finally { artSlots.Release(); }
    }

    public async Task<IReadOnlyList<NewsItem>> GetNewsAsync(string? gameId = null, CancellationToken ct = default)
    {
        var key = "news:" + (gameId ?? "");
        List<News> news;
        try
        {
            news = await api.ListAsync<News>("news" + (gameId == null ? "" : "?gameId=" + Uri.EscapeDataString(gameId)), ct, maxPages: 3);
            db.SetJson(key, news);
        }
        catch (JockstarException e) when (e.Code is "offline" or "sign_in") { news = db.GetJson<List<News>>(key) ?? []; }
        var read = db.Query("SELECT id FROM news_read", r => r.GetString(0)).ToHashSet();
        return [.. news.Select(n => new NewsItem(n, read.Contains(n.Id)))];
    }

    public void MarkNewsRead(string newsId) => db.Exec("INSERT INTO news_read VALUES (?1) ON CONFLICT DO NOTHING", newsId);
}
