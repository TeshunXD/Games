using System.ComponentModel;
using Jockstar.Core;
using Jockstar.Launcher.Controls;
using Jockstar.Launcher.Dialogs;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;
using Windows.UI;

namespace Jockstar.Launcher.Pages;

public sealed partial class ProfilePage : UserControl, IPage, INotifyPropertyChanged
{
    static readonly (string Id, string Name)[] Showcases = [("featured", "Featured game"), ("achievements", "Achievement showcase"), ("recent", "Recently played"), ("completed", "Completed games")];

    string? _username;
    Profile? _p;
    ProfilePatch? _edit;
    IReadOnlyList<AchievementProgress> _unlocked = [];

    public event PropertyChangedEventHandler? PropertyChanged;
    public double PageHeight { get; private set; } = 700;
    bool Mine => _username == null;

    public ProfilePage()
    {
        InitializeComponent();
        SizeChanged += (_, e) => { PageHeight = e.NewSize.Height; PropertyChanged?.Invoke(this, new(nameof(PageHeight))); };
        Loaded += (_, _) => { Svc.Account.Changed += OnChanged; Svc.Social.Changed += OnChanged; };
        Unloaded += (_, _) => { Svc.Account.Changed -= OnChanged; Svc.Social.Changed -= OnChanged; };
    }

    void OnChanged() => Ui.Post(() => { if (_edit != null || _p == null) return; if (Mine && Svc.Account.Current is { } me) _p = me; Build(); });

    public void Open(string? arg) { _username = arg; _ = Load(); }

    async Task Load()
    {
        _p = Mine ? Svc.Account.Current : null;
        if (_p != null) Build(); else State.Content = Make.Loading();
        try { _p = await Svc.Account.GetProfileAsync(_username ?? Svc.Account.Current!.Username); }
        catch (Exception e)
        {
            if (_p != null) return; // the saved copy stays on screen
            State.Content = Make.Problem(Ui.Message(e), () => _ = Load());
            return;
        }
        try { _unlocked = [.. (await Svc.Achievements.GetForUserAsync(_p.Username)).Where(a => a.UnlockedAt != null).OrderByDescending(a => a.UnlockedAt)]; }
        catch (JockstarException) { _unlocked = []; }
        catch (Exception e) { Log.Write("profile achievements", e); }
        if (_edit == null) Build();
    }

    // View

    Profile Shown => _edit is { } e && _p is { } p ? p with
    {
        DisplayName = e.DisplayName ?? p.DisplayName, StatusText = e.StatusText ?? p.StatusText, Avatar = e.Avatar ?? p.Avatar, Background = e.Background ?? p.Background,
        AccentColor = e.AccentColor ?? p.AccentColor, Frame = e.Frame ?? p.Frame
    } : _p!;

    void BuildHeader()
    {
        var p = Shown;
        State.Content = null;
        Header.Visibility = Body.Visibility = Visibility.Visible;
        Back.Id = p.Background;
        Face.Id = p.Avatar;
        Face.Frame = p.Frame;
        NameText.Text = p.DisplayName;
        UserText.Text = "@" + p.Username + (p.IsDeveloper ? "   Jockstar developer" : "");
        StatusText.Text = p.StatusText ?? "";
        LevelText.Text = p.Level.ToString();
        XpText.Text = $"{Fmt.Number(p.Xp)} XP, {Fmt.Number(Math.Max(0, p.XpForNext - p.Xp))} to level {p.Level + 1}";
        XpBar.Value = p.XpForNext > 0 ? 100.0 * p.Xp / p.XpForNext : 0;
        var accent = Theme.Parse(p.AccentColor, Theme.Hex("#FFB72B"));
        XpBar.Foreground = LevelRing.BorderBrush = new SolidColorBrush(accent);
        TintTop.Color = Theme.Alpha(Theme.Mix(accent, Color.FromArgb(255, 0x1B, 0x20, 0x27), 0.62), 0.94);
        TintMiddle.Color = Theme.Alpha(Theme.Mix(accent, Color.FromArgb(255, 0x1B, 0x20, 0x27), 0.84), 0.92);
        TintBottom.Color = Theme.Alpha(Theme.Mix(accent, Color.FromArgb(255, 0x12, 0x15, 0x1A), 0.93), 0.95);
    }

