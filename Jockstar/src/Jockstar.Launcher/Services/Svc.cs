using Jockstar.Core;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.UI;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Media;
using Microsoft.Win32;
using Windows.UI;

namespace Jockstar.Launcher;

/// <summary>Short access to the Core services.</summary>
public static class Svc
{
    public static IServiceProvider Provider { get; set; } = null!;
    public static IAccountService Account => Provider.GetRequiredService<IAccountService>();
    public static ILibraryService Library => Provider.GetRequiredService<ILibraryService>();
    public static IDownloadService Downloads => Provider.GetRequiredService<IDownloadService>();
    public static IGameLauncher Launcher => Provider.GetRequiredService<IGameLauncher>();
    public static IAchievementService Achievements => Provider.GetRequiredService<IAchievementService>();
    public static ISaveService Saves => Provider.GetRequiredService<ISaveService>();
    public static ISocialService Social => Provider.GetRequiredService<ISocialService>();
    public static ISettingsService Settings => Provider.GetRequiredService<ISettingsService>();
    public static ILauncherUpdateService Updates => Provider.GetRequiredService<ILauncherUpdateService>();
    public static IDiagnosticsService Diagnostics => Provider.GetRequiredService<IDiagnosticsService>();
}

static class Log
{
    static readonly Lock Gate = new();

    public static void Write(string area, Exception? e)
    {
        try
        {
            var folder = Svc.Diagnostics.LogFolder;
            Directory.CreateDirectory(folder);
            lock (Gate) File.AppendAllText(Path.Combine(folder, "launcher-ui.log"), $"{DateTime.UtcNow:O} {area} {e}\n");
        }
        catch (Exception x) when (x is IOException or UnauthorizedAccessException) { }
    }
}

public static class Ui
{
    /// <summary>Runs on the UI thread after the current work.</summary>
    public static void Post(Action a) => App.Queue.TryEnqueue(() => a());

    /// <summary>Runs an action and shows expected failures as a toast. Returns true on success.</summary>
    public static async Task<bool> Try(Func<Task> action)
    {
        try { await action(); return true; }
        catch (OperationCanceledException) { return false; }
        catch (Exception e)
        {
            Toasts.Error(Message(e));
            return false;
        }
    }

    public static string Message(Exception e)
    {
        if (e is JockstarException j) return j.Message;
        Log.Write("action", e);
        return e switch
        {
            HttpRequestException => "Jockstar servers cannot be reached right now.",
            UnauthorizedAccessException => "The system refused access to that file or folder.",
            IOException => e.Message,
            _ => "Something went wrong. Details are in the launcher log."
        };
    }

    public static T Res<T>(string key) => (T)Application.Current.Resources[key];
    public static Brush Brush(string key) => Res<Brush>(key);
    public static Style Style(string key) => Res<Style>(key);

    public static Visibility Show(bool v) => v ? Visibility.Visible : Visibility.Collapsed;
    public static Visibility Hide(bool v) => v ? Visibility.Collapsed : Visibility.Visible;
    public static Visibility ShowText(string? s) => Show(!string.IsNullOrEmpty(s));
}

public static class Theme
{
    static readonly Windows.UI.ViewManagement.UISettings System = new();

    /// <summary>True when page and element animations may run.</summary>
    public static bool Motion => !Svc.Settings.Current.ReduceMotion && System.AnimationsEnabled;

    public static void Apply()
    {
        Ui.Res<SolidColorBrush>("AccentBrush").Color = Parse(Svc.Settings.Current.AccentColor, Color.FromArgb(255, 0xFF, 0xB7, 0x2B));
    }

    public static Color Parse(string? hex, Color fallback)
    {
        if (hex is not { Length: 7 } || hex[0] != '#' || !int.TryParse(hex.AsSpan(1), global::System.Globalization.NumberStyles.HexNumber, null, out var v)) return fallback;
        return Color.FromArgb(255, (byte)(v >> 16), (byte)(v >> 8), (byte)v);
    }

    public static Color Hex(string hex) => Parse(hex, Colors.Gray);
    public static Color Mix(Color a, Color b, double t) => Color.FromArgb(255, (byte)(a.R + (b.R - a.R) * t), (byte)(a.G + (b.G - a.G) * t), (byte)(a.B + (b.B - a.B) * t));
    public static Color Alpha(Color c, double a) => Color.FromArgb((byte)(a * 255), c.R, c.G, c.B);
}

/// <summary>Core owns the Windows start entry. This adds the argument that tells a Windows start from a normal one.</summary>
static class StartWithWindows
{
    public static void Sync()
    {
        if (!OperatingSystem.IsWindows() || !Svc.Settings.Current.StartWithWindows) return;
        using var key = Registry.CurrentUser.CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run");
        key.SetValue("Jockstar", $"\"{Environment.ProcessPath}\" --startup");
    }
}
