using System.ComponentModel;
using System.Diagnostics;
using System.Drawing.Drawing2D;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text.Json;
using Jockstar.Core;
using Microsoft.Extensions.Logging;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace Jockstar.Player;

/// <summary>The game window. Shows the native loading screen until the page reports that the project runs.</summary>
sealed class GameForm : Form
{
    readonly PlayerStart start;
    readonly PipeChannel channel;
    readonly JockstarPaths paths;
    readonly ILogger log;
    readonly LoadingView loading;
    readonly WebView2 web = new() { Dock = DockStyle.Fill, DefaultBackgroundColor = Color.Black };
    readonly System.Windows.Forms.Timer heartbeat = new() { Interval = 15_000 };
    readonly Stopwatch played = new();
    readonly ToastQueue toasts;

    GameContent? content;
    ProgressStore? store;
    PlayerBridge? bridge;
    string? session;
    bool running, closing, closed;
    bool fullscreen;
    Rectangle windowedBounds;
    bool windowedMaximized;
    long lastToggle;

    [DesignerSerializationVisibility(DesignerSerializationVisibility.Hidden)]
    public int ExitCode { get; private set; }

    public GameForm(PlayerStart start, PipeChannel channel, JockstarPaths paths, ILogger log)
    {
        (this.start, this.channel, this.paths, this.log) = (start, channel, paths, log);
        AutoScaleMode = AutoScaleMode.None; // sizes below are already in pixels of the screen
        Text = start.Title;
        BackColor = Color.Black;
        KeyPreview = true;
        MinimumSize = new Size(320, 240);
        try { Icon = Icon.ExtractAssociatedIcon(Environment.ProcessPath!); } catch (Exception e) when (e is IOException or ArgumentException) { }
        toasts = new ToastQueue(this, start.NotificationCorner, start.ReduceMotion);

        var area = Screen.FromPoint(Cursor.Position).WorkingArea;
        var (width, height) = WindowSizing.Fit(start.Window.Width, start.Window.Height, area.Width, area.Height);
        StartPosition = FormStartPosition.Manual;
        ClientSize = new Size(width, height);
        Location = new Point(area.X + (area.Width - Width) / 2, area.Y + (area.Height - Height) / 2);

        loading = new LoadingView(start.Title, start.ArtPath) { Dock = DockStyle.Fill };
        // The browser needs a visible parent to render, so it sits below the loading screen instead of being hidden.
        Controls.Add(loading);
        Controls.Add(web);
        web.KeyDown += (_, e) => OnShortcut(e);
        heartbeat.Tick += (_, _) => Touch(false);
        if (start.Window.Mode == "borderless") SetFullscreen(true);
    }

    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        var dark = 1;
        DwmSetWindowAttribute(Handle, 20, ref dark, sizeof(int)); // DWMWA_USE_IMMERSIVE_DARK_MODE
    }

    protected override async void OnShown(EventArgs e)
    {
        base.OnShown(e);
        Activate();
        _ = ListenAsync();
        try { await LoadAsync(); }
        catch (Exception) when (closing) { }
        catch (WebView2RuntimeNotFoundException ex) { Fail("webview2_missing", "Microsoft Edge WebView2 is missing on this PC. Run the Jockstar installer again to add it.", ex); }
        catch (JockstarException ex) { Fail(ex.Code, ex.Message, ex); }
        catch (Exception ex) { Fail("player_start", "The game could not start.", ex); }
    }

    async Task LoadAsync()
    {
        await SendAsync(new { t = "state", state = "loading" });
        content = await Task.Run(() => GameContent.Open(start, DateTimeOffset.UtcNow));
        loading.SetProgress(0.08);
        store = await Task.Run(() => new ProgressStore(new Db(paths.Database), paths));
        bridge = new PlayerBridge(start, content.Release, store);
        bridge.Achievement += OnAchievement;
        bridge.Presence += text => _ = SendAsync(new { t = "presence", text });
        bridge.Saved += slot => _ = SendAsync(new { t = "saved", slot });

        var options = new CoreWebView2EnvironmentOptions
        {
            // Every file is served from memory. The resolver rule makes sure that nothing else is ever looked up or reached.
            AdditionalBrowserArguments = "--autoplay-policy=no-user-gesture-required --host-resolver-rules=\"MAP * ~NOTFOUND\" "
                + "--force-webrtc-ip-handling-policy=disable_non_proxied_udp --disable-background-networking --disable-component-update",
            IsCustomCrashReportingEnabled = true, // crash dumps stay on this PC and are not sent to Microsoft
            AreBrowserExtensionsEnabled = false,
            AllowSingleSignOnUsingOSPrimaryAccount = false,
            Language = start.Language
        };
        var environment = await CoreWebView2Environment.CreateAsync(null, paths.WebView(start.GameId), options);
        if (closing) return;
        await web.EnsureCoreWebView2Async(environment);
        if (closing) return;
        Configure(web.CoreWebView2);
        loading.SetProgress(0.15);
        await web.CoreWebView2.AddScriptToExecuteOnDocumentCreatedAsync(HostScript(content.Release.Runtime.MouseLock));
        web.CoreWebView2.Navigate(GameContent.Origin + "/index.html");
    }

    void Configure(CoreWebView2 core)
    {
        var s = core.Settings;
        s.AreDevToolsEnabled = s.AreDefaultContextMenusEnabled = s.AreBrowserAcceleratorKeysEnabled = s.IsStatusBarEnabled = false;
        s.IsZoomControlEnabled = s.IsPinchZoomEnabled = s.IsSwipeNavigationEnabled = false;
        s.IsGeneralAutofillEnabled = s.IsPasswordAutosaveEnabled = s.AreHostObjectsAllowed = s.IsBuiltInErrorPageEnabled = false;
        s.IsReputationCheckingRequired = false; // there is no web address to check
        s.IsWebMessageEnabled = s.IsScriptEnabled = true;

        core.AddWebResourceRequestedFilter("*", CoreWebView2WebResourceContext.All, CoreWebView2WebResourceRequestSourceKinds.All);
        core.WebResourceRequested += (_, e) =>
        {
            ContentResponse r;
            try { r = content!.Serve(e.Request.Method, e.Request.Uri); }
            catch (JockstarException ex)
            {
                BeginInvoke(() => Fail(ex.Code, "The game files are damaged. Repair the game in the launcher.", ex));
                r = new(500, "Damaged", "Cache-Control: no-store", []);
            }
            e.Response = core.Environment.CreateWebResourceResponse(new MemoryStream(r.Body, writable: false), r.Status, r.Reason, r.Headers);
        };
        core.NavigationStarting += (_, e) => e.Cancel = !e.Uri.StartsWith(GameContent.Origin + "/", StringComparison.Ordinal);
        core.FrameNavigationStarting += (_, e) => e.Cancel = !(e.Uri.StartsWith("blob:" + GameContent.Origin, StringComparison.Ordinal) || e.Uri.StartsWith("data:", StringComparison.Ordinal) || e.Uri.StartsWith("about:", StringComparison.Ordinal));
        core.NewWindowRequested += (_, e) => e.Handled = true;
        core.DownloadStarting += (_, e) => e.Cancel = e.Handled = true;
        core.LaunchingExternalUriScheme += (_, e) => e.Cancel = true;
        core.PermissionRequested += (_, e) =>
        {
            // Mouse lock is decided by the page policy and fullscreen by this window. Neither asks here.
            e.State = e.PermissionKind == CoreWebView2PermissionKind.Autoplay ? CoreWebView2PermissionState.Allow : CoreWebView2PermissionState.Deny;
            e.SavesInProfile = false;
        };
        core.WindowCloseRequested += (_, _) => Close();
        core.ContainsFullScreenElementChanged += (_, _) => SetFullscreen(core.ContainsFullScreenElement);
        core.WebMessageReceived += OnMessage;
        core.NavigationCompleted += (_, e) =>
        {
            if (!e.IsSuccess && !closing && !running) Fail("page_failed", "The game could not be loaded.", null, e.WebErrorStatus.ToString());
        };
        core.ProcessFailed += (_, e) =>
        {
            log.LogError("Browser process failed: {Kind} {Reason} {Code}", e.ProcessFailedKind, e.Reason, e.ExitCode);
            if (e.ProcessFailedKind is CoreWebView2ProcessFailedKind.BrowserProcessExited or CoreWebView2ProcessFailedKind.RenderProcessExited)
                Fail("game_crashed", "The game stopped unexpectedly. Your saved progress is safe.");
        };
    }

    /// <summary>
    /// Runs before the page: applies the volume, because WebView2 only offers mute, and reports loading progress from the
    /// elements that the TurboWarp packager puts into every page (#loading, #loading-inner, #error, #error-message).
    /// </summary>
    string HostScript(bool mouseLock) => $$"""
        (() => {
          if (window.top !== window) return;
          const volume = {{Math.Clamp(start.Volume, 0, 1).ToString(CultureInfo.InvariantCulture)}};
          if (volume < 1) {
            const connect = AudioNode.prototype.connect, masters = new WeakMap();
            AudioNode.prototype.connect = function (target, ...rest) {
              if (!(target instanceof AudioDestinationNode)) return connect.call(this, target, ...rest);
              let master = masters.get(target);
              if (!master) {
                master = target.context.createGain();
                master.gain.value = volume;
                connect.call(master, target);
                masters.set(target, master);
              }
              connect.call(this, master, ...rest);
              return target;
            };
          }
          if (!{{(mouseLock ? "true" : "false")}}) Element.prototype.requestPointerLock = () => Promise.reject(new DOMException('Not allowed', 'NotAllowedError'));
          const post = m => window.chrome.webview.postMessage({ host: 1, ...m });
          let last = -1, misses = 0;
          const timer = setInterval(() => {
            if (document.readyState === 'loading') return;
            const get = id => document.getElementById(id), error = get('error'), loading = get('loading');
            if (error && !error.hidden) {
              clearInterval(timer);
              post({ error: String((get('error-message') || error).textContent).slice(0, 500) });
            } else if (loading ? loading.hidden : ++misses > 10) {
              clearInterval(timer);
              requestAnimationFrame(() => post({ running: true }));
            } else {
              const inner = get('loading-inner'), value = inner ? parseFloat(inner.style.width) || 0 : 0;
              if (value !== last) post({ progress: last = value });
            }
          }, 100);
        })();
        """;

    void OnMessage(object? sender, CoreWebView2WebMessageReceivedEventArgs e)
    {
        var json = e.WebMessageAsJson;
        if (json.StartsWith("{\"host\":1,", StringComparison.Ordinal) && e.Source.StartsWith(GameContent.Origin + "/", StringComparison.Ordinal))
        {
            OnHostMessage(json);
            return;
        }
        if (bridge?.Handle(e.Source, json) is { } reply && !closed) web.CoreWebView2.PostWebMessageAsJson(reply);
    }

    void OnHostMessage(string json)
    {
        JsonElement m;
        try { m = Json.Read<JsonElement>(json); }
        catch (JsonException) { return; }
        if (m.TryGetProperty("progress", out var p) && p.TryGetDouble(out var percent)) loading.SetProgress(0.15 + percent / 100 * 0.85);
        else if (m.TryGetProperty("running", out _)) OnRunning();
        else if (m.TryGetProperty("error", out var error) && !running) Fail("game_error", "The game could not start. " + error.GetString());
    }

    void OnRunning()
    {
        if (running || closing) return;
        running = true;
        loading.SetProgress(1);
        session = store!.BeginSession(start.Player.Id, start.GameId, Environment.ProcessId);
        played.Start();
        heartbeat.Start();
        Controls.Remove(loading);
        loading.Dispose();
        web.Focus();
        _ = SendAsync(new { t = "state", state = "running" });
        log.LogInformation("{Game} runs", start.GameId);
    }

    void Touch(bool end)
    {
        if (session == null) return;
        try { store!.TouchSession(session, played.Elapsed, end); }
        catch (Microsoft.Data.Sqlite.SqliteException e) { log.LogWarning("Play time was not stored: {Message}", e.Message); }
    }

    void OnAchievement(AchievementDef def, int progress, bool unlocked)
    {
        _ = SendAsync(new { t = "achievement", id = def.Id, progress, unlocked });
        if (unlocked && start.Toasts) toasts.Show(def.Name, def.Description, LoadIcon(def.Icon));
    }

    Image? LoadIcon(string? icon)
    {
        if (string.IsNullOrEmpty(icon)) return null;
        try
        {
            var data = content!.ReadFile(icon) ?? content.ReadFile("jockstar/" + icon);
            if (data == null && Uri.TryCreate(LauncherConfig.Load(paths.LauncherFile).Server, icon, out var url) && File.Exists(paths.ArtFile(url))) data = File.ReadAllBytes(paths.ArtFile(url));
            return data == null ? null : Image.FromStream(new MemoryStream(data));
        }
        catch (Exception e) when (e is ArgumentException or IOException or JockstarException or ExternalException or JsonException) { return null; } // the toast draws a trophy instead
    }

    async Task SendAsync(object message)
    {
        // The game goes on when the launcher is closed. Everything important is already in the database.
        try { await channel.SendAsync(message); }
        catch (Exception e) when (e is IOException or ObjectDisposedException or InvalidOperationException) { }
    }

    async Task ListenAsync()
    {
        try
        {
            while (await channel.ReadLineAsync() is { } line)
                if (Json.Read<JsonElement>(line).TryGetProperty("t", out var t) && t.GetString() == "stop")
                {
                    Close();
                    return;
                }
        }
        catch (Exception e) when (e is JsonException or InvalidDataException or InvalidOperationException) { log.LogWarning("The launcher sent something unreadable: {Message}", e.Message); }
    }

    public void Fail(string code, string message, Exception? error = null, string? detail = null)
    {
        if (closing) return;
        closing = true;
        ExitCode = 1;
        log.LogError(error, "{Code} {Message} {Detail}", code, message, detail);
        _ = SendAsync(new { t = "error", code, message });
        SetFullscreen(false);
        Dialogs.Error(start.Title, message, this);
        Finish();
    }

    protected override async void OnFormClosing(FormClosingEventArgs e)
    {
        base.OnFormClosing(e);
        if (closed) return;
        if (e.CloseReason == CloseReason.WindowsShutDown)
        {
            Touch(true); // saves are stored the moment they arrive, so Windows does not have to wait
            return;
        }
        e.Cancel = true;
        if (closing) return;
        closing = true;
        Hide();
        if (running && web.CoreWebView2 != null)
        {
            bridge!.Closing = true;
            try
            {
                // The SDK sends its waiting saves on pagehide. They arrive as messages before the script result does.
                await web.CoreWebView2.ExecuteScriptAsync("window.dispatchEvent(new Event('pagehide'))").WaitAsync(TimeSpan.FromSeconds(2));
                await Task.Delay(100);
            }
            catch (Exception ex) when (ex is TimeoutException or InvalidOperationException or COMException) { log.LogWarning("The game did not answer while closing: {Message}", ex.Message); }
        }
        Finish();
    }

    async void Finish()
    {
        if (closed) return;
        closed = true;
        heartbeat.Stop();
        Touch(true);
        try { await SendAsync(new { t = "state", state = "exited", code = ExitCode }).WaitAsync(TimeSpan.FromSeconds(1)); }
        catch (TimeoutException) { }
        Close();
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            toasts.Dispose();
            heartbeat.Dispose();
            web.Dispose();
            content?.Dispose();
        }
        base.Dispose(disposing);
    }

    // ---- window ----

    protected override void OnKeyDown(KeyEventArgs e)
    {
        OnShortcut(e);
        base.OnKeyDown(e);
    }

    void OnShortcut(KeyEventArgs e)
    {
        if (e.KeyCode != Keys.F11 && !(e.Alt && e.KeyCode == Keys.Enter)) return;
        e.Handled = e.SuppressKeyPress = true;
        // A held key repeats, and the same press can arrive from the browser and from the window.
        if (Environment.TickCount64 - lastToggle < 250) return;
        lastToggle = Environment.TickCount64;
        SetFullscreen(!fullscreen);
    }

    void SetFullscreen(bool on)
    {
        if (fullscreen == on) return;
        fullscreen = on;
        if (on)
        {
            windowedMaximized = WindowState == FormWindowState.Maximized;
            WindowState = FormWindowState.Normal;
            windowedBounds = Bounds;
            FormBorderStyle = FormBorderStyle.None;
            Bounds = Screen.FromRectangle(windowedBounds).Bounds;
        }
        else
        {
            FormBorderStyle = FormBorderStyle.Sizable;
            Bounds = windowedBounds;
            if (windowedMaximized) WindowState = FormWindowState.Maximized;
        }
    }

    protected override void WndProc(ref Message m)
    {
        const int WM_SIZING = 0x214;
        if (m.Msg == WM_SIZING && start.Window is { Width: > 0, Height: > 0 } && content?.Release.Runtime.ResizeMode != "stretch")
        {
            var r = Marshal.PtrToStructure<RECT>(m.LParam);
            var frame = Size - ClientSize;
            var ratio = (double)start.Window.Width / start.Window.Height;
            var edge = m.WParam.ToInt32(); // 1 left, 2 right, 3 top, 4 top left, 5 top right, 6 bottom, 7 bottom left, 8 bottom right
            if (edge is 3 or 6) r.Right = r.Left + frame.Width + (int)Math.Round((r.Bottom - r.Top - frame.Height) * ratio);
            else
            {
                var height = frame.Height + (int)Math.Round((r.Right - r.Left - frame.Width) / ratio);
                if (edge is 4 or 5) r.Top = r.Bottom - height;
                else r.Bottom = r.Top + height;
            }
            Marshal.StructureToPtr(r, m.LParam, false);
            m.Result = 1;
            return;
        }
        base.WndProc(ref m);
    }

    protected override void OnDpiChanged(DpiChangedEventArgs e)
    {
        // Fullscreen already fills the new screen. The suggested size would leave a border.
        if (fullscreen) e.Cancel = true;
        base.OnDpiChanged(e);
    }

    [StructLayout(LayoutKind.Sequential)]
    struct RECT { public int Left, Top, Right, Bottom; }

    [DllImport("dwmapi.dll")]
    static extern int DwmSetWindowAttribute(IntPtr window, int attribute, ref int value, int size);
}

