using Jockstar.Core;
using Jockstar.Launcher.Dialogs;
using Jockstar.Launcher.Pages;
using Microsoft.UI;
using Microsoft.UI.Input;
using Microsoft.UI.Windowing;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;
using Microsoft.UI.Xaml.Media.Animation;
using Windows.Graphics;
using Windows.System;

namespace Jockstar.Launcher;

/// <summary>A view in the main area. Open runs each time the page is shown.</summary>
public interface IPage
{
    void Open(string? arg);
}

public sealed partial class MainWindow : Window
{
    readonly string[] _args;
    readonly nint _hwnd;
    readonly TaskbarProgress _taskbar;
    readonly LibraryPage _library = new();
    bool _exiting, _entered, _foreground = true, _coreEvents;
    readonly Microsoft.UI.Dispatching.DispatcherQueueTimer _refresh = App.Queue.CreateTimer(); // a field, so it is not collected
    string? _dismissedUpdate, _pendingPlay;

    internal Tray? Tray { get; private set; }
    public bool IsForeground => _foreground && AppWindow.IsVisible;

    public MainWindow(string[] args)
    {
        _args = args;
        InitializeComponent();
        _hwnd = WinRT.Interop.WindowNative.GetWindowHandle(this);
        _taskbar = new(_hwnd);
        Toasts.Host = ToastHost;

#if LINUX
        // The desktop draws the title bar and the window buttons.
        Title = "Jockstar Launcher";
        CaptionColumn.Width = new GridLength(8);
#else
        ExtendsContentIntoTitleBar = true;
        SetTitleBar(TitleBar);
        var bar = AppWindow.TitleBar;
        bar.PreferredHeightOption = TitleBarHeightOption.Standard;
        bar.ButtonBackgroundColor = bar.ButtonInactiveBackgroundColor = Colors.Transparent;
        bar.ButtonForegroundColor = Theme.Hex("#AAB2BD");
        bar.ButtonInactiveForegroundColor = Theme.Hex("#808B99");
        bar.ButtonHoverBackgroundColor = Theme.Hex("#343D49");
        bar.ButtonHoverForegroundColor = Theme.Hex("#F2F4F7");
        bar.ButtonPressedBackgroundColor = Theme.Hex("#39424D");
#endif
        var icon = Path.Combine(AppContext.BaseDirectory, "Assets", "jockstar.ico");
        if (File.Exists(icon)) AppWindow.SetIcon(icon);

        RestoreBounds();
        Body.SizeChanged += (_, _) => PlaceFriends();
        TitleBar.SizeChanged += (_, _) => UpdateDragRegions();
        AccountTools.SizeChanged += (_, _) => UpdateDragRegions();
        Activated += (_, e) => _foreground = (int)e.WindowActivationState != (int)WindowActivationState.Deactivated;
        AppWindow.Closing += OnClosing;
        AppWindow.Changed += OnWindowChanged;
        Closed += (_, _) => Tray?.Dispose();

        Accelerator(VirtualKey.Left, VirtualKeyModifiers.Menu, Nav.Back);
        Accelerator(VirtualKey.Right, VirtualKeyModifiers.Menu, Nav.Forward);
        Accelerator(VirtualKey.F, VirtualKeyModifiers.Control, () => { if (_entered) { if (Side.Visibility != Visibility.Visible) Nav.To("library"); Side.FocusSearch(); } });
        Accelerator(VirtualKey.F5, VirtualKeyModifiers.None, () => { if (_entered) _ = Refresh(true); });
        Root.PointerPressed += (_, e) =>
        {
            var p = e.GetCurrentPoint(Root).Properties;
            if (p.IsXButton1Pressed) Nav.Back(); else if (p.IsXButton2Pressed) Nav.Forward();
        };
        Nav.Moved += Navigate;
        BuildMenus();
        SetShellVisible(false);
        Program.Activated += a => Ui.Post(() => { ShowWindow(); HandleArgs(a); });
    }

