using Jockstar.Core;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;
using Microsoft.UI.Xaml.Shapes;

namespace Jockstar.Launcher.Controls;

/// <summary>Built-in avatar with optional frame and a presence line on the right edge.</summary>
public sealed partial class Avatar : Grid
{
    public static readonly string[] Ids = ["avatar-01", "avatar-02", "avatar-03", "avatar-04", "avatar-05", "avatar-06", "avatar-07", "avatar-08"];
    public static readonly string[] Names = ["Guiding star", "Compass", "Fox", "Rocket", "Tide", "Night peak", "Owl", "Crown"];
    public static readonly string[] Frames = ["frame-none", "frame-gold", "frame-steel", "frame-ember"];
    public static readonly string[] FrameNames = ["None", "Gold", "Steel", "Ember"];

    // Every avatar is a 64 by 64 drawing: background top, background bottom, then (path, colour) layers.
    static readonly (string Top, string Bottom, (string Data, string Fill)[] Layers)[] Art =
    [
        ("#2B3340", "#11151B", [
            ("M32 6L38 26L58 32L38 38L32 58L26 38L6 32L26 26Z", "#D98E12"), ("M32 6L38 26L32 32ZM58 32L38 38L32 32ZM32 58L26 38L32 32ZM6 32L26 26L32 32Z", "#FFD166"),
            ("M50 8L52 13L57 15L52 17L50 22L48 17L43 15L48 13Z", "#FFE9B0"), ("M13 44L14.500 48L18 49.500L14.500 51L13 55L11.500 51L8 49.500L11.500 48Z", "#FFE9B0")]),
        ("#1E4A57", "#0C2028", [
            ("M32 8A24 24 0 1 1 31.990 8ZM32 13A19 19 0 1 0 32.010 13Z", "#D9C08A"), ("M30 4H34V12H30ZM30 52H34V60H30ZM4 30H12V34H4ZM52 30H60V34H52Z", "#F0DFB4"),
            ("M44 20L36 36L28 28Z", "#E05757"), ("M20 44L28 28L36 36Z", "#F2F4F7"), ("M32 29A3 3 0 1 1 31.990 29Z", "#17323B")]),
        ("#4A2E22", "#1D120E", [
            ("M10 12L24 22H40L54 12L52 38L32 56L12 38Z", "#E8792B"), ("M10 12L24 22L16 30ZM54 12L40 22L48 30Z", "#B4501A"), ("M12 38L24 36L32 56ZM52 38L40 36L32 56Z", "#FBE9D7"),
            ("M20 31L28 34L22 37ZM44 31L36 34L42 37Z", "#22150F"), ("M28 49H36L32 56Z", "#22150F")]),
        ("#33295C", "#120E26", [
            ("M12 12H14V14H12ZM50 20H52V22H50ZM18 46H20V48H18ZM54 44H56V46H54ZM44 8H45V9H44Z", "#C8C2EE"), ("M32 6C41 14 43 26 40 42H24C21 26 23 14 32 6Z", "#F2F4F7"),
            ("M32 6C41 14 43 26 40 42H32Z", "#C9CFDA"), ("M32 19A5.500 5.500 0 1 1 31.990 19Z", "#409CFF"), ("M23 30L14 44L24 42ZM41 30L50 44L40 42Z", "#E05757"), ("M27 44H37L32 60Z", "#FFB72B")]),
        ("#8FC7D8", "#2E6C8C", [
            ("M46 10A7 7 0 1 1 45.990 10Z", "#FFF3CF"), ("M0 40C6 22 24 14 38 24C30 24 27 31 32 35C42 42 54 38 64 30V64H0Z", "#1C4C73"),
            ("M0 48C10 40 18 46 26 48C40 52 52 46 64 40V64H0Z", "#12344F"), ("M0 40C6 22 24 14 38 24C25 19 11 27 6 42Z", "#EAF6FA")]),
        ("#3D3350", "#171423", [
            ("M46 9A9 9 0 1 0 55 22A7.500 7.500 0 0 1 46 9Z", "#FFE9B0"), ("M4 56L24 20L34 36L40 28L60 56Z", "#5D6C8C"), ("M24 20L34 36L28 34L25 40L20 34L16 34Z", "#F2F4F7"),
            ("M40 28L50 42L44 39L41 43L37 33Z", "#D8DEEA"), ("M0 52L64 46V64H0Z", "#232A3D")]),
        ("#2C4438", "#101B16", [
            ("M12 10L24 16H40L52 10L54 34C54 48 44 58 32 58C20 58 10 48 10 34Z", "#8A6B4A"), ("M20 36C20 50 26 56 32 57C38 56 44 50 44 36Z", "#D9BE95"),
            ("M22 20A9 9 0 1 1 21.990 20ZM42 20A9 9 0 1 1 41.990 20Z", "#F6E7C6"), ("M23 24A5 5 0 1 1 22.990 24ZM41 24A5 5 0 1 1 40.990 24Z", "#1A130C"), ("M28 34H36L32 43Z", "#FFB72B")]),
        ("#5B2430", "#220C12", [
            ("M8 20L20 32L32 12L44 32L56 20L51 48H13Z", "#FFB72B"), ("M32 12L44 32L56 20L51 48H32Z", "#E39F1C"), ("M13 50H51V55H13Z", "#FFD166"),
            ("M32 36L36 41L32 46L28 41Z", "#E05757"), ("M8 15A3 3 0 1 1 7.990 15ZM32 6A3.500 3.500 0 1 1 31.990 6ZM56 15A3 3 0 1 1 55.990 15Z", "#FFE9B0")])
    ];