/// <summary>Game art, title, and a gold progress line, drawn without the browser.</summary>
sealed class LoadingView : Control
{
    static readonly Color Gold = Color.FromArgb(0xFF, 0xB7, 0x2B);
    readonly string title;
    readonly Image? art;
    readonly System.Windows.Forms.Timer timer = new() { Interval = 16 };
    double target, shown;

    public LoadingView(string title, string? artPath)
    {
        this.title = title;
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
        SetStyle(ControlStyles.Selectable, false);
        try { if (artPath != null) art = Image.FromStream(new MemoryStream(File.ReadAllBytes(artPath))); }
        catch (Exception e) when (e is ArgumentException or IOException or UnauthorizedAccessException or ExternalException) { } // for example WebP, which GDI+ cannot read
        timer.Tick += (_, _) =>
        {
            shown = Math.Min(target, shown + Math.Max(0.002, (target - shown) * 0.18));
            if (shown >= target) timer.Stop();
            Invalidate();
        };
    }

    public void SetProgress(double value)
    {
        if (IsDisposed) return;
        target = Math.Max(target, Math.Clamp(value, 0, 1));
        timer.Start();
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.Clear(Color.FromArgb(0x0C, 0x0C, 0x0E));
        if (Width < 1 || Height < 1) return;
        if (art != null)
        {
            var scale = Math.Max((float)Width / art.Width, (float)Height / art.Height);
            var (w, h) = (art.Width * scale, art.Height * scale);
            g.InterpolationMode = InterpolationMode.HighQualityBilinear;
            g.DrawImage(art, (Width - w) / 2, (Height - h) / 2, w, h);
            using var shade = new LinearGradientBrush(ClientRectangle, Color.FromArgb(90, 0, 0, 0), Color.FromArgb(235, 8, 8, 10), LinearGradientMode.Vertical);
            g.FillRectangle(shade, ClientRectangle);
        }
        var unit = Math.Max(8f, Math.Min(Width, Height * 1.6f) / 100f);
        var margin = unit * 6;
        using var font = new Font("Segoe UI Semibold", unit * 4.6f, GraphicsUnit.Pixel);
        using var small = new Font("Segoe UI", unit * 1.9f, GraphicsUnit.Pixel);
        using var muted = new SolidBrush(Color.FromArgb(170, 170, 176));
        using var format = new StringFormat(StringFormatFlags.NoWrap) { Trimming = StringTrimming.EllipsisCharacter, LineAlignment = StringAlignment.Far };
        g.TextRenderingHint = System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;
        var line = Height - margin;
        g.DrawString(title, font, Brushes.White, new RectangleF(margin - unit * 0.6f, line - unit * 12, Width - margin * 2, unit * 7.5f), format);
        g.DrawString("Loading", small, muted, new RectangleF(margin, line - unit * 4.6f, Width - margin * 2, unit * 3.2f), format);
        var bar = Math.Max(2f, unit * 0.45f);
        using var track = new SolidBrush(Color.FromArgb(46, 255, 255, 255));
        using var gold = new SolidBrush(Gold);
        g.FillRectangle(track, margin, line, Width - margin * 2, bar);
        g.FillRectangle(gold, margin, line, (float)((Width - margin * 2) * shown), bar);
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            timer.Dispose();
            art?.Dispose();
        }
        base.Dispose(disposing);
    }
}