    void Build()
    {
        if (_p is not { } p) return;
        BuildHeader();
        Actions.Children.Clear();
        if (Mine)
        {
            if (_edit == null) Actions.Children.Add(Make.Button("Edit profile", "ProfileEdit", StartEdit));
        }
        else
        {
            var friend = Svc.Social.List.Friends.FirstOrDefault(f => f.Id == p.Id);
            if (friend != null) Actions.Children.Add(Make.Button("Message", "ProfileMessage", () => App.Window.OpenChat(friend)));
            else if (Svc.Social.List.Outgoing.Any(o => o.User.Id == p.Id)) Actions.Children.Add(Make.Text("Friend request sent", "Small"));
            else Actions.Children.Add(Make.AsyncButton("Add friend", "ProfileAddFriend", async () => { if (await Ui.Try(() => Svc.Social.SendRequestAsync(p.Username))) Toasts.Info("The request was sent."); }));
        }
        Left.Children.Clear();
        if (_edit != null) { BuildEditor(); BuildRight(p); return; }
        foreach (var id in Order(p)) if (Showcase(p, id) is { } box) Left.Children.Add(box);
        if (Left.Children.Count == 0)
            Left.Children.Add(Panel("Showcase", Make.Text(Mine ? "Play a game and your progress shows up here. Edit your profile to pick what others see." : $"{p.DisplayName} has nothing to show here, or keeps it private.", "Body2", true)));
        BuildRight(p);
    }

    static IReadOnlyList<string> Order(Profile p) => p.ShowcaseOrder is { Count: > 0 } o ? o : [.. Showcases.Select(s => s.Id)];

    static StackPanel Panel(string title, params UIElement[] content)
    {
        var s = Make.Stack(0, new Border { Background = Ui.Brush("ScrimBrush"), Padding = new(12, 8, 12, 9), Child = Make.Text(title) });
        var body = Make.Stack(10, content);
        s.Children.Add(new Border { Background = new SolidColorBrush(Color.FromArgb(0x59, 0x10, 0x12, 0x16)), Padding = new(12), Child = body });
        return s;
    }

    static StackPanel Big(string value, string label)
    {
        var v = Make.Text(value, "PageTitle");
        v.FontWeight = Microsoft.UI.Text.FontWeights.Normal;
        return Make.Stack(0, v, Make.Text(label, "Small"));
    }

