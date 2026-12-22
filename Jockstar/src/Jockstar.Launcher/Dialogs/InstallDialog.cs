using Jockstar.Launcher.Controls;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Dialogs;

static class InstallDialog
{
    public static string DefaultFolder => Path.Combine(Environment.GetEnvironmentVariable("JOCKSTAR_DATA") ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Jockstar"), "Games");
    public static List<string> Folders() => Svc.Settings.Current.LibraryFolders is { Count: > 0 } f ? [.. f] : [DefaultFolder];

    public static long? FreeSpace(string folder)
    {
        try { return new DriveInfo(Path.GetPathRoot(Path.GetFullPath(folder))!).AvailableFreeSpace; }
        catch (Exception e) when (e is IOException or ArgumentException or UnauthorizedAccessException) { return null; }
    }

    /// <summary>Library folder to install to, or null when the player cancels.</summary>
    public static async Task<string?> Show(GameVm g)
    {
        var size = g.Game.Latest?.Size ?? 0;
        var folders = Folders();
        string? result = null;
        ContentDialog d = null!;
        var free = Make.Text("", "Small");
        var where = new ComboBox { HorizontalAlignment = HorizontalAlignment.Stretch };
        AutomationProperties.SetAutomationId(where, "InstallFolder");
        AutomationProperties.SetName(where, "Install in");
        var install = Make.Button("Install", "InstallConfirm", () => { result = folders[Math.Max(0, where.SelectedIndex)]; d.Hide(); }, "GoldButton");
        void Fill(int pick) { where.Items.Clear(); foreach (var f in folders) where.Items.Add(f); where.SelectedIndex = pick; }
        where.SelectionChanged += (_, _) =>
        {
            if (where.SelectedIndex < 0) return;
            var space = FreeSpace(folders[where.SelectedIndex]);
            free.Text = space is { } s ? Fmt.Size(s) + " free" : "Free space is unknown";
            var low = space < size * 1.1;
            free.Foreground = Ui.Brush(low ? "ErrorBrush" : "Text2Brush");
            if (low) free.Text += ", not enough for this game";
            install.IsEnabled = !low;
        };
        Fill(0);
        var add = Make.AsyncButton("Add folder...", "InstallAddFolder", async () =>
        {
            if (await Picker.Folder() is not { } path) return;
            if (!folders.Contains(path, StringComparer.OrdinalIgnoreCase))
            {
                folders.Add(path);
                Svc.Settings.Update(s => s.LibraryFolders = [.. folders]);
            }
            Fill(folders.FindIndex(f => f.Equals(path, StringComparison.OrdinalIgnoreCase)));
        });
        var cancel = Make.Button("Cancel", "InstallCancel", () => d.Hide());
        install.Height = cancel.Height = 36;
        install.HorizontalAlignment = cancel.HorizontalAlignment = HorizontalAlignment.Stretch;
        d = new ContentDialog
        {
            Title = "Install " + g.Title,
            Content = Make.Stack(16,
                Make.Columns(16, (150, new ArtImage { Kind = "wide", DecodeWidth = 300, Height = 84, Stretch = Microsoft.UI.Xaml.Media.Stretch.UniformToFill, Url = g.Landscape, Title = g.Title }),
                    (-1, Make.Center(Make.Stack(3, Make.Text("Space needed", "Small"), Make.Text(size > 0 ? Fmt.Size(size) : "Unknown", "ShelfTitle"), Make.Text(g.Game.Latest is { } l ? "Version " + l.Version : "", "Tiny"))))),
                Make.Stack(6, Make.Text("Install in", "Small"), Make.Columns(8, (-1, where), (0, add)), free),
                Make.Columns(8, (-1, install), (-1, cancel))),
            MinWidth = 480
        };
        await Dialog.Open(d);
        return result;
    }
}
