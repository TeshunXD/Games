using Jockstar.Core;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Controls;

/// <summary>News entry: day, picture, headline, and the game it belongs to.</summary>
public sealed partial class NewsCard : Button
{
    public NewsCard(NewsItem item, double width = 280)
    {
        var (n, read) = (item.News, item.Read);
        var game = GameStore.Find(n.GameId);
        Style = Ui.Style("BareButton");
        VerticalAlignment = VerticalAlignment.Top;
        Width = width;
        var p = new StackPanel { Spacing = 5 };
        var top = new Grid();
        top.Children.Add(new TextBlock { Text = Fmt.Day(n.PublishedAt), Style = Ui.Style("Tiny") });
        if (n.Kind == "patch") top.Children.Add(new TextBlock { Text = "Update notes", Style = Ui.Style("Tiny"), HorizontalAlignment = HorizontalAlignment.Right });
        p.Children.Add(top);
        var art = new Grid { Height = width * 9 / 16 };
        art.Children.Add(new ArtImage { Kind = "wide", DecodeWidth = 480, Stretch = Microsoft.UI.Xaml.Media.Stretch.UniformToFill, Title = game?.Title ?? "Jockstar", Url = n.Art ?? game?.Landscape });
        if (!read)
            art.Children.Add(new Border
            {
                Background = Ui.Brush("InstallBrush"), CornerRadius = new(2), Padding = new(6, 1, 6, 2), Margin = new(8), HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Bottom,
                Child = new TextBlock { Text = "NEW", FontSize = 10.5, FontWeight = Microsoft.UI.Text.FontWeights.Bold, Foreground = Ui.Brush("OnAccentBrush") }
            });
        p.Children.Add(art);
        p.Children.Add(new TextBlock { Text = n.Title, Style = Ui.Style("Body"), TextWrapping = TextWrapping.Wrap, MaxLines = 2, LineHeight = 18, Foreground = Ui.Brush(read ? "Text2Brush" : "TextBrush") });
        var chip = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 0 };
        chip.Children.Add(game != null ? new ArtImage { Kind = "icon", DecodeWidth = 32, Width = 20, Height = 20, Title = game.Title, Url = game.Icon }
            : new Border { Width = 20, Height = 20, Background = Ui.Brush("InsetBrush"), Child = new Viewbox { Margin = new(4), Child = Shapes.Star(Ui.Brush("GoldBrush")) } });
        chip.Children.Add(new Border { Background = Ui.Brush("ElevatedBrush"), Height = 20, Padding = new(6, 0, 8, 0), Child = new TextBlock { Text = game?.Title ?? "Jockstar", Style = Ui.Style("Small"), FontSize = 12.5, VerticalAlignment = VerticalAlignment.Center } });
        p.Children.Add(chip);
        Content = p;
        AutomationProperties.SetName(this, $"{n.Title}, {game?.Title ?? "Jockstar"}, {Fmt.Day(n.PublishedAt)}{(read ? "" : ", new")}");
        AutomationProperties.SetAutomationId(this, "News_" + n.Id);
        Click += (_, _) => Nav.To("news:" + n.Id);
    }
}
