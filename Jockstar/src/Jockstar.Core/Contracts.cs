namespace Jockstar.Core;

// Service contracts between the launcher UI and Core. Data shapes follow docs/CONTRACTS.md.
// Events can fire on any thread. The UI must marshal to its dispatcher.

public sealed record GameArt(string? Icon, string? Portrait, string? Landscape, string? Hero, string? Logo);
public sealed record Requirements(string? Os, string? Cpu, string? Memory, string? Storage);
public sealed record LatestBuild(string BuildId, string Version, long Size, DateTimeOffset ReleasedAt);
public sealed record AchievementDef(string Id, string Name, string Description, string? Icon, string? IconLocked, bool Hidden, int MaxProgress);
public sealed record Game(string Id, string Slug, string Title, string Tagline, string Description, string Status,
    DateTimeOffset? ReleaseDate, bool Free, bool Owned, GameArt Art, IReadOnlyList<string> Screenshots,
    IReadOnlyList<string> Genres, IReadOnlyList<string> Input, Requirements? Requirements, bool CloudSaves,
    LatestBuild? Latest, IReadOnlyList<AchievementDef> Achievements);

public sealed record News(string Id, string? GameId, string Kind, string Title, string Summary, string Body, string? Art, DateTimeOffset PublishedAt);
public sealed record NewsItem(News News, bool Read);

public sealed record PresenceInfo(string State, string? GameId, string? Text);
public sealed record UserSummary(string Id, string Username, string DisplayName, string? Avatar, string? AccentColor, PresenceInfo? Presence);
public sealed record AchievementRef(string GameId, string Id);
public sealed record Badge(string Id, string Name);
public sealed record ProfileStats(int GamesOwned, int GamesCompleted, int Achievements, long PlaySeconds, int Friends);
public sealed record PrivacySettings(string Profile, string Activity, string Friends, string Achievements);
public sealed record Profile(string Id, string Username, string DisplayName, string? Avatar, string? AccentColor, string? StatusText,
    string? Background, string? Frame, int Level, int Xp, int XpForNext, string? FeaturedGameId, AchievementRef? FavoriteAchievement,
    IReadOnlyList<string>? ShowcaseOrder, IReadOnlyList<Badge>? Badges, ProfileStats? Stats, PrivacySettings? Privacy,
    bool IsDeveloper, PresenceInfo? Presence);
public sealed record ProfilePatch(string? DisplayName = null, string? StatusText = null, string? Avatar = null, string? Background = null,
    string? AccentColor = null, string? Frame = null, string? FeaturedGameId = null, AchievementRef? FavoriteAchievement = null,
    IReadOnlyList<string>? ShowcaseOrder = null, PrivacySettings? Privacy = null, string? PresenceMode = null);
public sealed record SessionInfo(string Id, string DeviceName, DateTimeOffset CreatedAt, DateTimeOffset LastSeenAt, bool Current);

/// <summary>State of the primary action button on the game page.</summary>
public enum GameState
{
    ComingSoon, NotInstalled, Queued, Preparing, Downloading, Paused, Verifying, Installing,
    UpdateAvailable, Ready, Launching, Running, NeedsRepair, Offline, LicenseRequired
}

public sealed record LibraryEntry(Game Game, GameState State, string? InstalledVersion, string? InstalledBuildId, string? InstallPath,
    long InstalledSize, DateTimeOffset? InstalledAt, bool Favorite, IReadOnlyList<string> Collections, long PlaySeconds,
    DateTimeOffset? LastPlayedAt, int AchievementsUnlocked, bool CanRollback, string Channel);

public enum DownloadState { Queued, Preparing, Downloading, Paused, Verifying, Installing, Completed, Failed, Canceled }
public sealed record DownloadItem(string GameId, string BuildId, string Title, string Version, bool IsUpdate, DownloadState State,
    long BytesDone, long BytesTotal, double BytesPerSecond, double PeakBytesPerSecond, double DiskBytesPerSecond,
    TimeSpan? Remaining, string? Error, DateTimeOffset UpdatedAt);

public sealed record AchievementStatus(AchievementDef Def, int Progress, DateTimeOffset? UnlockedAt, double? GlobalPercent);
public sealed record AchievementProgress(string GameId, string Id, int Progress, DateTimeOffset? UnlockedAt);

public sealed record SaveSlotMeta(string Slot, int Version, long Size, string Sha256, DateTimeOffset ModifiedAt, string DeviceName, string? Summary);
public enum SaveSyncState { NotSupported, LocalOnly, Synced, Pending, Syncing, Conflict, Offline, Error }
public sealed record SaveStatus(string GameId, SaveSyncState State, SaveSlotMeta? Local, SaveSlotMeta? Cloud, DateTimeOffset? LastSyncAt, string? Error);