    readonly Viewbox _view = new() { Stretch = Stretch.UniformToFill };
    readonly Rectangle _presence = new() { Width = 3, HorizontalAlignment = HorizontalAlignment.Right, Visibility = Visibility.Collapsed };
    Border? _frame;
    string? _id = "";
    string _frameId = "frame-none";
    double _size = 32;

    public Avatar()
    {
        Children.Add(_view);
        Children.Add(_presence);
        Microsoft.UI.Xaml.Automation.AutomationProperties.SetAccessibilityView(this, Microsoft.UI.Xaml.Automation.Peers.AccessibilityView.Raw);
        Size = 32;
        Id = null;
    }

    public double Size { get => _size; set { _size = Width = Height = value; _view.Width = _view.Height = value; if (_frame != null) SetFrame(); } }

    public string? Id
    {
        get => _id;
        set
        {
            if (_id == value) return;
            _id = value;
            var art = Art[Math.Max(0, Array.IndexOf(Ids, value))];
            var g = new Grid { Width = 64, Height = 64, Background = Shapes.Vertical(Theme.Hex(art.Top), Theme.Hex(art.Bottom)) };
            foreach (var (data, fill) in art.Layers) g.Children.Add(Shapes.Path(data, fill));
            _view.Child = g;
        }
    }

    public string? Frame { get => _frameId; set { _frameId = value ?? "frame-none"; SetFrame(); } }

    void SetFrame()
    {
        if (_frame != null) Children.Remove(_frame);
        _frame = null;
        var (light, dark) = _frameId switch
        {
            "frame-gold" => ("#FFE3A0", "#C58814"), "frame-steel" => ("#DDE3EC", "#66717F"), "frame-ember" => ("#FF9A4A", "#A3261E"), _ => ("", "")
        };
        if (light == "") return;
        var t = Math.Max(2, _size / 26);
        _frame = new Border
        {
            Margin = new(-t - 2), BorderThickness = new(t), CornerRadius = new(2),
            BorderBrush = new LinearGradientBrush { StartPoint = new(0, 0), EndPoint = new(1, 1), GradientStops = { new() { Color = Theme.Hex(light), Offset = 0 }, new() { Color = Theme.Hex(dark), Offset = 0.55 }, new() { Color = Theme.Hex(light), Offset = 1 } } }
        };
        Children.Add(_frame);
    }

    public UserSummary? User { get => null; set { Id = value?.Avatar; Presence = value?.Presence; } }

    public PresenceInfo? Presence
    {
        get => null;
        set { _presence.Visibility = Ui.Show(value != null); _presence.Fill = PresenceView.Brush(value); _presence.Width = Math.Max(2, _size / 14); }
    }
}

/// <summary>Words and colours for a presence state.</summary>
public static class PresenceView
{
    public static Brush Brush(PresenceInfo? p) => p?.State switch
    {
        "playing" => Ui.Brush("PlayBrush"), "away" => Ui.Brush("WarningBrush"), "busy" => Ui.Brush("ErrorBrush"),
        null or "offline" => Ui.Brush("Text3Brush"), _ => Ui.Brush("InstallBrush")
    };

    public static string Text(PresenceInfo? p) => p?.State switch
    {
        "playing" => string.IsNullOrEmpty(p.Text) ? "Playing " + GameStore.Name(p.GameId) : p.Text,
        "away" => "Away", "busy" => "Busy", null or "offline" => "Offline", "inLauncher" => "In the launcher", _ => "Online"
    };

    public static bool Online(PresenceInfo? p) => p is { State: not "offline" };
}
