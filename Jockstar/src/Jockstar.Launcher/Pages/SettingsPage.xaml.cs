using Jockstar.Core;
using Jockstar.Launcher.Controls;
using Jockstar.Launcher.Dialogs;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;

namespace Jockstar.Launcher.Pages;

public sealed partial class SettingsPage : UserControl, IPage
{
    static readonly string[] Sections = ["General", "Library", "Downloads", "Interface", "Gameplay", "Account", "Cloud", "Advanced"];
    public static readonly (string Name, string Hex)[] Accents = [("Gold", "#FFB72B"), ("Blue", "#409CFF"), ("Green", "#65B843"), ("Red", "#E05757"), ("Teal", "#35B8B0"), ("Orange", "#F0803C"), ("Silver", "#C3CAD4")];

    static LauncherSettings S => Svc.Settings.Current;
    static void Set(Action<LauncherSettings> change) => Svc.Settings.Update(change);
    string _current = "";

    public SettingsPage()
    {
        InitializeComponent();
        foreach (var s in Sections)
        {
            var t = new RadioButton { Content = s, Style = Ui.Style("SectionTab"), GroupName = "settings" };
            AutomationProperties.SetAutomationId(t, "SettingsTab_" + s);
            t.Checked += (_, _) => Show(s);
            Tabs.Children.Add(t);
        }
    }

    public void Open(string? arg) => ((RadioButton)Tabs.Children[Math.Max(0, Array.IndexOf(Sections, arg))]).IsChecked = true;

    void Show(string section)
    {
        _current = section;
        Heading.Text = section;
        Rows.Children.Clear();
        Scroller.ChangeView(null, 0, null, true);
        foreach (var r in section switch
        {
            "General" => General(), "Library" => Library(), "Downloads" => Downloads(), "Interface" => Interface(), "Gameplay" => Gameplay(),
            "Account" => Account(), "Cloud" => Cloud(), _ => Advanced()
        }) Rows.Children.Add(r);
    }

    static IEnumerable<UIElement> General() =>
    [
#if !LINUX
        Form.Toggle("SetStartup", "Start with Windows", "Opens Jockstar when you sign in to this computer.", S.StartWithWindows, v => Set(s => s.StartWithWindows = v)),
        Form.Toggle("SetStartMinimized", "Start in the tray", "When Windows starts Jockstar, no window opens.", S.StartMinimized, v => Set(s => s.StartMinimized = v)),
        Form.Toggle("SetMinimizeTray", "Minimize to the tray", null, S.MinimizeToTray, v => Set(s => s.MinimizeToTray = v)),
        Form.Toggle("SetCloseTray", "Close to the tray", "The close button hides the window. Exit from the tray menu.", S.CloseToTray, v => Set(s => s.CloseToTray = v)),
#endif
        Form.Choice("SetStartPage", "First page", null, [("library", "Library"), ("games", "Games"), ("profile", "Profile")], S.StartPage, v => Set(s => s.StartPage = v)),
#if !LINUX
        Form.Row("Launcher version", "Version " + MainWindow.Version, Make.AsyncButton("Check for updates", "SetCheckUpdate", () => Ui.Try(async () => { if (await Svc.Updates.CheckAsync() == null) Toasts.Info("Jockstar Launcher is up to date."); })))
#endif
    ];

