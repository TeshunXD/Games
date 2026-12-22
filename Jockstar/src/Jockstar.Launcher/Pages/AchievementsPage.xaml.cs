using Jockstar.Core;
using Jockstar.Launcher.Controls;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Pages;

public sealed record AchievementRow(string? Heading, AchievementStatus? Status, bool Global, IReadOnlyList<(UserSummary User, bool Has)> Players);

/// <summary>One list entry: a group heading or an achievement.</summary>
public sealed partial class AchievementRowView : UserControl
{
    AchievementRow? _row;
    public AchievementRow? Row { get => _row; set { if (_row == value) return; _row = value; Content = value == null ? null : Build(value); } }

    static FrameworkElement Build(AchievementRow r)
    {
        if (r.Status is not { } a)
        {
            var h = Make.Text(r.Heading ?? "", "Caps");
            h.FontSize = 13;
            h.Margin = new(0, 8, 0, 8);
            return h;
        }
        var got = a.UnlockedAt != null;
        var secret = a.Def.Hidden && !got;
        var name = Make.Text(secret ? "Hidden achievement" : a.Def.Name, brush: got ? "TextBrush" : "Text2Brush");
        name.FontWeight = Microsoft.UI.Text.FontWeights.SemiBold;
        name.FontSize = 14.5;
        var text = Make.Stack(3, name, Make.Text(secret ? "Keep playing to find out what it is." : a.Def.Description, "Small", true, got ? "Text2Brush" : "Text3Brush"));
        if (!got && !secret && a.Def.MaxProgress > 1)
        {
            var bar = Make.Bar(100.0 * a.Progress / a.Def.MaxProgress, "InstallBrush", 6);
            bar.Width = 240;
            text.Children.Add(Make.Row(10, Make.Center(bar), Make.Text($"{Fmt.Number(a.Progress)} / {Fmt.Number(a.Def.MaxProgress)}", "Tiny")));
        }
        var right = Make.Stack(3);
        right.HorizontalAlignment = HorizontalAlignment.Right;
        if (got) right.Children.Add(Right(Make.Text("Unlocked " + Fmt.Date(a.UnlockedAt), "Small")));
        if (r.Global && a.GlobalPercent is { } p) right.Children.Add(Right(Make.Text($"{Fmt.Percent(p)} of players", "Small", brush: p < AchievementIcon.Rare ? "GoldLightBrush" : "Text3Brush")));
        else if (a.GlobalPercent is < AchievementIcon.Rare && got) right.Children.Add(Right(Make.Text("Rare", "Small", brush: "GoldLightBrush")));

        var players = Make.Row(6);
        foreach (var (user, has) in r.Players)
        {
            var box = new Border { Child = new Avatar { Size = 26, Id = user.Avatar }, BorderThickness = new(1), Padding = new(1), BorderBrush = Ui.Brush(has ? "InstallBrush" : "ClearBrush"), Opacity = has ? 1 : 0.25 };
            ToolTipService.SetToolTip(box, $"{user.DisplayName}: {(has ? "unlocked" : "locked")}");
            players.Children.Add(box);
        }
        var g = Make.Columns(18, (0, new AchievementIcon { Size = 58, Status = secret ? a with { Def = a.Def with { Icon = null, IconLocked = null } } : a }), (-1, Make.Center(text)), (0, Make.Center(right)),
            (0, new Border { Child = players, Background = Ui.Brush("SidebarBrush"), Padding = new(8, 6, 8, 6), CornerRadius = new(2), VerticalAlignment = VerticalAlignment.Center, Visibility = Ui.Show(r.Players.Count > 1) }));
        g.Padding = new(6, 10, 6, 10);
        var root = new Grid { BorderBrush = Ui.Brush("FaintLineBrush"), BorderThickness = new(0, 1, 0, 0) };
        if (r.Global && a.GlobalPercent is { } share)
        {
            var back = new Grid { ColumnDefinitions = { new() { Width = new(Math.Max(0.001, share), GridUnitType.Star) }, new() { Width = new(Math.Max(0.001, 100 - share), GridUnitType.Star) } } };
            back.Children.Add(new Border { Background = Ui.Brush("ElevatedBrush"), Margin = new(76, 4, 0, 4), Opacity = 0.8 });
            root.Children.Add(back);
        }
        root.Children.Add(g);
        AutomationProperties.SetName(root, $"{name.Text}, {(got ? "unlocked " + Fmt.Date(a.UnlockedAt) : "locked")}");
        return root;
    }

    static TextBlock Right(TextBlock t) { t.HorizontalAlignment = HorizontalAlignment.Right; return t; }
}

public sealed partial class AchievementsPage : UserControl, IPage
{
    sealed record Friend(UserSummary User, HashSet<string> Unlocked);

    GameVm? _g;
    IReadOnlyList<AchievementStatus> _items = [];
    List<Friend> _friends = [];
    readonly HashSet<string> _picked = [];
    bool _ready;

