using Jockstar.Core;
using Jockstar.Launcher.Controls;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;

namespace Jockstar.Launcher.Pages;

public sealed partial class DownloadsPage : UserControl, IPage
{
    sealed record RowParts(Grid Root, TextBlock Text, TextBlock Detail, ProgressBar Bar);

    readonly Dictionary<string, RowParts> _rows = [];
    string _layout = "";
    bool _queued;

    public DownloadsPage()
    {
        InitializeComponent();
        Loaded += (_, _) => { Svc.Downloads.Changed += Queue; Update(); };
        Unloaded += (_, _) => Svc.Downloads.Changed -= Queue;
    }

    public void Open(string? arg) => Update();

    void Queue()
    {
        if (Interlocked.Exchange(ref _queued, true)) return;
        Ui.Post(() => { _queued = false; Update(); });
    }

    static bool Active(DownloadItem d) => d.State is DownloadState.Preparing or DownloadState.Downloading or DownloadState.Verifying or DownloadState.Installing;

    void Update()
    {
        var items = Svc.Downloads.Items.Where(d => d.State != DownloadState.Canceled).ToList();
        var active = items.FirstOrDefault(Active);
        var top = active ?? items.FirstOrDefault(d => d.State == DownloadState.Paused);
        ActiveArt.Visibility = ArtFade.Visibility = GraphPart.Visibility = Ui.Show(top != null);
        Idle.Visibility = Ui.Show(top == null);
        IdleText.Text = Svc.Settings.Current.AutoUpdateGames ? "Your games update by themselves." : "Automatic updates are off in Settings.";
        if (top != null)
        {
            ActiveArt.Title = top.Title;
            ActiveArt.Url = GameStore.Find(top.GameId)?.Landscape;
            Numbers.Children.Clear();
            void Number(string label, string value, string brush) => Numbers.Children.Add(Make.Stack(0, Make.Text(label, "Caps", brush: "Text3Brush"), Make.Text(value, "ShelfTitle", brush: brush)));
            Number("NETWORK", Fmt.Speed(top.BytesPerSecond), "InstallBrush");
            Number("PEAK", Fmt.Speed(top.PeakBytesPerSecond), "TextBrush");
            Number("DISK", Fmt.Speed(top.DiskBytesPerSecond), "PlayBrush");
            if (top.Remaining != null) Number("TIME", Fmt.Eta(top.Remaining), "TextBrush");
            Graph.Set(Svc.Downloads.SpeedHistory);
        }

        var groups = new (string Title, List<DownloadItem> Items)[]
        {
            ("Now downloading", [.. items.Where(Active)]),
            ("Up next", [.. items.Where(d => d.State is DownloadState.Queued or DownloadState.Paused)]),
            ("Failed", [.. items.Where(d => d.State == DownloadState.Failed)]),
            ("Completed", [.. items.Where(d => d.State == DownloadState.Completed)])
        };
        var layout = string.Join('|', groups.SelectMany(g => g.Items.Select(i => $"{g.Title}{i.GameId}{i.BuildId}{i.State}")));
        if (layout != _layout || Sections.Children.Count == 0)
        {
            _layout = layout;
            _rows.Clear();
            Sections.Children.Clear();
            foreach (var (title, list) in groups)
            {
                if (list.Count == 0) continue;
                FrameworkElement tail = title == "Completed" ? Make.Button("Clear", "DownloadsClear", Svc.Downloads.ClearCompleted, "GhostButton") : new Border();
                var head = Make.Columns(12, (0, Make.Center(Make.Text(title, "ShelfTitle"))), (0, Make.Center(Make.Text($"({list.Count})", "Small", brush: "Text3Brush"))),
                    (-1, new Microsoft.UI.Xaml.Shapes.Rectangle { Style = Ui.Style("Separator"), VerticalAlignment = VerticalAlignment.Center }), (0, tail));
                head.Margin = new(0, Sections.Children.Count == 0 ? 0 : 16, 0, 2);
                head.MinHeight = 32;
                Sections.Children.Add(head);
                foreach (var d in list) Sections.Children.Add(Row(d));
            }
            if (Sections.Children.Count == 0) Sections.Children.Add(Make.Text("Games that you install or update appear here.", "Body2"));
        }
        foreach (var d in items) Fill(d);
    }

