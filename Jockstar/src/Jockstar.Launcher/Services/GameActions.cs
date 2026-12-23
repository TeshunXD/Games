using System.Diagnostics;
using Jockstar.Core;
using Jockstar.Launcher.Dialogs;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;

namespace Jockstar.Launcher;

/// <summary>What the player can do with a game, shared by every button and menu.</summary>
public static class GameActions
{
    public static async Task Primary(GameVm g)
    {
        switch (g.State)
        {
            case GameState.NotInstalled when !g.Owned && !g.Game.Free: await Dialog.Redeem(); break;
            case GameState.NotInstalled: await Install(g); break;
            case GameState.UpdateAvailable: case GameState.NeedsRepair: await Ui.Try(() => Svc.Downloads.EnqueueAsync(g.Id)); break;
            case GameState.Downloading: Svc.Downloads.Pause(g.Id); break;
            case GameState.Paused: Svc.Downloads.Resume(g.Id); break;
            case GameState.Queued: Nav.To("downloads"); break;
            case GameState.Running: await Ui.Try(() => Svc.Launcher.StopAsync()); break;
            case GameState.Ready: case GameState.LicenseRequired: await Play(g); break;
        }
    }

    public static async Task Play(GameVm g)
    {
        if (Svc.Saves.GetStatus(g.Id).State == SaveSyncState.Conflict && !await SaveConflictDialog.Show(g)) return;
        await Ui.Try(() => Svc.Launcher.PlayAsync(g.Id));
    }

    public static async Task Install(GameVm g)
    {
        var folder = await InstallDialog.Show(g);
        if (folder == null) return;
        await Ui.Try(async () =>
        {
            if (!g.Game.Owned) await Svc.Library.ClaimAsync(g.Id);
            await Svc.Downloads.EnqueueAsync(g.Id, folder);
        });
    }

    public static async Task Claim(GameVm g)
    {
        if (await Ui.Try(() => Svc.Library.ClaimAsync(g.Id))) Toasts.Info($"{g.Title} is in your library.");
    }

    public static async Task Verify(GameVm g)
    {
        if (g.State == GameState.Running) { Toasts.Error("Close the game before you verify its files."); return; }
        Toasts.Info($"Checking the files of {g.Title}.");
        await Ui.Try(async () =>
        {
            if (await Svc.Library.VerifyAsync(g.Id)) Toasts.Info($"All files of {g.Title} are good.");
            else Toasts.Error($"{g.Title} has damaged files. Press Repair to download them again.");
        });
    }

    public static async Task Uninstall(GameVm g)
    {
        var keep = new CheckBox { Content = "Keep my saved progress on this computer", IsChecked = true };
        AutomationProperties.SetAutomationId(keep, "UninstallKeepSaves");
        var panel = new StackPanel
        {
            Spacing = 12,
            Children = { new TextBlock { Text = $"{Fmt.Size(g.Entry.InstalledSize)} will be freed. The game stays in your library and you can install it again at any time.", TextWrapping = TextWrapping.Wrap, Style = Ui.Style("Body2") }, keep }
        };
        if (!await Dialog.Confirm($"Uninstall {g.Title}?", panel, "Uninstall")) return;
        if (await Ui.Try(() => Svc.Library.UninstallAsync(g.Id, keep.IsChecked == true))) Toasts.Info($"{g.Title} was uninstalled.");
    }

    public static void Browse(GameVm g)
    {
        if (g.Entry.InstallPath is { } p && Directory.Exists(p)) Open(p);
        else Toasts.Error("The install folder is not there. Verify the game files to repair it.");
    }

    public static void Open(string path) => _ = Ui.Try(() => { Process.Start(new ProcessStartInfo(path) { UseShellExecute = true })?.Dispose(); return Task.CompletedTask; });

