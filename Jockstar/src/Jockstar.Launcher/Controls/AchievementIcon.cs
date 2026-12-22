using Jockstar.Core;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;

namespace Jockstar.Launcher.Controls;

/// <summary>Achievement picture. Locked ones are dim, unlocked rare ones have a gold edge.</summary>
public sealed partial class AchievementIcon : Grid
{
    public const double Rare = 10;
    double _size = 56;

    public AchievementIcon() { Size = 56; CornerRadius = new(2); }

    public double Size { get => _size; set => _size = Width = Height = value; }

    public AchievementStatus? Status
    {
        get => null;
        set
        {
            if (value is not { } a) return;
            var got = a.UnlockedAt != null;
            var url = got ? a.Def.Icon : a.Def.IconLocked ?? a.Def.Icon;
            var face = new Grid { Background = got ? Ui.Brush("SelectedBrush") : Ui.Brush("InsetBrush") };
            face.Children.Add(new Viewbox { Margin = new(_size * 0.24), Child = new TrophyIcon { Fill = Ui.Brush(got ? "GoldBrush" : "Text3Brush") } });
            if (url != null) face.Children.Add(new ArtImage { Kind = "plain", DecodeWidth = 64, Url = url, Stretch = Stretch.UniformToFill, Opacity = got || a.Def.IconLocked != null ? 1 : 0.35 });
            Children.Clear();
            Children.Add(face);
            BorderThickness = new(got && a.GlobalPercent is < Rare ? 2 : 0);
            BorderBrush = Ui.Brush("GoldGradient");
        }
    }
}
