using Jockstar.Core;
using Jockstar.Launcher.Controls;
using Jockstar.Launcher.Dialogs;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;

namespace Jockstar.Launcher.Pages;

public sealed partial class GamePage : UserControl, IPage
{
    GameVm? _g;
    string _id = "", _built = "";
    IReadOnlyList<AchievementStatus>? _achievements;
    Action? _notice;

    const double NarrowWidth = 860;
    bool Narrow => ActualWidth is > 0 and < NarrowWidth;

    public GamePage()
    {
        InitializeComponent();
        SizeChanged += (_, e) => { if (Narrow != e.PreviousSize.Width < NarrowWidth && _g != null) BuildStats(_g); };
        Loaded += (_, _) =>
        {
            GameStore.Changed += Refresh;
            Svc.Saves.Changed += OnSaves;
            Svc.Social.Changed += OnSocial;
            Refresh(); // something may have changed between Open and Loaded
        };
        Unloaded += (_, _) =>
        {
            GameStore.Changed -= Refresh;
            Svc.Saves.Changed -= OnSaves;
            Svc.Social.Changed -= OnSocial;
        };
    }

    void OnSaves(string id) { if (id == _id) Ui.Post(Refresh); }
    void OnSocial() => Ui.Post(() => { _built = ""; Refresh(); });

    public void Open(string? arg)
    {
        _id = arg ?? "";
        Refresh();
        if (_g == null) { State.Content = Make.Problem("This game is not available.", () => _ = Ui.Try(() => Svc.Library.RefreshAsync())); return; }
        _ = LoadDetails();
    }

    void Refresh()
    {
        _g = GameStore.Find(_id);
        Scroller.Visibility = Ui.Show(_g != null);
        if (_g is not { } g) return;
        State.Content = null;
        HeroArt.Title = g.Title;
        HeroArt.Url = g.Hero;
        LogoArt.Url = g.Game.Art.Logo;
        LogoArt.Visibility = Ui.Show(g.Game.Art.Logo != null);
        TitleText.Text = g.Title;
        TitleText.Visibility = Ui.Show(g.Game.Art.Logo == null);
        TaglineText.Text = g.Game.Tagline;

        PrimaryText.Text = g.PrimaryLabel;
        PrimaryIcon.Glyph = g.PrimaryGlyph;
        Primary.Background = g.PrimaryBrush;
        Primary.Foreground = PrimaryIcon.Foreground = g.PrimaryForeground;
        Primary.IsEnabled = g.PrimaryEnabled;
        AutomationProperties.SetName(Primary, g.PrimaryLabel);

        ProgressPart.Visibility = Ui.Show(g.Busy);
        if (g.Busy)
        {
            var d = g.Download;
            ProgressText.Text = g.State == GameState.Downloading ? Fmt.Speed(d?.BytesPerSecond ?? 0) : g.StateText;
            ProgressRight.Text = d == null ? "" : g.State == GameState.Downloading && d.Remaining != null ? Fmt.Eta(d.Remaining) : $"{Fmt.Size(d.BytesDone)} of {Fmt.Size(d.BytesTotal)}";
            ProgressValue.IsIndeterminate = g.State is GameState.Preparing;
            ProgressValue.Value = g.Progress;
        }
        FavoriteButton.Visibility = PropertiesButton.Visibility = Ui.Show(g.Owned);
        FavoriteIcon.Glyph = g.Favorite ? "\uE735" : "\uE734";
        FavoriteIcon.Foreground = Ui.Brush(g.Favorite ? "AccentBrush" : "TextBrush");
        AutomationProperties.SetName(FavoriteButton, g.Favorite ? "Remove from favorites" : "Add to favorites");
        ToolTipService.SetToolTip(FavoriteButton, g.Favorite ? "Remove from favorites" : "Add to favorites");
        BuildStats(g);
        BuildNotice(g);

        var key = $"{g.Entry.InstalledBuildId}|{g.Owned}|{g.Entry.InstalledSize}|{g.Entry.AchievementsUnlocked}|{Svc.Saves.GetStatus(g.Id).State}|{g.Entry.Channel}";
        if (key == _built) return;
        _built = key;
        BuildAside(g);
    }

