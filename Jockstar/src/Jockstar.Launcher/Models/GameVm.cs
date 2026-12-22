using CommunityToolkit.Mvvm.ComponentModel;
using Jockstar.Core;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Media;

namespace Jockstar.Launcher;

/// <summary>One game as every view shows it. Lives for the whole session and updates in place.</summary>
public sealed class GameVm(LibraryEntry entry) : ObservableObject
{
    public LibraryEntry Entry { get; private set; } = entry;
    public DownloadItem? Download { get; private set; }

    public Game Game => Entry.Game;
    public string Id => Game.Id;
    public string Title => Game.Title;
    public GameState State => Entry.State;
    public bool Owned => Game.Owned || Installed;
    public bool Installed => Entry.InstalledBuildId != null;
    public bool Favorite => Entry.Favorite;

    public void Update(LibraryEntry entry, DownloadItem? download)
    {
        if (ReferenceEquals(entry, Entry) && Equals(download, Download)) return;
        Entry = entry;
        Download = download;
        OnPropertyChanged(string.Empty);
    }

    // Art, with the closest substitute when one is missing
    public string? Icon => Game.Art.Icon;
    public string? Portrait => Game.Art.Portrait;
    public string? Landscape => Game.Art.Landscape ?? Game.Art.Hero;
    public string? Hero => Game.Art.Hero ?? Game.Art.Landscape;

    public bool Busy => State is GameState.Queued or GameState.Preparing or GameState.Downloading or GameState.Paused or GameState.Verifying or GameState.Installing;
    public double Progress => Download is { BytesTotal: > 0 } d ? Math.Clamp(100.0 * d.BytesDone / d.BytesTotal, 0, 100) : 0;
    public Visibility BusyVisible => Ui.Show(Busy);
    public Visibility PlayVisible => Ui.Show(State == GameState.Ready);
    public Visibility NewVisible => Ui.Show(Owned && Entry.PlaySeconds == 0 && Installed);
    public Visibility FavoriteVisible => Ui.Show(Favorite);

    public string StateText => State switch
    {
        GameState.ComingSoon => Game.ReleaseDate is { } d ? "Coming " + Fmt.Date(d) : "Coming soon",
        GameState.NotInstalled => Owned ? "Not installed" : "Not in your library",
        GameState.Queued => "Queued",
        GameState.Preparing => "Preparing",
        GameState.Downloading => $"Downloading {Progress:0}%",
        GameState.Paused => "Paused",
        GameState.Verifying => "Verifying files",
        GameState.Installing => "Installing",
        GameState.UpdateAvailable => "Update available",
        GameState.Ready => "Ready to play",
        GameState.Launching => "Launching",
        GameState.Running => "Running",
        GameState.NeedsRepair => "Needs repair",
        GameState.Offline => "Offline",
        _ => "License needed"
    };

    /// <summary>Title in the sidebar, with the state added while something happens.</summary>
    public string SidebarText => State switch
    {
        GameState.Queued => $"{Title} - Queued",
        GameState.Preparing or GameState.Installing or GameState.Verifying => $"{Title} - {StateText}",
        GameState.Downloading => $"{Title} - {Progress:0}%",
        GameState.Paused => $"{Title} - Paused",
        GameState.UpdateAvailable => $"{Title} - Update available",
        GameState.Running => $"{Title} - Running",
        GameState.NeedsRepair => $"{Title} - Needs repair",
        _ => Title
    };

    public Brush SidebarBrush => Ui.Brush(State switch
    {
        GameState.Running or GameState.Launching => "PlayBrush",
        GameState.NeedsRepair => "WarningBrush",
        GameState.UpdateAvailable or GameState.Queued or GameState.Preparing or GameState.Downloading or GameState.Paused or GameState.Verifying or GameState.Installing => "InstallBrush",
        _ => Installed ? "TextBrush" : "Text3Brush"
    });
    public double IconOpacity => Installed || Busy ? 1 : 0.45;

