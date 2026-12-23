using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Logging;

namespace Jockstar.Core;

/// <summary>Where local data lives (docs/CONTRACTS.md section 7).</summary>
public sealed class JockstarPaths
{
    public string AppDir { get; }
    public string DataDir { get; }
    public string Database => Path.Combine(DataDir, "jockstar.db");
    public string Logs => Path.Combine(DataDir, "logs");
    public string ArtCache => Path.Combine(DataDir, "artcache");
    public string DefaultLibrary => Path.Combine(DataDir, "Games");
    public string TrustFile => Override("trust.json") ?? Shipped("trust.json");
    public string LauncherFile => Override("launcher.json") ?? Shipped("launcher.json");
    public bool DevOverride => Override("trust.json") != null || Override("launcher.json") != null;

    public JockstarPaths(JockstarOptions options)
    {
        AppDir = Path.GetFullPath(options.AppDir);
        var configured = options.DataDir ?? Environment.GetEnvironmentVariable("JOCKSTAR_DATA");
        DataDir = Path.GetFullPath(string.IsNullOrWhiteSpace(configured)
            ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Jockstar")
            : configured);
        Directory.CreateDirectory(DataDir);
    }

    public string Saves(string userId, string gameId) => Path.Combine(DataDir, "saves", SafeName(userId), SafeName(gameId));
    public string WebView(string gameId) => Path.Combine(DataDir, "webview", SafeName(gameId));

    /// <summary>The cache file for a server art URL. The player uses it too, to show icons without network access.</summary>
    public string ArtFile(Uri url)
    {
        var ext = Path.GetExtension(url.AbsolutePath).ToLowerInvariant();
        return Path.Combine(ArtCache, Hex.Sha256(Encoding.UTF8.GetBytes(url.AbsoluteUri))[..40] + (Regex.IsMatch(ext, @"^\.[a-z0-9]{2,5}$") ? ext : ".img"));
    }

    string? Override(string name)
    {
        var path = Path.Combine(DataDir, name);
        return File.Exists(path) ? path : null;
    }

    string Shipped(string name)
    {
        var path = Path.Combine(AppDir, name);
        return File.Exists(path) ? path : Path.Combine(AppDir, "config", name);
    }

    static string SafeName(string id) =>
        id.Length is > 0 and <= 80 && id.All(c => char.IsAsciiLetterOrDigit(c) || c is '-' or '_') ? id : Hex.Sha256(Encoding.UTF8.GetBytes(id))[..40];
}

public sealed record LauncherConfig(string ServerUrl, string? Channel)
{
    public Uri Server => new(ServerUrl.TrimEnd('/') + "/");
    public static LauncherConfig Load(string path) => Json.Read<LauncherConfig>(File.ReadAllText(path)) ?? throw new JockstarException("bad_config", "launcher.json is empty.");
}

/// <summary>Values that tests and development builds replace. The defaults are what ships.</summary>
public sealed class CoreTuning
{
    public TimeSpan RetryBase { get; init; } = TimeSpan.FromSeconds(1);
    public TimeSpan RetryMax { get; init; } = TimeSpan.FromMinutes(1);
    public int MaxRetries { get; init; } = 8;
    public TimeSpan OfflineProbe { get; init; } = TimeSpan.FromSeconds(30);
    public TimeSpan FullSync { get; init; } = TimeSpan.FromMinutes(30);
    public TimeSpan PlayerConnect { get; init; } = TimeSpan.FromSeconds(30);
    public TimeSpan PlayerStop { get; init; } = TimeSpan.FromSeconds(10);
    public bool Background { get; init; } = true;
    public bool WindowsOnlyUpdates { get; init; } = true;
    public int PasswordIterations { get; init; } = 600_000;
    public Func<string, long> FreeSpace { get; init; } = Disk.FreeSpace;
    public Func<string, string, IPlayerProcess> StartPlayer { get; init; } = PlayerProcess.Start;
    public Action<string, string> StartUpdater { get; init; } = LauncherUpdateService.StartUpdater;
    public string Version { get; init; } = CoreVersion.Current;
}

public static class CoreVersion
{
    public static string Current { get; } =
        (typeof(CoreVersion).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion ?? "0.0.0").Split('+')[0];
}