    Grid Row(DownloadItem d)
    {
        var g = GameStore.Find(d.GameId);
        var art = Make.Click(new ArtImage { Kind = "wide", DecodeWidth = 260, Stretch = Microsoft.UI.Xaml.Media.Stretch.UniformToFill, Title = d.Title, Url = g?.Landscape }, d.Title, "DownloadOpen_" + d.GameId, () => Nav.Game(d.GameId));
        (art.Width, art.Height) = (128, 60);
        var text = Make.Text("", "Small");
        var detail = Make.Text("", "Tiny");
        detail.HorizontalAlignment = HorizontalAlignment.Right;
        var bar = Make.Bar(0);
        bar.Visibility = Ui.Show(d.State is not (DownloadState.Completed or DownloadState.Failed or DownloadState.Queued));
        var tools = Make.Row(4);
        void Tool(string glyph, string name, Action run)
        {
            var b = new Button { Style = Ui.Style("IconButton"), Content = Make.Icon(glyph, 14) };
            AutomationProperties.SetName(b, $"{name} {d.Title}");
            AutomationProperties.SetAutomationId(b, $"Download{name.Replace(" ", "")}_{d.GameId}");
            ToolTipService.SetToolTip(b, name);
            b.Click += (_, _) => run();
            tools.Children.Add(b);
        }
        if (d.State == DownloadState.Downloading) Tool("\uE769", "Pause", () => Svc.Downloads.Pause(d.GameId));
        if (d.State == DownloadState.Paused) Tool("\uF5B0", "Resume", () => Svc.Downloads.Resume(d.GameId));
        if (d.State is DownloadState.Queued or DownloadState.Paused) Tool("\uE74A", "Move to top", () => Svc.Downloads.MoveToTop(d.GameId));
        if (d.State == DownloadState.Failed) Tool("\uE72C", "Retry", () => _ = Ui.Try(() => Svc.Downloads.EnqueueAsync(d.GameId)));
        if (d.State is not (DownloadState.Completed or DownloadState.Verifying or DownloadState.Installing)) Tool("\uE711", "Cancel", () => Svc.Downloads.Cancel(d.GameId));
        if (d.State == DownloadState.Completed && g is { State: GameState.Ready }) tools.Children.Add(Make.AsyncButton("Play", "DownloadPlay_" + d.GameId, () => GameActions.Play(g), "PlayButton"));
        var middle = Make.Stack(4, Make.Columns(12, (-1, Make.Text(d.Title)), (0, detail)), text, bar);
        var root = Make.Columns(16, (0, art), (-1, Make.Center(middle)), (0, Make.Center(tools)));
        root.Background = Ui.Brush("ElevatedBrush");
        root.CornerRadius = new(2);
        root.Padding = new(8, 8, 12, 8);
        if (g != null) root.ContextRequested += (_, e) => GameActions.ShowMenu(g, root, e);
        _rows[d.GameId + d.BuildId] = new(root, text, detail, bar);
        return root;
    }

    void Fill(DownloadItem d)
    {
        if (!_rows.TryGetValue(d.GameId + d.BuildId, out var r)) return;
        var kind = d.IsUpdate ? "Update to " + d.Version : "Version " + d.Version;
        r.Text.Text = d.State switch
        {
            DownloadState.Downloading => $"{kind}, {Fmt.Size(d.BytesDone)} of {Fmt.Size(d.BytesTotal)}",
            DownloadState.Preparing => kind + ", preparing",
            DownloadState.Verifying => kind + ", checking files",
            DownloadState.Installing => kind + ", installing",
            DownloadState.Paused => $"{kind}, paused at {Fmt.Size(d.BytesDone)} of {Fmt.Size(d.BytesTotal)}",
            DownloadState.Failed => d.Error ?? "The download failed.",
            DownloadState.Completed => kind + ", " + Fmt.Size(d.BytesTotal),
            _ => $"{kind}, {Fmt.Size(d.BytesTotal)}"
        };
        r.Text.Foreground = Ui.Brush(d.State == DownloadState.Failed ? "ErrorBrush" : "Text2Brush");
        r.Detail.Text = d.State == DownloadState.Completed ? Fmt.Ago(d.UpdatedAt) : d.State == DownloadState.Downloading ? Fmt.Eta(d.Remaining) : "";
        r.Bar.IsIndeterminate = d.State is DownloadState.Preparing;
        r.Bar.Value = d.BytesTotal > 0 ? 100.0 * d.BytesDone / d.BytesTotal : 0;
    }
}