    void BuildStats(GameVm g)
    {
        Stats.Children.Clear();
        Stats.Spacing = Narrow ? 18 : 32;
        void Stat(string glyph, string label, string value, UIElement? extra = null)
        {
            var text = Make.Stack(1, Make.Text(label, "Caps"), Make.Text(value, "Small"));
            ((TextBlock)text.Children[0]).FontSize = 11;
            if (extra != null) text.Children.Add(extra);
            if (Narrow) { Stats.Children.Add(Make.Center(text)); return; }
            FrameworkElement icon = glyph == "trophy" ? new TrophyIcon { Width = 20, Height = 20 } : Make.Icon(glyph, 20, "Text2Brush");
            Stats.Children.Add(Make.Row(12, Make.Center(icon), text));
        }
        if (g.Busy) return;
        if (g.Installed || g.Entry.PlaySeconds > 0)
        {
            Stat("\uE787", "LAST PLAYED", g.LastPlayedShort);
            Stat("\uE823", "PLAY TIME", Fmt.Hours(g.Entry.PlaySeconds));
        }
        else if (g.Game.Latest is { } l) Stat("\uE896", "DOWNLOAD", Fmt.Size(l.Size));
        if (!g.Installed && g.Entry.PlaySeconds == 0 && g.Game.ReleaseDate is { } r) Stat("\uE787", r > DateTimeOffset.UtcNow ? "COMING" : "RELEASED", Fmt.Date(r));
        if (g.Game.Achievements.Count > 0)
        {
            var bar = Make.Bar(g.AchievementPercent, "InstallBrush", 4);
            bar.Width = Narrow ? 84 : 120;
            bar.Margin = new(0, 3, 0, 0);
            Stat("trophy", "ACHIEVEMENTS", g.AchievementText, bar);
        }
    }

    void BuildNotice(GameVm g)
    {
        (string Text, string? Button, Action? Run) n = g.State switch
        {
            GameState.NeedsRepair => ("Some game files are damaged or missing. Repair downloads only what is needed.", null, null),
            GameState.UpdateAvailable => ($"Version {g.Game.Latest?.Version} is available. You have {g.Entry.InstalledVersion}.", "What changed", () => Nav.To("news")),
            GameState.LicenseRequired => ("This copy has to check its license online once before it can start.", null, null),
            GameState.Offline => (g.Installed ? "Connect to the internet to renew the license of this game." : "Connect to the internet to install this game.", "Try again", () => _ = Ui.Try(() => Svc.Library.RefreshAsync())),
            _ => ("", null, null)
        };
        if (n.Text == "" && Svc.Saves.GetStatus(g.Id).State == SaveSyncState.Conflict)
            n = ("Your saved progress here is different from the one in the cloud.", "Choose", () => _ = SaveConflictDialog.Show(g));
        if (n.Text == "" && g.Download == null && Svc.Downloads.Items.FirstOrDefault(d => d.GameId == g.Id) is { State: DownloadState.Failed } failed)
            n = (failed.Error ?? "The last download failed.", "Open downloads", () => Nav.To("downloads"));
        NoticeBar.Visibility = Ui.Show(n.Text != "");
        NoticeText.Text = n.Text;
        NoticeButton.Visibility = Ui.Show(n.Button != null);
        NoticeButton.Content = n.Button;
        _notice = n.Run;
    }

    // Left column

    async Task LoadDetails()
    {
        if (_g is not { } g) return;
        BuildMain(g, null);
        var news = Array.Empty<NewsItem>();
        try { news = [.. (await Svc.Library.GetNewsAsync(g.Id)).OrderByDescending(n => n.News.PublishedAt).Take(6)]; }
        catch (Exception e) { Log.Write("news", e); }
        if (_g?.Id != g.Id) return;
        BuildMain(g, news);
        if (g.Game.Achievements.Count == 0) return;
        try { _achievements = await Svc.Achievements.GetAsync(g.Id); }
        catch (Exception e) { Log.Write("achievements", e); }
        _built = "";
        Refresh();
    }

