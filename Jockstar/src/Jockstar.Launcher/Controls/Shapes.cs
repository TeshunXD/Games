using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Markup;
using Microsoft.UI.Xaml.Media;
using Windows.UI;
using ShapePath = Microsoft.UI.Xaml.Shapes.Path;

namespace Jockstar.Launcher.Controls;

/// <summary>Jockstar vector shapes used from code.</summary>
static class Shapes
{
    public const string StarData = "M32 0L39 23L64 32L39 41L32 64L25 41L0 32L25 23Z";
    public const string TrophyData = "M6 2H18V4H22V8C22 11 20 13 17.4 13.3C16.5 15 15 16.2 13 16.7V19H17V22H7V19H11V16.7C9 16.2 7.5 15 6.6 13.3C4 13 2 11 2 8V4H6ZM6 6H4V8C4 9.5 4.8 10.6 6 11.1ZM18 6V11.1C19.2 10.6 20 9.5 20 8V6Z";

    public static Geometry Geo(string data) => (Geometry)XamlBindingHelper.ConvertValue(typeof(Geometry), data);
    public static ShapePath Path(string data, Brush fill) => new() { Data = Geo(data), Fill = fill };
    public static ShapePath Path(string data, string hex) => Path(data, new SolidColorBrush(Theme.Hex(hex)));
    public static ShapePath Star(Brush fill) => Path(StarData, fill);
    public static LinearGradientBrush Vertical(Color top, Color bottom) => new()
    {
        StartPoint = new(0, 0), EndPoint = new(0, 1), GradientStops = { new() { Color = top, Offset = 0 }, new() { Color = bottom, Offset = 1 } }
    };
}

/// <summary>Trophy icon that follows the text colour of its place.</summary>
public sealed partial class TrophyIcon : Grid
{
    readonly ShapePath _p = Shapes.Path(Shapes.TrophyData, Ui.Brush("Text2Brush"));
    public TrophyIcon() { Children.Add(new Viewbox { Child = new Grid { Width = 24, Height = 24, Children = { _p } } }); Width = Height = 16; }
    public Brush Fill { get => _p.Fill; set => _p.Fill = value; }
}

/// <summary>The JOCKSTAR wordmark from assets/wordmark.svg.</summary>
public sealed partial class Wordmark : Grid
{
    public Wordmark()
    {
        static ShapePath Letter(string d, string brush) => new() { Data = Shapes.Geo(d), Stroke = Ui.Brush(brush), StrokeThickness = 11, StrokeLineJoin = PenLineJoin.Miter };
        Children.Add(new Viewbox { Stretch = Stretch.Uniform, Child = new Grid
        {
            Width = 560, Height = 72,
            Children =
            {
                Letter("M50 8V50L38 62H20L8 50V42M84 12H112L122 22V50L112 62H84L74 50V22ZM192 24V22L182 12H156L146 22V50L156 62H182L192 50V48M220 6V68M262 8L226 37L264 66", "TextBrush"),
                Letter("M332 24V22L322 12H298L288 22V28L298 37H322L332 46V52L322 62H298L288 52V50M350 12H402M376 12V68M412 68L436 12H440L464 68M422 49H454M488 68V12H520L530 22V32L520 42H488M512 42L532 68", "GoldBrush")
            }
        } });
        Microsoft.UI.Xaml.Automation.AutomationProperties.SetName(this, "Jockstar");
    }
}