    IEnumerable<UIElement> Library()
    {
        yield return Form.Range("SetCoverSize", "Cover size", "Used by the grid of all games.", 110, 240, 10, S.CoverSize, v => $"{v:0} px", v => Set(s => s.CoverSize = v));
        yield return Form.Head("Library folders");
        var folders = InstallDialog.Folders();
        for (var i = 0; i < folders.Count; i++)
        {
            var folder = folders[i];
            var used = GameStore.All.Where(g => g.Entry.InstallPath?.StartsWith(folder, StringComparison.OrdinalIgnoreCase) == true).ToList();
            var tools = Make.Row(6);
            tools.Children.Add(Make.Button("Open", "FolderOpen_" + i, () => { Directory.CreateDirectory(folder); GameActions.Open(folder); }));
            if (i > 0) tools.Children.Add(Make.Button("Make default", "FolderDefault_" + i, () => { Set(s => { s.LibraryFolders.Remove(folder); s.LibraryFolders.Insert(0, folder); }); Show(_current); }));
            if (folders.Count > 1 && used.Count == 0) tools.Children.Add(Make.Button("Remove", "FolderRemove_" + i, () => { Set(s => s.LibraryFolders.Remove(folder)); Show(_current); }));
            var free = InstallDialog.FreeSpace(folder);
            yield return Form.Row(folder, $"{(i == 0 ? "Default. " : "")}{Fmt.Count(used.Count, "game")}, {Fmt.Size(used.Sum(g => g.Entry.InstalledSize))} used{(free is { } f ? $", {Fmt.Size(f)} free" : "")}", tools);
        }
        yield return Form.Row("Add a folder", "Games can be on more than one drive.", Make.AsyncButton("Add folder...", "FolderAdd", async () =>
        {
            if (await Picker.Folder() is not { } path || folders.Contains(path, StringComparer.OrdinalIgnoreCase)) return;
            Set(s => s.LibraryFolders = [.. folders, path]);
            Show(_current);
        }));
        yield return Form.Row("Find installed games", "Looks for Jockstar games that are already in these folders.", Make.AsyncButton("Search", "FolderDiscover", () => Ui.Try(async () =>
        {
            var n = await Svc.Library.DiscoverAsync();
            Toasts.Info(n == 0 ? "No other installed games were found." : Fmt.Count(n, "game") + " found and added.");
        })));
    }

    static IEnumerable<UIElement> Downloads()
    {
        yield return Form.Toggle("SetAutoUpdate", "Keep games up to date", "Downloads updates by itself. Each game can have its own choice in Properties.", S.AutoUpdateGames, v => Set(s => s.AutoUpdateGames = v));
        yield return Form.Toggle("SetPauseWhilePlaying", "Pause downloads while a game runs", null, S.PauseDownloadsWhilePlaying, v => Set(s => s.PauseDownloadsWhilePlaying = v));
        yield return Form.Choice("SetBandwidth", "Speed limit", null,
            [("0", "No limit"), ("512", "512 KB/s"), ("1024", "1 MB/s"), ("2048", "2 MB/s"), ("5120", "5 MB/s"), ("10240", "10 MB/s"), ("25600", "25 MB/s"), .. Custom()], S.BandwidthLimitKBps.ToString(), v => Set(s => s.BandwidthLimitKBps = int.Parse(v)));
        UIElement from = null!, to = null!;
        (string, string)[] hours = [.. Enumerable.Range(0, 24).Select(h => (h.ToString(), $"{h:00}:00"))];
        yield return Form.Toggle("SetDownloadWindow", "Download only at set times", null, S.DownloadFromHour != null, v =>
        {
            Set(s => (s.DownloadFromHour, s.DownloadToHour) = v ? ((int?)(s.DownloadFromHour ?? 1), (int?)(s.DownloadToHour ?? 7)) : (null, null));
            from.Visibility = to.Visibility = Ui.Show(v);
        });
        from = Form.Choice("SetDownloadFrom", "From", null, hours, (S.DownloadFromHour ?? 1).ToString(), v => Set(s => s.DownloadFromHour = int.Parse(v)));
        to = Form.Choice("SetDownloadTo", "Until", null, hours, (S.DownloadToHour ?? 7).ToString(), v => Set(s => s.DownloadToHour = int.Parse(v)));
        from.Visibility = to.Visibility = Ui.Show(S.DownloadFromHour != null);
        yield return from;
        yield return to;

        static (string, string)[] Custom() => S.BandwidthLimitKBps is 0 or 512 or 1024 or 2048 or 5120 or 10240 or 25600 ? [] : [(S.BandwidthLimitKBps.ToString(), S.BandwidthLimitKBps + " KB/s")];
    }

