using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text.Json;
using Jockstar.Core;
using Microsoft.Extensions.Logging;
using static Jockstar.Player.Gtk;

namespace Jockstar.Player;

/// <summary>The game window on Linux. It serves the package from memory through its own URI scheme, like the Windows player does through WebView2.</summary>
sealed class GameWindow(PlayerStart start, PipeChannel channel, JockstarPaths paths, ILogger log)
{
    const string Origin = "jockstar://game";
    delegate int Idle(nint data);
    delegate int Event(nint widget, nint e, nint data);
    delegate void Signal(nint sender, nint arg, nint data);
    delegate int Decide(nint view, nint decision, int type, nint data);
    delegate void Ended(nint view, int reason, nint data);

    readonly List<Delegate> alive = []; // native code calls these, so the collector must keep them
    readonly Stopwatch played = new();
    readonly Queue<(AchievementDef Def, byte[]? Icon)> toasts = new();
    nint window, overlay, view, loading, bar;
    GameContent? content;
    ProgressStore? store;
    PlayerBridge? bridge;
    string? session;
    bool running, closing, fullscreen, toasting;
    long lastToggle;
    Timer? heartbeat;
    int exitCode;

    nint Keep(Delegate d) { alive.Add(d); return Marshal.GetFunctionPointerForDelegate(d); }

    void Post(Action run)
    {
        GCHandle self = default;
        Idle once = data =>
        {
            try { run(); }
            catch (Exception e) { log.LogError(e, "Window call failed"); }
            finally { self.Free(); }
            return 0; // GLib then removes the source
        };
        self = GCHandle.Alloc(once);
        g_idle_add_full(0, Marshal.GetFunctionPointerForDelegate(once), 0, 0);
    }

    void Send(object message) => _ = SendAsync(message);
    async Task SendAsync(object message)
    {
        try { await channel.SendAsync(message); }
        catch (Exception e) when (e is IOException or ObjectDisposedException or InvalidOperationException) { }
    }

    public int Run()
    {
        g_set_prgname("jockstar-" + start.GameId);
        if (gtk_init_check(0, 0) == 0) throw new InvalidOperationException("There is no display.");
        Build();
        using var term = PosixSignalRegistration.Create(PosixSignal.SIGTERM, c => { c.Cancel = true; Post(Close); });
        _ = Task.Run(ListenAsync);
        Send(new { t = "state", state = "loading" });
        _ = Task.Run(() =>
        {
            try
            {
                content = GameContent.Open(start, DateTimeOffset.UtcNow);
                store = new ProgressStore(new Db(paths.Database), paths);
                bridge = new PlayerBridge(start, content.Release, store);
                bridge.Achievement += OnAchievement;
                bridge.Presence += text => Send(new { t = "presence", text });
                bridge.Saved += slot => Send(new { t = "saved", slot });
                Post(OpenPage);
            }
            catch (JockstarException e) { Post(() => Fail(e.Code, e.Message, e)); }
            catch (Exception e) { Post(() => Fail("player_start", "The game could not start.", e)); }
        });
        gtk_main();
        content?.Dispose();
        return exitCode;
    }