    void Accelerator(VirtualKey key, VirtualKeyModifiers mods, Action run)
    {
        var a = new KeyboardAccelerator { Key = key, Modifiers = mods };
        a.Invoked += (_, e) => { e.Handled = true; run(); };
        Root.KeyboardAccelerators.Add(a);
        Root.KeyboardAcceleratorPlacementMode = KeyboardAcceleratorPlacementMode.Hidden;
    }

    // Start and session

    public async void Start()
    {
        var settings = Svc.Settings.Current;
        var icon = Path.Combine(AppContext.BaseDirectory, "Assets", "jockstar.ico");
        Tray = new Tray(_hwnd, icon, "Jockstar Launcher", ShowWindow, TrayMenu);
        if (!(_args.Contains("--startup") && settings.StartMinimized)) Activate();
        _ = Ui.Try(() => { StartWithWindows.Sync(); return Task.CompletedTask; });
        var signedIn = false;
        await Ui.Try(async () => signedIn = await Svc.Account.RestoreAsync());
        Svc.Account.Changed += () => Ui.Post(OnAccountChanged);
        HandleArgs(_args);
        if (signedIn && Svc.Account.Current != null) Enter(); else ShowAuth();
#if FIXTURES
        if (Environment.GetEnvironmentVariable("JOCKSTAR_SHOTS") is { } folder) _ = new Fixtures.ShotRunner(this, _hwnd, folder).Run();
#endif
    }

    void ShowAuth()
    {
        _entered = false;
        Dialog.CloseOpen();
        Loading.Visibility = Visibility.Collapsed;
        SetShellVisible(false);
        AuthHost.Content = new AuthPage(Enter);
        AuthHost.Visibility = Visibility.Visible;
    }

    void SetShellVisible(bool on)
    {
        NavRow.Visibility = AccountTools.Visibility = StatusBar.Visibility = Body.Visibility = Ui.Show(on);
        MenuView.Visibility = MenuGames.Visibility = MenuFriends.Visibility = Ui.Show(on);
        if (!on) { Side.Visibility = Friends.Visibility = UpdateBanner.Visibility = Visibility.Collapsed; }
    }

    void Enter()
    {
        if (_entered) return;
        _entered = true;
        Loading.Visibility = AuthHost.Visibility = Visibility.Collapsed;
        AuthHost.Content = null;
        SetShellVisible(true);
        if (!_coreEvents)
        {
            _coreEvents = true;
            GameStore.Start();
            Notices.Start();
            Notices.Changed += UpdateTools;
            GameStore.Changed += UpdateStatus;
            Svc.Downloads.Changed += () => Ui.Post(UpdateStatus);
            Svc.Social.Changed += () => Ui.Post(UpdateStatus);
            Svc.Settings.Changed += () => Ui.Post(OnSettingsChanged);
            Svc.Updates.Changed += () => Ui.Post(UpdateLauncherBanner);
            Svc.Saves.Changed += id => Ui.Post(() => OnSaveChanged(id));
            _refresh.Interval = TimeSpan.FromMinutes(15);
            _refresh.Tick += (_, _) => { if (_entered) _ = Refresh(false); };
            _refresh.Start();
        }
        Side.Start();
        Friends.Start();
        OnAccountChanged();
        UpdateStatus();
        UpdateLauncherBanner();
        Nav.Reset();
        Nav.To(Svc.Settings.Current.StartPage is var p && p is "games" or "profile" ? p : "library");
        _ = Refresh(false);
        if (_pendingPlay is { } play) { _pendingPlay = null; PlayById(play); }
    }

    /// <summary>Loads everything that can change on the server. Failures stay quiet unless the player asked.</summary>
    async Task Refresh(bool asked)
    {
        async Task Run(Func<Task> f)
        {
            if (asked) { await Ui.Try(f); return; }
            try { await f(); } catch (Exception e) { Log.Write("refresh", e); }
        }
        await Run(() => Svc.Library.RefreshAsync());
        await Run(() => Svc.Social.RefreshAsync());
        await Run(() => Svc.Achievements.SyncAsync());
        await Run(() => Svc.Updates.CheckAsync());
        await LoadUnreadNews();
        if (asked) Toasts.Info("Everything is up to date.");
    }