public sealed record FriendRequest(string Id, UserSummary User);
public sealed record FriendsList(IReadOnlyList<UserSummary> Friends, IReadOnlyList<FriendRequest> Incoming,
    IReadOnlyList<FriendRequest> Outgoing, IReadOnlyList<UserSummary> Blocked);
public sealed record ChatMessage(string Id, string FromUserId, string Text, DateTimeOffset SentAt);

public sealed record LauncherUpdate(string Version, string Notes, long Size, DateTimeOffset ReleasedAt);

/// <summary>An expected failure with a message that is safe to show to the player.</summary>
public sealed class JockstarException(string code, string message, Exception? inner = null) : Exception(message, inner)
{
    public string Code { get; } = code;
}

public interface IAccountService
{
    Profile? Current { get; }
    bool Online { get; }
    /// <summary>True when trust.json or launcher.json in the data folder overrides the shipped files.</summary>
    bool DevOverride { get; }
    event Action? Changed;
    /// <summary>Restores the saved session. Works offline when the account was signed in before. Returns false when sign-in is needed.</summary>
    Task<bool> RestoreAsync(CancellationToken ct = default);
    /// <summary>Returns the one-time recovery codes.</summary>
    Task<IReadOnlyList<string>> RegisterAsync(string username, string displayName, string password, CancellationToken ct = default);
    Task LoginAsync(string username, string password, CancellationToken ct = default);
    Task RecoverAsync(string username, string recoveryCode, string newPassword, CancellationToken ct = default);
    Task ChangePasswordAsync(string password, string newPassword, CancellationToken ct = default);
    Task LogoutAsync();
    Task DeleteAccountAsync(string password, CancellationToken ct = default);
    Task<Profile> UpdateProfileAsync(ProfilePatch patch, CancellationToken ct = default);
    Task<Profile> GetProfileAsync(string username, CancellationToken ct = default);
    Task<IReadOnlyList<SessionInfo>> GetSessionsAsync(CancellationToken ct = default);
    Task RevokeSessionAsync(string id, CancellationToken ct = default);
}

public interface ILibraryService
{
    IReadOnlyList<LibraryEntry> Entries { get; }
    IReadOnlyList<string> Collections { get; }
    /// <summary>The game id that changed, or null when the whole list changed.</summary>
    event Action<string?>? Changed;
    Task RefreshAsync(CancellationToken ct = default);
    Task ClaimAsync(string gameId, CancellationToken ct = default);
    Task<string> RedeemAsync(string code, CancellationToken ct = default);
    void SetFavorite(string gameId, bool favorite);
    void CreateCollection(string name);
    void DeleteCollection(string name);
    void SetInCollection(string gameId, string collection, bool member);
    Task SetChannelAsync(string gameId, string channel, CancellationToken ct = default);
    /// <summary>Checks every block. True when the install is good. Otherwise the state becomes NeedsRepair.</summary>
    Task<bool> VerifyAsync(string gameId, IProgress<double>? progress = null, CancellationToken ct = default);
    Task RollbackAsync(string gameId, CancellationToken ct = default);
    Task UninstallAsync(string gameId, bool keepSaves, CancellationToken ct = default);
    /// <summary>Finds installs that already exist in the library folders. Returns how many were added.</summary>
    Task<int> DiscoverAsync(CancellationToken ct = default);
    /// <summary>Returns a local file path for server art (cached), or null when it is not available.</summary>
    Task<string?> GetArtAsync(string? url, CancellationToken ct = default);
    Task<IReadOnlyList<NewsItem>> GetNewsAsync(string? gameId = null, CancellationToken ct = default);
    void MarkNewsRead(string newsId);
}

public interface IDownloadService
{
    /// <summary>Active first, then queued, paused, failed, and completed.</summary>
    IReadOnlyList<DownloadItem> Items { get; }
    /// <summary>Real network bytes per second, one sample each second, the last 120 samples.</summary>
    IReadOnlyList<double> SpeedHistory { get; }
    event Action? Changed;
    /// <summary>Installs, updates, or repairs. libraryFolder null uses the default (or the present location).</summary>
    Task EnqueueAsync(string gameId, string? libraryFolder = null, CancellationToken ct = default);
    void Pause(string gameId);
    void Resume(string gameId);
    void Cancel(string gameId);
    void MoveToTop(string gameId);
    void ClearCompleted();
}

public interface IGameLauncher
{
    string? RunningGameId { get; }
    event Action? Changed;
    /// <summary>Game id, achievement, unlocked now.</summary>
    event Action<string, AchievementDef, bool>? AchievementReported;
    /// <summary>Game id and message when a game stopped with an error.</summary>
    event Action<string, string>? Crashed;
    Task PlayAsync(string gameId, CancellationToken ct = default);
    Task StopAsync();
}