    static StackPanel Section(string title, params UIElement[] items)
    {
        var s = Make.Stack(12, items);
        s.Children.Insert(0, Make.Columns(12, (0, Make.Text(title, "ShelfTitle")), (-1, new Microsoft.UI.Xaml.Shapes.Rectangle { Style = Ui.Style("Separator"), VerticalAlignment = VerticalAlignment.Center })));
        return s;
    }

    void BuildMain(GameVm g, NewsItem[]? news)
    {
        Main.Children.Clear();
        if (news?.Length > 0)
        {
            var row = Make.Row(16);
            foreach (var n in news) row.Children.Add(new NewsCard(n, 252));
            Main.Children.Add(Section("News and updates", new ScrollViewer { Content = row, HorizontalScrollBarVisibility = ScrollBarVisibility.Auto, VerticalScrollBarVisibility = ScrollBarVisibility.Disabled, HorizontalScrollMode = ScrollMode.Enabled, VerticalScrollMode = ScrollMode.Disabled, Padding = new(0, 0, 0, 12) }));
        }
        if (g.Game.Screenshots.Count > 0)
        {
            var row = Make.Row(10);
            for (var i = 0; i < g.Game.Screenshots.Count; i++)
            {
                var at = i;
                var b = Make.Click(new ArtImage { Kind = "wide-plain", DecodeWidth = 480, Stretch = Stretch.UniformToFill, Title = g.Title, Url = g.Game.Screenshots[i] }, $"Screenshot {i + 1} of {g.Game.Screenshots.Count}", "Screenshot_" + i, () => _ = ScreenshotViewer.Show(g, at));
                (b.Width, b.Height) = (284, 160);
                row.Children.Add(b);
            }
            Main.Children.Add(Section("Screenshots", new ScrollViewer { Content = row, HorizontalScrollBarVisibility = ScrollBarVisibility.Auto, VerticalScrollBarVisibility = ScrollBarVisibility.Disabled, HorizontalScrollMode = ScrollMode.Enabled, VerticalScrollMode = ScrollMode.Disabled, Padding = new(0, 0, 0, 12) }));
        }
        if (g.Game.Description.Length > 0)
        {
            var text = Make.Stack(12, [.. Make.Article(g.Game.Description, "Body2")]);
            text.MaxWidth = 760;
            text.HorizontalAlignment = HorizontalAlignment.Left;
            Main.Children.Add(Section("About this game", text));
        }
    }

    // Right column

    static Border Card(string title, params UIElement[] items)
    {
        var s = Make.Stack(8, items);
        s.Children.Insert(0, Make.Text(title.ToUpperInvariant(), "Caps"));
        return new Border { Child = s, Background = Ui.Brush("ElevatedBrush"), CornerRadius = new(2), Padding = new(14, 12, 14, 14) };
    }

    static UIElement Fact(string name, string value)
    {
        var v = Make.Text(value, "Small", true, "TextBrush");
        v.HorizontalAlignment = HorizontalAlignment.Right;
        v.TextAlignment = TextAlignment.Right;
        return Make.Columns(12, (0, Make.Text(name, "Small")), (-1, v));
    }