    unsafe void Build()
    {
        var css = gtk_css_provider_new();
        gtk_css_provider_load_from_data(css, """
            #jk-window { background: #000; }
            #jk-loading { background: #0C0C0E; padding: 48px; }
            #jk-title { color: #fff; font-size: 34px; font-weight: 600; }
            #jk-sub { color: #AAAAB0; font-size: 14px; }
            #jk-loading progress { background: #FFB72B; border: none; border-radius: 0; min-height: 4px; }
            #jk-loading trough { background: rgba(255,255,255,.18); border: none; border-radius: 0; min-height: 4px; }
            #jk-toast { background: #1B2027; border: 1px solid #39424D; border-left: 3px solid #FFB72B; padding: 10px 16px 10px 10px; margin: 16px; }
            #jk-toast-head { color: #FFB72B; font-size: 11px; font-weight: 600; }
            #jk-toast-name { color: #F2F4F7; font-size: 15px; font-weight: 600; }
            #jk-toast-text { color: #AAB2BD; font-size: 12px; }
            """, -1, 0);
        gtk_style_context_add_provider_for_screen(gdk_screen_get_default(), css, 800);
        window = gtk_window_new(0);
        gtk_widget_set_name(window, "jk-window");
        gtk_window_set_title(window, start.Title);
        var icon = Path.Combine(AppContext.BaseDirectory, "Assets", "mark-256.png");
        if (File.Exists(icon)) gtk_window_set_icon_from_file(window, icon, 0);
        var display = gdk_display_get_default();
        var monitor = gdk_display_get_primary_monitor(display);
        if (monitor == 0) monitor = gdk_display_get_monitor(display, 0);
        var area = stackalloc int[4];
        gdk_monitor_get_workarea(monitor, area);
        var (w, h) = WindowSizing.Fit(start.Window.Width, start.Window.Height, area[2], area[3]);
        gtk_window_set_default_size(window, w, h);
        gtk_window_set_position(window, 1);
        g_signal_connect_data(window, "delete-event", Keep(new Event((_, _, _) => { Close(); return 1; })), 0, 0, 0);
        g_signal_connect_data(window, "key-press-event", Keep(new Event(OnKey)), 0, 0, 0);
        overlay = gtk_overlay_new();
        gtk_container_add(window, overlay);
        loading = gtk_box_new(1, 10);
        gtk_widget_set_name(loading, "jk-loading");
        var fill = gtk_box_new(1, 0);
        gtk_box_pack_start(loading, fill, 1, 1, 0);
        foreach (var (text, name) in new[] { (start.Title, "jk-title"), ("Loading", "jk-sub") }) gtk_box_pack_start(loading, Label(text, name), 0, 0, 0);
        bar = gtk_progress_bar_new();
        gtk_box_pack_start(loading, bar, 0, 0, 0);
        gtk_overlay_add_overlay(overlay, loading);
        gtk_widget_show_all(window);
        gtk_window_present(window);
        if (start.Window.Mode == "borderless") SetFullscreen(true);
    }

    static nint Label(string text, string name)
    {
        var l = gtk_label_new(text);
        gtk_widget_set_name(l, name);
        gtk_label_set_xalign(l, 0);
        return l;
    }