    public AchievementsPage()
    {
        InitializeComponent();
        foreach (var t in new[] { "All achievements", "Unlocked", "Locked", "In progress", "Rare" }) FilterBox.Items.Add(t);
        foreach (var t in new[] { "Newest first", "Name", "Rarest first", "Closest first" }) SortBox.Items.Add(t);
        FilterBox.SelectedIndex = SortBox.SelectedIndex = 0;
        _ready = true;
        Loaded += (_, _) => Svc.Launcher.AchievementReported += OnReported;
        Unloaded += (_, _) => Svc.Launcher.AchievementReported -= OnReported;
    }

    void OnReported(string id, AchievementDef d, bool unlocked) { if (id == _g?.Id) Ui.Post(() => _ = Load()); }

    public void Open(string? arg)
    {
        _g = GameStore.Find(arg);
        if (_g is not { } g) { State.Content = Make.Problem("This game is not available.", null); return; }
        Blur.Title = Cover.Title = g.Title;
        Blur.Url = g.Hero;
        Cover.Url = g.Portrait;
        AutomationProperties.SetName(CoverButton, "Open " + g.Title);
        MeAvatar.Id = Svc.Account.Current?.Avatar;
        MeAvatar.Frame = Svc.Account.Current?.Frame;
        CrumbUser.Content = Svc.Account.Current?.DisplayName;
        CrumbGame.Text = g.Title + " Achievements";
        TitleText.Text = g.Title;
        State.Content = Make.Loading();
        _ = Load();
    }

    async Task Load()
    {
        var g = _g!;
        try { _items = await Svc.Achievements.GetAsync(g.Id); }
        catch (Exception e) { State.Content = Make.Problem(Ui.Message(e), () => _ = Load()); return; }
        Header();
        Rebuild();
        await LoadFriends(g);
    }

    void Header()
    {
        var got = _items.Count(a => a.UnlockedAt != null);
        var rare = _items.Count(a => a.UnlockedAt != null && a.GlobalPercent < AchievementIcon.Rare);
        SubText.Text = $"Achievements: {got} / {_items.Count}   |   Time played: {Fmt.Hours(_g!.Entry.PlaySeconds)}   |   {_g.LastPlayed}";
        TotalText.Text = $"{got}/{_items.Count} achievements unlocked ({(_items.Count == 0 ? 0 : 100.0 * got / _items.Count):0.#}%)";
        RareText.Text = rare > 0 ? $"{rare} rare" : "";
        TotalBar.Value = _items.Count == 0 ? 0 : 100.0 * got / _items.Count;
    }

    async Task LoadFriends(GameVm g)
    {
        if (!Svc.Account.Online) return;
        var found = new List<Friend>();
        foreach (var f in Svc.Social.List.Friends.Take(30))
        {
            try
            {
                var p = await Svc.Achievements.GetForUserAsync(f.Username, g.Id);
                if (p.Count > 0) found.Add(new(f, [.. p.Where(x => x.UnlockedAt != null).Select(x => x.Id)]));
            }
            catch (JockstarException) { } // the friend keeps achievements private
            catch (Exception e) { Log.Write("friend achievements", e); break; }
        }
        if (_g?.Id != g.Id || found.Count == 0) return;
        _friends = [.. found.OrderByDescending(f => f.Unlocked.Count)];
        if (_picked.Count == 0) foreach (var f in _friends.Take(3)) _picked.Add(f.User.Id);
        FriendsMenu.Items.Clear();
        foreach (var f in _friends)
        {
            var i = new ToggleMenuFlyoutItem { Text = f.User.DisplayName, IsChecked = _picked.Contains(f.User.Id) };
            i.Click += (_, _) =>
            {
                if (!i.IsChecked) _picked.Remove(f.User.Id);
                else if (_picked.Count >= 3) { i.IsChecked = false; Toasts.Info("You can compare with three friends at a time."); return; }
                else _picked.Add(f.User.Id);
                BuildCompare();
                Rebuild();
            };
            FriendsMenu.Items.Add(i);
        }
        BuildCompare();
        Rebuild();
    }

    List<Friend> Picked => [.. _friends.Where(f => _picked.Contains(f.User.Id))];

