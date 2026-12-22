using System.Collections.ObjectModel;
using Jockstar.Core;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Automation.Peers;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media.Animation;

namespace Jockstar.Launcher;

public sealed record Notice(string Glyph, string Title, string Text, DateTimeOffset At, Action? Open)
{
    public string When => Fmt.Ago(At);
}

/// <summary>Everything that happened in this session, for the bell menu.</summary>
public static class Notices
{
    public static ObservableCollection<Notice> Items { get; } = [];
    public static int Unread { get; private set; }
    public static event Action? Changed;
    static readonly Dictionary<string, DownloadState> Seen = [];
    static readonly HashSet<string> Requests = [];

    public static void Start()
    {
        foreach (var d in Svc.Downloads.Items) Seen[d.GameId + d.BuildId] = d.State;
        Svc.Downloads.Changed += () => Ui.Post(CheckDownloads);
        Svc.Social.Changed += () => Ui.Post(CheckRequests);
        Svc.Social.MessageReceived += (m, from) => Ui.Post(() =>
        {
            if (App.Window.IsChatOpen(from.Id)) return;
            void Open() => App.Window.OpenChat(from);
            Add(new("\uE8BD", from.DisplayName, m.Text, m.SentAt, Open), Svc.Settings.Current.MessageNotifications);
        });
        Svc.Launcher.Crashed += (id, message) => Ui.Post(() => Add(new("\uE7BA", GameStore.Name(id) + " stopped", message, DateTimeOffset.UtcNow, () => Nav.Game(id)), true));
        Svc.Launcher.AchievementReported += (id, def, unlocked) => Ui.Post(() =>
        {
            if (unlocked) Add(new("\uE734", "Achievement unlocked", $"{def.Name} in {GameStore.Name(id)}", DateTimeOffset.UtcNow, () => Nav.Achievements(id)), false);
        });
        Svc.Updates.Changed += () => Ui.Post(CheckUpdate);
        CheckRequests();
        CheckUpdate();
    }

    static LauncherUpdate? _update;
    static void CheckUpdate()
    {
        if (Svc.Updates.Available is not { } u || u.Version == _update?.Version) return;
        _update = u;
        Add(new("\uE895", "Launcher update", $"Jockstar Launcher {u.Version} is ready to install.", DateTimeOffset.UtcNow, null), false);
    }

    static void CheckDownloads()
    {
        foreach (var d in Svc.Downloads.Items)
        {
            var key = d.GameId + d.BuildId;
            var old = Seen.GetValueOrDefault(key, DownloadState.Queued);
            Seen[key] = d.State;
            if (old == d.State) continue;
            if (d.State == DownloadState.Completed)
                Add(new("\uE73E", d.IsUpdate ? $"{d.Title} is up to date" : $"{d.Title} is ready to play", "Version " + d.Version, DateTimeOffset.UtcNow, () => Nav.Game(d.GameId)), true);
            else if (d.State == DownloadState.Failed)
                Add(new("\uE783", $"{d.Title} could not be installed", d.Error ?? "The download failed.", DateTimeOffset.UtcNow, () => Nav.To("downloads")), true, true);
        }
    }

    static void CheckRequests()
    {
        foreach (var r in Svc.Social.List.Incoming)
            if (Requests.Add(r.Id)) Add(new("\uE77B", "Friend request", $"{r.User.DisplayName} wants to be your friend.", DateTimeOffset.UtcNow, () => App.Window.ShowFriends(true)), true);
    }

    static void Add(Notice n, bool toast, bool error = false)
    {
        Items.Insert(0, n);
        while (Items.Count > 50) Items.RemoveAt(50);
        Unread++;
        Changed?.Invoke();
        if (!toast) return;
        if (App.Window.IsForeground) Toasts.Show(n.Title, n.Text, n.Glyph, n.Open, error);
        else App.Window.Tray?.Notify(n.Title, n.Text, n.Open);
    }

