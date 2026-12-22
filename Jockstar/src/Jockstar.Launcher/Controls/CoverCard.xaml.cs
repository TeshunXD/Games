using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;

namespace Jockstar.Launcher.Controls;

/// <summary>Portrait cover with details on hover or focus.</summary>
public sealed partial class CoverCard : UserControl
{
    GameVm? _vm;

    public CoverCard()
    {
        InitializeComponent();
        Card.GotFocus += (_, _) => Info.Opacity = Card.FocusState == FocusState.Keyboard ? 1 : Info.Opacity;
        Card.LostFocus += (_, _) => Info.Opacity = 0;
    }

    public GameVm? Vm
    {
        get => _vm;
        set
        {
            if (_vm == value) return;
            _vm = value;
            Bindings.Update();
            if (value == null) return;
            AutomationProperties.SetName(Card, value.Title);
            AutomationProperties.SetAutomationId(Card, "Cover_" + value.Id);
        }
    }

    void Card_Click(object s, RoutedEventArgs e) { if (_vm != null) Nav.Game(_vm.Id); }
    void Card_ContextRequested(UIElement s, ContextRequestedEventArgs e) { if (_vm != null) GameActions.ShowMenu(_vm, Card, e); }

    void Card_PointerEntered(object s, PointerRoutedEventArgs e) => Hover(true);
    void Card_PointerExited(object s, PointerRoutedEventArgs e) => Hover(false);

    void Hover(bool on)
    {
        Info.Opacity = on ? 1 : 0;
        if (!Theme.Motion) return;
        CenterPoint = new((float)ActualWidth / 2, (float)ActualHeight / 2, 0);
        ScaleTransition ??= new Vector3Transition { Duration = TimeSpan.FromMilliseconds(140) };
        Scale = on ? new(1.03f, 1.03f, 1) : new(1, 1, 1);
        Canvas.SetZIndex(this, on ? 1 : 0);
    }
}
