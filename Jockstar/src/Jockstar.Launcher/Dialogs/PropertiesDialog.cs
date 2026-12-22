using Jockstar.Core;
using Jockstar.Launcher.Controls;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Dialogs;

/// <summary>Per game options. Only sections that apply to the game are shown.</summary>
static class PropertiesDialog
{
    public static async Task Show(GameVm g, string? section = null)
    {
        var id = g.Id;
        ContentDialog d = null!;
        var body = new StackPanel { Padding = new(0, 0, 16, 16) };
        var tabs = new StackPanel { Spacing = 2, Width = 160 };
        var pages = new List<(string Name, Func<UIElement[]> Build)>();
        var current = "";
        void Open(string name) { current = name; body.Children.Clear(); foreach (var e in pages.First(p => p.Name == name).Build()) body.Children.Add(e); }
        void Set(Func<GameOptions, GameOptions> change) => Svc.Settings.SetGameOptions(id, change(Svc.Settings.GetGameOptions(id)));
        GameVm Now() => GameStore.Find(id) ?? g;
        void After(Func<Task> run) { d.Hide(); _ = run(); }

        pages.Add(("General", () =>
        [
            Form.Fact("Time played", Fmt.Hours(Now().Entry.PlaySeconds)),
            Form.Fact("Last played", Fmt.DateTime_(Now().Entry.LastPlayedAt) is { Length: > 0 } t ? t : "Never"),
            Form.Toggle("PropFavorite", "Favorite", "Shown at the top of the library.", Now().Favorite, v => Svc.Library.SetFavorite(id, v)),
            .. Svc.Library.Collections.Select(c => Form.Toggle("PropCollection_" + c, "In collection " + c, null, Now().Entry.Collections.Contains(c), v => Svc.Library.SetInCollection(id, c, v)))
        ]));

        if (g.Installed)
        {
            pages.Add(("Installed files", () =>
            {
                var e = Now().Entry;
                var verifyText = Make.Text("", "Small", true);
                var bar = Make.Bar(0);
                bar.Visibility = Visibility.Collapsed;
                var verify = Make.AsyncButton("Verify", "PropVerify", async () =>
                {
                    bar.Visibility = Visibility.Visible;
                    verifyText.Text = "Checking every file...";
                    var good = false;
                    var progress = new Progress<double>(p => bar.Value = p * 100);
                    if (await Ui.Try(async () => good = await Svc.Library.VerifyAsync(id, progress)))
                        verifyText.Text = good ? "All files are good." : "Damaged files were found. Use Repair on the game page.";
                    else verifyText.Text = "";
                    bar.Visibility = Visibility.Collapsed;
                });
                var list = new List<UIElement>
                {
                    Form.Fact("Size", Fmt.Size(e.InstalledSize)),
                    Form.Row("Location", e.InstallPath, Make.Button("Browse", "PropBrowse", () => GameActions.Browse(Now()))),
                    Form.Row("Verify game files", "Finds damaged files that stop the game from starting.", verify), verifyText, bar
                };
                if (e.CanRollback)
                    list.Add(Form.Row("Go back to the previous version", "Use this when the last update does not work for you.", Make.AsyncButton("Go back", "PropRollback", async () =>
                    {
                        if (await Ui.Try(() => Svc.Library.RollbackAsync(id))) { Toasts.Info($"The previous version of {g.Title} is active."); Open(current); }
                    })));
                list.Add(Form.Row("Uninstall", "The game stays in your library.", Make.Button("Uninstall...", "PropUninstall", () => After(() => GameActions.Uninstall(Now())))));
                return [.. list];
            }));
            pages.Add(("Updates", () =>
            [
                Form.Fact("Installed version", Now().Entry.InstalledVersion ?? ""),
                Form.Fact("Latest version", Now().Game.Latest is { } l ? $"{l.Version}, {Fmt.Date(l.ReleasedAt)}" : "Unknown"),
                Form.Toggle("PropAutoUpdate", "Update automatically", "Downloads new versions in the background.", Svc.Settings.GetGameOptions(id).AutoUpdate, v => Set(o => o with { AutoUpdate = v }))
            ]));
        }
        if (g.Game.Input.Contains("gamepad"))
            pages.Add(("Controller", () =>
            {
                var state = Make.Text("", "Body2");
                void Count() => state.Text = Windows.Gaming.Input.Gamepad.Gamepads.Count is > 0 and var n ? Fmt.Count(n, "controller") + " connected" : "No controller connected";
                Count();
                return [Form.Row("Controller support", $"{g.Title} works with Xbox compatible controllers.", state), Form.Row("Connected now", "Turn the controller on, then check again.", Make.Button("Check again", "PropController", Count))];
            }));
        pages.Add(("Graphics", () =>
        [
            Form.Choice("PropWindowMode", "Display mode", "Press F11 in the game to switch while you play.",
                [("", "Same as launcher setting"), ("windowed", "Window"), ("borderless", "Borderless full screen")], Svc.Settings.GetGameOptions(id).WindowMode ?? "", v => Set(o => o with { WindowMode = v == "" ? null : v }))
        ]));
        if (g.Game.CloudSaves)
            pages.Add(("Cloud saves", () =>
            {
                var s = Svc.Saves.GetStatus(id);
                var list = new List<UIElement>
                {
                    Form.Row("Status", s.Error ?? (s.LastSyncAt is { } at ? "Last sync " + Fmt.Ago(at) : null), Make.Text(SaveText.Short(s), "Body2")),
                    Form.Toggle("PropCloudSync", "Keep saves in the cloud", "Your progress follows you to other computers.", Svc.Settings.GetGameOptions(id).CloudSync, v => Set(o => o with { CloudSync = v }))
                };
                if (s.State == SaveSyncState.Conflict) list.Add(Form.Row("Two different saves", "Pick the one you want to keep.", Make.Button("Choose", "PropConflict", () => After(() => SaveConflictDialog.Show(Now())))));
                else list.Add(Form.Row("Sync now", s.Local is { } m ? $"{Fmt.Size(m.Size)}, saved {Fmt.DateTime_(m.ModifiedAt)}" : "No save on this computer yet.",
                    Make.AsyncButton("Sync", "PropSync", async () => { await Ui.Try(() => Svc.Saves.SyncAsync(id)); Open(current); })));
                if (s.Local != null)
                    list.Add(Form.Row("Export", "Writes a copy of your save to a file.", Make.AsyncButton("Export...", "PropExport", async () =>
                    {
                        if (await Picker.SaveFile(id + "-save", ".json", "Save file") is { } file && await Ui.Try(() => Svc.Saves.ExportAsync(id, file))) Toasts.Info("Your save was exported.");
                    })));
                return [.. list];
            }));
        if (g.Owned)
            pages.Add(("Betas", () =>
            [
                Form.Choice("PropChannel", "Version channel", "Beta versions come earlier and can have problems. Your saves stay the same.", [("stable", "Stable"), ("beta", "Beta")], Now().Entry.Channel, async v =>
                {
                    if (!await Ui.Try(() => Svc.Library.SetChannelAsync(id, v))) Open(current);
                })
            ]));
        pages.Add(("Launch", () =>
        {
            var o = Svc.Settings.GetGameOptions(id);
            UIElement volume = null!;
            var list = new List<UIElement>
            {
                Form.Toggle("PropOwnVolume", "Own volume for this game", "When off, the volume from Settings is used.", o.Volume != null, v => { Set(x => x with { Volume = v ? Svc.Settings.Current.Volume : null }); volume.Visibility = Ui.Show(v); }),
                (volume = Form.Range("PropVolume", "Volume", null, 0, 100, 5, (o.Volume ?? Svc.Settings.Current.Volume) * 100, v => $"{v:0}%", v => Set(x => x with { Volume = v / 100 })))
            };
            volume.Visibility = Ui.Show(o.Volume != null);
            if (Now().Installed) list.Add(Form.Row("Desktop shortcut", "Starts the game straight from the desktop.", Make.AsyncButton("Create", "PropShortcut", () => GameActions.Shortcut(Now()))));
            return [.. list];
        }));

        foreach (var (name, _) in pages)
        {
            var t = new RadioButton { Content = name, Style = Ui.Style("SectionTab"), GroupName = "properties" };
            AutomationProperties.SetAutomationId(t, "PropTab_" + name.Replace(" ", ""));
            t.Checked += (_, _) => Open(name);
            tabs.Children.Add(t);
            if (name == (section ?? "General")) t.IsChecked = true;
        }
        d = new ContentDialog
        {
            Title = g.Title,
            Content = Make.Columns(24, (160, tabs), (540, new ScrollViewer { Content = body, Height = 400, VerticalScrollBarVisibility = ScrollBarVisibility.Auto })),
            CloseButtonText = "Close", Resources = { ["ContentDialogMaxWidth"] = 820.0 }
        };
        await Dialog.Open(d);
    }
}