    void BuildCompare()
    {
        FriendsBox.Visibility = Visibility.Visible;
        FriendsText.Text = $"{Fmt.Count(_friends.Count, "friend")} {(_friends.Count == 1 ? "has" : "have")} achievements in this game";
        var picked = Picked;
        var pick = Make.Row(6);
        foreach (var f in picked) pick.Children.Add(new Avatar { Size = 22, Id = f.User.Avatar });
        pick.Children.Add(Make.Center(Make.Text(picked.Count == 0 ? "Pick friends" : Fmt.Count(picked.Count, "friend"))));
        pick.Children.Add(Make.Icon("\uE70D", 9));
        FriendsPick.Content = pick;

        Compare.Children.Clear();
        Compare.ColumnDefinitions.Clear();
        var rare = _items.Where(a => a.GlobalPercent < AchievementIcon.Rare).Select(a => a.Def.Id).ToHashSet();
        var me = _items.Where(a => a.UnlockedAt != null).Select(a => a.Def.Id).ToHashSet();
        var people = new List<(string? Avatar, string Name, HashSet<string> Got, string Note)>
        {
            (Svc.Account.Current?.Avatar, Svc.Account.Current?.DisplayName ?? "You", me, Fmt.Hours(_g!.Entry.PlaySeconds) + " played")
        };
        people.AddRange(picked.Select(f => (f.User.Avatar, f.User.DisplayName, f.Unlocked, Both(me, f.Unlocked))));
        for (var i = 0; i < 4; i++)
        {
            Compare.ColumnDefinitions.Add(new());
            if (i >= people.Count) continue;
            var (avatar, name, got, note) = people[i];
            var percent = _items.Count == 0 ? 0 : 100.0 * got.Count / _items.Count;
            var s = Make.Stack(5,
                Make.Row(8, new Avatar { Size = 24, Id = avatar }, Make.Center(Make.Text(name))),
                Make.Columns(6, (-1, Make.Text($"{got.Count} / {_items.Count} ({percent:0.#}%) unlocked", "Small", brush: "TextBrush")), (0, Make.Text(got.Overlaps(rare) ? got.Count(rare.Contains) + " rare" : "", "Small", brush: "GoldLightBrush"))),
                Make.Bar(percent, "InstallBrush", 8),
                Make.Text(note, "Small"));
            Grid.SetColumn(s, i);
            Compare.Children.Add(s);
        }
    }

    static string Both(HashSet<string> me, HashSet<string> other) => Fmt.Count(me.Intersect(other).Count(), "achievement") + " in common";

    void Rebuild()
    {
        if (!_ready || _g == null) return;
        var q = SearchBox.Text.Trim();
        bool Match(AchievementStatus a) => (q.Length == 0 || (!(a.Def.Hidden && a.UnlockedAt == null) && (a.Def.Name.Contains(q, StringComparison.CurrentCultureIgnoreCase) || a.Def.Description.Contains(q, StringComparison.CurrentCultureIgnoreCase))))
            && FilterBox.SelectedIndex switch { 1 => a.UnlockedAt != null, 2 => a.UnlockedAt == null, 3 => a.UnlockedAt == null && a.Progress > 0, 4 => a.GlobalPercent < AchievementIcon.Rare, _ => true };
        IEnumerable<AchievementStatus> Order(IEnumerable<AchievementStatus> x) => SortBox.SelectedIndex switch
        {
            1 => x.OrderBy(a => a.Def.Name), 2 => x.OrderBy(a => a.GlobalPercent ?? 101), 3 => x.OrderByDescending(a => (double)a.Progress / Math.Max(1, a.Def.MaxProgress)),
            _ => x.OrderByDescending(a => a.UnlockedAt ?? DateTimeOffset.MinValue)
        };
        var picked = Picked;
        var me = Svc.Account.Current is { } p ? new UserSummary(p.Id, p.Username, p.DisplayName, p.Avatar, p.AccentColor, null) : null;
        AchievementRow Row(AchievementStatus a) => new(null, a, GlobalToggle.IsOn, me == null ? [] : [(me, a.UnlockedAt != null), .. picked.Select(f => (f.User, f.Unlocked.Contains(a.Def.Id)))]);
        var rows = new List<AchievementRow>();
        void Group(string title, IEnumerable<AchievementStatus> items)
        {
            var l = Order(items.Where(Match)).ToList();
            if (l.Count == 0) return;
            rows.Add(new($"{title} ({l.Count})", null, false, []));
            rows.AddRange(l.Select(Row));
        }
        Group("UNLOCKED ACHIEVEMENTS", _items.Where(a => a.UnlockedAt != null));
        Group("LOCKED ACHIEVEMENTS", _items.Where(a => a.UnlockedAt == null && !a.Def.Hidden));
        Group("HIDDEN ACHIEVEMENTS", _items.Where(a => a.UnlockedAt == null && a.Def.Hidden));
        List.ItemsSource = rows;
        State.Content = rows.Count > 0 ? null : Make.Problem(_items.Count == 0 ? "This game has no achievements." : "No achievements match.", null);
    }

    void Global_Toggled(object s, RoutedEventArgs e) => Rebuild();
    void Filter_Changed(object s, SelectionChangedEventArgs e) => Rebuild();
    void Search_TextChanged(object s, TextChangedEventArgs e) => Rebuild();
    void CrumbUser_Click(object s, RoutedEventArgs e) => Nav.Profile();
    void CrumbLibrary_Click(object s, RoutedEventArgs e) => Nav.To("library");
    void Cover_Click(object s, RoutedEventArgs e) { if (_g != null) Nav.Game(_g.Id); }

    internal void ShowGlobal() => GlobalToggle.IsOn = true;
}
