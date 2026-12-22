using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;
using Microsoft.UI.Xaml.Shapes;

namespace Jockstar.Launcher.Controls;

/// <summary>Network speed for the last two minutes, one point for each second.</summary>
public sealed partial class SpeedGraph : Canvas
{
    const int Samples = 120;
    readonly Polygon _area = new() { Fill = Shapes.Vertical(Theme.Alpha(Theme.Hex("#409CFF"), 0.38), Theme.Alpha(Theme.Hex("#409CFF"), 0.04)) };
    readonly Polyline _line = new() { Stroke = Ui.Brush("InstallBrush"), StrokeThickness = 1.5, StrokeLineJoin = PenLineJoin.Round };
    readonly Line[] _grid = [.. Enumerable.Range(0, 3).Select(_ => new Line { Stroke = Ui.Brush("LineBrush"), StrokeThickness = 1, Opacity = 0.7 })];
    IReadOnlyList<double> _values = [];

    public SpeedGraph()
    {
        foreach (var l in _grid) Children.Add(l);
        Children.Add(_area);
        Children.Add(_line);
        SizeChanged += (_, _) => Draw();
    }

    public void Set(IReadOnlyList<double> values) { _values = values; Draw(); }

    void Draw()
    {
        double w = ActualWidth, h = ActualHeight;
        if (w < 1 || h < 1) return;
        for (var i = 0; i < 3; i++) (_grid[i].X1, _grid[i].X2, _grid[i].Y1, _grid[i].Y2) = (0, w, h * (i + 1) / 4, h * (i + 1) / 4);
        var max = Math.Max(1024 * 64, _values.Count > 0 ? _values.Max() * 1.15 : 0);
        var area = new PointCollection();
        var line = new PointCollection();
        var start = Samples - Math.Min(Samples, _values.Count);
        for (var i = 0; i < _values.Count && i < Samples; i++)
        {
            var p = new Windows.Foundation.Point((start + i) * w / (Samples - 1), h - 1 - _values[_values.Count - Math.Min(Samples, _values.Count) + i] / max * (h - 2));
            if (i == 0) area.Add(new(p.X, h));
            line.Add(p); area.Add(p);
        }
        if (line.Count > 0) area.Add(new(w, h));
        _line.Points = line;
        _area.Points = area;
    }
}