    void OnAccountChanged()
    {
        if (Svc.Account.Current is not { } me)
        {
            if (_entered) ShowAuth();
            return;
        }
        if (!_entered) return;
        AccountName.Text = me.DisplayName;
        AccountAvatar.Id = me.Avatar;
        AutomationProperties.SetName(AccountButton, "Account " + me.DisplayName);
        UpdateStatus();
    }

    void OnSettingsChanged()
    {
        Theme.Apply();
        _ = Ui.Try(() => { StartWithWindows.Sync(); return Task.CompletedTask; });
    }

    readonly HashSet<string> _askedConflicts = [];
    async void OnSaveChanged(string id)
    {
        if (Svc.Saves.GetStatus(id).State != SaveSyncState.Conflict) { _askedConflicts.Remove(id); return; }
        if (Svc.Launcher.RunningGameId == id || !_askedConflicts.Add(id) || GameStore.Find(id) is not { } g) return;
        await SaveConflictDialog.Show(g);
    }

    // Navigation

    void Navigate(string route, bool back)
    {
        var name = route.Split(':')[0];
        IPage page = name switch
        {
            "library" or "grid" => _library,
            "games" => new GamesPage(),
            "game" => new GamePage(),
            "achievements" => new AchievementsPage(),
            "profile" => new ProfilePage(),
            "downloads" => new DownloadsPage(),
            "news" => new NewsPage(),
            _ => new SettingsPage()
        };
        var inLibrary = name is "library" or "grid" or "game";
        Side.Visibility = Ui.Show(inLibrary);
        Side.Select(route);
        NavGames.IsChecked = name == "games";
        NavLibrary.IsChecked = inLibrary || name == "achievements";
        NavProfile.IsChecked = name == "profile" && Nav.Arg(route) == null;
        BackButton.IsEnabled = Nav.CanBack;
        ForwardButton.IsEnabled = Nav.CanForward;
        var element = (FrameworkElement)page;
        if (!ReferenceEquals(PageHost.Content, page)) PageHost.Content = page;
        if (!WideBody) ShowFriends(false);
        page.Open(name == "grid" ? "grid" : Nav.Arg(route));
        if (Theme.Motion) Animate(element, back);
        else element.Opacity = 1;
    }

    static void Animate(FrameworkElement e, bool back)
    {
        var move = new Microsoft.UI.Xaml.Media.TranslateTransform();
        e.RenderTransform = move;
        var time = new Duration(TimeSpan.FromMilliseconds(190));
        var ease = new CubicEase { EasingMode = EasingMode.EaseOut };
        var slide = new DoubleAnimation { From = back ? -14 : 14, To = 0, Duration = time, EasingFunction = ease };
        Storyboard.SetTarget(slide, move);
        Storyboard.SetTargetProperty(slide, "X");
        var fade = new DoubleAnimation { From = 0, To = 1, Duration = time };
        Storyboard.SetTarget(fade, e);
        Storyboard.SetTargetProperty(fade, "Opacity");
        new Storyboard { Children = { slide, fade } }.Begin();
    }

    void Back_Click(object s, RoutedEventArgs e) => Nav.Back();
    void Forward_Click(object s, RoutedEventArgs e) => Nav.Forward();
    void NavGames_Click(object s, RoutedEventArgs e) => Tab("games");
    void NavLibrary_Click(object s, RoutedEventArgs e) => Tab("library");
    void NavProfile_Click(object s, RoutedEventArgs e) => Tab("profile");

    void Tab(string route)
    {
        Nav.To(route);
        // The toggle switched itself off when the page was already open.
        NavGames.IsChecked = Nav.Current == "games";
        NavLibrary.IsChecked = Nav.Current.Split(':')[0] is "library" or "grid" or "game" or "achievements";
        NavProfile.IsChecked = Nav.Current == "profile";
    }