public static class Disk
{
    public static long FreeSpace(string folder)
    {
        try { return new DriveInfo(OperatingSystem.IsWindows() ? Path.GetPathRoot(Path.GetFullPath(folder))! : folder).AvailableFreeSpace; }
        catch (ArgumentException) { return long.MaxValue; } // network shares have no DriveInfo
    }

    /// <summary>Writes beside the target and renames, so a crash leaves either the old or the new file.</summary>
    public static void WriteAtomic(string path, ReadOnlySpan<byte> data)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        var temp = path + "." + Guid.NewGuid().ToString("N")[..8] + ".tmp";
        using (var f = new FileStream(temp, FileMode.CreateNew))
        {
            f.Write(data);
            f.Flush(flushToDisk: true);
        }
        Move(temp, path);
    }

    /// <summary>Virus scanners often hold new files for a moment, so a sharing error gets a few more tries.</summary>
    public static void Move(string from, string to) => Retry(() => File.Move(from, to, overwrite: true));
    public static void Delete(string path) => Retry(() => File.Delete(path));

    static void Retry(Action action)
    {
        for (var attempt = 1; ; attempt++)
            try { action(); return; }
            catch (Exception e) when (attempt < 6 && e is IOException and not (FileNotFoundException or DirectoryNotFoundException) || attempt < 6 && e is UnauthorizedAccessException)
            {
                Thread.Sleep(50 * attempt);
            }
    }

    public static void DeleteFolder(string path)
    {
        if (Directory.Exists(path)) Retry(() => Directory.Delete(path, recursive: true));
    }
}

public interface ISecretProtector
{
    byte[] Protect(byte[] data);
    byte[] Unprotect(byte[] data);
}

sealed class DpapiProtector : ISecretProtector
{
    static readonly byte[] Entropy = "jockstar.v1"u8.ToArray();
#pragma warning disable CA1416 // only made on Windows, see SecretProtector.Create
    public byte[] Protect(byte[] data) => ProtectedData.Protect(data, Entropy, DataProtectionScope.CurrentUser);
    public byte[] Unprotect(byte[] data) => ProtectedData.Unprotect(data, Entropy, DataProtectionScope.CurrentUser);
#pragma warning restore CA1416
}

/// <summary>For tests and development away from Windows: AES-GCM with a key file that only the owner can read.</summary>
sealed class KeyFileProtector(string path) : ISecretProtector
{
    readonly Lazy<byte[]> key = new(() =>
    {
        if (!File.Exists(path))
        {
            var options = new FileStreamOptions { Mode = FileMode.CreateNew, Access = FileAccess.Write };
            if (!OperatingSystem.IsWindows()) options.UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite;
            using var f = new FileStream(path, options);
            f.Write(RandomNumberGenerator.GetBytes(32));
        }
        return File.ReadAllBytes(path);
    });

    public byte[] Protect(byte[] data)
    {
        var result = new byte[28 + data.Length];
        RandomNumberGenerator.Fill(result.AsSpan(0, 12));
        using var aes = new AesGcm(key.Value, 16);
        aes.Encrypt(result.AsSpan(0, 12), data, result.AsSpan(28), result.AsSpan(12, 16));
        return result;
    }

    public byte[] Unprotect(byte[] data)
    {
        if (data.Length < 28) throw new CryptographicException("The protected data is too short.");
        var result = new byte[data.Length - 28];
        using var aes = new AesGcm(key.Value, 16);
        aes.Decrypt(data.AsSpan(0, 12), data.AsSpan(28), data.AsSpan(12, 16), result);
        return result;
    }
}

public static class SecretProtector
{
    public static ISecretProtector Create(JockstarPaths paths) =>
        OperatingSystem.IsWindows() ? new DpapiProtector() : new KeyFileProtector(Path.Combine(paths.DataDir, "dev.key"));
}

/// <summary>State shared by services that must not depend on each other.</summary>
public sealed class Activity
{
    string? game;
    public event Action? Changed;
    public bool Launching { get; private set; }
    public string? GameId => game;

    public void Set(string? gameId, bool launching)
    {
        if (game == gameId && Launching == launching) return;
        (game, Launching) = (gameId, launching);
        Changed?.Invoke();
    }
}

