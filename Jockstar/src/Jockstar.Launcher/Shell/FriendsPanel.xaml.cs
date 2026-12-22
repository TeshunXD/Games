using Jockstar.Core;
using Jockstar.Launcher.Controls;
using Jockstar.Launcher.Dialogs;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;
using Microsoft.UI.Xaml.Media.Animation;

namespace Jockstar.Launcher.Shell;

public sealed partial class FriendsPanel : UserControl
{
    public static readonly (string Mode, string Text)[] Modes = [("online", "Online"), ("away", "Away"), ("busy", "Do not disturb"), ("invisible", "Invisible")];

    readonly Dictionary<string, int> _unread = [];
    readonly HashSet<string> _closed = [];
    UserSummary? _chat;
    string? _oldest;
    int _search;
    IReadOnlyList<UserSummary>? _results;
    bool _started;

    public int UnreadCount => _unread.Values.Sum();

    public FriendsPanel() => InitializeComponent();

    public void Start()
    {
        Rebuild();
        if (_started) return;
        _started = true;
        foreach (var (mode, text) in Modes)
        {
            var i = new MenuFlyoutItem { Text = text };
            i.Click += (_, _) => _ = Ui.Try(() => Svc.Account.UpdateProfileAsync(new ProfilePatch(PresenceMode: mode)));
            StatusMenu.Items.Add(i);
        }
        Svc.Social.Changed += () => Ui.Post(Rebuild);
        Svc.Account.Changed += () => Ui.Post(Rebuild);
        Svc.Social.MessageReceived += (m, from) => Ui.Post(() =>
        {
            if (_chat?.Id == from.Id) Append(m);
            if (IsChatOpen(from.Id) && App.Window.IsForeground) return;
            _unread[from.Id] = _unread.GetValueOrDefault(from.Id) + 1;
            Rebuild();
            App.Window.RefreshStatus();
        });
    }

    public void Toggle(bool on)
    {
        if (on == (Visibility == Visibility.Visible)) return;
        Visibility = Ui.Show(on);
        if (!on) return;
        Rebuild();
        if (Theme.Motion)
        {
            var move = new Microsoft.UI.Xaml.Media.TranslateTransform();
            RenderTransform = move;
            var a = new DoubleAnimation { From = 40, To = 0, Duration = new(TimeSpan.FromMilliseconds(180)), EasingFunction = new CubicEase { EasingMode = EasingMode.EaseOut } };
            Storyboard.SetTarget(a, move);
            Storyboard.SetTargetProperty(a, "X");
            new Storyboard { Children = { a } }.Begin();
        }
        if (_chat != null) MarkRead(_chat.Id);
    }

    public void FocusSearch() { ShowList(); SearchBox.Focus(FocusState.Programmatic); }
    public bool IsChatOpen(string id) => Visibility == Visibility.Visible && _chat?.Id == id;
    void Close_Click(object s, RoutedEventArgs e) => Toggle(false);

