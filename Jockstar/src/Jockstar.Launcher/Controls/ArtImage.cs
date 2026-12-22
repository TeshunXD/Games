using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;
using Microsoft.UI.Xaml.Media.Imaging;
using Windows.UI;

namespace Jockstar.Launcher.Controls;

/// <summary>
/// Shows art from the server through the local cache. Until it is there, or when a game has none,
/// a cover drawn from the title takes its place.
/// </summary>
public sealed partial class ArtImage : Grid
{
    static readonly Dictionary<string, WeakReference<ImageSource>> Cache = [];

    readonly Image _image = new() { Opacity = 0, OpacityTransition = new ScalarTransition { Duration = TimeSpan.FromMilliseconds(160) } };
    Grid? _fallback;
    TextBlock? _name;
    string? _url, _title;
    int _version;
    bool _loaded;

    public ArtImage()
    {
        Children.Add(_image);
        Loaded += (_, _) => { _loaded = true; Refresh(); };
        Unloaded += (_, _) => _loaded = false;
        SizeChanged += (_, e) =>
        {
            Clip = new RectangleGeometry { Rect = new(0, 0, e.NewSize.Width, e.NewSize.Height) };
            FitName();
        };
    }

    public string? Url { get => _url; set { if (_url == value && _image.Source != null) return; _url = value; Refresh(); } }
    public string? Title { get => _title; set { if (_title == value) return; _title = value; DropFallback(); Refresh(); } }
    public double DecodeWidth { get; set; } = 300;
    public Stretch Stretch { get => _image.Stretch; set => _image.Stretch = value; }
    public HorizontalAlignment Align { get => _image.HorizontalAlignment; set => _image.HorizontalAlignment = value; }
    /// <summary>cover | wide | icon | blur | plain</summary>
    public string Kind { get; set; } = "cover";

    async void Refresh()
    {
        if (!_loaded) return;
        var version = ++_version;
        var url = _url;
        if (url != null && Cache.TryGetValue(Key(url), out var hit) && hit.TryGetTarget(out var cached)) { Show(cached); return; }
        _image.Source = null;
        _image.Opacity = 0;
        ShowFallback();
        if (url == null) return;
        string? path = null;
        try { path = await Svc.Library.GetArtAsync(url); }
        catch (Exception e) when (e is not OutOfMemoryException) { Log.Write("art", e); }
        if (version != _version || path == null) return;
        ImageSource source = path.EndsWith(".svg", StringComparison.OrdinalIgnoreCase)
            ? new SvgImageSource(new Uri(path)) { RasterizePixelWidth = Kind == "icon" ? 128 : DecodeWidth }
            : new BitmapImage { DecodePixelType = DecodePixelType.Logical, DecodePixelWidth = Kind == "blur" ? 20 : (int)DecodeWidth, UriSource = new Uri(path) };
        Cache[Key(url)] = new(source);
        Show(source);
    }

    string Key(string url) => $"{url}|{(Kind == "blur" ? 20 : DecodeWidth)}";

    void Show(ImageSource source)
    {
        _image.Source = source;
        if (source is BitmapImage { PixelWidth: 0 } b)
        {
            void Opened(object s, RoutedEventArgs e) { b.ImageOpened -= Opened; if (_image.Source == b) Reveal(); }
            b.ImageOpened += Opened;
        }
        else Reveal();
    }

    void Reveal()
    {
        _image.Opacity = 1;
        // The icon and logo art can have transparent parts.
        if (_fallback != null) _fallback.Visibility = Visibility.Collapsed;
    }

    void DropFallback()
    {
        if (_fallback == null) return;
        Children.Remove(_fallback);
        _fallback = null;
    }

    void ShowFallback()
    {
        if (Kind == "plain") return;
        if (_fallback == null) Children.Insert(0, _fallback = BuildFallback());
        FitName();
        _fallback.Visibility = Visibility.Visible;
    }

    /// <summary>A small tile only shows the drawing. Its title stands next to it.</summary>
    void FitName() { if (_name != null) _name.Visibility = Ui.Show(ActualWidth >= (Kind == "wide" ? 210 : 100)); }

    static readonly string[] Tones = ["#31465C", "#4A3B57", "#54413A", "#2F4F4A", "#5A4A2C", "#3C4660", "#573A44", "#3F5139"];

    Grid BuildFallback()
    {
        var title = _title ?? "";
        var hash = 17;
        foreach (var c in title) hash = hash * 31 + c;
        var tone = Theme.Hex(Tones[(uint)hash % Tones.Length]);
        var g = new Grid
        {
            Background = new LinearGradientBrush
            {
                StartPoint = new(0, 0), EndPoint = new(0.6, 1),
                GradientStops = { new() { Color = tone, Offset = 0 }, new() { Color = Theme.Mix(tone, Color.FromArgb(255, 16, 18, 22), 0.75), Offset = 1 } }
            }
        };
        if (Kind == "blur") return g;
        if (Kind == "icon")
        {
            g.Children.Add(new Viewbox
            {
                Margin = new(3),
                Child = new TextBlock { Text = title.Length > 0 ? title[..1].ToUpperInvariant() : "J", FontWeight = Microsoft.UI.Text.FontWeights.Bold, Foreground = Ui.Brush("GoldLightBrush") }
            });
            return g;
        }
        g.Children.Add(new Viewbox { Child = Shapes.Star(new SolidColorBrush(Theme.Alpha(Theme.Mix(tone, Color.FromArgb(255, 255, 255, 255), 0.4), 0.16))), Margin = new(12), Stretch = Stretch.Uniform });
        if (Kind == "cover" || Kind == "wide")
            g.Children.Add(_name = new TextBlock
            {
                Text = title.ToUpperInvariant(), TextWrapping = TextWrapping.Wrap, TextTrimming = TextTrimming.CharacterEllipsis, MaxLines = 4, TextAlignment = TextAlignment.Center,
                FontFamily = Ui.Res<FontFamily>("DisplayFont"), FontWeight = Microsoft.UI.Text.FontWeights.Bold, FontSize = Kind == "wide" ? 22 : 17, CharacterSpacing = 30,
                Foreground = Ui.Brush("TextBrush"), VerticalAlignment = VerticalAlignment.Center, HorizontalAlignment = HorizontalAlignment.Center, Margin = new(10)
            });
        return g;
    }
}