    unsafe void OpenPage()
    {
        if (closing) return;
        var folder = paths.WebView(start.GameId);
        var data = webkit_website_data_manager_new("base-data-directory", folder, "base-cache-directory", Path.Combine(folder, "cache"), 0);
        // Everything comes from the package. A proxy that does not exist stops all other traffic.
        webkit_website_data_manager_set_network_proxy_settings(data, 2, webkit_network_proxy_settings_new("http://127.0.0.1:1", 0));
        var context = webkit_web_context_new_with_website_data_manager(data);
        webkit_web_context_set_cache_model(context, 0); // no cache on disk
        webkit_web_context_register_uri_scheme(context, "jockstar", Keep(new Signal((request, _, _) => Serve(request))), 0, 0);
        var security = webkit_web_context_get_security_manager(context);
        webkit_security_manager_register_uri_scheme_as_secure(security, "jockstar");
        webkit_security_manager_register_uri_scheme_as_cors_enabled(security, "jockstar");
        view = webkit_web_view_new_with_context(context);
        var settings = webkit_web_view_get_settings(view);
        webkit_settings_set_enable_developer_extras(settings, 0);
        webkit_settings_set_enable_webgl(settings, 1);
        webkit_settings_set_media_playback_requires_user_gesture(settings, 0);
        if (Environment.GetEnvironmentVariable("JOCKSTAR_CONSOLE") == "1") webkit_settings_set_enable_write_console_messages_to_stdout(settings, 1);
        var black = stackalloc double[4] { 0, 0, 0, 1 };
        webkit_web_view_set_background_color(view, black);

        var scripts = webkit_web_view_get_user_content_manager(view);
        g_signal_connect_data(scripts, "script-message-received::jockstar", Keep(new Signal((_, result, _) => OnMessage(result))), 0, 0, 0);
        webkit_user_content_manager_register_script_message_handler(scripts, "jockstar");
        // The SDK and the host script speak to a WebView2 object, so this gives them the same one.
        const string shim = """
            if (window.top === window) {
              const target = new EventTarget(), handler = window.webkit.messageHandlers.jockstar;
              window.chrome = { webview: { postMessage: m => handler.postMessage(JSON.stringify(m)), addEventListener: (...a) => target.addEventListener(...a), removeEventListener: (...a) => target.removeEventListener(...a) } };
              Object.defineProperty(window, '__jockstarReply', { value: data => target.dispatchEvent(new MessageEvent('message', { data })) });
            }

            """;
        webkit_user_content_manager_add_script(scripts, webkit_user_script_new(shim + PageScript.Host(start.Volume, content!.Release.Runtime.MouseLock), 1, 0, 0, 0));
        g_signal_connect_data(view, "decide-policy", Keep(new Decide(OnDecide)), 0, 0, 0);
        g_signal_connect_data(view, "permission-request", Keep(new Event((_, request, _) => { webkit_permission_request_deny(request); return 1; })), 0, 0, 0);
        g_signal_connect_data(view, "context-menu", Keep(new Event((_, _, _) => 1)), 0, 0, 0);
        g_signal_connect_data(view, "create", Keep(new Event((_, _, _) => 0)), 0, 0, 0);
        g_signal_connect_data(view, "web-process-terminated", Keep(new Ended((_, reason, _) => Fail("game_crashed", "The game stopped unexpectedly. Your saved progress is safe.", null, "reason " + reason))), 0, 0, 0);
        gtk_container_add(overlay, view);
        gtk_widget_show_all(view);
        webkit_web_view_load_uri(view, Origin + "/index.html");
    }

    int OnDecide(nint sender, nint decision, int type, nint data)
    {
        if (type == 2) { webkit_policy_decision_use(decision); return 1; }
        var uri = Text(webkit_uri_request_get_uri(webkit_navigation_action_get_request(webkit_navigation_policy_decision_get_navigation_action(decision))));
        if (type == 0 && (uri.StartsWith(Origin + "/") || uri.StartsWith("blob:" + Origin) || uri.StartsWith("data:") || uri.StartsWith("about:"))) webkit_policy_decision_use(decision);
        else webkit_policy_decision_ignore(decision);
        return 1;
    }

    void Serve(nint request)
    {
        ContentResponse r;
        var uri = Text(webkit_uri_scheme_request_get_uri(request));
        try { r = content!.Serve(Text(webkit_uri_scheme_request_get_http_method(request)), uri.StartsWith(Origin + "/") ? GameContent.Origin + uri[Origin.Length..] : uri); }
        catch (JockstarException e)
        {
            var error = g_error_new_literal(g_quark_from_string("jockstar"), 1, "Damaged");
            webkit_uri_scheme_request_finish_error(request, error);
            g_error_free(error);
            Post(() => Fail(e.Code, "The game files are damaged. Repair the game in the launcher.", e));
            return;
        }
        var stream = Stream(r.Body);
        var response = webkit_uri_scheme_response_new(stream, r.Body.Length);
        webkit_uri_scheme_response_set_status(response, (uint)r.Status, r.Reason);
        var headers = soup_message_headers_new(1);
        foreach (var line in r.Headers.Split("\r\n"))
        {
            var (name, value) = (line[..line.IndexOf(':')], line[(line.IndexOf(':') + 1)..].Trim());
            if (name == "Content-Type") webkit_uri_scheme_response_set_content_type(response, value.Split(';')[0]);
            soup_message_headers_append(headers, name, value); // the nosniff check reads the type from here
        }
        webkit_uri_scheme_response_set_http_headers(response, headers);
        webkit_uri_scheme_request_finish_with_response(request, response);
        g_object_unref(response);
        g_object_unref(stream);
    }