    UIElement? Showcase(Profile p, string id)
    {
        switch (id)
        {
            case "featured":
                if (GameStore.Find(p.FeaturedGameId) is not { } f) return null;
                var got = _unlocked.Count(a => a.GameId == f.Id);
                var info = Make.Stack(6, Make.Text(f.Title, "Section"), Make.Text(f.Game.Tagline, "Small", true));
                if (Mine) info.Children.Add(Make.Text(f.PlayTime + (f.Entry.PlaySeconds > 0 ? " played" : ""), "Small", brush: "TextBrush"));
                if (f.Game.Achievements.Count > 0)
                {
                    info.Children.Add(Make.Text($"{got} of {f.Game.Achievements.Count} achievements", "Small", brush: "TextBrush"));
                    info.Children.Add(Make.Bar(100.0 * got / f.Game.Achievements.Count, "AccentBrush"));
                }
                var art = Make.Click(new ArtImage { Kind = "wide", DecodeWidth = 640, Stretch = Stretch.UniformToFill, Url = f.Landscape, Title = f.Title }, f.Title, "ProfileFeatured", () => Nav.Game(f.Id));
                art.Height = 164;
                return Panel("Featured game", Make.Columns(16, (300, art), (-1, Make.Center(info))));

            case "achievements":
                if (_unlocked.Count == 0) return null;
                var row = Make.Row(10);
                var fav = p.FavoriteAchievement;
                foreach (var a in _unlocked.OrderByDescending(a => fav != null && a.GameId == fav.GameId && a.Id == fav.Id).Take(8))
                {
                    if (GameStore.Find(a.GameId)?.Game.Achievements.FirstOrDefault(d => d.Id == a.Id) is not { } def) continue;
                    var icon = new AchievementIcon { Size = 62, Status = new(def, a.Progress, a.UnlockedAt, null) };
                    var b = Make.Click(icon, $"{def.Name}, {GameStore.Name(a.GameId)}", null, () => Nav.Achievements(a.GameId));
                    b.HorizontalAlignment = HorizontalAlignment.Left;
                    ToolTipService.SetToolTip(b, $"{def.Name}\n{def.Description}\n{GameStore.Name(a.GameId)}, {Fmt.Date(a.UnlockedAt)}");
                    row.Children.Add(b);
                }
                return Panel("Achievement showcase", row, Make.Row(40, Big(Fmt.Number(p.Stats?.Achievements ?? _unlocked.Count), "Achievements"), Big(Fmt.Number(p.Stats?.GamesCompleted ?? 0), "Games completed")));

            case "recent":
                if (!Mine) return null;
                var recent = GameStore.Owned.Where(g => g.Entry.LastPlayedAt != null).OrderByDescending(g => g.Entry.LastPlayedAt).Take(3).ToList();
                if (recent.Count == 0) return null;
                return Panel("Recently played", [.. recent.Select(g =>
                {
                    var side = Make.Stack(1, Make.Text(g.PlayTime, "Small", brush: "TextBrush"), Make.Text(g.LastPlayed, "Tiny"));
                    foreach (var t in side.Children.OfType<TextBlock>()) t.HorizontalAlignment = HorizontalAlignment.Right;
                    var text = Make.Stack(4, Make.Text(g.Title));
                    if (g.Game.Achievements.Count > 0) text.Children.Add(Make.Row(10, Make.Text($"Achievements {g.AchievementText}", "Small"), Make.Center(Sized(Make.Bar(g.AchievementPercent, "AccentBrush"), 150))));
                    var r = Make.Columns(14, (150, new ArtImage { Kind = "wide", DecodeWidth = 300, Height = 70, Stretch = Stretch.UniformToFill, Url = g.Landscape, Title = g.Title }), (-1, Make.Center(text)), (0, Make.Center(side)));
                    r.Padding = new(0, 0, 8, 0);
                    r.Background = Ui.Brush("ScrimBrush");
                    return Make.Click(r, g.Title, "ProfileRecent_" + g.Id, () => Nav.Game(g.Id));
                })]);

            case "completed":
                var done = GameStore.All.Where(g => g.Game.Achievements.Count > 0 && _unlocked.Count(a => a.GameId == g.Id) >= g.Game.Achievements.Count).Take(6).ToList();
                if (done.Count == 0) return null;
                var grid = new Grid { ColumnSpacing = 10, RowSpacing = 10, ColumnDefinitions = { new(), new() } };
                for (var i = 0; i < done.Count; i++)
                {
                    var g = done[i];
                    if (i % 2 == 0) grid.RowDefinitions.Add(new() { Height = GridLength.Auto });
                    var label = Make.Columns(8, (0, new TrophyIcon { Fill = Ui.Brush("GoldBrush") }), (-1, Make.Text(g.Title, "Small", brush: "TextBrush")), (0, Make.Text(Fmt.Count(g.Game.Achievements.Count, "achievement"), "Small")));
                    label.Padding = new(8, 6, 8, 7);
                    label.Background = Ui.Brush("ScrimBrush");
                    var card = Make.Click(Make.Stack(0, new ArtImage { Kind = "wide", DecodeWidth = 480, Height = 128, Stretch = Stretch.UniformToFill, Url = g.Landscape, Title = g.Title }, label), g.Title, "ProfileCompleted_" + g.Id, () => Nav.Achievements(g.Id));
                    Grid.SetRow(card, i / 2);
                    Grid.SetColumn(card, i % 2);
                    grid.Children.Add(card);
                }
                return Panel("Completed games", grid);
        }
        return null;
    }

    static ProgressBar Sized(ProgressBar b, double w) { b.Width = w; return b; }

    void BuildRight(Profile p)
    {
        Right.Children.Clear();
        var presence = Mine ? p.Presence ?? new("online", null, null) : p.Presence;
        var state = Make.Text(PresenceView.Text(presence), "Section");
        state.FontWeight = Microsoft.UI.Text.FontWeights.Normal;
        state.Foreground = PresenceView.Brush(presence);
        Right.Children.Add(state);

        if (p.Badges is { Count: > 0 } badges)
        {
            var wrap = Make.Row(8);
            foreach (var b in badges.Take(5))
            {
                var medal = new Grid { Width = 44, Height = 44 };
                medal.Children.Add(new Viewbox { Child = Shapes.Path("M22 0L41 11V33L22 44L3 33V11Z", Ui.Brush("ScrimBrush")) });
                medal.Children.Add(new Viewbox { Margin = new(10), Child = b.Id.Contains("complet") ? new TrophyIcon { Fill = Ui.Brush("GoldBrush") } : Shapes.Star(Ui.Brush("GoldGradient")) });
                ToolTipService.SetToolTip(medal, b.Name);
                AutomationProperties.SetName(medal, b.Name);
                wrap.Children.Add(medal);
            }
            Right.Children.Add(Make.Stack(8, Count("Badges", badges.Count), wrap));
        }
        if (p.Stats is { } s)
        {
            var list = Make.Stack(9, Count("Games", s.GamesOwned), Count("Achievements", s.Achievements), Count("Games completed", s.GamesCompleted));
            list.Children.Add(Line("Time played", Fmt.Hours(s.PlaySeconds)));
            Right.Children.Add(list);
        }
        if (!Mine) return;
        var friends = Svc.Social.List.Friends.OrderBy(f => PresenceView.Online(f.Presence) ? 0 : 1).ThenBy(f => f.DisplayName).ToList();
        var box = Make.Stack(8, Count("Friends", friends.Count));
        foreach (var f in friends.Take(8))
            box.Children.Add(Make.Click(Make.Columns(10, (0, new Avatar { Size = 36, User = f }), (-1, Make.Center(Make.Stack(0, Make.Text(f.DisplayName, "Small", brush: "TextBrush"), Make.Text(PresenceView.Text(f.Presence), "Tiny"))))),
                f.DisplayName, "ProfileFriend_" + f.Username, () => Nav.Profile(f.Username)));
        if (friends.Count == 0) box.Children.Add(Make.Button("Find friends", "ProfileFindFriends", () => App.Window.ShowFriends(true)));
        Right.Children.Add(box);
    }