    void HandleArgs(string[] args)
    {
        var i = Array.IndexOf(args, "--play");
        if (i < 0 || i + 1 >= args.Length) return;
        if (_entered) PlayById(args[i + 1]); else _pendingPlay = args[i + 1];
    }

    static void PlayById(string id)
    {
        if (GameStore.Find(id) is not { } g) { Toasts.Error("That game is not in your library."); return; }
        Nav.Game(id);
        _ = GameActions.Primary(g);
    }

    // Menus

    void BuildMenus()
    {
        static void Fill(MenuFlyout m, params (string Text, string Id, Action Run)?[] items)
        {
            foreach (var it in items)
            {
                if (it is not { } x) { m.Items.Add(new MenuFlyoutSeparator()); continue; }
                var i = new MenuFlyoutItem { Text = x.Text };
                AutomationProperties.SetAutomationId(i, x.Id);
                i.Click += (_, _) => x.Run();
                m.Items.Add(i);
            }
        }
        void FillMain()
        {
            JockstarMenu.Items.Clear();
#if !LINUX
            Fill(JockstarMenu, ("Check for launcher updates", "CheckLauncherUpdate", () => _ = CheckUpdate()));
#endif
            if (_entered) Fill(JockstarMenu, ("Settings", "MenuSettings", () => Nav.To("settings")), ("Sign out", "MenuSignOut", () => _ = SignOut()));
            Fill(JockstarMenu, null, ("Exit", "MenuExit", Exit));
        }
        FillMain();
        JockstarMenu.Opening += (_, _) => FillMain();
        Fill(ViewMenu, ("Library", "ViewLibrary", () => Nav.To("library")), ("All games as a grid", "ViewGrid", () => Nav.To("grid")), ("News", "ViewNews", () => Nav.To("news")),
            ("Downloads", "ViewDownloads", () => Nav.To("downloads")), ("Friends and Chat", "ViewFriends", () => ShowFriends(true)), null);
        var compact = new ToggleMenuFlyoutItem { Text = "Compact lists" };
        compact.Click += (_, _) => Svc.Settings.Update(x => x.CompactMode = compact.IsChecked);
        ViewMenu.Items.Add(compact);
        ViewMenu.Opening += (_, _) => compact.IsChecked = Svc.Settings.Current.CompactMode;
        Fill(ViewMenu, ("Refresh", "ViewRefresh", () => _ = Refresh(true)));
        Fill(GamesMenu, ("Browse games", "GamesBrowse", () => Nav.To("games")), ("Redeem a code...", "GamesRedeem", () => _ = Dialog.Redeem()), ("New collection...", "GamesCollection", () => _ = GameActions.NewCollection(null)), null,
            ("Check for game updates", "GamesUpdates", () => _ = Refresh(true)), ("Find installed games", "GamesDiscover", () => _ = Discover()));
        Fill(FriendsMenu, ("View friends list", "FriendsView", () => ShowFriends(true)), ("Add a friend...", "FriendsAdd", () => { ShowFriends(true); Friends.FocusSearch(); }));
        var status = new MenuFlyoutSubItem { Text = "Status" };
        foreach (var (mode, text) in Shell.FriendsPanel.Modes)
        {
            var i = new MenuFlyoutItem { Text = text };
            i.Click += (_, _) => _ = Ui.Try(() => Svc.Account.UpdateProfileAsync(new ProfilePatch(PresenceMode: mode)));
            status.Items.Add(i);
        }
        FriendsMenu.Items.Add(status);
        Fill(HelpMenu, ("Open log folder", "HelpLogs", OpenLogs), ("Export diagnostics...", "HelpDiagnostics", () => _ = ExportDiagnostics()), null, ("About Jockstar Launcher", "HelpAbout", () => _ = About()));
        Fill(AccountFlyout, ("View my profile", "AccountProfile", () => Nav.Profile()), ("Account settings", "AccountSettings", () => Nav.To("settings:Account")), null, ("Sign out", "AccountSignOut", () => _ = SignOut()));
    }

    static void OpenLogs() { Directory.CreateDirectory(Svc.Diagnostics.LogFolder); GameActions.Open(Svc.Diagnostics.LogFolder); }

