using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;

namespace Jockstar.Launcher.Controls;

/// <summary>Large tile for the last played game, used when the library holds only a few games.</summary>
public sealed partial class FeatureTile : UserControl
{
    GameVm? _vm;

    public FeatureTile() => InitializeComponent();

    public GameVm? Vm
    {
        get => _vm;
        set
        {
            if (_vm == value) return;
            _vm = value;
            Bindings.Update();
            if (value == null) return;
            AchievementsPart.Visibility = Ui.Show(value.Game.Achievements.Count > 0);
            AutomationProperties.SetName(Open, value.Title);
            AutomationProperties.SetAutomationId(Open, "Continue_" + value.Id);
            AutomationProperties.SetName(Play, value.TileAction);
            AutomationProperties.SetAutomationId(Play, "ContinuePlay_" + value.Id);
        }
    }

    void Open_Click(object s, RoutedEventArgs e) { if (_vm != null) Nav.Game(_vm.Id); }
    async void Play_Click(object s, RoutedEventArgs e) { if (_vm != null) await GameActions.Primary(_vm); }
    void Tile_ContextRequested(UIElement s, ContextRequestedEventArgs e) { if (_vm != null) GameActions.ShowMenu(_vm, Tile, e); }
}
