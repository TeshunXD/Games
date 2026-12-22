#if FIXTURES
using System.Text.Json;
using Jockstar.Core;
using Microsoft.Extensions.DependencyInjection;

namespace Jockstar.Launcher.Fixtures;

/// <summary>Services with made up data for screenshots. Not compiled into release builds.</summary>
sealed class FixtureServices : IAccountService, ILibraryService, IDownloadService, IGameLauncher, IAchievementService, ISaveService, ISocialService, ISettingsService, ILauncherUpdateService, IDiagnosticsService
{
    public static FixtureServices Instance { get; private set; } = null!;

    public static void Add(IServiceCollection s)
    {
        var f = Instance = new FixtureServices();
        s.AddSingleton<IAccountService>(f).AddSingleton<ILibraryService>(f).AddSingleton<IDownloadService>(f).AddSingleton<IGameLauncher>(f).AddSingleton<IAchievementService>(f)
            .AddSingleton<ISaveService>(f).AddSingleton<ISocialService>(f).AddSingleton<ISettingsService>(f).AddSingleton<ILauncherUpdateService>(f).AddSingleton<IDiagnosticsService>(f);
    }

    static readonly DateTimeOffset Now = DateTimeOffset.Now;
    readonly string? _art = Environment.GetEnvironmentVariable("JOCKSTAR_FIXTURE_ART");
    readonly string _data = Environment.GetEnvironmentVariable("JOCKSTAR_DATA") ?? Path.GetTempPath();
    readonly List<LibraryEntry> _few = [], _many = [];

    public bool Many, Empty, SignedIn = true, Online = true;

    FixtureServices()
    {
        var games = _art != null && Directory.Exists(_art) ? Directory.GetFiles(_art, "game.json", SearchOption.AllDirectories).Where(f => !f.Contains("node_modules")).Select(Read).ToList() : [];
        while (games.Count < 2) games.Add(Plain(games.Count == 0 ? "grand-seas" : "star-courier", games.Count == 0 ? "Grand Seas" : "Star Courier"));
        games = [.. games.OrderBy(g => g.Id == "star-courier" ? 1 : 0)];
        _few.Add(Entry(games[0], GameState.UpdateAvailable, 66240, -1) with { Favorite = true });
        _few.Add(Entry(games[1], GameState.Ready, 9000, 0) with { AchievementsUnlocked = 4 });
        string[] a = ["Iron", "Silent", "Neon", "Lost", "Crimson", "Hollow", "Golden", "Frozen", "Wild", "Last", "Paper", "Midnight", "Copper", "Broken", "Hidden"], b = ["Harbor", "Runner", "Kingdom", "Signal", "Orchard", "Station", "Tactics", "Rally", "Dungeon", "Garden", "Circuit", "Voyage", "Arena"];
        for (var i = 0; i < 1000; i++)
        {
            var id = "sample-" + i;
            var art = i % 4 == 0 ? games[i / 4 % 2].Art : new GameArt(null, null, null, null, null);
            var g = games[i % 2] with { Id = id, Slug = id, Title = $"{a[i % a.Length]} {b[i / a.Length % b.Length]}{(i >= 195 ? " " + (i / 195 + 1) : "")}", Art = art, ReleaseDate = Now.AddDays(-i) };
            var state = i % 97 == 5 ? GameState.UpdateAvailable : i % 5 < 2 ? GameState.Ready : GameState.NotInstalled;
            _many.Add(Entry(g, state, i % 3 == 0 ? i * 137 % 200000 : 0, i % 3 == 0 && i < 40 ? -i : null) with { Favorite = i is 3 or 18 or 40, Collections = i % 200 == 7 ? ["Co-op nights"] : i % 160 == 1 ? ["Short games"] : [] });
        }
        _many[0] = _many[0] with { Game = games[1] };
        _many[3] = _many[3] with { Game = games[0] };
        _profile = new("u1", "jock", "Jock", "avatar-01", "#C2410C", "Building worlds out of blocks. Currently sailing for the Grand Tide.", "bg-01", "frame-gold", 7, 540, 800, games[0].Id,
            new(games[1].Id, "full_load"), ["featured", "achievements", "recent", "completed"], [new("first-achievement", "First achievement"), new("completed-game", "Completed a game"), new("early", "Early player")],
            new(2, 1, 11, 75240, 4), new("public", "friends", "friends", "public"), true, new("online", null, null));
        List = new(
            [User("mira", "Mira", "avatar-03", new("playing", games[1].Id, null)), User("tobias", "Tobias K", "avatar-07", new("online", null, null)), User("len", "Len", "avatar-04", new("away", null, null)), User("ari", "Ari", "avatar-05", new("offline", null, null))],
            [new("r1", User("noor", "Noor", "avatar-06", null))], [new("r2", User("sam_w", "Sam W", "avatar-08", null))], []);
        Active();
    }