    internal static async Task ExportDiagnostics()
    {
        var file = await Picker.SaveFile("jockstar-diagnostics", ".zip", "Zip archive");
        if (file != null && await Ui.Try(() => Svc.Diagnostics.ExportAsync(file))) Toasts.Info("Diagnostics were exported.");
    }

    static async Task Discover() => await Ui.Try(async () =>
    {
        var n = await Svc.Library.DiscoverAsync();
        Toasts.Info(n == 0 ? "No other installed games were found." : Fmt.Count(n, "game") + " found and added.");
    });

#if !LINUX
    static async Task CheckUpdate() => await Ui.Try(async () =>
    {
        if (await Svc.Updates.CheckAsync() == null) Toasts.Info("Jockstar Launcher is up to date.");
    });
#endif

    static Task About() => Dialog.Open(new ContentDialog
    {
        Title = "Jockstar Launcher",
        Content = new TextBlock { Text = $"Version {Version}\n{Svc.Diagnostics.RuntimeInfo}", TextWrapping = TextWrapping.Wrap, Style = Ui.Style("Body2"), IsTextSelectionEnabled = true },
        CloseButtonText = "Close"
    });

    public static string Version => typeof(App).Assembly.GetName().Version?.ToString(3) ?? "";

    internal static async Task SignOut()
    {
        if (!await Dialog.Confirm("Sign out?", "Installed games stay on this computer. Sign in again to play them.", "Sign out")) return;
        await Ui.Try(() => Svc.Account.LogoutAsync());
    }

    IEnumerable<TrayItem?> TrayMenu()
    {
        yield return new("Open Jockstar", ShowWindow, Default: true);
        yield return null;
        if (_entered)
        {
            foreach (var g in GameStore.Owned.Where(g => g.State == GameState.Ready).OrderByDescending(g => g.Entry.LastPlayedAt).Take(5))
                yield return new("Play " + g.Title, () => _ = GameActions.Play(g));
            if (GameStore.Owned.Any(g => g.State == GameState.Ready)) yield return null;
            yield return new("Library", () => { ShowWindow(); Nav.To("library"); });
            yield return new("Friends", () => { ShowWindow(); ShowFriends(true); });
            yield return new("Downloads", () => { ShowWindow(); Nav.To("downloads"); });
            yield return new("Settings", () => { ShowWindow(); Nav.To("settings"); });
            yield return null;
        }
        yield return new("Exit", Exit);
    }

    // Title bar tools

    List<NewsItem> _news = [];

    async Task LoadUnreadNews()
    {
        try { _news = [.. await Svc.Library.GetNewsAsync()]; }
        catch (Exception e) { Log.Write("news", e); }
        UpdateTools();
    }

    void UpdateTools()
    {
        var unread = _news.Any(n => !n.Read);
        NewsButton.Background = Ui.Brush(unread ? "InstallBrush" : "ElevatedBrush");
        NewsIcon.Foreground = Ui.Brush(unread ? "TextBrush" : "Text2Brush");
        BellButton.Background = Ui.Brush(Notices.Unread > 0 ? "AccentBrush" : "ElevatedBrush");
        BellIcon.Foreground = Ui.Brush(Notices.Unread > 0 ? "OnAccentBrush" : "Text2Brush");
        AutomationProperties.SetName(BellButton, Notices.Unread > 0 ? $"Notifications, {Notices.Unread} new" : "Notifications");
    }

    public void NewsRead(string id)
    {
        Svc.Library.MarkNewsRead(id);
        _news = [.. _news.Select(n => n.News.Id == id ? n with { Read = true } : n)];
        UpdateTools();
    }

