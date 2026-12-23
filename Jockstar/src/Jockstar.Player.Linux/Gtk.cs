using System.Runtime.InteropServices;

namespace Jockstar.Player;

/// <summary>The few GTK 3 and WebKitGTK 4.1 functions that the game window needs.</summary>
static unsafe partial class Gtk
{
    const string G = "libgtk-3.so.0", D = "libgdk-3.so.0", O = "libgobject-2.0.so.0", L = "libglib-2.0.so.0", I = "libgio-2.0.so.0", W = "libwebkit2gtk-4.1.so.0", J = "libjavascriptcoregtk-4.1.so.0", S = "libsoup-3.0.so.0", P = "libgdk_pixbuf-2.0.so.0";
    const StringMarshalling U = StringMarshalling.Utf8;

    [LibraryImport(G)] public static partial int gtk_init_check(nint argc, nint argv);
    [LibraryImport(G)] public static partial void gtk_main();
    [LibraryImport(G)] public static partial void gtk_main_quit();
    [LibraryImport(G)] public static partial nint gtk_window_new(int type);
    [LibraryImport(G, StringMarshalling = U)] public static partial void gtk_window_set_title(nint w, string title);
    [LibraryImport(G)] public static partial void gtk_window_set_default_size(nint w, int width, int height);
    [LibraryImport(G)] public static partial void gtk_window_set_position(nint w, int position);
    [LibraryImport(G, StringMarshalling = U)] public static partial int gtk_window_set_icon_from_file(nint w, string file, nint error);
    [LibraryImport(G)] public static partial void gtk_window_fullscreen(nint w);
    [LibraryImport(G)] public static partial void gtk_window_unfullscreen(nint w);
    [LibraryImport(G)] public static partial void gtk_window_present(nint w);
    [LibraryImport(G)] public static partial nint gtk_overlay_new();
    [LibraryImport(G)] public static partial void gtk_overlay_add_overlay(nint o, nint child);
    [LibraryImport(G)] public static partial void gtk_overlay_set_overlay_pass_through(nint o, nint child, int pass);
    [LibraryImport(G)] public static partial void gtk_container_add(nint c, nint child);
    [LibraryImport(G)] public static partial nint gtk_box_new(int vertical, int spacing);
    [LibraryImport(G)] public static partial void gtk_box_pack_start(nint box, nint child, int expand, int fill, uint padding);
    [LibraryImport(G, StringMarshalling = U)] public static partial nint gtk_label_new(string text);
    [LibraryImport(G)] public static partial void gtk_label_set_xalign(nint l, float x);
    [LibraryImport(G)] public static partial nint gtk_image_new_from_pixbuf(nint p);
    [LibraryImport(G)] public static partial nint gtk_progress_bar_new();
    [LibraryImport(G)] public static partial void gtk_progress_bar_set_fraction(nint p, double value);
    [LibraryImport(G)] public static partial nint gtk_revealer_new();
    [LibraryImport(G)] public static partial void gtk_revealer_set_reveal_child(nint r, int on);
    [LibraryImport(G)] public static partial void gtk_revealer_set_transition_duration(nint r, uint ms);
    [LibraryImport(G)] public static partial void gtk_revealer_set_transition_type(nint r, int type);
    [LibraryImport(G)] public static partial void gtk_widget_set_halign(nint w, int align);
    [LibraryImport(G)] public static partial void gtk_widget_set_valign(nint w, int align);
    [LibraryImport(G)] public static partial void gtk_widget_show_all(nint w);
    [LibraryImport(G)] public static partial void gtk_widget_hide(nint w);
    [LibraryImport(G)] public static partial void gtk_widget_destroy(nint w);
    [LibraryImport(G)] public static partial void gtk_widget_grab_focus(nint w);
    [LibraryImport(G, StringMarshalling = U)] public static partial void gtk_widget_set_name(nint w, string name);
    [LibraryImport(G)] public static partial nint gtk_css_provider_new();
    [LibraryImport(G, StringMarshalling = U)] public static partial int gtk_css_provider_load_from_data(nint p, string css, nint length, nint error);
    [LibraryImport(G)] public static partial void gtk_style_context_add_provider_for_screen(nint screen, nint provider, uint priority);
    [LibraryImport(G)] public static partial nint gtk_message_dialog_new(nint parent, int flags, int type, int buttons, nint format);
    [LibraryImport(G)] public static partial int gtk_dialog_run(nint d);
    [LibraryImport(D)] public static partial nint gdk_screen_get_default();
    [LibraryImport(D)] public static partial nint gdk_display_get_default();
    [LibraryImport(D)] public static partial nint gdk_display_get_monitor(nint d, int i);
    [LibraryImport(D)] public static partial nint gdk_display_get_primary_monitor(nint d);
    [LibraryImport(D)] public static partial void gdk_monitor_get_workarea(nint m, int* rect);
    [LibraryImport(D)] public static partial int gdk_event_get_keyval(nint e, out uint key);
    [LibraryImport(D)] public static partial int gdk_event_get_state(nint e, out uint state);
    [LibraryImport(P)] public static partial nint gdk_pixbuf_new_from_stream_at_scale(nint stream, int w, int h, int keep, nint cancel, nint error);

