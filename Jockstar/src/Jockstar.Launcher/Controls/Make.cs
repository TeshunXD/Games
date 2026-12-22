using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;

namespace Jockstar.Launcher.Controls;

/// <summary>Small builders for views that depend on data.</summary>
static class Make
{
    public static TextBlock Text(string text, string style = "Body", bool wrap = false, string? brush = null)
    {
        var t = new TextBlock { Text = text, Style = Ui.Style(style) };
        if (wrap) { t.TextWrapping = TextWrapping.Wrap; t.TextTrimming = TextTrimming.None; }
        if (brush != null) t.Foreground = Ui.Brush(brush);
        return t;
    }

    public static FontIcon Icon(string glyph, double size = 16, string? brush = null)
    {
        var i = new FontIcon { Glyph = glyph, Style = Ui.Style("Icon"), FontSize = size };
        if (brush != null) i.Foreground = Ui.Brush(brush);
        return i;
    }

    public static Button Button(string text, string id, Action run, string style = "QuietButton")
    {
        var b = new Button { Content = text, Style = Ui.Style(style) };
        AutomationProperties.SetAutomationId(b, id);
        b.Click += (_, _) => run();
        return b;
    }

    public static Button AsyncButton(string text, string id, Func<Task> run, string style = "QuietButton")
    {
        var b = new Button { Content = text, Style = Ui.Style(style) };
        AutomationProperties.SetAutomationId(b, id);
        b.Click += async (_, _) => { b.IsEnabled = false; await run(); b.IsEnabled = true; };
        return b;
    }

    public static Button Click(UIElement content, string name, string? id, Action run)
    {
        var b = new Button { Content = content, Style = Ui.Style("BareButton"), HorizontalAlignment = HorizontalAlignment.Stretch, VerticalAlignment = VerticalAlignment.Stretch };
        AutomationProperties.SetName(b, name);
        if (id != null) AutomationProperties.SetAutomationId(b, id);
        b.Click += (_, _) => run();
        return b;
    }

    /// <summary>Items side by side. Negative width means a share of the free space.</summary>
    public static Grid Columns(double gap, params (double Width, UIElement Item)[] items)
    {
        var g = new Grid { ColumnSpacing = gap };
        for (var i = 0; i < items.Length; i++)
        {
            var w = items[i].Width;
            g.ColumnDefinitions.Add(new() { Width = w == 0 ? GridLength.Auto : w < 0 ? new(-w, GridUnitType.Star) : new(w) });
            Grid.SetColumn((FrameworkElement)items[i].Item, i);
            g.Children.Add(items[i].Item);
        }
        return g;
    }

    public static StackPanel Stack(double gap, params UIElement[] items)
    {
        var s = new StackPanel { Spacing = gap };
        foreach (var i in items) s.Children.Add(i);
        return s;
    }

    public static StackPanel Row(double gap, params UIElement[] items)
    {
        var s = Stack(gap, items);
        s.Orientation = Orientation.Horizontal;
        return s;
    }

    public static T Center<T>(T e) where T : FrameworkElement { e.VerticalAlignment = VerticalAlignment.Center; return e; }

    /// <summary>Loading ring, or a message with an optional retry button.</summary>
    public static FrameworkElement Loading() => new ProgressRing { IsActive = true, Width = 28, Height = 28, Foreground = Ui.Brush("AccentBrush"), Margin = new(32), HorizontalAlignment = HorizontalAlignment.Center };

    public static FrameworkElement Problem(string text, Action? retry)
    {
        var s = Stack(12, Icon("\uE783", 22, "Text3Brush"), Text(text, "Body2", true));
        s.MaxWidth = 420;
        s.Margin = new(24);
        s.HorizontalAlignment = HorizontalAlignment.Center;
        ((TextBlock)s.Children[1]).TextAlignment = TextAlignment.Center;
        if (retry != null) { var b = Button("Try again", "Retry", retry); b.HorizontalAlignment = HorizontalAlignment.Center; s.Children.Add(b); }
        return s;
    }

    public static ProgressBar Bar(double percent, string brush = "InstallBrush", double height = 6) => new()
    {
        Value = percent, Style = Ui.Style("ThinBar"), Height = height, MinHeight = height, Foreground = Ui.Brush(brush)
    };

    /// <summary>Text with "# " headings and "- " list lines.</summary>
    public static IEnumerable<FrameworkElement> Article(string text, string style = "Body")
    {
        foreach (var raw in text.Split('\n'))
        {
            var line = raw.TrimEnd();
            if (line.Length == 0) continue;
            if (line.StartsWith('#'))
            {
                var h = Text(line.TrimStart('#', ' '), "Section", true);
                h.Margin = new(0, 8, 0, 0);
                yield return h;
            }
            else if (line.StartsWith("- "))
            {
                var row = Columns(10, (0, new Microsoft.UI.Xaml.Shapes.Ellipse { Width = 5, Height = 5, Fill = Ui.Brush("AccentBrush"), VerticalAlignment = VerticalAlignment.Top, Margin = new(4, 9, 0, 0) }), (-1, Text(line[2..], style, true)));
                row.Margin = new(0, -6, 0, 0);
                yield return row;
            }
            else
            {
                var p = Text(line, style, true);
                p.LineHeight = 22;
                yield return p;
            }
        }
    }
}