    public string PrimaryLabel => State switch
    {
        GameState.ComingSoon => "COMING SOON",
        GameState.NotInstalled => "INSTALL",
        GameState.Queued => "QUEUED",
        GameState.Preparing => "PREPARING",
        GameState.Downloading => "PAUSE",
        GameState.Paused => "RESUME",
        GameState.Verifying => "VERIFYING",
        GameState.Installing => "INSTALLING",
        GameState.UpdateAvailable => "UPDATE",
        GameState.Ready => "PLAY",
        GameState.Launching => "LAUNCHING",
        GameState.Running => "STOP",
        GameState.NeedsRepair => "REPAIR",
        GameState.Offline => "OFFLINE",
        _ => "GET LICENSE"
    };
    public string PrimaryGlyph => State switch
    {
        GameState.Ready or GameState.Launching => "\uF5B0",
        GameState.Running => "\uE71A",
        GameState.Downloading => "\uE769",
        GameState.Paused => "\uF5B0",
        GameState.ComingSoon or GameState.Queued => "\uE823",
        GameState.NeedsRepair => "\uE90F",
        GameState.Offline => "\uE7BA",
        GameState.LicenseRequired => "\uE8D7",
        GameState.UpdateAvailable => "\uE895",
        _ => "\uE896"
    };
    public Brush PrimaryBrush => Ui.Brush(State switch
    {
        GameState.Ready or GameState.Launching => "PlayGradient",
        GameState.NotInstalled or GameState.UpdateAvailable or GameState.Paused or GameState.Downloading or GameState.LicenseRequired or GameState.Queued
            or GameState.Preparing or GameState.Verifying or GameState.Installing => "InstallGradient",
        GameState.NeedsRepair => "GoldGradient",
        _ => "HoverBrush"
    });
    public Brush PrimaryForeground => Ui.Brush(State == GameState.NeedsRepair ? "OnAccentBrush" : "TextBrush");
    public bool PrimaryEnabled => State is not (GameState.ComingSoon or GameState.Preparing or GameState.Verifying or GameState.Installing or GameState.Launching or GameState.Offline);
    /// <summary>The square on the wide tile uses the play triangle for a running game too, in blue for installs.</summary>
    public string TileAction => char.ToUpper(PrimaryLabel[0]) + PrimaryLabel[1..].ToLowerInvariant() + " " + Title;

    public string PlayedText => Entry.PlaySeconds > 0 ? PlayTime + " played" : PlayTime;
    public string PlayTime => Entry.PlaySeconds > 0 ? Fmt.Hours(Entry.PlaySeconds) : "Not played yet";
    public string LastPlayed => Entry.LastPlayedAt is null ? "Never played" : "Last played " + Lower(Fmt.Day(Entry.LastPlayedAt));
    public string LastPlayedShort => Fmt.Day(Entry.LastPlayedAt);
    public string AchievementText => $"{Entry.AchievementsUnlocked}/{Game.Achievements.Count}";
    public double AchievementPercent => Game.Achievements.Count == 0 ? 0 : 100.0 * Entry.AchievementsUnlocked / Game.Achievements.Count;

    static string Lower(string s) => s is "Today" or "Yesterday" || s.StartsWith("Last") ? s.ToLowerInvariant() : s;
}

/// <summary>All games, keyed by id. UI thread only.</summary>
public static class GameStore
{
    static readonly Dictionary<string, GameVm> Map = [];
    static List<GameVm> _all = [];
    static bool _queued;

    public static IReadOnlyList<GameVm> All => _all;
    public static IEnumerable<GameVm> Owned => _all.Where(g => g.Owned);
    /// <summary>Raised after any change, at most once for each UI pass.</summary>
    public static event Action? Changed;

    public static GameVm? Find(string? id) => id != null && Map.TryGetValue(id, out var vm) ? vm : null;
    public static string Name(string? id) => Find(id)?.Title ?? "a game";

    public static void Start()
    {
        Svc.Library.Changed += _ => Queue();
        Svc.Downloads.Changed += Queue;
        Svc.Launcher.Changed += Queue;
        Reload();
    }

    static void Queue()
    {
        if (Interlocked.Exchange(ref _queued, true)) return;
        Ui.Post(() => { _queued = false; Reload(); });
    }

    static void Reload()
    {
        var downloads = Svc.Downloads.Items.Where(d => d.State is not (DownloadState.Completed or DownloadState.Canceled or DownloadState.Failed))
            .GroupBy(d => d.GameId).ToDictionary(g => g.Key, g => g.First());
        var list = new List<GameVm>();
        foreach (var e in Svc.Library.Entries)
        {
            if (!Map.TryGetValue(e.Game.Id, out var vm)) Map[e.Game.Id] = vm = new GameVm(e);
            vm.Update(e, downloads.GetValueOrDefault(e.Game.Id));
            list.Add(vm);
        }
        foreach (var gone in Map.Keys.Except(list.Select(l => l.Id)).ToList()) Map.Remove(gone);
        _all = list;
        Changed?.Invoke();
    }
}