    void News_Click(object sender, RoutedEventArgs e)
    {
        var list = new StackPanel { Width = 330 };
        foreach (var n in _news.OrderByDescending(n => n.News.PublishedAt).Take(6))
        {
            var row = FlyoutRow(n.Read ? "" : "\uE915", n.News.Title, $"{(n.News.GameId == null ? "Jockstar" : GameStore.Name(n.News.GameId))}, {Fmt.Day(n.News.PublishedAt)}", () => Nav.To("news:" + n.News.Id));
            list.Children.Add(row);
        }
        if (_news.Count == 0) list.Children.Add(new TextBlock { Text = "No announcements yet.", Style = Ui.Style("Body2"), Margin = new(12) });
        else list.Children.Add(FlyoutRow("\uE8F1", "All news", "", () => Nav.To("news")));
        OpenFlyout(NewsButton, "Announcements", list);
    }

    void Settings_Click(object sender, RoutedEventArgs e) => Nav.To("settings");

    void Bell_Click(object sender, RoutedEventArgs e)
    {
        var list = new StackPanel { Width = 330 };
        foreach (var n in Notices.Items.Take(8)) list.Children.Add(FlyoutRow(n.Glyph, n.Title, n.Text + "  " + n.When, n.Open));
        if (Notices.Items.Count == 0) list.Children.Add(new TextBlock { Text = "Nothing new.", Style = Ui.Style("Body2"), Margin = new(12) });
        else list.Children.Add(FlyoutRow("\uE74D", "Clear all", "", Notices.Clear));
        OpenFlyout(BellButton, "Notifications", list);
        Notices.MarkRead();
    }

    Flyout? _flyout;
    void OpenFlyout(FrameworkElement at, string title, StackPanel list)
    {
        list.Children.Insert(0, new TextBlock { Text = title.ToUpperInvariant(), Style = Ui.Style("Caps"), Margin = new(12, 8, 12, 8) });
        var style = new Style(typeof(FlyoutPresenter));
        style.Setters.Add(new Setter(Control.PaddingProperty, new Thickness(0, 4, 0, 4)));
        style.Setters.Add(new Setter(FrameworkElement.MaxWidthProperty, 400));
        _flyout = new Flyout { Content = list, FlyoutPresenterStyle = style, Placement = Microsoft.UI.Xaml.Controls.Primitives.FlyoutPlacementMode.BottomEdgeAlignedRight };
        _flyout.ShowAt(at);
    }

    Button FlyoutRow(string glyph, string title, string text, Action? run)
    {
        var g = new Grid { ColumnSpacing = 12, Padding = new(12, 8, 12, 8), ColumnDefinitions = { new() { Width = new(16) }, new() } };
        g.Children.Add(new FontIcon { Glyph = glyph, Style = Ui.Style("Icon"), FontSize = glyph == "\uE915" ? 8 : 14, Foreground = Ui.Brush("AccentBrush"), VerticalAlignment = VerticalAlignment.Top, Margin = new(0, 3, 0, 0) });
        var t = new StackPanel();
        t.Children.Add(new TextBlock { Text = title, Style = Ui.Style("Body") });
        if (text != "") t.Children.Add(new TextBlock { Text = text, Style = Ui.Style("Tiny"), TextWrapping = TextWrapping.Wrap, MaxLines = 3 });
        Grid.SetColumn(t, 1);
        g.Children.Add(t);
        var b = new Button { Style = Ui.Style("BareButton"), Content = g, HorizontalAlignment = HorizontalAlignment.Stretch };
        AutomationProperties.SetName(b, title);
        b.Click += (_, _) => { _flyout?.Hide(); run?.Invoke(); };
        return b;
    }

    // Status bar