    public static Task Shortcut(GameVm g) => Ui.Try(() =>
    {
        var name = string.Concat(g.Title.Select(c => Path.GetInvalidFileNameChars().Contains(c) ? ' ' : c)).Trim();
        var file = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), name + Native.ShortcutExtension);
        Native.CreateShortcut(file, Environment.ProcessPath!, "--play " + g.Id, "Play " + g.Title, null);
        Toasts.Info($"A shortcut to {g.Title} is on your desktop.");
        return Task.CompletedTask;
    });

    public static async Task NewCollection(GameVm? g)
    {
        var name = await Dialog.Prompt("New collection", "Name", "Create", "CollectionName", 40);
        if (string.IsNullOrWhiteSpace(name)) return;
        await Ui.Try(() =>
        {
            Svc.Library.CreateCollection(name.Trim());
            if (g != null) Svc.Library.SetInCollection(g.Id, name.Trim(), true);
            return Task.CompletedTask;
        });
    }

    public static MenuFlyout Menu(GameVm g)
    {
        var m = new MenuFlyout();
        void Add(ICollection<MenuFlyoutItemBase> to, string id, string text, string? glyph, Func<Task> run, bool enabled = true)
        {
            var i = new MenuFlyoutItem { Text = text, IsEnabled = enabled };
            if (glyph != null) i.Icon = new FontIcon { Glyph = glyph, FontFamily = Ui.Res<Microsoft.UI.Xaml.Media.FontFamily>("IconFont") };
            AutomationProperties.SetAutomationId(i, "Menu" + id);
            i.Click += async (_, _) => await run();
            to.Add(i);
        }
        static Func<Task> Do(Action a) => () => { a(); return Task.CompletedTask; };

        if (g.State != GameState.ComingSoon)
        {
            var word = char.ToUpper(g.PrimaryLabel[0]) + g.PrimaryLabel[1..].ToLowerInvariant();
            Add(m.Items, "Primary", g.State == GameState.Offline ? "Offline" : word, g.PrimaryGlyph, () => Primary(g), g.PrimaryEnabled);
            if (g.State is GameState.Downloading or GameState.Paused or GameState.Queued) Add(m.Items, "CancelDownload", "Cancel download", "\uE711", Do(() => Svc.Downloads.Cancel(g.Id)));
            if (!g.Owned && g.Game.Free) Add(m.Items, "Claim", "Add to library", "\uE710", () => Claim(g));
            m.Items.Add(new MenuFlyoutSeparator());
        }
        if (g.Owned)
        {
            Add(m.Items, "Favorite", g.Favorite ? "Remove from favorites" : "Add to favorites", g.Favorite ? "\uE735" : "\uE734", Do(() => Svc.Library.SetFavorite(g.Id, !g.Favorite)));
            var sub = new MenuFlyoutSubItem { Text = "Collections", Icon = new FontIcon { Glyph = "\uE8F1", FontFamily = Ui.Res<Microsoft.UI.Xaml.Media.FontFamily>("IconFont") } };
            foreach (var c in Svc.Library.Collections)
            {
                var t = new ToggleMenuFlyoutItem { Text = c, IsChecked = g.Entry.Collections.Contains(c) };
                t.Click += (_, _) => Svc.Library.SetInCollection(g.Id, c, t.IsChecked);
                sub.Items.Add(t);
            }
            if (sub.Items.Count > 0) sub.Items.Add(new MenuFlyoutSeparator());
            Add(sub.Items, "NewCollection", "New collection...", "\uE710", () => NewCollection(g));
            m.Items.Add(sub);
        }
        if (g.Installed)
        {
            var manage = new MenuFlyoutSubItem { Text = "Manage", Icon = new FontIcon { Glyph = "\uE713", FontFamily = Ui.Res<Microsoft.UI.Xaml.Media.FontFamily>("IconFont") } };
            Add(manage.Items, "Shortcut", "Add desktop shortcut", "\uE71B", () => Shortcut(g));
            Add(manage.Items, "Browse", "Browse local files", "\uE838", Do(() => Browse(g)));
            Add(manage.Items, "Verify", "Verify game files", "\uE73E", () => Verify(g), g.State is not (GameState.Running or GameState.Launching));
            manage.Items.Add(new MenuFlyoutSeparator());
            Add(manage.Items, "Uninstall", "Uninstall...", "\uE74D", () => Uninstall(g), g.State is not (GameState.Running or GameState.Launching));
            m.Items.Add(manage);
        }
        if (g.Game.Achievements.Count > 0) Add(m.Items, "Achievements", "View achievements", "\uEB95", Do(() => Nav.Achievements(g.Id)));
        if (g.Owned)
        {
            m.Items.Add(new MenuFlyoutSeparator());
            Add(m.Items, "Properties", "Properties...", "\uE946", () => PropertiesDialog.Show(g));
        }
        return m;
    }

    public static void ShowMenu(GameVm g, UIElement at, ContextRequestedEventArgs e)
    {
        e.Handled = true;
        var menu = Menu(g);
        if (e.TryGetPosition(at, out var p)) menu.ShowAt(at, p);
        else menu.ShowAt((FrameworkElement)at);
    }
}