    IEnumerable<UIElement> Interface()
    {
        var swatches = Make.Row(6);
        foreach (var (name, hex) in Accents) swatches.Children.Add(Swatch(name, hex, S.AccentColor.Equals(hex, StringComparison.OrdinalIgnoreCase), () => { Set(s => s.AccentColor = hex); Show(_current); }));
        yield return Form.Row("Accent color", "Used for the active tab, highlights, and progress.", swatches);
        yield return Form.Toggle("SetCompact", "Compact lists", "Smaller rows and covers, so more games fit.", S.CompactMode, v => Set(s => s.CompactMode = v));
        yield return Form.Toggle("SetReduceMotion", "Reduce motion", "Turns page and card animations off.", S.ReduceMotion, v => Set(s => s.ReduceMotion = v));
        yield return Form.Head("Notifications");
        yield return Form.Toggle("SetToasts", "Show achievements in the game", null, S.AchievementToasts, v => Set(s => s.AchievementToasts = v));
        yield return Form.Toggle("SetMessages", "Show new messages", null, S.MessageNotifications, v => Set(s => s.MessageNotifications = v));
        yield return Form.Choice("SetCorner", "Corner", "Where notifications appear.", [("topLeft", "Top left"), ("topRight", "Top right"), ("bottomLeft", "Bottom left"), ("bottomRight", "Bottom right")], S.NotificationCorner,
            v => { Set(s => s.NotificationCorner = v); Toasts.Info("Notifications appear here now."); });
    }

    internal static Button Swatch(string name, string hex, bool on, Action pick)
    {
        var b = new Button { Style = Ui.Style("QuietButton"), Width = 28, Height = 28, Padding = new(0), Background = new SolidColorBrush(Theme.Hex(hex)), BorderBrush = Ui.Brush("TextBrush"), BorderThickness = new(on ? 2 : 0) };
        AutomationProperties.SetName(b, name + (on ? ", selected" : ""));
        ToolTipService.SetToolTip(b, name);
        b.Click += (_, _) => pick();
        return b;
    }

    static IEnumerable<UIElement> Gameplay() =>
    [
        Form.Choice("SetWindowMode", "Open games in", "Press F11 in a game to switch. Each game can have its own choice in Properties.", [("windowed", "A window"), ("borderless", "Borderless full screen")], S.WindowMode, v => Set(s => s.WindowMode = v)),
        Form.Range("SetVolume", "Game volume", "Applies the next time a game starts.", 0, 100, 5, S.Volume * 100, v => $"{v:0}%", v => Set(s => s.Volume = v / 100))
    ];

    IEnumerable<UIElement> Account()
    {
        if (Svc.Account.Current is not { } me) yield break;
        yield return Form.Fact("Username", me.Username);
        yield return Form.Row("Profile", "Name, avatar, background, and privacy.", Make.Button("Edit profile", "SetEditProfile", () => { Nav.Profile(); }));
        yield return Form.Row("Password", "Other devices stay signed in until you sign them out below.", Make.Button("Change password...", "SetPassword", () => _ = ChangePassword()));
        yield return Form.Row("Sign out", "On this computer.", Make.Button("Sign out", "SetSignOut", () => _ = MainWindow.SignOut()));
        yield return Form.Head("Signed in devices");
        var list = new StackPanel();
        list.Children.Add(Make.Loading());
        _ = LoadSessions(list);
        yield return list;
        yield return Form.Head("Delete account");
        yield return Form.Row("Delete this account", "Removes your profile, friends, cloud saves, and achievements for good.", Make.Button("Delete account...", "SetDelete", () => _ = DeleteAccount()));
    }