    static UserSummary User(string name, string display, string avatar, PresenceInfo? p) => new("id-" + name, name, display, avatar, null, p);

    Game Read(string file)
    {
        using var doc = JsonDocument.Parse(File.ReadAllText(file));
        var r = doc.RootElement;
        var dir = Path.GetDirectoryName(file)!;
        string? P(string? rel) => rel != null && File.Exists(Path.Combine(dir, rel)) ? Path.GetFullPath(Path.Combine(dir, rel)) : null;
        string? S(JsonElement e, string n) => e.TryGetProperty(n, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;
        string[] L(string n) => r.TryGetProperty(n, out var v) ? [.. v.EnumerateArray().Select(x => x.GetString()!)] : [];
        var art = r.GetProperty("art");
        var req = r.TryGetProperty("requirements", out var q) ? new Requirements(S(q, "os"), S(q, "cpu"), S(q, "memory"), S(q, "storage")) : null;
        return new(S(r, "id")!, S(r, "slug")!, S(r, "title")!, S(r, "tagline")!, S(r, "description")!, S(r, "status")!, Now.AddDays(-20), true, true,
            new(P(S(art, "icon")), P(S(art, "portrait")), P(S(art, "landscape")), P(S(art, "hero")), P(S(art, "logo"))),
            [.. L("screenshots").Select(P).OfType<string>()], L("genres"), [.. L("input"), "gamepad"], req, r.TryGetProperty("cloudSaves", out var c) && c.GetBoolean(),
            new("b2", "1.1.0", 48234496, Now.AddDays(-1)),
            r.TryGetProperty("achievements", out var ach) ? [.. ach.EnumerateArray().Select(x => new AchievementDef(S(x, "id")!, S(x, "name")!, S(x, "description")!, P(S(x, "icon")), P(S(x, "iconLocked")), x.TryGetProperty("hidden", out var h) && h.GetBoolean(), x.TryGetProperty("maxProgress", out var m) ? m.GetInt32() : 1))] : []);
    }

    static Game Plain(string id, string title) => new(id, id, title, "A game about finding your way.", "A longer text about the game.", "released", Now.AddDays(-20), true, true, new(null, null, null, null, null), [], ["Action"], ["keyboard", "mouse"],
        new("Windows 10", "Dual-core 2 GHz", "4 GB RAM", "50 MB"), true, new("b2", "1.1.0", 48234496, Now), [.. Enumerable.Range(1, 9).Select(i => new AchievementDef("a" + i, "Achievement " + i, "Do the thing number " + i, null, null, i == 9, i == 6 ? 100 : 1))]);

    static LibraryEntry Entry(Game g, GameState s, long play, int? lastDays) => new(g, s, s == GameState.NotInstalled ? null : "1.0.2", s == GameState.NotInstalled ? null : "b1", s == GameState.NotInstalled ? null : @"C:\Users\Jock\AppData\Local\Jockstar\Games\" + g.Id,
        s == GameState.NotInstalled ? 0 : 47185920, s == GameState.NotInstalled ? null : Now.AddDays((lastDays ?? -30) - 3), false, [], play, lastDays is { } d ? Now.AddDays(d) : null, 0, true, "stable");

    // Shot control

    public void SetMany(bool on) { Many = on; LibraryChanged?.Invoke(null); }
    public void SetState(int index, GameState s) { _few[index] = _few[index] with { State = s, InstalledBuildId = s is GameState.NotInstalled or GameState.ComingSoon ? null : "b1" }; LibraryChanged?.Invoke(null); }
    public void Downloading(bool on) { if (on) Active(); else Items = []; DownloadsChanged?.Invoke(); }
    public void SetConflict() { Conflict = true; SavesChanged?.Invoke("star-courier"); }
    bool Conflict;

    void Active()
    {
        var (g, h) = (_few[0].Game, _few[1].Game);
        Items =
        [
            new(g.Id, "b2", g.Title, "1.1.0", true, DownloadState.Downloading, 29360128, 48234496, 6815744, 9437184, 7340032, TimeSpan.FromSeconds(3), null, Now),
            new(h.Id, "b3", h.Title, "1.2.0", true, DownloadState.Queued, 0, 12582912, 0, 0, 0, null, null, Now),
            new(h.Id, "b1", h.Title, "1.1.0", false, DownloadState.Completed, 12582912, 12582912, 0, 0, 0, null, null, Now.AddHours(-5))
        ];
        var r = new Random(4);
        SpeedHistory = [.. Enumerable.Range(0, 96).Select(i => i < 8 ? i * 700000.0 : 5400000 + Math.Sin(i / 7.0) * 1600000 + r.NextDouble() * 1500000 - (i is > 50 and < 58 ? 3200000 : 0))];
    }

    public void SetEmpty(bool on) { Empty = on; LibraryChanged?.Invoke(null); }
    public void SetOnline(bool on) { Online = on; AccountChanged?.Invoke(); LibraryChanged?.Invoke(null); }

    // Account
    bool IAccountService.Online => Online;
    Profile _profile;
    public Profile? Current => SignedIn ? _profile : null;
    public bool DevOverride => true;
    event Action? AccountChanged;
    event Action? IAccountService.Changed { add => AccountChanged += value; remove => AccountChanged -= value; }
    public Task<bool> RestoreAsync(CancellationToken ct = default) => Task.FromResult(true);
    public Task<IReadOnlyList<string>> RegisterAsync(string u, string d, string p, CancellationToken ct = default) => Task.FromResult<IReadOnlyList<string>>(["7K2M-QX4D-91TB", "HJ3P-88LW-C5NV", "R6YA-20GE-ZK1S", "MT9C-4BQF-7D3X", "W5NL-PJ62-VH8R", "3XEG-T1AK-YS0M", "BQ7D-9RCV-26LF", "ZP4H-KM5T-E8JN"]);
    public Task LoginAsync(string u, string p, CancellationToken ct = default) { SignedIn = true; return Task.CompletedTask; }
    public Task RecoverAsync(string u, string r, string n, CancellationToken ct = default) => Task.CompletedTask;
    public Task ChangePasswordAsync(string p, string n, CancellationToken ct = default) => Task.CompletedTask;
    public Task LogoutAsync() { SignedIn = false; AccountChanged?.Invoke(); return Task.CompletedTask; }
    public Task DeleteAccountAsync(string p, CancellationToken ct = default) => LogoutAsync();
    public Task<Profile> UpdateProfileAsync(ProfilePatch p, CancellationToken ct = default)
    {
        _profile = _profile with { Background = p.Background ?? _profile.Background, AccentColor = p.AccentColor ?? _profile.AccentColor, Avatar = p.Avatar ?? _profile.Avatar, Frame = p.Frame ?? _profile.Frame, DisplayName = p.DisplayName ?? _profile.DisplayName };
        AccountChanged?.Invoke();
        return Task.FromResult(_profile);
    }
    public Task<Profile> GetProfileAsync(string u, CancellationToken ct = default) => Task.FromResult(u == "jock" ? _profile
        : _profile with { Id = "id-" + u, Username = u, DisplayName = "Mira", Avatar = "avatar-03", Background = "bg-02", AccentColor = "#2F7DB8", Frame = "frame-steel", IsDeveloper = false, StatusText = "Parcels before pirates.", Presence = new("playing", "star-courier", null) });
    public Task<IReadOnlyList<SessionInfo>> GetSessionsAsync(CancellationToken ct = default) => Task.FromResult<IReadOnlyList<SessionInfo>>([new("s1", "JOCK-PC", Now.AddDays(-30), Now, true), new("s2", "JOCK-LAPTOP", Now.AddDays(-9), Now.AddDays(-2), false)]);
    public Task RevokeSessionAsync(string id, CancellationToken ct = default) => Task.CompletedTask;

    // Library
    public IReadOnlyList<LibraryEntry> Entries => Empty ? [] : Many ? _many : _few;
    public IReadOnlyList<string> Collections => Many ? ["Co-op nights", "Short games"] : [];
    event Action<string?>? LibraryChanged;
    event Action<string?>? ILibraryService.Changed { add => LibraryChanged += value; remove => LibraryChanged -= value; }
    public Task RefreshAsync(CancellationToken ct = default) => Task.CompletedTask;
    public Task ClaimAsync(string id, CancellationToken ct = default) => Task.CompletedTask;
    public Task<string> RedeemAsync(string code, CancellationToken ct = default) => Task.FromResult("star-courier");
    public void SetFavorite(string id, bool f) { var l = Many ? _many : _few; var i = l.FindIndex(e => e.Game.Id == id); l[i] = l[i] with { Favorite = f }; LibraryChanged?.Invoke(id); }
    public void CreateCollection(string n) { }
    public void DeleteCollection(string n) { }
    public void SetInCollection(string id, string c, bool m) { }
    public Task SetChannelAsync(string id, string c, CancellationToken ct = default) => Task.CompletedTask;
    public Task<bool> VerifyAsync(string id, IProgress<double>? p = null, CancellationToken ct = default) => Task.FromResult(true);
    public Task RollbackAsync(string id, CancellationToken ct = default) => Task.CompletedTask;
    public Task UninstallAsync(string id, bool k, CancellationToken ct = default) => Task.CompletedTask;
    public Task<int> DiscoverAsync(CancellationToken ct = default) => Task.FromResult(0);
    public Task<string?> GetArtAsync(string? url, CancellationToken ct = default) => Task.FromResult(File.Exists(url) ? url : null);
    readonly HashSet<string> _read = ["n3", "n4"];
    public Task<IReadOnlyList<NewsItem>> GetNewsAsync(string? gameId = null, CancellationToken ct = default)
    {
        string g = _few[0].Game.Id, h = _few[1].Game.Id;
        string? Shot(int e, int i) => _few[e].Game.Screenshots.ElementAtOrDefault(i);
        News[] all =
        [
            new("n1", g, "patch", "Version 1.1: the harbor opens", "New shipwright, calmer seas, and faster boats.", "The harbor in the south east is open for business.\n# What is new\n- A shipwright who repairs and paints your boat\n- Bandits no longer walk through tents\n- The camera moves more smoothly on wide screens\n# Fixes\n- Fixed a rare freeze when the game was saved during a fight", null, Now.AddHours(-20)),
            new("n2", h, "news", "Star Courier is out now", "Five sectors, one ship, and a lot of parcels.", "Fly fast. Pack heavy. Deliver on time.", Shot(1, 1), Now.AddDays(-1)),
            new("n3", null, "news", "Welcome to Jockstar Launcher", "One place for every Jockstar game.", "Install, play, and keep your progress.", null, Now.AddDays(-4)),
            new("n4", g, "news", "Behind the bandit camp redraw", "How the trees, roads, and tents got their new look.", "Every tree on Driftwood Cay is new.", Shot(0, 1), Now.AddDays(-12)),
            new("n5", h, "patch", "Version 1.0.2: fair drones", "Drones now warn you before they fire.", "- Drones flash before a shot", Shot(1, 2), Now.AddDays(-16))
        ];
        return Task.FromResult<IReadOnlyList<NewsItem>>([.. all.Where(n => gameId == null || n.GameId == gameId).Select(n => new NewsItem(n, _read.Contains(n.Id)))]);
    }
    public void MarkNewsRead(string id) => _read.Add(id);

    // Downloads
    public IReadOnlyList<DownloadItem> Items { get; private set; } = [];
    public IReadOnlyList<double> SpeedHistory { get; private set; } = [];
    event Action? DownloadsChanged;
    event Action? IDownloadService.Changed { add => DownloadsChanged += value; remove => DownloadsChanged -= value; }
    public Task EnqueueAsync(string id, string? f = null, CancellationToken ct = default) => Task.CompletedTask;
    public void Pause(string id) { }
    public void Resume(string id) { }
    public void Cancel(string id) { }
    public void MoveToTop(string id) { }
    public void ClearCompleted() { }

    // Launcher
    public string? RunningGameId => null;
    event Action? IGameLauncher.Changed { add { } remove { } }
    public event Action<string, AchievementDef, bool>? AchievementReported { add { } remove { } }
    public event Action<string, string>? Crashed { add { } remove { } }
    public Task PlayAsync(string id, CancellationToken ct = default) => Task.CompletedTask;
    public Task StopAsync() => Task.CompletedTask;

    // Achievements
    static bool Got(int i) => i is 0 or 1 or 2 or 4;
    public Task<IReadOnlyList<AchievementStatus>> GetAsync(string id, CancellationToken ct = default)
    {
        double[] share = [81.4, 34.2, 46, 12.7, 6.3, 21.5, 4.1, 3, 2];
        return Task.FromResult<IReadOnlyList<AchievementStatus>>([.. Entries.First(e => e.Game.Id == id).Game.Achievements.Select((a, i) =>
            new AchievementStatus(a, Got(i) ? a.MaxProgress : a.MaxProgress > 1 ? a.MaxProgress * 62 / 100 : 0, Got(i) ? Now.AddDays(-i * 2 - 1) : null, share.ElementAtOrDefault(i)))]);
    }
    public Task<IReadOnlyList<AchievementProgress>> GetForUserAsync(string u, string? id = null, CancellationToken ct = default)
    {
        var defs = _few[1].Game.Achievements;
        var n = u switch { "jock" => 7, "mira" => 6, "tobias" => 3, "len" => 1, _ => 0 };
        return Task.FromResult<IReadOnlyList<AchievementProgress>>([.. defs.Take(n).Select((a, i) => new AchievementProgress(_few[1].Game.Id, a.Id, a.MaxProgress, Now.AddDays(-i)))]);
    }
    Task IAchievementService.SyncAsync(CancellationToken ct) => Task.CompletedTask;

    // Saves
    event Action<string>? SavesChanged;
    event Action<string>? ISaveService.Changed { add => SavesChanged += value; remove => SavesChanged -= value; }
    public SaveStatus GetStatus(string id) => new(id, Conflict && id == "star-courier" ? SaveSyncState.Conflict : SaveSyncState.Synced, new("main", 12, 18432, "", Now.AddHours(-2), "JOCK-PC", "Sector 4, 86 parcels"), new("main", 13, 17920, "", Now.AddHours(-9), "JOCK-LAPTOP", "Sector 3, 71 parcels"), Now.AddMinutes(-14), null);
    Task ISaveService.SyncAsync(string id, CancellationToken ct) => Task.CompletedTask;
    public Task ResolveAsync(string id, bool k, CancellationToken ct = default) { Conflict = false; return Task.CompletedTask; }
    Task ISaveService.ExportAsync(string id, string f, CancellationToken ct) => Task.CompletedTask;

    // Social
    public FriendsList List { get; private set; }
    event Action? ISocialService.Changed { add { } remove { } }
    public event Action<ChatMessage, UserSummary>? MessageReceived { add { } remove { } }
    Task ISocialService.RefreshAsync(CancellationToken ct) => Task.CompletedTask;
    public Task<IReadOnlyList<UserSummary>> SearchAsync(string q, CancellationToken ct = default) => Task.FromResult<IReadOnlyList<UserSummary>>([User("milo", "Milo", "avatar-02", null)]);
    public Task SendRequestAsync(string u, CancellationToken ct = default) => Task.CompletedTask;
    public Task RespondAsync(string id, bool a, CancellationToken ct = default) => Task.CompletedTask;
    public Task CancelRequestAsync(string id, CancellationToken ct = default) => Task.CompletedTask;
    public Task RemoveAsync(string id, CancellationToken ct = default) => Task.CompletedTask;
    public Task SetBlockedAsync(string id, bool b, CancellationToken ct = default) => Task.CompletedTask;
    public Task<IReadOnlyList<ChatMessage>> GetMessagesAsync(string id, string? before = null, CancellationToken ct = default) => Task.FromResult<IReadOnlyList<ChatMessage>>(
    [
        new("m5", id, "Sector 4 is brutal. Race you to 100 parcels?", Now.AddMinutes(-3)), new("m4", "u1", "Ram it with the boost. There is a secret for that.", Now.AddMinutes(-9)), new("m3", id, "How do you beat the drone near the third gate?", Now.AddMinutes(-11)),
        new("m2", "u1", "Out now, go get it", Now.AddDays(-1)), new("m1", id, "Is Star Courier out yet?", Now.AddDays(-1).AddMinutes(-4))
    ]);
    public Task<ChatMessage> SendMessageAsync(string id, string t, CancellationToken ct = default) => Task.FromResult(new ChatMessage("x", "u1", t, Now));

    // Settings
    LauncherSettings ISettingsService.Current { get; } = new();
    event Action? SettingsChanged;
    event Action? ISettingsService.Changed { add => SettingsChanged += value; remove => SettingsChanged -= value; }
    public void Update(Action<LauncherSettings> change) { change(((ISettingsService)this).Current); SettingsChanged?.Invoke(); }
    readonly Dictionary<string, GameOptions> _options = [];
    public GameOptions GetGameOptions(string id) => _options.GetValueOrDefault(id, new());
    public void SetGameOptions(string id, GameOptions o) => _options[id] = o;

    // Launcher update
    public LauncherUpdate? Available { get; private set; }
    event Action? UpdatesChanged;
    event Action? ILauncherUpdateService.Changed { add => UpdatesChanged += value; remove => UpdatesChanged -= value; }
    public void OfferUpdate(bool on) { Available = on ? new("0.2.0", "Faster start.", 73400320, Now) : null; UpdatesChanged?.Invoke(); }
    public Task<LauncherUpdate?> CheckAsync(CancellationToken ct = default) => Task.FromResult(Available);
    public Task ApplyAsync(IProgress<double>? p = null, CancellationToken ct = default) => Task.CompletedTask;

    // Diagnostics
    public string LogFolder => Path.Combine(_data, "logs");
    public string RuntimeInfo => "Windows 11, .NET 10, WebView2 158";
    Task IDiagnosticsService.ExportAsync(string f, CancellationToken ct) => Task.CompletedTask;
    public Task ClearCacheAsync(CancellationToken ct = default) => Task.CompletedTask;
}
#endif