    void OnMessage(nint result)
    {
        var p = jsc_value_to_string(webkit_javascript_result_get_js_value(result));
        var json = Text(p);
        g_free(p);
        if (!Text(webkit_web_view_get_uri(view)).StartsWith(Origin + "/")) return;
        if (json.StartsWith("{\"host\":1,"))
        {
            JsonElement m;
            try { m = Json.Read<JsonElement>(json); } catch (JsonException) { return; }
            if (m.TryGetProperty("progress", out var v) && v.TryGetDouble(out var percent)) gtk_progress_bar_set_fraction(bar, Math.Clamp(0.15 + percent / 100 * 0.85, 0, 1));
            else if (m.TryGetProperty("running", out _)) OnRunning();
            else if (m.TryGetProperty("error", out var error) && !running) Fail("game_error", "The game could not start. " + error.GetString());
        }
        else if (bridge!.Handle(GameContent.Origin + "/index.html", json) is { } reply)
            // A JSON text is also a valid script value, except for these two line breaks in old engines.
            webkit_web_view_evaluate_javascript(view, "window.__jockstarReply(" + reply.Replace("\u2028", "\\u2028").Replace("\u2029", "\\u2029") + ")", -1, 0, 0, 0, 0, 0);
    }

    void OnRunning()
    {
        if (running || closing) return;
        running = true;
        session = store!.BeginSession(start.Player.Id, start.GameId, Environment.ProcessId);
        played.Start();
        heartbeat = new Timer(_ => Touch(false), null, 15_000, 15_000);
        gtk_widget_hide(loading);
        gtk_widget_grab_focus(view);
        Send(new { t = "state", state = "running" });
        log.LogInformation("{Game} runs", start.GameId);
    }

    void Touch(bool end)
    {
        if (session == null) return;
        try { store!.TouchSession(session, played.Elapsed, end); }
        catch (Microsoft.Data.Sqlite.SqliteException e) { log.LogWarning("Play time was not stored: {Message}", e.Message); }
    }

    // Achievements

    void OnAchievement(AchievementDef def, int progress, bool unlocked)
    {
        Send(new { t = "achievement", id = def.Id, progress, unlocked });
        if (!unlocked || !start.Toasts) return;
        byte[]? icon = null;
        try
        {
            icon = content!.ReadFile(def.Icon) ?? content.ReadFile("jockstar/" + def.Icon);
            if (icon == null && def.Icon != null && Uri.TryCreate(LauncherConfig.Load(paths.LauncherFile).Server, def.Icon, out var url) && File.Exists(paths.ArtFile(url))) icon = File.ReadAllBytes(paths.ArtFile(url));
        }
        catch (Exception e) when (e is IOException or JockstarException or JsonException) { }
        toasts.Enqueue((def, icon));
        ShowToast();
    }

    void ShowToast()
    {
        if (toasting || closing || !toasts.TryDequeue(out var t)) return;
        toasting = true;
        var card = gtk_box_new(0, 12);
        gtk_widget_set_name(card, "jk-toast");
        if (t.Icon != null)
        {
            var stream = Stream(t.Icon);
            var picture = gdk_pixbuf_new_from_stream_at_scale(stream, 48, 48, 1, 0, 0);
            g_object_unref(stream);
            if (picture != 0) { gtk_box_pack_start(card, gtk_image_new_from_pixbuf(picture), 0, 0, 0); g_object_unref(picture); }
        }
        var lines = gtk_box_new(1, 2);
        foreach (var (text, name) in new[] { ("ACHIEVEMENT UNLOCKED", "jk-toast-head"), (t.Def.Name, "jk-toast-name"), (t.Def.Description, "jk-toast-text") }) gtk_box_pack_start(lines, Label(text, name), 0, 0, 0);
        gtk_box_pack_start(card, lines, 1, 1, 0);
        var reveal = gtk_revealer_new();
        gtk_container_add(reveal, card);
        var corner = start.NotificationCorner;
        gtk_widget_set_halign(reveal, corner.EndsWith("Left") ? 1 : 2);
        gtk_widget_set_valign(reveal, corner.StartsWith("top") ? 1 : 2);
        gtk_revealer_set_transition_type(reveal, corner.StartsWith("top") ? 5 : 4);
        gtk_revealer_set_transition_duration(reveal, start.ReduceMotion ? 0u : 220u);
        gtk_overlay_add_overlay(overlay, reveal);
        gtk_overlay_set_overlay_pass_through(overlay, reveal, 1);
        gtk_widget_show_all(reveal);
        Post(() => gtk_revealer_set_reveal_child(reveal, 1));
        _ = Task.Run(async () =>
        {
            await Task.Delay(5000);
            Post(() => gtk_revealer_set_reveal_child(reveal, 0));
            await Task.Delay(300);
            Post(() => { gtk_widget_destroy(reveal); toasting = false; ShowToast(); });
        });
    }

