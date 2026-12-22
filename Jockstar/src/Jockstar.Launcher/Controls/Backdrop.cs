using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;
using Microsoft.UI.Xaml.Shapes;
using Windows.Foundation;
using Windows.UI;

namespace Jockstar.Launcher.Controls;

/// <summary>Built-in profile backgrounds. Each one is a drawn scene that fills any size.</summary>
public sealed partial class Backdrop : Grid
{
    public static readonly string[] Ids = ["bg-01", "bg-02", "bg-03", "bg-04", "bg-05", "bg-06"];
    public static readonly string[] Names = ["Dusk ridge", "Night harbor", "Pine valley", "City rain", "Red canyon", "Far orbit"];
    const double W = 1600, H = 900;

    readonly Viewbox _view = new() { Stretch = Stretch.UniformToFill, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center };
    string? _id = "";

    public Backdrop()
    {
        Children.Add(_view);
        SizeChanged += (_, e) => Clip = new RectangleGeometry { Rect = new(0, 0, e.NewSize.Width, e.NewSize.Height) };
        Id = null;
    }

    public string? Id
    {
        get => _id;
        set { if (_id == value) return; _id = value; _view.Child = Build(Math.Max(0, Array.IndexOf(Ids, value))); }
    }

    static Canvas Build(int i)
    {
        var c = new Canvas { Width = W, Height = H };
        var r = new Random(41 + i * 7);
        switch (i)
        {
            case 0:
                Sky(c, "#2A2440", "#8A4B4A", "#D98A55");
                Disc(c, 1140, 470, 74, "#FFE0A8", 0.95); Disc(c, 1140, 470, 150, "#FFD9A0", 0.18);
                Ridge(c, r, 560, 90, 9, "#7C4A55"); Ridge(c, r, 640, 100, 8, "#553649"); Ridge(c, r, 730, 90, 7, "#33253A"); Ridge(c, r, 820, 60, 6, "#1A1523");
                break;
            case 1:
                Sky(c, "#0C1626", "#1B3551", "#3B6479");
                Stars(c, r, 110, 380); Disc(c, 420, 210, 58, "#EAF2F5", 0.95); Disc(c, 420, 210, 130, "#BFD8E4", 0.12);
                Ridge(c, r, 545, 40, 7, "#1D3A50"); Box(c, 0, 560, W, 340, "#12283A");
                for (var k = 0; k < 46; k++) Box(c, 420 + (r.NextDouble() - 0.5) * (40 + k * 7), 566 + k * 7, 30 + r.NextDouble() * 60, 2, "#BFD8E4", 0.35 - k * 0.006);
                Ship(c, 1080, 560); Ship(c, 220, 590, 0.55);
                Wave(c, r, 690, "#0D1F2F"); Wave(c, r, 780, "#081521");
                break;
            case 2:
                Sky(c, "#16302F", "#3F6A5E", "#A9BFA0");
                Disc(c, 1180, 300, 60, "#F4F0D0", 0.8);
                Ridge(c, r, 470, 90, 8, "#5F8574"); Trees(c, r, 600, 46, "#3E6456", 60); Trees(c, r, 690, 30, "#264539", 96); Trees(c, r, 830, 18, "#12261F", 170);
                break;
            case 3:
                Sky(c, "#121726", "#2B3050", "#6A4C6B");
                Skyline(c, r, 640, 260, "#33365A", 0.25); Skyline(c, r, 740, 330, "#212440", 0.5); Skyline(c, r, 900, 330, "#121427", 0.75);
                for (var k = 0; k < 130; k++) { double x = r.NextDouble() * W, y = r.NextDouble() * H; Line(c, x, y, x - 7, y + 34, "#C8CFEF", 0.10); }
                break;
            case 4:
                Sky(c, "#5A1F22", "#B4492D", "#F0A44E");
                Disc(c, 520, 420, 120, "#FFE1A0", 0.9);
                Mesa(c, r, 620, 170, "#A2452F"); Mesa(c, r, 730, 240, "#6B2824"); Mesa(c, r, 880, 200, "#351416");
                break;
            default:
                Sky(c, "#070911", "#10162B", "#24214A");
                Stars(c, r, 340, 900);
                Disc(c, 1230, 760, 420, "#3B4F86", 1); Disc(c, 1270, 800, 400, "#1A2447", 0.85);
                c.Children.Add(new Ellipse { Width = 1240, Height = 180, Stroke = new SolidColorBrush(Theme.Alpha(Theme.Hex("#C9A86A"), 0.45)), StrokeThickness = 9, RenderTransform = new CompositeTransform { Rotation = -14, TranslateX = 610, TranslateY = 820 } });
                Disc(c, 330, 240, 46, "#C08A66", 1); Disc(c, 344, 250, 42, "#6B4640", 0.8);
                break;
        }
        return c;
    }

