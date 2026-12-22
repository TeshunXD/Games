using Microsoft.Extensions.Logging;
using Microsoft.Win32;

namespace Jockstar.Core;

public sealed class SettingsService : ISettingsService
{
    readonly Db db;
    readonly JockstarPaths paths;
    readonly ILogger<SettingsService> log;
    readonly Lock gate = new();
    LauncherSettings current;

    public event Action? Changed;
    public LauncherSettings Current => current;

    public SettingsService(Db db, JockstarPaths paths, ILogger<SettingsService> log)
    {
        (this.db, this.paths, this.log) = (db, paths, log);
        current = Normalize(db.GetJson<LauncherSettings>("settings") ?? new());
    }

    LauncherSettings Normalize(LauncherSettings s)
    {
        s.LibraryFolders = (s.LibraryFolders ?? []).Where(f => !string.IsNullOrWhiteSpace(f) && Path.IsPathFullyQualified(f)).Select(Path.TrimEndingDirectorySeparator)
            .Distinct(OperatingSystem.IsWindows() ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal).ToList();
        if (s.LibraryFolders.Count == 0) s.LibraryFolders.Add(paths.DefaultLibrary);
        s.Volume = double.IsFinite(s.Volume) ? Math.Clamp(s.Volume, 0, 1) : 1;
        s.BandwidthLimitKBps = Math.Max(0, s.BandwidthLimitKBps);
        if (s.DownloadFromHour is not (>= 0 and <= 23) || s.DownloadToHour is not (>= 0 and <= 24)) s.DownloadFromHour = s.DownloadToHour = null;
        if (s.WindowMode is not ("windowed" or "borderless")) s.WindowMode = "windowed";
        if (s.NotificationCorner is not ("topLeft" or "topRight" or "bottomLeft" or "bottomRight")) s.NotificationCorner = "bottomRight";
        if (s.StartPage is not ("library" or "games" or "profile")) s.StartPage = "library";
        return s;
    }

    public void Update(Action<LauncherSettings> change)
    {
        bool startup;
        lock (gate)
        {
            // Work on a copy, so readers on other threads never see half a change.
            var next = Json.Read<LauncherSettings>(Json.Write(current))!;
            change(next);
            Normalize(next);
            db.SetJson("settings", next);
            startup = next.StartWithWindows != current.StartWithWindows;
            current = next;
        }
        if (startup) ApplyStartup();
        Changed?.Invoke();
    }

    void ApplyStartup()
    {
        if (!OperatingSystem.IsWindows()) return;
        try
        {
            using var run = Registry.CurrentUser.CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run");
            if (current.StartWithWindows) run.SetValue("Jockstar", $"\"{Path.Combine(paths.AppDir, "JockstarLauncher.exe")}\"");
            else run.DeleteValue("Jockstar", throwOnMissingValue: false);
        }
        catch (Exception e) when (e is UnauthorizedAccessException or IOException or System.Security.SecurityException)
        {
            log.LogWarning("Start with Windows could not be changed: {Message}", e.Message);
        }
    }

    public GameOptions GetGameOptions(string gameId) =>
        db.One("SELECT options FROM library WHERE gameId = ?1", r => r.Str(0), gameId) is { } json ? Json.Read<GameOptions>(json) ?? new() : new();

    public void SetGameOptions(string gameId, GameOptions options)
    {
        db.Exec("INSERT INTO library (gameId, options) VALUES (?1, ?2) ON CONFLICT (gameId) DO UPDATE SET options = ?2", gameId, Json.Write(options));
        Changed?.Invoke();
    }
}