    void Rebuild()
    {
        if (Svc.Account.Current is not { } me) { Sections.Children.Clear(); _unread.Clear(); ShowList(); return; }
        MyAvatar.Id = me.Avatar;
        MyAvatar.Presence = me.Presence;
        MyName.Text = me.DisplayName;
        MyStatus.Text = Svc.Account.Online ? PresenceView.Text(me.Presence ?? new("online", null, null)) : "Not connected";
        MyStatus.Foreground = Svc.Account.Online ? PresenceView.Brush(me.Presence ?? new("online", null, null)) : Ui.Brush("Text3Brush");
        var list = Svc.Social.List;
        if (_chat != null && list.Friends.FirstOrDefault(f => f.Id == _chat.Id) is { } fresh) { _chat = fresh; ShowChatHead(); }
        Sections.Children.Clear();
        if (_results != null)
        {
            Section("results", "Players", _results.Count, () => _results.Select(ResultRow), alwaysOpen: true);
            if (_results.Count == 0) Note("No player has that name.");
            return;
        }
        if (!Svc.Account.Online) Note("You are offline. Friends and messages come back when Jockstar can connect.");
        Section("in", "Friend requests", list.Incoming.Count, () => list.Incoming.Select(r => Row(r.User, "Wants to be your friend",
            ("\uE73E", "Accept", () => Ui.Try(() => Svc.Social.RespondAsync(r.Id, true))), ("\uE711", "Decline", () => Ui.Try(() => Svc.Social.RespondAsync(r.Id, false))))));
        var online = list.Friends.Where(f => PresenceView.Online(f.Presence)).OrderBy(f => f.Presence!.State == "playing" ? 0 : 1).ThenBy(f => f.DisplayName).ToList();
        Section("on", "Online friends", online.Count, () => online.Select(FriendRow));
        var off = list.Friends.Except(online).OrderBy(f => f.DisplayName).ToList();
        Section("off", "Offline", off.Count, () => off.Select(FriendRow));
        Section("out", "Sent requests", list.Outgoing.Count, () => list.Outgoing.Select(r => Row(r.User, "Waiting for an answer", ("\uE711", "Cancel request", () => Ui.Try(() => Svc.Social.CancelRequestAsync(r.Id))))));
        Section("block", "Blocked", list.Blocked.Count, () => list.Blocked.Select(u => Row(u, "Blocked", ("\uE785", "Unblock", () => Ui.Try(() => Svc.Social.SetBlockedAsync(u.Id, false))))));
        if (Svc.Account.Online && list.Friends.Count == 0 && list.Incoming.Count == 0) Note("You have no friends here yet. Search for a player name above to send a request.");
    }

    void Note(string text) => Sections.Children.Add(new TextBlock { Text = text, Style = Ui.Style("Small"), TextWrapping = TextWrapping.Wrap, Margin = new(16, 14, 16, 8) });

