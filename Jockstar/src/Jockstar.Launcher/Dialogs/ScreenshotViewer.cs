using Jockstar.Launcher.Controls;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;

namespace Jockstar.Launcher.Dialogs;

static class ScreenshotViewer
{
    public static async Task Show(GameVm g, int index)
    {
        var shots = g.Game.Screenshots;
        var root = App.Window.Content.XamlRoot.Size;
        var width = Math.Min(root.Width - 280, (root.Height - 290) * 16 / 9);
        var art = new ArtImage { Kind = "plain", DecodeWidth = width, Stretch = Stretch.Uniform, Width = width, Height = width * 9 / 16, Url = shots[index] };
        var count = Make.Text("", "Small");
        count.HorizontalAlignment = HorizontalAlignment.Center;
        void Go(int to) { index = (to + shots.Count) % shots.Count; art.Url = shots[index]; count.Text = $"{index + 1} of {shots.Count}"; AutomationProperties.SetName(art, $"Screenshot {count.Text}"); }
        Button Arrow(string glyph, string name, int way)
        {
            var b = new Button { Style = Ui.Style("IconButton"), Height = 60, Content = Make.Icon(glyph, 20), VerticalAlignment = VerticalAlignment.Center, IsEnabled = shots.Count > 1 };
            AutomationProperties.SetName(b, name);
            b.Click += (_, _) => Go(index + way);
            return b;
        }
        var d = new ContentDialog
        {
            Content = Make.Stack(10, Make.Columns(8, (0, Arrow("\uE76B", "Previous screenshot", -1)), (0, art), (0, Arrow("\uE76C", "Next screenshot", 1))), count),
            CloseButtonText = "Close", Resources = { ["ContentDialogMaxWidth"] = 2400.0, ["ContentDialogMaxHeight"] = 1600.0 }
        };
        d.PreviewKeyDown += (_, e) =>
        {
            if (e.Key is not (Windows.System.VirtualKey.Left or Windows.System.VirtualKey.Right)) return;
            e.Handled = true;
            Go(index + (e.Key == Windows.System.VirtualKey.Left ? -1 : 1));
        };
        Go(index);
        await Dialog.Open(d);
    }
}