    void BuildAside(GameVm g)
    {
        Aside.Children.Clear();
        if (g.Game.Achievements.Count > 0) Aside.Children.Add(AchievementCard(g));

        var playing = Svc.Social.List.Friends.Where(f => f.Presence is { State: "playing" } p && p.GameId == g.Id).ToList();
        if (playing.Count > 0)
            Aside.Children.Add(Card("Friends playing now", [.. playing.Select(f => Make.Click(
                Make.Columns(10, (0, new Avatar { Size = 32, User = f }), (-1, Make.Center(Make.Stack(0, Make.Text(f.DisplayName, "Small", brush: "PlayBrush"), Make.Text(PresenceView.Text(f.Presence), "Tiny"))))),
                f.DisplayName, null, () => App.Window.OpenChat(f)))]));

        var info = new List<UIElement>();
        if (g.Game.Genres.Count > 0) info.Add(Fact("Genre", string.Join(", ", g.Game.Genres)));
        if (g.Game.Input.Count > 0) info.Add(Fact("Controls", string.Join(", ", g.Game.Input.Select(i => i == "gamepad" ? "Controller" : char.ToUpper(i[0]) + i[1..]))));
        if (g.Game.ReleaseDate is { } d) info.Add(Fact("Release date", Fmt.Date(d)));
        if (g.Installed) info.Add(Fact("Version", g.Entry.InstalledVersion + (g.Entry.Channel == "stable" ? "" : $" ({g.Entry.Channel})")));
        else if (g.Game.Latest is { } l) info.Add(Fact("Version", l.Version));
        if (g.Game.CloudSaves) info.Add(Fact("Cloud saves", SaveText.Short(Svc.Saves.GetStatus(g.Id))));
        if (info.Count > 0) Aside.Children.Add(Card("Details", [.. info]));

        if (g.Installed && g.Entry.InstallPath is { } path)
        {
            var row = Fact("On disk", Fmt.Size(g.Entry.InstalledSize));
            var place = Make.Text(path, "Tiny", true);
            var browse = Make.Button("Browse local files", "GameBrowse", () => GameActions.Browse(g));
            browse.HorizontalAlignment = HorizontalAlignment.Stretch;
            Aside.Children.Add(Card("Storage", row, place, browse));
        }
        if (g.Game.Requirements is { } r)
        {
            var rows = new[] { ("System", r.Os), ("Processor", r.Cpu), ("Memory", r.Memory), ("Storage", r.Storage) }.Where(x => !string.IsNullOrEmpty(x.Item2)).Select(x => Fact(x.Item1, x.Item2!)).ToArray();
            if (rows.Length > 0) Aside.Children.Add(Card("System requirements", rows));
        }
    }

    Border AchievementCard(GameVm g)
    {
        var items = new List<UIElement>();
        items.Add(Make.Columns(8, (-1, Make.Text($"{g.Entry.AchievementsUnlocked} of {g.Game.Achievements.Count} unlocked", "Small", brush: "TextBrush")), (0, Make.Text($"{g.AchievementPercent:0}%", "Small"))));
        items.Add(Make.Bar(g.AchievementPercent));
        if (_achievements != null)
        {
            var row = new Grid { ColumnSpacing = 8, Margin = new(0, 4, 0, 0) };
            var shown = _achievements.Where(a => a.UnlockedAt != null).OrderByDescending(a => a.UnlockedAt).Concat(_achievements.Where(a => a.UnlockedAt == null && !a.Def.Hidden)).Take(5).ToList();
            for (var i = 0; i < 5; i++)
            {
                row.ColumnDefinitions.Add(new());
                if (i >= shown.Count) continue;
                var a = shown[i];
                var icon = new AchievementIcon { Size = 50, Status = a };
                ToolTipService.SetToolTip(icon, $"{a.Def.Name}\n{a.Def.Description}");
                Grid.SetColumn(icon, i);
                row.Children.Add(icon);
            }
            items.Add(row);
            if (shown.FirstOrDefault(a => a.UnlockedAt != null) is { } last) items.Add(Make.Text($"Latest: {last.Def.Name}, {Fmt.Day(last.UnlockedAt)}", "Tiny"));
        }
        var open = Make.Button("View all achievements", "GameAchievements", () => Nav.Achievements(g.Id));
        open.HorizontalAlignment = HorizontalAlignment.Stretch;
        items.Add(open);
        return Card("Achievements", [.. items]);
    }

    async void Primary_Click(object s, RoutedEventArgs e) { if (_g != null) await GameActions.Primary(_g); }
    void Favorite_Click(object s, RoutedEventArgs e) { if (_g != null) Svc.Library.SetFavorite(_g.Id, !_g.Favorite); }
    void Properties_Click(object s, RoutedEventArgs e) { if (_g != null) _ = PropertiesDialog.Show(_g); }
    void More_Click(object s, RoutedEventArgs e) { if (_g != null) GameActions.Menu(_g).ShowAt(MoreButton); }
    void Notice_Click(object s, RoutedEventArgs e) => _notice?.Invoke();
}