public static partial class Redactor
{
    [GeneratedRegex("""(?i)(bearer\s+)[^\s"',;]+""")] private static partial Regex Bearer();
    [GeneratedRegex("""(?i)(\\?["']?(?:access_?token|refresh_?token|content_?key|new_?auth_?key|auth_?key|recovery_?codes?|password|ticket|code|secret|authorization)\\?["']?\s*[:=]\s*)(?:\\?"(?:[^"\\]|\\.)*"|\[[^\]]*\]|[^\s,;}&]+)""")] private static partial Regex Named();
    [GeneratedRegex("""(?<![A-Za-z0-9+/=_-])[A-Za-z0-9+/_-]{32,}={0,2}""")] private static partial Regex Blob();
    [GeneratedRegex("""(?i)([\\/](?:users|home)[\\/])[^\\/\s"']+""")] private static partial Regex UserFolder();
    [GeneratedRegex("""[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}""")] private static partial Regex Email();

    public static string Clean(string text)
    {
        text = Bearer().Replace(text, "$1[removed]");
        text = Named().Replace(text, "$1[removed]");
        // Hex hashes and URL paths are useful in a report. Random base64 always mixes upper case, lower case, and digits.
        text = Blob().Replace(text, m => m.Value.Any(char.IsAsciiLetterUpper) && m.Value.Any(char.IsAsciiLetterLower) && m.Value.Any(char.IsAsciiDigit) ? "[removed]" : m.Value);
        text = UserFolder().Replace(text, "$1[user]");
        return Email().Replace(text, "[removed]");
    }
}

/// <summary>Writes redacted lines to logs/[name].log and keeps a few older files.</summary>
public sealed class FileLoggerProvider(string folder, string name, long maxBytes = 2 * 1024 * 1024, int keep = 5) : ILoggerProvider
{
    readonly Lock gate = new();
    string FilePath => Path.Combine(folder, name + ".log");

    public ILogger CreateLogger(string category) => new FileLogger(this, category[(category.LastIndexOf('.') + 1)..]);
    public void Dispose() { }

    void Write(string line)
    {
        lock (gate)
            try
            {
                Directory.CreateDirectory(folder);
                if (File.Exists(FilePath) && new FileInfo(FilePath).Length > maxBytes)
                {
                    for (var i = keep - 1; i >= 1; i--)
                    {
                        var from = i == 1 ? FilePath : Path.Combine(folder, $"{name}.{i - 1}.log");
                        if (File.Exists(from)) File.Move(from, Path.Combine(folder, $"{name}.{i}.log"), overwrite: true);
                    }
                }
                using var f = new FileStream(FilePath, FileMode.Append, FileAccess.Write, FileShare.ReadWrite | FileShare.Delete);
                f.Write(Encoding.UTF8.GetBytes(line));
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException) { } // logging must never stop the launcher
    }

    sealed class FileLogger(FileLoggerProvider owner, string category) : ILogger
    {
        public IDisposable? BeginScope<TState>(TState state) where TState : notnull => null;
        public bool IsEnabled(LogLevel level) => level is >= LogLevel.Information and not LogLevel.None;

        public void Log<TState>(LogLevel level, EventId id, TState state, Exception? exception, Func<TState, Exception?, string> formatter)
        {
            if (!IsEnabled(level)) return;
            var text = formatter(state, exception) + (exception == null ? "" : Environment.NewLine + exception);
            owner.Write($"{DateTime.UtcNow:yyyy-MM-dd HH:mm:ss.fff}Z {level.ToString()[..4].ToUpperInvariant()} {category}: {Redactor.Clean(text)}{Environment.NewLine}");
        }
    }
}

static class Failures
{
    public static JockstarException Offline(Exception? inner = null) => new("offline", "Jockstar cannot reach the server. Check your connection and try again.", inner);
    public static JockstarException SignIn() => new("sign_in", "Sign in to continue.");

    public static bool IsNetwork(Exception e) => e is HttpRequestException or IOException { InnerException: System.Net.Sockets.SocketException } or HttpIOException or WebException;

    public static async void Forget(this Task task, ILogger log)
    {
        try { await task.ConfigureAwait(false); }
        catch (OperationCanceledException) { }
        catch (JockstarException e) { log.LogInformation("Background work stopped: {Message}", e.Message); }
        catch (Exception e) { log.LogError(e, "Background work failed"); }
    }
}
