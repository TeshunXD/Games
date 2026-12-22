using Jockstar.Core;
using Jockstar.Launcher.Controls;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Pages;

public sealed partial class NewsPage : UserControl, IPage
{
    List<NewsItem> _items = [];
    string? _open;

    public NewsPage() => InitializeComponent();

    public async void Open(string? arg)
    {
        Article.Children.Clear();
        Article.Children.Add(Make.Loading());
        try { _items = [.. (await Svc.Library.GetNewsAsync()).OrderByDescending(n => n.News.PublishedAt)]; }
        catch (Exception e)
        {
            Article.Children.Clear();
            Article.Children.Add(Make.Problem(Ui.Message(e), () => Open(arg)));
            return;
        }
        if ((_items.FirstOrDefault(n => n.News.Id == arg) ?? _items.FirstOrDefault()) is { } first) Show(first);
        else
        {
            Article.Children.Clear();
            Article.Children.Add(Make.Problem("There is no news yet.", null));
        }
    }

    void Show(NewsItem item)
    {
        var n = item.News;
        _open = n.Id;
        if (!item.Read)
        {
            App.Window.NewsRead(n.Id);
            _items = [.. _items.Select(i => i.News.Id == n.Id ? i with { Read = true } : i)];
        }
        BuildList();
        var game = GameStore.Find(n.GameId);
        Article.Children.Clear();
        if ((n.Art ?? game?.Hero) is { } art) Article.Children.Add(new ArtImage { Kind = "wide-plain", DecodeWidth = 1000, Height = 340, Stretch = Microsoft.UI.Xaml.Media.Stretch.UniformToFill, Url = art, Title = game?.Title ?? "Jockstar" });
        Article.Children.Add(Make.Text($"{(n.Kind == "patch" ? "UPDATE NOTES" : "NEWS")}   {Fmt.Date(n.PublishedAt)}", "Caps", brush: "AccentBrush"));
        Article.Children.Add(Make.Text(n.Title, "PageTitle", true));
        if (n.Summary.Length > 0) Article.Children.Add(Make.Text(n.Summary, "ShelfTitle", true, "Text2Brush"));
        // Plain text body. Lines that start with "- " become bullets and "# " a heading.
        foreach (var line in n.Body.Replace("\r", "").Split('\n'))
        {
            if (line.Trim().Length == 0) continue;
            if (line.StartsWith('#')) { var h = Make.Text(line.TrimStart('#', ' '), "Section", true); h.Margin = new(0, 8, 0, 0); Article.Children.Add(h); }
            else if (line.StartsWith("- "))
            {
                var row = Make.Columns(10, (0, new Microsoft.UI.Xaml.Shapes.Ellipse { Width = 5, Height = 5, Fill = Ui.Brush("AccentBrush"), VerticalAlignment = VerticalAlignment.Top, Margin = new(4, 9, 0, 0) }), (-1, Make.Text(line[2..], "Body", true)));
                row.Margin = new(0, -6, 0, 0);
                Article.Children.Add(row);
            }
            else { var p = Make.Text(line, "Body", true); p.LineHeight = 22; Article.Children.Add(p); }
        }
        if (game != null)
        {
            var b = Make.Button("Open " + game.Title, "NewsOpenGame", () => Nav.Game(game.Id));
            b.HorizontalAlignment = HorizontalAlignment.Left;
            b.Margin = new(0, 8, 0, 0);
            Article.Children.Add(b);
        }
        Scroller.ChangeView(null, 0, null, true);
    }

    void BuildList()
    {
        List.Children.Clear();
        foreach (var i in _items)
        {
            var title = Make.Text(i.News.Title, "Body", true, i.Read ? "Text2Brush" : "TextBrush");
            title.MaxLines = 2;
            var row = Make.Columns(10, (6, new Microsoft.UI.Xaml.Shapes.Ellipse { Width = 6, Height = 6, Fill = Ui.Brush("InstallBrush"), Opacity = i.Read ? 0 : 1, VerticalAlignment = VerticalAlignment.Top, Margin = new(0, 7, 0, 0) }),
                (-1, Make.Stack(2, title, Make.Text($"{GameStore.Find(i.News.GameId)?.Title ?? "Jockstar"}, {Fmt.Day(i.News.PublishedAt)}", "Tiny"))));
            row.Padding = new(10, 9, 12, 10);
            var b = Make.Click(row, i.News.Title, "NewsItem_" + i.News.Id, () => Show(i));
            if (i.News.Id == _open) b.Background = Ui.Brush("SelectedBrush");
            List.Children.Add(b);
        }
    }
}
