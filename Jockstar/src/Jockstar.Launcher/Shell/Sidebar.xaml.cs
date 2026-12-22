using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using Jockstar.Core;
using Microsoft.UI.Input;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;

namespace Jockstar.Launcher.Shell;

public sealed partial class SidebarRow : ObservableObject
{
    public required string Key { get; init; }
    public string Title { get; init; } = "";
    public int Count { get; init; }
    public bool Collapsed { get; init; }
    public GameVm? Vm { get; init; }
    public double RowHeight { get; init; } = 24;
    public string CountText => $"({Count})";
    [ObservableProperty] public partial bool Selected { get; set; }
}

public sealed partial class SidebarSelector : DataTemplateSelector
{
    public DataTemplate? Header { get; set; }
    public DataTemplate? Game { get; set; }
    protected override DataTemplate? SelectTemplateCore(object item) => item is SidebarRow { Vm: null } ? Header : Game;
    protected override DataTemplate? SelectTemplateCore(object item, DependencyObject container) => SelectTemplateCore(item);
}

public sealed partial class SplitHandle : Grid
{
    public SplitHandle() => ProtectedCursor = InputSystemCursor.Create(InputSystemCursorShape.SizeWestEast);
}

public sealed partial class Sidebar : UserControl
{
    static readonly (string Id, string Text)[] ShowModes = [("all", "All games"), ("installed", "Installed"), ("notInstalled", "Not installed"), ("favorites", "Favorites"), ("updates", "Updates available")];

    readonly HashSet<string> _collapsed = [];
    string _signature = "", _selected = "";
    bool _started;

    public Sidebar() => InitializeComponent();

    public void Start()
    {
        Root.Width = Math.Clamp(Svc.Settings.Current.SidebarWidth, 250, 290);
        if (_started) { Rebuild(); return; }
        _started = true;
        foreach (var (id, text) in ShowModes)
        {
            var i = new RadioMenuFlyoutItem { Text = text, GroupName = "show", IsChecked = id == LibraryFilter.Show };
            i.Click += (_, _) => { LibraryFilter.Show = id; ShowText.Text = text.ToUpperInvariant(); LibraryFilter.Raise(); };
            ShowMenu.Items.Add(i);
        }
        LibraryFilter.Changed += Rebuild;
        GameStore.Changed += Rebuild;
        Svc.Settings.Changed += () => Ui.Post(Rebuild);
        Rebuild();
    }

    void Rebuild()
    {
        var games = LibraryFilter.Sorted(GameStore.All.Where(LibraryFilter.Match)).ToList();
        var height = Svc.Settings.Current.CompactMode ? 21 : 24;
        var rows = new List<SidebarRow>();
        void Section(string key, string title, List<GameVm> items)
        {
            if (items.Count == 0) return;
            var closed = _collapsed.Contains(key) && LibraryFilter.Search.Length == 0;
            rows.Add(new() { Key = key, Title = title.ToUpperInvariant(), Count = items.Count, Collapsed = closed, RowHeight = height });
            if (!closed) rows.AddRange(items.Select(g => new SidebarRow { Key = key + "/" + g.Id, Vm = g, RowHeight = height, Selected = g.Id == _selected }));
        }
        Section("fav", "Favorites", [.. games.Where(g => g.Favorite)]);
        foreach (var c in Svc.Library.Collections) Section("c:" + c, c, [.. games.Where(g => g.Entry.Collections.Contains(c))]);
        Section("installed", "Installed", [.. games.Where(g => g.Installed || g.Busy)]);
        Section("all", "All games", games);

        // Keep the containers when only the state of a game changed.
        var signature = string.Join('|', rows.Select(r => r.Key + (r.Vm == null ? r.Count + (r.Collapsed ? "-" : "+") : ""))) + height;
        if (signature != _signature)
        {
            _signature = signature;
            List.ItemsSource = rows;
        }
        EmptyText.Visibility = Ui.Show(rows.Count == 0);
        EmptyText.Text = GameStore.Owned.Any() ? "No games match these filters." : "Your library is empty. Open GAMES to add your first one.";
        AdvancedIcon.Foreground = Ui.Brush(LibraryFilter.AdvancedCount > 0 ? "AccentBrush" : "Text2Brush");
    }

    public void Select(string route)
    {
        _selected = route.StartsWith("game:") ? route[5..] : "";
        HomeButton.Background = Ui.Brush(route == "library" ? "SelectedBrush" : "ElevatedBrush");
        GridToggle.IsChecked = route == "grid";
        if (List.ItemsSource is List<SidebarRow> rows)
            foreach (var r in rows) if (r.Vm != null) r.Selected = r.Vm.Id == _selected;
    }

    public void FocusSearch() { SearchBox.Focus(FocusState.Keyboard); SearchBox.SelectAll(); }