    public static void MarkRead() { Unread = 0; Changed?.Invoke(); }
    public static void Clear() { Items.Clear(); MarkRead(); }
}

/// <summary>Short messages in the corner of the window that the player picked in Settings.</summary>
public static class Toasts
{
    public static StackPanel? Host { get; set; }

    public static void Info(string text) => Show(null, text, "\uE73E", null, false);
    public static void Error(string text) => Show(null, text, "\uE783", null, true);

    public static void Show(string? title, string text, string glyph, Action? open, bool error)
    {
        if (Host is not { } host) return;
        var corner = Svc.Settings.Current.NotificationCorner;
        host.VerticalAlignment = corner.StartsWith("top") ? VerticalAlignment.Top : VerticalAlignment.Bottom;
        host.HorizontalAlignment = corner.EndsWith("Left") ? HorizontalAlignment.Left : HorizontalAlignment.Right;
        while (host.Children.Count >= 3) host.Children.RemoveAt(0);

        var body = new StackPanel { VerticalAlignment = VerticalAlignment.Center, Spacing = 1 };
        if (title != null) body.Children.Add(new TextBlock { Text = title, Style = Ui.Style("Body"), FontWeight = Microsoft.UI.Text.FontWeights.SemiBold });
        body.Children.Add(new TextBlock { Text = text, Style = Ui.Style(title == null ? "Body" : "Small"), TextWrapping = TextWrapping.Wrap, MaxLines = 4 });
        var grid = new Grid { ColumnSpacing = 12, Padding = new(14, 10, 8, 10), ColumnDefinitions = { new() { Width = GridLength.Auto }, new(), new() { Width = GridLength.Auto } } };
        grid.Children.Add(new FontIcon { Glyph = glyph, Style = Ui.Style("Icon"), Foreground = Ui.Brush(error ? "ErrorBrush" : "AccentBrush"), VerticalAlignment = VerticalAlignment.Center });
        Grid.SetColumn(body, 1);
        grid.Children.Add(body);
        var close = new Button { Style = Ui.Style("IconButton"), Width = 26, Height = 26, Content = new FontIcon { Glyph = "\uE711", FontSize = 10, FontFamily = Ui.Res<Microsoft.UI.Xaml.Media.FontFamily>("IconFont") }, VerticalAlignment = VerticalAlignment.Top };
        AutomationProperties.SetName(close, "Dismiss");
        AutomationProperties.SetAutomationId(close, "ToastDismiss");
        Grid.SetColumn(close, 2);
        grid.Children.Add(close);
        var card = new Border { Child = grid, Width = 340, MinHeight = 54, Background = Ui.Brush("ElevatedBrush"), BorderBrush = Ui.Brush(error ? "ErrorBrush" : "SelectedBrush"), BorderThickness = new(1), CornerRadius = new(4) };
        AutomationProperties.SetLiveSetting(card, error ? AutomationLiveSetting.Assertive : AutomationLiveSetting.Polite);
        AutomationProperties.SetName(card, title == null ? text : title + ". " + text);
        void Remove() => host.Children.Remove(card);
        close.Click += (_, _) => Remove();
        if (open != null) card.Tapped += (_, _) => { Remove(); open(); };
        host.Children.Add(card);
        FrameworkElementAutomationPeer.CreatePeerForElement(body)?.RaiseAutomationEvent(AutomationEvents.LiveRegionChanged);
        if (Theme.Motion)
        {
            card.Opacity = 0;
            card.OpacityTransition = new ScalarTransition { Duration = TimeSpan.FromMilliseconds(180) };
            Ui.Post(() => card.Opacity = 1);
        }
        var timer = App.Queue.CreateTimer();
        timer.Interval = TimeSpan.FromSeconds(error ? 9 : 6);
        timer.IsRepeating = false;
        timer.Tick += (_, _) => Remove();
        timer.Start();
    }
}