    static SolidColorBrush B(string hex, double a = 1) => new(Theme.Alpha(Theme.Hex(hex), a));

    static void Sky(Canvas c, string a, string b, string d) => c.Children.Add(new Rectangle
    {
        Width = W, Height = H, Fill = new LinearGradientBrush { StartPoint = new(0, 0), EndPoint = new(0, 1), GradientStops = { new() { Color = Theme.Hex(a) }, new() { Color = Theme.Hex(b), Offset = 0.5 }, new() { Color = Theme.Hex(d), Offset = 0.85 } } }
    });

    static void Box(Canvas c, double x, double y, double w, double h, string hex, double a = 1)
    {
        var e = new Rectangle { Width = w, Height = h, Fill = B(hex, a) };
        Canvas.SetLeft(e, x); Canvas.SetTop(e, y); c.Children.Add(e);
    }

    static void Disc(Canvas c, double x, double y, double rad, string hex, double a)
    {
        var e = new Ellipse { Width = rad * 2, Height = rad * 2, Fill = B(hex, a) };
        Canvas.SetLeft(e, x - rad); Canvas.SetTop(e, y - rad); c.Children.Add(e);
    }

    static void Line(Canvas c, double x1, double y1, double x2, double y2, string hex, double a) =>
        c.Children.Add(new Line { X1 = x1, Y1 = y1, X2 = x2, Y2 = y2, Stroke = B(hex, a), StrokeThickness = 1.5 });

    static void Stars(Canvas c, Random r, int n, double depth)
    {
        for (var k = 0; k < n; k++) Disc(c, r.NextDouble() * W, r.NextDouble() * depth, 0.7 + r.NextDouble() * r.NextDouble() * 2, "#EAF0FF", 0.25 + r.NextDouble() * 0.7);
    }

    static void Fill(Canvas c, PointCollection p, string hex) => c.Children.Add(new Polygon
    {
        Points = p, Fill = Shapes.Vertical(Theme.Mix(Theme.Hex(hex), Color.FromArgb(255, 255, 255, 255), 0.06), Theme.Mix(Theme.Hex(hex), Color.FromArgb(255, 0, 0, 0), 0.25))
    });

    static void Ridge(Canvas c, Random r, double y, double amp, int peaks, string hex)
    {
        var p = new PointCollection { new Point(-10, H + 10) };
        var step = W / (peaks * 4);
        double phase = r.NextDouble() * 6, second = r.NextDouble() * 6;
        for (var x = -10.0; x <= W + step; x += step)
        {
            var t = x / W * peaks;
            var peak = Math.Abs((t + phase) % 2 - 1);
            p.Add(new Point(x, y - amp * (peak - 0.4) - amp * 0.35 * Math.Sin(t * 1.7 + second) - r.NextDouble() * amp * 0.22));
        }
        p.Add(new Point(W + 10, H + 10));
        Fill(c, p, hex);
    }

