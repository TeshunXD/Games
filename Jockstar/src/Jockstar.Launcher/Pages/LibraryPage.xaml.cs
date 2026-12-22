using Jockstar.Core;
using Jockstar.Launcher.Controls;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Pages;

/// <summary>Library home with shelves, or only the grid when opened with "grid". One instance lives for the session.</summary>
public sealed partial class LibraryPage : UserControl, IPage
{
    static readonly (string Text, Func<IEnumerable<GameVm>, IEnumerable<GameVm>> Order)[] Sorts =
    [
        ("Name", g => g.OrderBy(x => x.Title, StringComparer.CurrentCultureIgnoreCase)),
        ("Last played", g => g.OrderByDescending(x => x.Entry.LastPlayedAt ?? DateTimeOffset.MinValue).ThenBy(x => x.Title)),
        ("Time played", g => g.OrderByDescending(x => x.Entry.PlaySeconds).ThenBy(x => x.Title)),
        ("Date installed", g => g.OrderByDescending(x => x.Entry.InstalledAt ?? DateTimeOffset.MinValue).ThenBy(x => x.Title)),
        ("Release date", g => g.OrderByDescending(x => x.Game.ReleaseDate ?? DateTimeOffset.MinValue).ThenBy(x => x.Title)),
        ("Size on disk", g => g.OrderByDescending(x => x.Entry.InstalledSize).ThenBy(x => x.Title)),
        ("Achievements", g => g.OrderByDescending(x => x.AchievementPercent).ThenBy(x => x.Title))
    ];

    FeatureTile? _feature;
    int _beside;
    bool _grid, _wired;
    string _shelfKey = "", _gridKey = "", _newsKey = "";

    public LibraryPage()
    {
        InitializeComponent();
        foreach (var s in Sorts) SortBox.Items.Add(s.Text);
        SortBox.SelectedIndex = 0;
        SizeChanged += (_, _) => FitFeature();
    }

    /// <summary>The large tile gives way so that the covers beside it stay visible.</summary>
    void FitFeature() { if (_feature != null && ActualWidth > 0) _feature.Width = Math.Clamp(ActualWidth - 48 - 184 * _beside, 680, 860); }

    public void Open(string? arg)
    {
        if (!_wired)
        {
            _wired = true;
            GameStore.Changed += Rebuild;
            LibraryFilter.Changed += Rebuild;
            Svc.Settings.Changed += () => Ui.Post(Rebuild);
        }
        _grid = arg == "grid";
        Scroller.ChangeView(null, 0, null, true);
        Rebuild();
        _ = LoadNews();
    }

    void Rebuild()
    {
        var owned = GameStore.Owned.ToList();
        Empty.Visibility = Ui.Show(owned.Count == 0);
        Scroller.Visibility = Ui.Show(owned.Count > 0);
        if (owned.Count == 0)
        {
            var online = Svc.Account.Online;
            EmptyTitle.Text = online ? "Your library is empty" : "You are offline";
            EmptyText.Text = online ? "Add a game from the catalogue and it shows up here." : "Connect to the internet once to load your games. Installed games work offline after that.";
            EmptyButton.Content = online ? "Browse games" : "Try again";
            return;
        }
        Home.Visibility = Ui.Show(!_grid);
        BuildGrid(owned);
        if (!_grid) BuildShelves(owned);
    }

    void BuildGrid(List<GameVm> owned)
    {
        var size = Math.Clamp(Svc.Settings.Current.CoverSize, 110, 240) * (Svc.Settings.Current.CompactMode ? 0.85 : 1);
        if (CoverLayout.MinItemWidth != size) { CoverLayout.MinItemWidth = size; CoverLayout.MinItemHeight = size * 1.5; }
        var list = Sorts[Math.Max(0, SortBox.SelectedIndex)].Order(owned.Where(LibraryFilter.Match)).ToList();
        CountText.Text = $"({Fmt.Number(list.Count)})";
        NoMatch.Visibility = Ui.Show(list.Count == 0);
        var key = string.Join('|', list.Select(g => g.Id));
        if (key == _gridKey) return;
        _gridKey = key;
        Covers.ItemsSource = list;
    }

    void BuildShelves(List<GameVm> owned)
    {
        var played = owned.Where(g => g.Entry.LastPlayedAt != null).OrderByDescending(g => g.Entry.LastPlayedAt).Take(12).ToList();
        if (played.Count == 0) played = [.. owned.Where(g => g.Installed).OrderByDescending(g => g.Entry.InstalledAt).Take(1)];
        var few = owned.Count <= 3;
        var added = few || owned.Count < 6 ? [] : owned.Where(g => g.Entry.InstalledAt != null).OrderByDescending(g => g.Entry.InstalledAt).Take(16).ToList();
        var key = few + string.Join('|', played.Select(g => g.Id + Fmt.Bucket(g.Entry.LastPlayedAt))) + "/" + string.Join('|', added.Select(g => g.Id));
        if (key == _shelfKey) return;
        _shelfKey = key;

        ContinueShelf.Visibility = Ui.Show(played.Count > 0);
        ContinueShelf.Title = played.Any(g => g.Entry.LastPlayedAt != null) ? "Continue playing" : "Ready to play";
        _feature = null;
        var items = new List<UIElement>();
        string? last = null;
        foreach (var g in played)
        {
            FrameworkElement card = items.Count > 0 ? new CoverCard { Vm = g, Width = few ? 168 : 148, Height = few ? 252 : 222 }
                : few ? _feature = new FeatureTile { Vm = g, Width = 860 } : new WideTile { Vm = g, Width = 312, Height = 222 };
            var bucket = Fmt.Bucket(g.Entry.LastPlayedAt);
            items.Add(new StackPanel { Spacing = 6, Children = { new TextBlock { Text = bucket == last ? "" : bucket, Style = Ui.Style("Tiny"), Height = 16 }, card } });
            last = bucket;
        }
        ContinueShelf.Set(items);
        _beside = items.Count - 1;
        FitFeature();
        RecentShelf.Visibility = Ui.Show(added.Count > 0);
        RecentShelf.Set(added.Select(g => new CoverCard { Vm = g, Width = 148, Height = 222 }));
    }

    async Task LoadNews()
    {
        IReadOnlyList<NewsItem> news = [];
        try { news = await Svc.Library.GetNewsAsync(); }
        catch (Exception e) { Log.Write("news", e); }
        var top = news.OrderByDescending(n => n.News.PublishedAt).Take(12).ToList();
        NewsBand.Visibility = Ui.Show(top.Count > 0);
        var key = string.Join('|', top.Select(n => n.News.Id + n.Read));
        if (key == _newsKey) return;
        _newsKey = key;
        NewsShelf.Set(top.Select(n => new NewsCard(n)));
    }

    void Sort_SelectionChanged(object s, SelectionChangedEventArgs e) { if (_wired) Rebuild(); }

    async void Empty_Click(object s, RoutedEventArgs e)
    {
        if (Svc.Account.Online) Nav.To("games");
        else await Ui.Try(() => Svc.Library.RefreshAsync());
    }
}