    void UpdateStatus()
    {
        if (!_entered) return;
        var active = Svc.Downloads.Items.FirstOrDefault(d => d.State is DownloadState.Downloading or DownloadState.Preparing or DownloadState.Verifying or DownloadState.Installing)
                     ?? Svc.Downloads.Items.FirstOrDefault(d => d.State is DownloadState.Paused or DownloadState.Queued);
        DownloadsBar.Visibility = Ui.Show(active != null);
        if (active != null)
        {
            var part = active.BytesTotal > 0 ? (double)active.BytesDone / active.BytesTotal : 0;
            DownloadsBar.Value = part * 100;
            DownloadsText.Text = active.State switch
            {
                DownloadState.Downloading => $"{active.Title}  {part * 100:0}%  {Fmt.Speed(active.BytesPerSecond)}",
                DownloadState.Paused => $"{active.Title}  {part * 100:0}%  Paused",
                _ => $"{active.Title}  {active.State}"
            };
            _taskbar.Set(part, active.State == DownloadState.Paused);
        }
        else
        {
            DownloadsText.Text = "Manage Downloads";
            _taskbar.Set(null);
        }

        var online = Svc.Account.Online;
        var friends = Svc.Social.List.Friends.Count(f => Controls.PresenceView.Online(f.Presence));
        FriendsText.Text = !online ? "Offline mode" : friends > 0 ? $"Friends & Chat ({friends} online)" : "Friends & Chat";
        ConnectionDot.Fill = Ui.Brush(online ? "PlayBrush" : "Text3Brush");
        ToolTipService.SetToolTip(FriendsButton, online ? "Connected to Jockstar" : "Not connected. Installed games still work.");
        var badge = Svc.Social.List.Incoming.Count + Friends.UnreadCount;
        FriendsBadge.Visibility = Ui.Show(badge > 0);
        FriendsBadgeText.Text = badge.ToString();
        DevTag.Visibility = Ui.Show(Svc.Account.DevOverride);
        AccountAvatar.Presence = Svc.Account.Current?.Presence;
    }

    public void RefreshStatus() => UpdateStatus();

    void Redeem_Click(object s, RoutedEventArgs e) => _ = Dialog.Redeem();
    void Downloads_Click(object s, RoutedEventArgs e) => Nav.To("downloads");
    void Friends_Click(object s, RoutedEventArgs e) => ShowFriends(Friends.Visibility != Visibility.Visible);
    public void ShowFriends(bool on) { if (_entered) Friends.Toggle(on); }
    bool WideBody => Body.ActualWidth >= 1200;
    // In a wide window the panel has its own column. In a narrow one it covers the page and closes on navigation.
    void PlaceFriends()
    {
        Grid.SetColumn(Friends, WideBody ? 2 : 0);
        Grid.SetColumnSpan(Friends, WideBody ? 1 : 3);
    }
    public void OpenChat(UserSummary user) { ShowFriends(true); Friends.OpenChat(user); }
    public bool IsChatOpen(string userId) => IsForeground && Friends.IsChatOpen(userId);

    // Launcher update

    void UpdateLauncherBanner()
    {
        var u = Svc.Updates.Available;
        UpdateBanner.Visibility = Ui.Show(_entered && u != null && u.Version != _dismissedUpdate);
        if (u != null) UpdateText.Text = $"Jockstar Launcher {u.Version} is available ({Fmt.Size(u.Size)}).";
    }

    void UpdateLater_Click(object s, RoutedEventArgs e) { _dismissedUpdate = Svc.Updates.Available?.Version; UpdateLauncherBanner(); }

    async void UpdateNow_Click(object s, RoutedEventArgs e)
    {
        if (Svc.Launcher.RunningGameId != null) { Toasts.Error("Close the running game first."); return; }
        UpdateNow.IsEnabled = false;
        var progress = new Progress<double>(p => UpdateText.Text = $"Downloading the update  {p * 100:0}%");
        if (await Ui.Try(() => Svc.Updates.ApplyAsync(progress))) Exit();
        UpdateNow.IsEnabled = true;
        UpdateLauncherBanner();
    }

    // Window

    double Scale => Native.GetDpiForWindow(_hwnd) / 96.0;