    void Section(string key, string title, int count, Func<IEnumerable<UIElement>> rows, bool alwaysOpen = false)
    {
        if (count == 0) return;
        var open = alwaysOpen || !_closed.Contains(key);
        var head = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 8, Padding = new(12, 7, 12, 7) };
        head.Children.Add(new FontIcon { Glyph = open ? "\uE70D" : "\uE76C", Style = Ui.Style("Icon"), FontSize = 9 });
        head.Children.Add(new TextBlock { Text = title.ToUpperInvariant(), Style = Ui.Style("Caps") });
        head.Children.Add(new TextBlock { Text = $"({count})", Style = Ui.Style("Tiny") });
        var b = new Button { Style = Ui.Style("BareButton"), HorizontalAlignment = HorizontalAlignment.Stretch, Content = head };
        AutomationProperties.SetName(b, $"{title}, {count}");
        b.Click += (_, _) => { if (!_closed.Remove(key)) _closed.Add(key); Rebuild(); };
        Sections.Children.Add(b);
        if (open) foreach (var r in rows()) Sections.Children.Add(r);
    }

    Grid Row(UserSummary u, string text, params (string Glyph, string Name, Func<Task> Run)[] actions)
    {
        var g = new Grid { Padding = new(12, 5, 8, 5), ColumnSpacing = 10, Background = Ui.Brush("ClearBrush"), ColumnDefinitions = { new() { Width = GridLength.Auto }, new(), new() { Width = GridLength.Auto } } };
        g.Children.Add(new Avatar { Size = 34, User = u });
        var t = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
        t.Children.Add(new TextBlock { Text = u.DisplayName, Style = Ui.Style("Body"), FontSize = 13.5, Foreground = PresenceView.Online(u.Presence) ? PresenceView.Brush(u.Presence) : Ui.Brush("Text2Brush") });
        t.Children.Add(new TextBlock { Text = text, Style = Ui.Style("Tiny") });
        Grid.SetColumn(t, 1);
        g.Children.Add(t);
        var side = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center };
        foreach (var (glyph, name, run) in actions)
        {
            var b = new Button { Style = Ui.Style("IconButton"), Width = 28, Height = 28, Content = new FontIcon { Glyph = glyph, Style = Ui.Style("Icon"), FontSize = 13 } };
            AutomationProperties.SetName(b, $"{name} {u.DisplayName}");
            ToolTipService.SetToolTip(b, name);
            b.Click += async (_, _) => { b.IsEnabled = false; await run(); b.IsEnabled = true; };
            side.Children.Add(b);
        }
        Grid.SetColumn(side, 2);
        g.Children.Add(side);
        return g;
    }

    UIElement FriendRow(UserSummary u)
    {
        var g = Row(u, PresenceView.Text(u.Presence));
        if (_unread.GetValueOrDefault(u.Id) is > 0 and var n)
        {
            var badge = new Border { Background = Ui.Brush("AccentBrush"), CornerRadius = new(2), Padding = new(5, 0, 5, 1), VerticalAlignment = VerticalAlignment.Center, Margin = new(0, 0, 6, 0), Child = new TextBlock { Text = n.ToString(), FontSize = 11, FontWeight = Microsoft.UI.Text.FontWeights.Bold, Foreground = Ui.Brush("OnAccentBrush") } };
            Grid.SetColumn(badge, 2);
            g.Children.Add(badge);
        }
        var b = new Button { Style = Ui.Style("BareButton"), HorizontalAlignment = HorizontalAlignment.Stretch, Content = g };
        AutomationProperties.SetName(b, $"{u.DisplayName}, {PresenceView.Text(u.Presence)}");
        AutomationProperties.SetAutomationId(b, "Friend_" + u.Username);
        b.Click += (_, _) => OpenChat(u);
        b.ContextRequested += (_, e) => { e.Handled = true; FriendMenu(u).ShowAt(b); };
        return b;
    }

    MenuFlyout FriendMenu(UserSummary u)
    {
        var m = new MenuFlyout();
        void Add(string text, Action run) { var i = new MenuFlyoutItem { Text = text }; i.Click += (_, _) => run(); m.Items.Add(i); }
        Add("Send message", () => OpenChat(u));
        Add("View profile", () => Nav.Profile(u.Username));
        if (u.Presence is { State: "playing", GameId: { } id } && GameStore.Find(id) != null) Add("View game", () => Nav.Game(id));
        m.Items.Add(new MenuFlyoutSeparator());
        Add("Remove friend", async () => { if (await Dialog.Confirm($"Remove {u.DisplayName}?", "You will no longer see each other online or be able to chat.", "Remove")) await Ui.Try(() => Svc.Social.RemoveAsync(u.Id)); });
        Add("Block", async () => { if (await Dialog.Confirm($"Block {u.DisplayName}?", "They cannot send you requests or messages.", "Block")) await Ui.Try(() => Svc.Social.SetBlockedAsync(u.Id, true)); });
        return m;
    }

    Grid ResultRow(UserSummary u)
    {
        var list = Svc.Social.List;
        var profile = ("\uE77B", "View profile of", (Func<Task>)(() => { Nav.Profile(u.Username); return Task.CompletedTask; }));
        if (u.Id == Svc.Account.Current?.Id) return Row(u, "This is you", profile);
        if (list.Friends.Any(f => f.Id == u.Id)) return Row(u, "Already your friend", profile);
        if (list.Outgoing.Any(f => f.User.Id == u.Id)) return Row(u, "Request sent", profile);
        return Row(u, "@" + u.Username, profile, ("\uE710", "Add friend", async () =>
        {
            if (await Ui.Try(() => Svc.Social.SendRequestAsync(u.Username))) Toasts.Info($"A request was sent to {u.DisplayName}.");
        }));
    }

    async void Search_TextChanged(object s, TextChangedEventArgs e)
    {
        var n = ++_search;
        var q = SearchBox.Text.Trim();
        if (q.Length < 2) { _results = null; Rebuild(); return; }
        await Task.Delay(300);
        if (n != _search) return;
        IReadOnlyList<UserSummary> found = [];
        await Ui.Try(async () => found = await Svc.Social.SearchAsync(q));
        if (n != _search) return;
        _results = found;
        Rebuild();
    }

    // Chat

    void ShowList() { _chat = null; ChatView.Visibility = Visibility.Collapsed; ListView.Visibility = Visibility.Visible; }
    void ChatBack_Click(object s, RoutedEventArgs e) { ShowList(); Rebuild(); }

    void MarkRead(string id)
    {
        if (!_unread.Remove(id)) return;
        App.Window.RefreshStatus();
    }

    void ShowChatHead()
    {
        ChatAvatar.User = _chat;
        ChatName.Text = _chat!.DisplayName;
        ChatState.Text = PresenceView.Text(_chat.Presence);
        ChatState.Foreground = PresenceView.Brush(_chat.Presence);
    }

    public async void OpenChat(UserSummary u)
    {
        _chat = u;
        _oldest = null;
        ShowChatHead();
        MarkRead(u.Id);
        ListView.Visibility = Visibility.Collapsed;
        ChatView.Visibility = Visibility.Visible;
        Messages.Children.Clear();
        OlderButton.Visibility = Visibility.Collapsed;
        ChatNote.Text = "Loading messages...";
        ChatNote.Visibility = Visibility.Visible;
        await Load(u);
        ChatBox.Focus(FocusState.Programmatic);
    }

    async Task Load(UserSummary u)
    {
        try
        {
            var page = await Svc.Social.GetMessagesAsync(u.Id, _oldest);
            if (_chat?.Id != u.Id) return;
            var first = _oldest == null;
            foreach (var m in page) Messages.Children.Insert(0, Bubble(m));
            if (page.Count > 0) _oldest = page[^1].Id;
            OlderButton.Visibility = Ui.Show(page.Count >= 30);
            ChatNote.Visibility = Ui.Show(Messages.Children.Count == 0);
            ChatNote.Text = $"Say hello to {u.DisplayName}.";
            if (first) ScrollDown();
        }
        catch (Exception e) { ChatNote.Visibility = Visibility.Visible; ChatNote.Text = Ui.Message(e); }
    }

    void Older_Click(object s, RoutedEventArgs e) { if (_chat != null) _ = Load(_chat); }

    void ScrollDown() => App.Queue.TryEnqueue(Microsoft.UI.Dispatching.DispatcherQueuePriority.Low, () => ChatScroll.ChangeView(null, ChatScroll.ScrollableHeight + 200, null, true));

    void Append(ChatMessage m) { ChatNote.Visibility = Visibility.Collapsed; Messages.Children.Add(Bubble(m)); ScrollDown(); }

    static Border Bubble(ChatMessage m)
    {
        var mine = m.FromUserId == Svc.Account.Current?.Id;
        var t = new StackPanel();
        t.Children.Add(new TextBlock { Text = m.Text, Style = Ui.Style("Body"), FontSize = 13.5, TextWrapping = TextWrapping.Wrap, TextTrimming = TextTrimming.None, IsTextSelectionEnabled = true });
        t.Children.Add(new TextBlock { Text = Fmt.Time(m.SentAt), Style = Ui.Style("Tiny"), FontSize = 11, HorizontalAlignment = mine ? HorizontalAlignment.Right : HorizontalAlignment.Left });
        return new Border
        {
            Child = t, Background = Ui.Brush(mine ? "SelectedBrush" : "ElevatedBrush"), CornerRadius = new(4), Padding = new(10, 6, 10, 5), MaxWidth = 250, Margin = new(0, 1, 0, 1),
            HorizontalAlignment = mine ? HorizontalAlignment.Right : HorizontalAlignment.Left
        };
    }

    void ChatBox_PreviewKeyDown(object s, KeyRoutedEventArgs e)
    {
        var shift = Microsoft.UI.Input.InputKeyboardSource.GetKeyStateForCurrentThread(Windows.System.VirtualKey.Shift).HasFlag(Windows.UI.Core.CoreVirtualKeyStates.Down);
        if (e.Key != Windows.System.VirtualKey.Enter || shift) return;
        e.Handled = true;
        Send();
    }

    void Send_Click(object s, RoutedEventArgs e) => Send();

    async void Send()
    {
        var text = ChatBox.Text.Trim();
        if (_chat is not { } to || text.Length == 0) return;
        ChatBox.Text = "";
        if (!await Ui.Try(async () =>
        {
            var sent = await Svc.Social.SendMessageAsync(to.Id, text);
            if (_chat?.Id == to.Id) Append(sent);
        }) && _chat?.Id == to.Id && ChatBox.Text.Length == 0) ChatBox.Text = text;
    }
}
