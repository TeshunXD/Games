using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Dialogs;

/// <summary>Opens content dialogs one after the other, because only one can be open.</summary>
public static class Dialog
{
    static readonly SemaphoreSlim Gate = new(1, 1);
    static ContentDialog? _open;

    public static async Task<ContentDialogResult> Open(ContentDialog d)
    {
        await Gate.WaitAsync();
        try
        {
            d.XamlRoot = App.Window.Content.XamlRoot;
            d.RequestedTheme = ElementTheme.Dark;
            _open = d;
            return await d.ShowAsync();
        }
        finally { _open = null; Gate.Release(); }
    }

    public static void CloseOpen() => _open?.Hide();

    public static async Task<bool> Confirm(string title, UIElement body, string yes, string no = "Cancel") => await Open(new ContentDialog
    {
        Title = title, Content = body, PrimaryButtonText = yes, CloseButtonText = no, DefaultButton = ContentDialogButton.Primary
    }) == ContentDialogResult.Primary;

    public static Task<bool> Confirm(string title, string text, string yes, string no = "Cancel") =>
        Confirm(title, new TextBlock { Text = text, TextWrapping = TextWrapping.Wrap, Style = Ui.Style("Body2") }, yes, no);

    public static async Task<string?> Prompt(string title, string label, string yes, string id, int max, string? hint = null)
    {
        var box = new TextBox { Header = label, MaxLength = max, PlaceholderText = hint ?? "" };
        AutomationProperties.SetAutomationId(box, id);
        var d = new ContentDialog { Title = title, Content = box, PrimaryButtonText = yes, CloseButtonText = "Cancel", DefaultButton = ContentDialogButton.Primary, IsPrimaryButtonEnabled = false };
        box.TextChanged += (_, _) => d.IsPrimaryButtonEnabled = !string.IsNullOrWhiteSpace(box.Text);
        return await Open(d) == ContentDialogResult.Primary ? box.Text.Trim() : null;
    }

    public static async Task Redeem()
    {
        var code = await Prompt("Redeem code", "Enter the code you received", "Redeem", "RedeemCode", 40, "XXXX-XXXX-XXXX");
        if (code == null) return;
        await Ui.Try(async () =>
        {
            var id = await Svc.Library.RedeemAsync(code);
            await Svc.Library.RefreshAsync();
            Toasts.Info("The game is in your library.");
            Nav.Game(id);
        });
    }
}
