using System.Diagnostics;
using System.Runtime.InteropServices;
using Windows.Storage.Pickers;

namespace Jockstar.Launcher;

public sealed record TrayItem(string Text, Action Run, bool Enabled = true, bool Default = false);

/// <summary>Linux desktops have no common tray, so background messages go to the desktop notification service.</summary>
#pragma warning disable CS9113 // the same constructors as on Windows
sealed class Tray(nint hwnd, string iconPath, string tip, Action open, Func<IEnumerable<TrayItem?>> menu) : IDisposable
{
    public void Notify(string title, string text, Action? click)
    {
        try { Process.Start(new ProcessStartInfo("notify-send") { ArgumentList = { "--app-name=" + tip, "--icon=" + Path.ChangeExtension(iconPath, null).Replace("jockstar", "mark-256") + ".png", "--", title, text }, UseShellExecute = false })?.Dispose(); }
        catch (System.ComponentModel.Win32Exception) { } // notify-send is not installed
    }

    public void Dispose() { }
}

sealed class TaskbarProgress(nint hwnd)
{
    public void Set(double? value, bool paused = false, bool error = false) { }
}

#pragma warning restore CS9113

static class Native
{
    [DllImport("libX11.so.6")] static extern nint XOpenDisplay(nint name);
    [DllImport("libX11.so.6")] static extern int XDisplayWidth(nint display, int screen);
    [DllImport("libX11.so.6")] static extern int XDisplayHeight(nint display, int screen);
    [DllImport("libX11.so.6")] static extern int XCloseDisplay(nint display);

    public static (int Width, int Height) ScreenSize()
    {
        var d = XOpenDisplay(0);
        if (d == 0) return (1440, 900);
        var size = (XDisplayWidth(d, 0), XDisplayHeight(d, 0));
        XCloseDisplay(d);
        return (size.Item1 - 40, size.Item2 - 100); // room for the window frame and the panel
    }

    public const string ShortcutExtension = ".desktop";
    public static void SetForegroundWindow(nint hwnd) { }
    public static void SetCurrentProcessExplicitAppUserModelID(string id) { }
    public static uint GetDpiForWindow(nint hwnd) => 96;

    public static void CreateShortcut(string path, string target, string arguments, string description, string? icon)
    {
        // The start script also starts the server on this PC.
        var start = Environment.GetEnvironmentVariable("JOCKSTAR_START") ?? target;
        var name = description.StartsWith("Play ") ? description[5..] : description;
        File.WriteAllText(path, $"[Desktop Entry]\nType=Application\nName={name.ReplaceLineEndings(" ")}\nExec=\"{start}\" {arguments}\nIcon={Path.Combine(AppContext.BaseDirectory, "Assets", "mark-256.png")}\nCategories=Game;\n");
        File.SetUnixFileMode(path, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
    }
}

static class Picker
{
    public static async Task<string?> SaveFile(string name, string extension, string kind)
    {
        var p = new FileSavePicker { SuggestedFileName = name, DefaultFileExtension = extension };
        p.FileTypeChoices.Add(kind, [extension]);
        return (await p.PickSaveFileAsync())?.Path;
    }

    public static async Task<string?> Folder() => (await new FolderPicker { FileTypeFilter = { "*" } }.PickSingleFolderAsync())?.Path;
}
