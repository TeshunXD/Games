using System.ComponentModel;
using Jockstar.Core;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;

namespace Jockstar.Launcher.Controls;

/// <summary>Catalogue entry. The button adds the game first, then follows its state.</summary>
public sealed partial class CatalogRow : UserControl
{
    GameVm? _vm;
    bool _wired;

    public CatalogRow()
    {
        InitializeComponent();
        Loaded += (_, _) => Wire(true);
        Unloaded += (_, _) => Wire(false);
    }

    void Wire(bool on)
    {
        if (_vm == null || on == _wired) return;
        _wired = on;
        if (on) { _vm.PropertyChanged += Changed; UpdateAction(); }
        else _vm.PropertyChanged -= Changed;
    }

    void Changed(object? s, PropertyChangedEventArgs e) => UpdateAction();

    public GameVm? Vm
    {
        get => _vm;
        set
        {
            if (_vm == value) return;
            Wire(false);
            _vm = value;
            Bindings.Update();
            if (value == null) return;
            AutomationProperties.SetName(Open, value.Title);
            AutomationProperties.SetAutomationId(Open, "CatalogOpen_" + value.Id);
            AutomationProperties.SetAutomationId(Act, "CatalogAction_" + value.Id);
            Wire(true);
        }
    }

    bool Claimable => _vm is { Owned: false, State: GameState.NotInstalled } g && g.Game.Free;

    void UpdateAction()
    {
        if (_vm is not { } g) return;
        Act.Content = Claimable ? "ADD TO LIBRARY" : !g.Owned && g.State == GameState.NotInstalled ? "REDEEM CODE" : g.PrimaryLabel;
        Act.Background = Claimable ? Ui.Brush("SelectedBrush") : g.PrimaryBrush;
        Act.Foreground = Claimable ? Ui.Brush("TextBrush") : g.PrimaryForeground;
        Act.IsEnabled = g.PrimaryEnabled;
    }

    public static string Meta(GameVm? g)
    {
        if (g == null) return "";
        var parts = new List<string>();
        if (g.Game.Genres.Count > 0) parts.Add(string.Join(", ", g.Game.Genres));
        if (g.Game.ReleaseDate is { } d) parts.Add(Fmt.Date(d));
        if (g.Game.Latest is { } l) parts.Add(Fmt.Size(l.Size));
        if (g.Game.Free) parts.Add("Free");
        return string.Join("   |   ", parts);
    }

    void Open_Click(object s, RoutedEventArgs e) { if (_vm != null) Nav.Game(_vm.Id); }
    void Row_ContextRequested(UIElement s, ContextRequestedEventArgs e) { if (_vm != null) GameActions.ShowMenu(_vm, Row, e); }

    async void Act_Click(object s, RoutedEventArgs e)
    {
        if (_vm is not { } g) return;
        if (Claimable) await GameActions.Claim(g);
        else if (!g.Owned && g.State == GameState.NotInstalled) await Dialogs.Dialog.Redeem();
        else await GameActions.Primary(g);
    }
}