    static UIElement Count(string label, int n) => Line(label, Fmt.Number(n));
    static UIElement Line(string label, string value)
    {
        var v = Make.Text(value, "ShelfTitle", brush: "Text2Brush");
        return Make.Row(8, Make.Center(Make.Text(label)), v);
    }

    // Edit

    internal void StartEdit()
    {
        if (_p is not { } p) return;
        _edit = new(ShowcaseOrder: [.. Order(p)], Privacy: p.Privacy ?? new("public", "friends", "friends", "public"), FeaturedGameId: p.FeaturedGameId, FavoriteAchievement: p.FavoriteAchievement);
        Build();
    }

    void Change(Func<ProfilePatch, ProfilePatch> f) { _edit = f(_edit!); BuildHeader(); }

    void BuildEditor()
    {
        var (p, e) = (_p!, _edit!);
        var name = new TextBox { Header = "Display name", Text = e.DisplayName ?? p.DisplayName, MaxLength = 32 };
        AutomationProperties.SetAutomationId(name, "ProfileDisplayName");
        name.TextChanged += (_, _) => Change(x => x with { DisplayName = name.Text.Trim() });
        var status = new TextBox { Header = "Status text", Text = e.StatusText ?? p.StatusText ?? "", MaxLength = 140 };
        AutomationProperties.SetAutomationId(status, "ProfileStatusText");
        status.TextChanged += (_, _) => Change(x => x with { StatusText = status.Text });
        Left.Children.Add(Panel("Name and status", name, status));

        Left.Children.Add(Panel("Avatar", Picker_(Avatar.Ids, Avatar.Names, Shown.Avatar, i => new Avatar { Size = 60, Id = i }, 60, 60, "Avatar", id => Change(x => x with { Avatar = id })),
            Make.Text("Frame", "Small"), Picker_(Avatar.Frames, Avatar.FrameNames, Shown.Frame ?? "frame-none", i => new Border { Padding = new(7), Child = new Avatar { Size = 46, Id = Shown.Avatar, Frame = i } }, 60, 60, "Frame", id => Change(x => x with { Frame = id }))));
        Left.Children.Add(Panel("Background", Picker_(Backdrop.Ids, Backdrop.Names, Shown.Background ?? "bg-01", i => new Backdrop { Id = i }, 180, 96, "Background", id => Change(x => x with { Background = id }))));

        var colors = Make.Row(6);
        foreach (var (n, hex) in SettingsPage.Accents) colors.Children.Add(SettingsPage.Swatch(n, hex, string.Equals(Shown.AccentColor ?? "#FFB72B", hex, StringComparison.OrdinalIgnoreCase), () => { Change(x => x with { AccentColor = hex }); Build(); }));
        Left.Children.Add(Panel("Profile color", colors));

        var games = GameStore.Owned.OrderBy(g => g.Title).ToList();
        var show = new List<UIElement>();
        if (games.Count > 0)
            show.Add(Form.Choice("ProfileFeaturedGame", "Featured game", null, [("", "None"), .. games.Select(g => (g.Id, g.Title))], e.FeaturedGameId ?? "", v => Change(x => x with { FeaturedGameId = v })));
        var medals = _unlocked.Select(a => (Ref: a, Def: GameStore.Find(a.GameId)?.Game.Achievements.FirstOrDefault(d => d.Id == a.Id))).Where(x => x.Def != null).ToList();
        if (medals.Count > 0)
            show.Add(Form.Choice("ProfileFavoriteAchievement", "Favorite achievement", "Shown first in the showcase.", [("", "Most recent"), .. medals.Select(m => ($"{m.Ref.GameId}/{m.Ref.Id}", m.Def!.Name))],
                e.FavoriteAchievement is { } fa ? $"{fa.GameId}/{fa.Id}" : "", v => { if (v.Split('/') is [var g, var a]) Change(x => x with { FavoriteAchievement = new(g, a) }); }));
        var order = e.ShowcaseOrder!.ToList();
        foreach (var id in order.Concat(Showcases.Select(s => s.Id).Except(order)))
        {
            var at = order.IndexOf(id);
            var title = Showcases.FirstOrDefault(s => s.Id == id).Name ?? id;
            var tools = Make.Row(4);
            void Tool(string glyph, string label, bool on, Action act)
            {
                var b = new Button { Style = Ui.Style("IconButton"), Width = 28, Height = 28, Content = Make.Icon(glyph, 12), IsEnabled = on };
                AutomationProperties.SetName(b, $"{label} {title}");
                b.Click += (_, _) => { act(); Change(x => x with { ShowcaseOrder = [.. order] }); Build(); };
                tools.Children.Add(b);
            }
            Tool("\uE74A", "Move up", at > 0, () => { order.RemoveAt(at); order.Insert(at - 1, id); });
            Tool("\uE74B", "Move down", at >= 0 && at < order.Count - 1, () => { order.RemoveAt(at); order.Insert(at + 1, id); });
            Tool(at >= 0 ? "\uE711" : "\uE710", at >= 0 ? "Hide" : "Show", at < 0 || order.Count > 1, () => { if (at >= 0) order.Remove(id); else order.Add(id); });
            show.Add(Form.Row(title, at >= 0 ? null : "Hidden", tools));
        }
        Left.Children.Add(Panel("Showcases", [.. show]));

        (string, string)[] levels = [("public", "Everyone"), ("friends", "Friends only"), ("private", "Only me")];
        var v = e.Privacy!;
        Left.Children.Add(Panel("Who can see it",
            Form.Choice("PrivacyProfile", "Profile", null, levels, v.Profile, x => Change(q => q with { Privacy = q.Privacy! with { Profile = x } })),
            Form.Choice("PrivacyActivity", "What I play", null, levels, v.Activity, x => Change(q => q with { Privacy = q.Privacy! with { Activity = x } })),
            Form.Choice("PrivacyFriends", "Friends list", null, levels, v.Friends, x => Change(q => q with { Privacy = q.Privacy! with { Friends = x } })),
            Form.Choice("PrivacyAchievements", "Achievements", null, levels, v.Achievements, x => Change(q => q with { Privacy = q.Privacy! with { Achievements = x } }))));

        Actions.Children.Add(Make.AsyncButton("Save", "ProfileSave", Save, "GoldButton"));
        Actions.Children.Add(Make.Button("Cancel", "ProfileCancel", () => { _edit = null; Build(); }));
    }

