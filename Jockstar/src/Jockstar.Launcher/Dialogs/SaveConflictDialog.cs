using Jockstar.Core;
using Jockstar.Launcher.Controls;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Dialogs;

public static class SaveText
{
    public static string Short(SaveStatus s) => s.State switch
    {
        SaveSyncState.Synced => "Up to date", SaveSyncState.Pending => "Waiting to upload", SaveSyncState.Syncing => "Syncing", SaveSyncState.Conflict => "Needs a choice",
        SaveSyncState.Offline => "Offline", SaveSyncState.Error => "Sync failed", SaveSyncState.LocalOnly => "Only on this computer", _ => "Not supported"
    };
}

static class SaveConflictDialog
{
    /// <summary>Lets the player pick a copy. False when they decide later.</summary>
    public static async Task<bool> Show(GameVm g)
    {
        var s = Svc.Saves.GetStatus(g.Id);
        if (s.Local == null || s.Cloud == null) return true;
        bool? local = null;
        ContentDialog d = null!;
        var newest = s.Local.ModifiedAt >= s.Cloud.ModifiedAt;
        Button Choice(string title, string glyph, SaveSlotMeta m, bool isLocal, string id)
        {
            var newer = isLocal == newest;
            var p = Make.Stack(5,
                Make.Row(10, Make.Icon(glyph, 18, "AccentBrush"), Make.Text(title, "ShelfTitle")),
                Make.Text(newer ? "NEWER" : "OLDER", "Caps", brush: newer ? "PlayBrush" : "Text3Brush"),
                Make.Text(Fmt.DateTime_(m.ModifiedAt)),
                Make.Text("Saved on " + m.DeviceName, "Small", true),
                Make.Text(Fmt.Size(m.Size), "Small"));
            if (!string.IsNullOrEmpty(m.Summary)) p.Children.Add(Make.Text(m.Summary, "Small", true, "TextBrush"));
            p.Children.Add(new Border { Background = Ui.Brush("SelectedBrush"), CornerRadius = new(2), Padding = new(0, 7, 0, 8), Margin = new(0, 8, 0, 0), Child = new TextBlock { Text = "Use this copy", Style = Ui.Style("Body"), HorizontalAlignment = HorizontalAlignment.Center } });
            p.Padding = new(16, 14, 16, 16);
            var b = Make.Click(p, $"{title}, {Fmt.DateTime_(m.ModifiedAt)}, {m.DeviceName}", id, () => { local = isLocal; d.Hide(); });
            b.Background = Ui.Brush("ElevatedBrush");
            return b;
        }
        d = new ContentDialog
        {
            Title = "Which saved progress do you want?",
            Content = Make.Stack(14,
                Make.Text($"{g.Title} was played on two computers without a sync in between. The copy that you do not pick stays in the version history.", "Body2", true),
                Make.Columns(12, (-1, Choice("This computer", "\uE7F4", s.Local, true, "SaveKeepLocal")), (-1, Choice("Cloud", "\uE753", s.Cloud, false, "SaveKeepCloud")))),
            CloseButtonText = "Decide later"
        };
        await Dialog.Open(d);
        if (local is not { } keep) return false;
        if (!await Ui.Try(() => Svc.Saves.ResolveAsync(g.Id, keep))) return false;
        Toasts.Info("Your progress is in sync.");
        return true;
    }
}