    void RestoreBounds()
    {
        var s = Svc.Settings.Current;
        var p = (OverlappedPresenter)AppWindow.Presenter;
        p.PreferredMinimumWidth = (int)(1000 * Scale);
        p.PreferredMinimumHeight = (int)(650 * Scale);
#if LINUX
        // The window manager picks the position.
        var screen = Native.ScreenSize();
        AppWindow.Resize(s.WindowBounds is [_, _, var sw, var sh]
            ? new() { Width = Math.Min(sw, screen.Width), Height = Math.Min(sh, screen.Height) }
            : new() { Width = Math.Min(1440, screen.Width), Height = Math.Min(900, screen.Height) });
#else
        RectInt32 rect;
        if (s.WindowBounds is [var x, var y, var w, var h])
        {
            rect = new() { X = x, Y = y, Width = w, Height = h };
            var area = DisplayArea.GetFromRect(rect, DisplayAreaFallback.Nearest).WorkArea;
            rect.Width = Math.Min(rect.Width, area.Width);
            rect.Height = Math.Min(rect.Height, area.Height);
            rect.X = Math.Clamp(rect.X, area.X, area.X + area.Width - rect.Width);
            rect.Y = Math.Clamp(rect.Y, area.Y, area.Y + area.Height - rect.Height);
        }
        else
        {
            var area = DisplayArea.GetFromWindowId(AppWindow.Id, DisplayAreaFallback.Primary).WorkArea;
            int w0 = Math.Min((int)(1440 * Scale), area.Width), h0 = Math.Min((int)(900 * Scale), area.Height);
            rect = new() { X = area.X + (area.Width - w0) / 2, Y = area.Y + (area.Height - h0) / 2, Width = w0, Height = h0 };
        }
        AppWindow.MoveAndResize(rect);
#endif
        if (s.WindowMaximized) p.Maximize();
    }

    void SaveBounds()
    {
        var maximized = AppWindow.Presenter is OverlappedPresenter { State: OverlappedPresenterState.Maximized };
        var normal = AppWindow.Presenter is OverlappedPresenter { State: OverlappedPresenterState.Restored } && AppWindow.IsVisible;
        Svc.Settings.Update(s =>
        {
            s.WindowMaximized = maximized;
            if (normal) s.WindowBounds = [AppWindow.Position.X, AppWindow.Position.Y, AppWindow.Size.Width, AppWindow.Size.Height];
        });
    }

    void OnWindowChanged(AppWindow w, AppWindowChangedEventArgs e)
    {
        if (e.DidPresenterChange || e.DidSizeChange)
        {
#if !LINUX
            if (w.Presenter is OverlappedPresenter { State: OverlappedPresenterState.Minimized } && w.IsVisible && Svc.Settings.Current.MinimizeToTray) w.Hide();
#endif
            UpdateDragRegions();
        }
    }

    void OnClosing(AppWindow w, AppWindowClosingEventArgs e)
    {
        SaveBounds();
#if LINUX
        _exiting = true;
#else
        if (_exiting || !Svc.Settings.Current.CloseToTray) { _exiting = true; return; }
        e.Cancel = true;
        w.Hide();
#endif
    }

    public void ShowWindow()
    {
        AppWindow.Show();
        if (AppWindow.Presenter is OverlappedPresenter { State: OverlappedPresenterState.Minimized } p) p.Restore();
        Activate();
        Native.SetForegroundWindow(_hwnd);
    }

    public void Exit()
    {
        SaveBounds();
        _exiting = true;
        Close();
    }

    /// <summary>The whole bar drags the window, except for the controls on it.</summary>
    void UpdateDragRegions()
    {
#if !LINUX
        if (Root.XamlRoot == null) return;
        var scale = Root.XamlRoot.RasterizationScale;
        CaptionColumn.Width = new GridLength(Math.Max(0, AppWindow.TitleBar.RightInset / scale));
        var rects = new List<RectInt32>();
        foreach (var e in new FrameworkElement[] { Menus, AccountTools, NavRow })
        {
            if (e.Visibility != Visibility.Visible || e.ActualWidth == 0) continue;
            var b = e.TransformToVisual(null).TransformBounds(new(0, 0, e.ActualWidth, e.ActualHeight));
            rects.Add(new((int)(b.X * scale), (int)(b.Y * scale), (int)Math.Ceiling(b.Width * scale), (int)Math.Ceiling(b.Height * scale)));
        }
        InputNonClientPointerSource.GetForWindowId(AppWindow.Id).SetRegionRects(NonClientRegionKind.Passthrough, [.. rects]);
#endif
    }
}
