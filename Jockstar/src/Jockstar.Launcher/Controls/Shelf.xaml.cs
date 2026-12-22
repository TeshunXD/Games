using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Controls;

/// <summary>A row of cards with arrows for the part that does not fit.</summary>
public sealed partial class Shelf : UserControl
{
    public Shelf() => InitializeComponent();

    public string Title
    {
        get => TitleText.Text;
        set { TitleText.Text = value; AutomationProperties.SetName(Scroller, value); }
    }
    /// <summary>Wide letter spacing and no line, for the news band.</summary>
    public bool Loud
    {
        get => TitleText.CharacterSpacing > 0;
        set { if (value) { TitleText.CharacterSpacing = 90; Line.Opacity = 0; } }
    }

    public void Set(IEnumerable<UIElement> items)
    {
        Items.Children.Clear();
        foreach (var i in items) Items.Children.Add(i);
        Ui.Post(UpdateArrows);
    }

    void Move(int way) => Scroller.ChangeView(Scroller.HorizontalOffset + way * Math.Max(200, Scroller.ViewportWidth - 200), null, null, !Theme.Motion);
    void Left_Click(object s, RoutedEventArgs e) => Move(-1);
    void Right_Click(object s, RoutedEventArgs e) => Move(1);
    void Scroller_ViewChanged(object? s, ScrollViewerViewChangedEventArgs e) => UpdateArrows();
    void Scroller_SizeChanged(object s, SizeChangedEventArgs e) => UpdateArrows();

    void UpdateArrows()
    {
        LeftButton.IsEnabled = Scroller.HorizontalOffset > 1;
        RightButton.IsEnabled = Scroller.HorizontalOffset < Scroller.ScrollableWidth - 1;
        LeftButton.Visibility = RightButton.Visibility = Ui.Show(Scroller.ScrollableWidth > 1);
    }
}