    static UIElement Picker_(string[] ids, string[] names, string? current, Func<string, FrameworkElement> view, double w, double h, string what, Action<string> pick)
    {
        var perRow = (int)(596 / (w + 14));
        var rows = Make.Stack(8);
        var all = new List<Button>();
        for (var i = 0; i < ids.Length; i++)
        {
            if (i % perRow == 0) rows.Children.Add(Make.Row(8));
            var id = ids[i];
            var b = new Button { Style = Ui.Style("BareButton"), Width = w + 6, Height = h + 6, Padding = new(1), BorderThickness = new(2), Content = view(id), Tag = id, BorderBrush = Ui.Brush(id == current ? "AccentBrush" : "ClearBrush") };
            AutomationProperties.SetName(b, $"{what} {names[i]}");
            AutomationProperties.SetAutomationId(b, "Pick_" + id);
            ToolTipService.SetToolTip(b, names[i]);
            b.Click += (_, _) => { foreach (var o in all) o.BorderBrush = Ui.Brush(o == b ? "AccentBrush" : "ClearBrush"); pick(id); };
            all.Add(b);
            ((StackPanel)rows.Children[^1]).Children.Add(b);
        }
        return rows;
    }

    async Task Save()
    {
        if (_edit is not { } e) return;
        if (e.DisplayName is { Length: 0 }) { Toasts.Error("Enter a display name."); return; }
        if (!await Ui.Try(async () => _p = await Svc.Account.UpdateProfileAsync(e))) return;
        _edit = null;
        Build();
        Toasts.Info("Your profile was saved.");
    }
}