    void Home_Click(object s, RoutedEventArgs e) => Nav.To("library");
    void Grid_Click(object s, RoutedEventArgs e)
    {
        var on = GridToggle.IsChecked == true;
        Nav.To(on ? "grid" : "library");
    }
    void Recent_Click(object s, RoutedEventArgs e) { LibraryFilter.Recent = RecentToggle.IsChecked == true; LibraryFilter.Raise(); }
    void Installed_Click(object s, RoutedEventArgs e) { LibraryFilter.InstalledOnly = InstalledToggle.IsChecked == true; LibraryFilter.Raise(); }
    void Search_TextChanged(object s, TextChangedEventArgs e) { LibraryFilter.Search = SearchBox.Text.Trim(); LibraryFilter.Raise(); }

    void List_ItemClick(object s, ItemClickEventArgs e)
    {
        var row = (SidebarRow)e.ClickedItem;
        if (row.Vm != null) { Nav.Game(row.Vm.Id); return; }
        if (!_collapsed.Remove(row.Key)) _collapsed.Add(row.Key);
        Rebuild();
    }

    void List_ContainerContentChanging(ListViewBase s, ContainerContentChangingEventArgs e)
    {
        if (e.InRecycleQueue || e.Item is not SidebarRow r) return;
        // The full list holds each game once, so its rows carry the plain id.
        var id = r.Vm == null ? "SidebarSection_" + r.Key : r.Key.StartsWith("all/") ? "SidebarGame_" + r.Vm.Id : "SidebarGame_" + r.Vm.Id + "_" + r.Key.Split('/')[0];
        AutomationProperties.SetAutomationId(e.ItemContainer, id);
        AutomationProperties.SetName(e.ItemContainer, r.Vm?.SidebarText ?? $"{r.Title}, {r.Count}, {(r.Collapsed ? "collapsed" : "expanded")}");
    }

    void List_ContextRequested(UIElement s, ContextRequestedEventArgs e)
    {
        if (e.OriginalSource is not FrameworkElement f) return;
        var row = f.DataContext as SidebarRow ?? (f as ContentControl)?.Content as SidebarRow;
        if (row?.Vm is { } g) { GameActions.ShowMenu(g, f, e); return; }
        if (row?.Key.StartsWith("c:") != true) return;
        e.Handled = true;
        var name = row.Key[2..];
        var remove = new MenuFlyoutItem { Text = "Delete collection" };
        remove.Click += (_, _) => Svc.Library.DeleteCollection(name);
        new MenuFlyout { Items = { remove } }.ShowAt(f);
    }

    void Advanced_Click(object s, RoutedEventArgs e)
    {
        var p = new StackPanel { Width = 240, Spacing = 2 };
        void Head(string t) => p.Children.Add(new TextBlock { Text = t.ToUpperInvariant(), Style = Ui.Style("Caps"), Margin = new(0, 8, 0, 2) });
        void Check(string text, bool on, Action<bool> set)
        {
            var c = new CheckBox { Content = text, IsChecked = on, MinHeight = 28, Padding = new(8, 3, 0, 0) };
            c.Click += (_, _) => { set(c.IsChecked == true); LibraryFilter.Raise(); };
            p.Children.Add(c);
        }
        Head("Play state");
        Check("Not played yet", LibraryFilter.UnplayedOnly, v => LibraryFilter.UnplayedOnly = v);
        Check("Has cloud saves", LibraryFilter.CloudOnly, v => LibraryFilter.CloudOnly = v);
        var inputs = GameStore.Owned.SelectMany(g => g.Game.Input).Distinct().ToList();
        if (inputs.Count > 0) Head("Controls");
        foreach (var i in inputs) Check(i == "gamepad" ? "Controller" : char.ToUpper(i[0]) + i[1..], LibraryFilter.Inputs.Contains(i), v => { if (v) LibraryFilter.Inputs.Add(i); else LibraryFilter.Inputs.Remove(i); });
        var genres = GameStore.Owned.SelectMany(g => g.Game.Genres).Distinct().Order().Take(14).ToList();
        if (genres.Count > 0) Head("Genre");
        foreach (var g in genres) Check(g, LibraryFilter.Genres.Contains(g), v => { if (v) LibraryFilter.Genres.Add(g); else LibraryFilter.Genres.Remove(g); });
        var clear = new Button { Content = "Clear filters", Style = Ui.Style("QuietButton"), Margin = new(0, 10, 0, 0), HorizontalAlignment = HorizontalAlignment.Stretch };
        p.Children.Add(clear);
        var f = new Flyout { Content = p, Placement = Microsoft.UI.Xaml.Controls.Primitives.FlyoutPlacementMode.RightEdgeAlignedTop };
        clear.Click += (_, _) => { LibraryFilter.ClearAdvanced(); LibraryFilter.Raise(); f.Hide(); };
        f.ShowAt(AdvancedButton);
    }

    // Resize

    bool _drag;
    void Handle_PointerPressed(object s, PointerRoutedEventArgs e) => _drag = Handle.CapturePointer(e.Pointer);
    void Handle_PointerMoved(object s, PointerRoutedEventArgs e) { if (_drag) Root.Width = Math.Clamp(e.GetCurrentPoint(Root).Position.X, 250, 290); }
    void Handle_PointerReleased(object s, PointerRoutedEventArgs e)
    {
        if (!_drag) return;
        _drag = false;
        Handle.ReleasePointerCapture(e.Pointer);
        Svc.Settings.Update(x => x.SidebarWidth = Root.Width);
    }
}