    // Window

    int OnKey(nint sender, nint e, nint data)
    {
        gdk_event_get_keyval(e, out var key);
        gdk_event_get_state(e, out var state);
        if (key != 0xFFC8 && !(key is 0xFF0D or 0xFF8D && (state & 8) != 0)) return 0; // F11, or Alt with Enter
        if (Environment.TickCount64 - lastToggle >= 250) { lastToggle = Environment.TickCount64; SetFullscreen(!fullscreen); }
        return 1;
    }

    void SetFullscreen(bool on)
    {
        fullscreen = on;
        if (on) gtk_window_fullscreen(window); else gtk_window_unfullscreen(window);
    }

    async Task ListenAsync()
    {
        try
        {
            while (await channel.ReadLineAsync() is { } line)
                if (Json.Read<JsonElement>(line).TryGetProperty("t", out var t) && t.GetString() == "stop") { Post(Close); return; }
        }
        catch (Exception e) when (e is JsonException or InvalidDataException or InvalidOperationException) { log.LogWarning("The launcher sent something unreadable: {Message}", e.Message); }
    }

    void Fail(string code, string message, Exception? error = null, string? detail = null)
    {
        if (closing) return;
        closing = true;
        exitCode = 1;
        log.LogError(error, "{Code} {Message} {Detail}", code, message, detail);
        Send(new { t = "error", code, message });
        var dialog = gtk_message_dialog_new(window, 1, 3, 2, 0);
        // A plain text property. The printf style constructor would read percent signs in the message.
        SetText(dialog, "text", start.Title);
        SetText(dialog, "secondary-text", message);
        gtk_dialog_run(dialog);
        gtk_widget_destroy(dialog);
        Finish();
    }

    static unsafe void SetText(nint o, string name, string text)
    {
        var value = stackalloc long[3];
        g_value_init((nint)value, 16 << 2); // G_TYPE_STRING
        g_value_set_string((nint)value, text);
        g_object_set_property(o, name, (nint)value);
        g_value_unset((nint)value);
    }
    [DllImport("libgobject-2.0.so.0")] static extern nint g_value_init(nint v, nint type);
    [DllImport("libgobject-2.0.so.0")] static extern void g_value_set_string(nint v, [MarshalAs(UnmanagedType.LPUTF8Str)] string s);
    [DllImport("libgobject-2.0.so.0")] static extern void g_value_unset(nint v);

    void Close()
    {
        if (closing) return;
        closing = true;
        gtk_widget_hide(window);
        if (!running) { Finish(); return; }
        bridge!.Closing = true;
        // The SDK sends its waiting saves on pagehide.
        webkit_web_view_evaluate_javascript(view, "window.dispatchEvent(new Event('pagehide'))", -1, 0, 0, 0, 0, 0);
        _ = Task.Run(async () => { await Task.Delay(400); Post(Finish); });
    }

    void Finish()
    {
        heartbeat?.Dispose();
        Touch(true);
        SendAsync(new { t = "state", state = "exited", code = exitCode }).Wait(1000);
        gtk_main_quit();
    }
}
