using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Controls;

/// <summary>Rows for Settings and Properties: label and note on the left, control on the right.</summary>
static class Form
{
    public static UIElement Head(string text)
    {
        var t = Make.Text(text, "ShelfTitle");
        t.Margin = new(0, 14, 0, 4);
        AutomationProperties.SetHeadingLevel(t, Microsoft.UI.Xaml.Automation.Peers.AutomationHeadingLevel.Level2);
        return t;
    }

    public static UIElement Row(string title, string? note, FrameworkElement control)
    {
        var text = Make.Stack(1, Make.Text(title));
        if (note != null) text.Children.Add(Make.Text(note, "Small", true, "Text3Brush"));
        if (string.IsNullOrEmpty(AutomationProperties.GetName(control)) && control is not (Button or Panel)) AutomationProperties.SetName(control, title);
        control.HorizontalAlignment = HorizontalAlignment.Right;
        return new Border { Child = Make.Columns(24, (-1, Make.Center(text)), (0, Make.Center(control))), Padding = new(0, 10, 0, 10), BorderBrush = Ui.Brush("FaintLineBrush"), BorderThickness = new(0, 0, 0, 1), MinHeight = 52 };
    }

    public static UIElement Toggle(string id, string title, string? note, bool value, Action<bool> set)
    {
        var t = new ToggleSwitch { IsOn = value, OnContent = null, OffContent = null, MinWidth = 0, Margin = new(0, 0, -4, 0) };
        AutomationProperties.SetAutomationId(t, id);
        t.Toggled += (_, _) => set(t.IsOn);
        return Row(title, note, t);
    }

    public static UIElement Choice(string id, string title, string? note, (string Value, string Text)[] options, string current, Action<string> set)
    {
        var c = new ComboBox { MinWidth = 190 };
        AutomationProperties.SetAutomationId(c, id);
        foreach (var o in options) c.Items.Add(o.Text);
        c.SelectedIndex = Math.Max(0, Array.FindIndex(options, o => o.Value == current));
        c.SelectionChanged += (_, _) => { if (c.SelectedIndex >= 0) set(options[c.SelectedIndex].Value); };
        return Row(title, note, c);
    }

    public static UIElement Range(string id, string title, string? note, double min, double max, double step, double value, Func<double, string> text, Action<double> set)
    {
        var label = Make.Text(text(value), "Small");
        label.Width = 56;
        label.TextAlignment = TextAlignment.Right;
        var s = new Slider { Minimum = min, Maximum = max, StepFrequency = step, Value = value, Width = 200, IsThumbToolTipEnabled = false };
        AutomationProperties.SetAutomationId(s, id);
        AutomationProperties.SetName(s, title);
        s.ValueChanged += (_, e) => { label.Text = text(e.NewValue); set(e.NewValue); };
        return Row(title, note, Make.Row(12, s, Make.Center(label)));
    }

    public static UIElement Fact(string title, string value)
    {
        var t = Make.Text(value, "Body2", true);
        t.MaxWidth = 380;
        t.TextAlignment = TextAlignment.Right;
        t.IsTextSelectionEnabled = true;
        return Row(title, null, t);
    }
}