    static void Trees(Canvas c, Random r, double y, int n, string hex, double h)
    {
        var p = new PointCollection { new Point(-10, H + 10), new Point(-10, y) };
        var w = (W + 40) / n;
        for (var k = 0; k < n; k++)
        {
            double x = -20 + k * w, t = h * (0.65 + r.NextDouble() * 0.6), mid = x + w * 0.5, b = y + r.NextDouble() * 12;
            p.Add(new Point(x, b)); p.Add(new Point(mid - w * 0.22, b - t * 0.38)); p.Add(new Point(mid - w * 0.34, b - t * 0.38));
            p.Add(new Point(mid - w * 0.13, b - t * 0.7)); p.Add(new Point(mid - w * 0.22, b - t * 0.7)); p.Add(new Point(mid, b - t));
            p.Add(new Point(mid + w * 0.22, b - t * 0.7)); p.Add(new Point(mid + w * 0.13, b - t * 0.7)); p.Add(new Point(mid + w * 0.34, b - t * 0.38)); p.Add(new Point(mid + w * 0.22, b - t * 0.38));
        }
        p.Add(new Point(W + 20, y)); p.Add(new Point(W + 20, H + 10));
        Fill(c, p, hex);
    }

    static void Skyline(Canvas c, Random r, double y, double h, string hex, double lit)
    {
        for (var x = -20.0; x < W;)
        {
            double w = 46 + r.NextDouble() * 80, t = h * (0.3 + r.NextDouble() * r.NextDouble());
            Box(c, x, y - t, w, t + 200, hex);
            if (r.NextDouble() < 0.3) Box(c, x + w / 2, y - t - 34, 2.5, 34, hex);
            for (var wy = y - t + 12; wy < y + 10; wy += 15)
                for (var wx = x + 8; wx < x + w - 9; wx += 13)
                    if (r.NextDouble() < 0.16 * lit) Box(c, wx, wy, 5, 7, r.NextDouble() < 0.7 ? "#FFCF7A" : "#A9C8FF", 0.55);
            x += w + 2;
        }
    }

    static void Mesa(Canvas c, Random r, double y, double h, string hex)
    {
        var p = new PointCollection { new Point(-10, H + 10) };
        for (var x = -40.0; x < W + 40;)
        {
            double gap = 70 + r.NextDouble() * 170, w = 90 + r.NextDouble() * 210, t = h * (0.4 + r.NextDouble() * 0.6);
            p.Add(new Point(x, y + r.NextDouble() * 14)); x += gap;
            p.Add(new Point(x, y)); p.Add(new Point(x + 26, y - t * 0.5)); p.Add(new Point(x + 34, y - t));
            p.Add(new Point(x + 34 + w * 0.6, y - t - 6)); p.Add(new Point(x + 40 + w * 0.6, y - t * 0.8)); p.Add(new Point(x + 34 + w, y - t * 0.8)); p.Add(new Point(x + 44 + w, y - t * 0.45));
            x += 74 + w;
        }
        p.Add(new Point(W + 200, y)); p.Add(new Point(W + 200, H + 10));
        Fill(c, p, hex);
    }

    static void Wave(Canvas c, Random r, double y, string hex)
    {
        var p = new PointCollection { new Point(-10, H + 10) };
        var ph = r.NextDouble() * 6;
        for (var x = -10.0; x <= W + 10; x += 12) p.Add(new Point(x, y + Math.Sin(x / 74 + ph) * 9 + Math.Sin(x / 31 + ph * 2) * 4));
        p.Add(new Point(W + 10, H + 10));
        Fill(c, p, hex);
    }

    static void Ship(Canvas c, double x, double y, double s = 1)
    {
        var p = Shapes.Path("M0 60L16 84H132L150 58L120 66H20ZM40 62V8H43V62ZM46 12C70 20 74 40 70 56H46ZM38 16C22 26 16 42 14 56H38ZM88 62V0H91V62ZM94 6C120 18 126 38 122 56H94ZM86 10C76 22 74 40 76 56H86ZM43 6L56 11L43 14ZM91 -4L104 1L91 4Z", "#091420");
        p.RenderTransform = new CompositeTransform { ScaleX = s, ScaleY = s, TranslateX = x, TranslateY = y - 78 * s };
        c.Children.Add(p);
    }
}