    static async Task LoadSessions(StackPanel list)
    {
        try
        {
            var sessions = await Svc.Account.GetSessionsAsync();
            list.Children.Clear();
            foreach (var x in sessions.OrderByDescending(x => x.Current).ThenByDescending(x => x.LastSeenAt))
                list.Children.Add(Form.Row(x.DeviceName, x.Current ? "This computer" : "Last seen " + Fmt.Ago(x.LastSeenAt), x.Current ? Make.Text("Active", "Small", brush: "PlayBrush")
                    : Make.AsyncButton("Sign out", "Session_" + x.Id, async () => { if (await Ui.Try(() => Svc.Account.RevokeSessionAsync(x.Id))) await LoadSessions(list); })));
        }
        catch (Exception e)
        {
            list.Children.Clear();
            list.Children.Add(Make.Problem(Ui.Message(e), () => _ = LoadSessions(list)));
        }
    }

    static async Task ChangePassword()
    {
        var old = new PasswordBox { Header = "Current password" };
        var next = new PasswordBox { Header = "New password", PlaceholderText = "At least 8 characters" };
        AutomationProperties.SetAutomationId(old, "PasswordOld");
        AutomationProperties.SetAutomationId(next, "PasswordNew");
        if (!await Dialog.Confirm("Change password", Make.Stack(12, old, next), "Change")) return;
        if (next.Password.Length < 8) { Toasts.Error("Choose a password with at least 8 characters."); return; }
        if (await Ui.Try(() => Svc.Account.ChangePasswordAsync(old.Password, next.Password))) Toasts.Info("Your password was changed.");
    }

    static async Task DeleteAccount()
    {
        var box = new PasswordBox { Header = "Enter your password to confirm" };
        if (!await Dialog.Confirm("Delete your account?", Make.Stack(12, Make.Text("Your profile, friends, messages, cloud saves, and achievements are removed. This cannot be undone.", "Body2", true), box), "Delete account")) return;
        await Ui.Try(() => Svc.Account.DeleteAccountAsync(box.Password));
    }

    static IEnumerable<UIElement> Cloud()
    {
        yield return Form.Toggle("SetCloud", "Cloud saves", "Copies your progress to your account after you play.", S.CloudSync, v => Set(s => s.CloudSync = v));
        var games = GameStore.Owned.Where(g => g.Game.CloudSaves).OrderBy(g => g.Title).ToList();
        if (games.Count == 0) yield break;
        yield return Form.Head("Games");
        foreach (var g in games.Take(100))
        {
            var s = Svc.Saves.GetStatus(g.Id);
            yield return Form.Row(g.Title, $"{SaveText.Short(s)}{(s.LastSyncAt is { } t ? ", last sync " + Fmt.Ago(t) : "")}", Make.AsyncButton("Sync now", "CloudSync_" + g.Id, async () =>
            {
                if (Svc.Saves.GetStatus(g.Id).State == SaveSyncState.Conflict) { await SaveConflictDialog.Show(g); return; }
                if (await Ui.Try(() => Svc.Saves.SyncAsync(g.Id))) Toasts.Info($"{g.Title}: {SaveText.Short(Svc.Saves.GetStatus(g.Id)).ToLowerInvariant()}.");
            }));
        }
    }

    static IEnumerable<UIElement> Advanced() =>
    [
        Form.Row("Log folder", Svc.Diagnostics.LogFolder, Make.Button("Open", "SetLogs", () => { Directory.CreateDirectory(Svc.Diagnostics.LogFolder); GameActions.Open(Svc.Diagnostics.LogFolder); })),
        Form.Row("Export diagnostics", "A zip with logs and system details. Names, tokens, and keys are taken out.", Make.AsyncButton("Export...", "SetDiagnostics", MainWindow.ExportDiagnostics)),
        Form.Row("Picture cache", "Pictures are downloaded again when they are needed.", Make.AsyncButton("Clear", "SetClearCache", async () => { if (await Ui.Try(() => Svc.Diagnostics.ClearCacheAsync())) Toasts.Info("The cache was cleared."); })),
        Form.Fact("System", Svc.Diagnostics.RuntimeInfo),
        Form.Fact("Connection", (Svc.Account.Online ? "Connected" : "Offline") + (Svc.Account.DevOverride ? ", developer override active" : ""))
    ];
}