    [LibraryImport(O, StringMarshalling = U)] public static partial ulong g_signal_connect_data(nint o, string signal, nint handler, nint data, nint destroy, int flags);
    [LibraryImport(O, StringMarshalling = U)] public static partial void g_object_set_property(nint o, string name, nint value);
    [LibraryImport(O)] public static partial void g_object_unref(nint o);
    [LibraryImport(L)] public static partial uint g_idle_add_full(int priority, nint f, nint data, nint destroy);
    [LibraryImport(L)] public static partial void g_free(nint p);
    [LibraryImport(L, StringMarshalling = U)] public static partial void g_set_prgname(string name);
    [LibraryImport(L)] public static partial nint g_bytes_new(byte* data, nuint size);
    [LibraryImport(L)] public static partial void g_bytes_unref(nint b);
    [LibraryImport(L, StringMarshalling = U)] public static partial uint g_quark_from_string(string s);
    [LibraryImport(L, StringMarshalling = U)] public static partial nint g_error_new_literal(uint domain, int code, string message);
    [LibraryImport(L)] public static partial void g_error_free(nint e);
    [LibraryImport(I)] public static partial nint g_memory_input_stream_new_from_bytes(nint bytes);

    [LibraryImport(W, StringMarshalling = U)] public static partial nint webkit_website_data_manager_new(string a, string av, string b, string bv, nint end);
    [LibraryImport(W)] public static partial void webkit_website_data_manager_set_network_proxy_settings(nint m, int mode, nint settings);
    [LibraryImport(W, StringMarshalling = U)] public static partial nint webkit_network_proxy_settings_new(string uri, nint ignore);
    [LibraryImport(W)] public static partial nint webkit_web_context_new_with_website_data_manager(nint m);
    [LibraryImport(W)] public static partial void webkit_web_context_set_cache_model(nint c, int model);
    [LibraryImport(W, StringMarshalling = U)] public static partial void webkit_web_context_register_uri_scheme(nint c, string scheme, nint f, nint data, nint destroy);
    [LibraryImport(W)] public static partial nint webkit_web_context_get_security_manager(nint c);
    [LibraryImport(W, StringMarshalling = U)] public static partial void webkit_security_manager_register_uri_scheme_as_secure(nint m, string scheme);
    [LibraryImport(W, StringMarshalling = U)] public static partial void webkit_security_manager_register_uri_scheme_as_cors_enabled(nint m, string scheme);
    [LibraryImport(W)] public static partial nint webkit_web_view_new_with_context(nint c);
    [LibraryImport(W)] public static partial nint webkit_web_view_get_settings(nint v);
    [LibraryImport(W)] public static partial void webkit_settings_set_enable_developer_extras(nint s, int on);
    [LibraryImport(W)] public static partial void webkit_settings_set_media_playback_requires_user_gesture(nint s, int on);
    [LibraryImport(W)] public static partial void webkit_settings_set_enable_webgl(nint s, int on);
    [LibraryImport(W)] public static partial void webkit_settings_set_enable_write_console_messages_to_stdout(nint s, int on);
    [LibraryImport(W)] public static partial nint webkit_web_view_get_user_content_manager(nint v);
    [LibraryImport(W, StringMarshalling = U)] public static partial int webkit_user_content_manager_register_script_message_handler(nint m, string name);
    [LibraryImport(W, StringMarshalling = U)] public static partial nint webkit_user_script_new(string source, int frames, int time, nint allow, nint block);
    [LibraryImport(W)] public static partial void webkit_user_content_manager_add_script(nint m, nint script);
    [LibraryImport(W, StringMarshalling = U)] public static partial void webkit_web_view_load_uri(nint v, string uri);
    [LibraryImport(W)] public static partial nint webkit_web_view_get_uri(nint v);
    [LibraryImport(W, StringMarshalling = U)] public static partial void webkit_web_view_evaluate_javascript(nint v, string script, nint length, nint world, nint source, nint cancel, nint callback, nint data);
    [LibraryImport(W)] public static partial void webkit_web_view_set_background_color(nint v, double* rgba);
    [LibraryImport(W)] public static partial nint webkit_uri_scheme_request_get_uri(nint r);
    [LibraryImport(W)] public static partial nint webkit_uri_scheme_request_get_http_method(nint r);
    [LibraryImport(W)] public static partial void webkit_uri_scheme_request_finish_with_response(nint r, nint response);
    [LibraryImport(W)] public static partial void webkit_uri_scheme_request_finish_error(nint r, nint error);
    [LibraryImport(W)] public static partial nint webkit_uri_scheme_response_new(nint stream, long length);
    [LibraryImport(W, StringMarshalling = U)] public static partial void webkit_uri_scheme_response_set_status(nint r, uint status, string reason);
    [LibraryImport(W, StringMarshalling = U)] public static partial void webkit_uri_scheme_response_set_content_type(nint r, string type);
    [LibraryImport(W)] public static partial void webkit_uri_scheme_response_set_http_headers(nint r, nint headers);
    [LibraryImport(W)] public static partial nint webkit_navigation_policy_decision_get_navigation_action(nint d);
    [LibraryImport(W)] public static partial nint webkit_navigation_action_get_request(nint a);
    [LibraryImport(W)] public static partial nint webkit_uri_request_get_uri(nint r);
    [LibraryImport(W)] public static partial void webkit_policy_decision_ignore(nint d);
    [LibraryImport(W)] public static partial void webkit_policy_decision_use(nint d);
    [LibraryImport(W)] public static partial void webkit_permission_request_deny(nint r);
    [LibraryImport(W)] public static partial nint webkit_javascript_result_get_js_value(nint r);
    [LibraryImport(J)] public static partial nint jsc_value_to_string(nint v);
    [LibraryImport(S)] public static partial nint soup_message_headers_new(int type);
    [LibraryImport(S, StringMarshalling = U)] public static partial void soup_message_headers_append(nint h, string name, string value);

    public static string Text(nint p) => Marshal.PtrToStringUTF8(p) ?? "";

    public static nint Stream(byte[] data)
    {
        nint bytes;
        fixed (byte* p = data) bytes = g_bytes_new(p, (nuint)data.Length);
        var stream = g_memory_input_stream_new_from_bytes(bytes);
        g_bytes_unref(bytes);
        return stream;
    }
}
