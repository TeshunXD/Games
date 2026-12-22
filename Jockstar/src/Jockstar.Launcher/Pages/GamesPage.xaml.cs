using Jockstar.Launcher.Controls;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Pages;

/// <summary>Every published game, with claim and install.</summary>
public sealed partial class GamesPage : UserControl, IPage
{
    GameVm? _feature;
    string _key = "";
    bool _loading;

    public GamesPage()
    {
        InitializeComponent();
        Scroller.SizeChanged += (_, e) => Column.Width = Math.Min(Column.MaxWidth, e.NewSize.Width);
        Loaded += (_, _) => { GameStore.Changed += Rebuild; Rebuild(); };
        Unloaded += (_, _) => GameStore.Changed -= Rebuild;
    }

    public async void Open(string? arg)
    {
        Rebuild();
        if (GameStore.All.Count > 0) return;
        await Load();
    }

    async Task Load()
    {
        _loading = true;
        State.Content = Make.Loading();
        string? problem = null;
        try { await Svc.Library.RefreshAsync(); }
        catch (Exception e) { problem = Ui.Message(e); }
        _loading = false;
        Rebuild();
        if (GameStore.All.Count == 0) State.Content = Make.Problem(problem ?? "No games are published yet.", () => _ = Load());
    }

    void Rebuild()
    {
        var q = SearchBox.Text.Trim();
        var all = GameStore.All.OrderBy(g => g.Game.Status == "comingSoon").ThenByDescending(g => g.Game.ReleaseDate).ToList();
        if (!_loading && all.Count > 0) State.Content = null;
        SearchBox.Visibility = Ui.Show(all.Count > 6);
        _feature = all.FirstOrDefault();
        Feature.Visibility = Ui.Show(_feature != null && q.Length == 0);
        if (_feature is { } f)
        {
            FeatureArt.Title = f.Title;
            FeatureArt.Url = f.Hero;
            FeatureNote.Text = f.Game.Status switch { "comingSoon" => "COMING SOON", "beta" => "IN BETA", _ => f.Game.ReleaseDate > DateTimeOffset.UtcNow.AddDays(-45) ? "NEW RELEASE" : "FEATURED" };
            FeatureTitle.Text = f.Title;
            FeatureText.Text = f.Game.Tagline;
            FeatureMeta.Text = CatalogRow.Meta(f);
            AutomationProperties.SetName(Feature, f.Title);
            AutomationProperties.SetAutomationId(Feature, "FeaturedGame");
        }
        var list = all.Where(g => q.Length == 0 || g.Title.Contains(q, StringComparison.CurrentCultureIgnoreCase)).ToList();
        var key = string.Join('|', list.Select(g => g.Id));
        if (key != _key) { _key = key; Rows.ItemsSource = list; }
        if (list.Count == 0 && all.Count > 0) State.Content = Make.Text("No game has that name.", "Body2");
    }

    void Feature_Click(object s, RoutedEventArgs e) { if (_feature != null) Nav.Game(_feature.Id); }
    void Search_TextChanged(object s, TextChangedEventArgs e) => Rebuild();
}