public interface IAchievementService
{
    Task<IReadOnlyList<AchievementStatus>> GetAsync(string gameId, CancellationToken ct = default);
    Task<IReadOnlyList<AchievementProgress>> GetForUserAsync(string username, string? gameId = null, CancellationToken ct = default);
    Task SyncAsync(CancellationToken ct = default);
}

public interface ISaveService
{
    event Action<string>? Changed;
    SaveStatus GetStatus(string gameId);
    Task SyncAsync(string gameId, CancellationToken ct = default);
    /// <summary>Resolves a conflict. The copy that loses is kept in the version history.</summary>
    Task ResolveAsync(string gameId, bool keepLocal, CancellationToken ct = default);
    Task ExportAsync(string gameId, string filePath, CancellationToken ct = default);
}

public interface ISocialService
{
    FriendsList List { get; }
    event Action? Changed;
    event Action<ChatMessage, UserSummary>? MessageReceived;
    Task RefreshAsync(CancellationToken ct = default);
    Task<IReadOnlyList<UserSummary>> SearchAsync(string query, CancellationToken ct = default);
    Task SendRequestAsync(string username, CancellationToken ct = default);
    Task RespondAsync(string requestId, bool accept, CancellationToken ct = default);
    Task CancelRequestAsync(string requestId, CancellationToken ct = default);
    Task RemoveAsync(string userId, CancellationToken ct = default);
    Task SetBlockedAsync(string userId, bool blocked, CancellationToken ct = default);
    Task<IReadOnlyList<ChatMessage>> GetMessagesAsync(string userId, string? before = null, CancellationToken ct = default);
    Task<ChatMessage> SendMessageAsync(string userId, string text, CancellationToken ct = default);
}

public sealed class LauncherSettings
{
    // General
    public bool StartWithWindows { get; set; }
    public bool StartMinimized { get; set; }
    public bool MinimizeToTray { get; set; }
    public bool CloseToTray { get; set; }
    public string StartPage { get; set; } = "library";            // library | games | profile
    // Library
    public List<string> LibraryFolders { get; set; } = [];        // first entry is the default
    public double CoverSize { get; set; } = 150;
    public double SidebarWidth { get; set; } = 270;
    // Downloads
    public int BandwidthLimitKBps { get; set; }                   // 0 = no limit
    public bool AutoUpdateGames { get; set; } = true;
    public bool PauseDownloadsWhilePlaying { get; set; } = true;
    public int? DownloadFromHour { get; set; }                    // both null = any time
    public int? DownloadToHour { get; set; }
    // Interface
    public string AccentColor { get; set; } = "#FFB72B";
    public bool ReduceMotion { get; set; }
    public bool CompactMode { get; set; }
    public string NotificationCorner { get; set; } = "bottomRight"; // topLeft | topRight | bottomLeft | bottomRight
    public bool AchievementToasts { get; set; } = true;
    public bool MessageNotifications { get; set; } = true;
    // Gameplay
    public string WindowMode { get; set; } = "windowed";          // windowed | borderless
    public double Volume { get; set; } = 1;                       // 0..1
    // Cloud
    public bool CloudSync { get; set; } = true;
    // Window placement
    public int[]? WindowBounds { get; set; }                      // x, y, width, height
    public bool WindowMaximized { get; set; }
}
public sealed record GameOptions(string? WindowMode = null, double? Volume = null, bool AutoUpdate = true, bool CloudSync = true);

public interface ISettingsService
{
    LauncherSettings Current { get; }
    event Action? Changed;
    /// <summary>Changes and saves the settings in one step.</summary>
    void Update(Action<LauncherSettings> change);
    GameOptions GetGameOptions(string gameId);
    void SetGameOptions(string gameId, GameOptions options);
}

public interface ILauncherUpdateService
{
    LauncherUpdate? Available { get; }
    event Action? Changed;
    Task<LauncherUpdate?> CheckAsync(CancellationToken ct = default);
    /// <summary>Downloads, verifies, and starts the updater. The caller then closes the launcher.</summary>
    Task ApplyAsync(IProgress<double>? progress = null, CancellationToken ct = default);
}

public interface IDiagnosticsService
{
    string LogFolder { get; }
    string RuntimeInfo { get; }
    /// <summary>Writes a zip of logs and system information. Tokens, keys, and names are removed.</summary>
    Task ExportAsync(string filePath, CancellationToken ct = default);
    Task ClearCacheAsync(CancellationToken ct = default);
}

public sealed record JockstarOptions(string AppDir, string? DataDir = null);
// Core supplies: public static IServiceCollection AddJockstarCore(this IServiceCollection services, JockstarOptions options)
// in class Jockstar.Core.ServiceRegistration. It registers every interface above as a singleton.
