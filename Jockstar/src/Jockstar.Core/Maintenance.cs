using System.Diagnostics;
using System.IO.Compression;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Logging;
using Microsoft.Win32;

namespace Jockstar.Core;

public sealed class LauncherUpdateService(ApiClient api, TrustStore trust, JockstarPaths paths, CoreTuning tuning, ILogger<LauncherUpdateService> log) : ILauncherUpdateService
{
    readonly SemaphoreSlim applying = new(1, 1);
    (Envelope Envelope, LauncherUpdatePayload Payload)? found;

    public LauncherUpdate? Available => found?.Payload is { } p ? new(p.Version, p.Notes ?? "", p.Size, p.ReleasedAt) : null;
    public event Action? Changed;

    public async Task<LauncherUpdate?> CheckAsync(CancellationToken ct = default)
    {
        if (tuning.WindowsOnlyUpdates && !OperatingSystem.IsWindows()) return null; // the signed update is a Windows installer
        var envelope = await api.GetPublicAsync<Envelope>($"launcher/update?channel={Uri.EscapeDataString(api.Channel)}&version={Uri.EscapeDataString(tuning.Version)}", ct);
        (Envelope, LauncherUpdatePayload)? next = null;
        if (envelope != null)
        {
            var payload = trust.Verify<LauncherUpdatePayload>(envelope, KeyUsage.LauncherUpdate);
            if (payload.Size <= 0 || !Hex.IsSha256(payload.Sha256)) throw new JockstarException("bad_signature", "The update description is not valid.");
            if (SemVer.Compare(payload.Version, tuning.Version) > 0) next = (envelope, payload);
        }
        var changed = next?.Item2 != found?.Payload;
        found = next;
        if (changed) Changed?.Invoke();
        return Available;
    }

    public async Task ApplyAsync(IProgress<double>? progress = null, CancellationToken ct = default)
    {
        var (envelope, payload) = found ?? throw new JockstarException("no_update", "There is no update to install.");
        await applying.WaitAsync(ct);
        // The folder is random and new, so nobody can place a file there before.
        var folder = Directory.CreateTempSubdirectory("jockstar-update-").FullName;
        try
        {
            // The name from the server is not used, so it cannot choose a path.
            var installer = Path.Combine(folder, "JockstarSetup.exe");
            await DownloadAsync(new Uri(api.Server, payload.Url), installer, payload, progress, ct);
            File.Copy(paths.TrustFile, Path.Combine(folder, "trust.json"));
            var job = new UpdateJob(envelope, installer, Path.Combine(folder, "trust.json"), tuning.Version, Path.Combine(paths.AppDir, "JockstarLauncher.exe"), Environment.ProcessId);
            var jobFile = Path.Combine(folder, "job.json");
            await File.WriteAllBytesAsync(jobFile, JsonSerializer.SerializeToUtf8Bytes(job, Json.Options), ct);
            log.LogInformation("Starting the updater for version {Version}", payload.Version);
            tuning.StartUpdater(paths.AppDir, jobFile);
        }
        catch (Exception e)
        {
            try { Directory.Delete(folder, true); } catch (IOException) { }
            if (e is HttpRequestException or IOException { InnerException: System.Net.Sockets.SocketException }) throw Failures.Offline(e);
            throw;
        }
        finally { applying.Release(); }
    }

    async Task DownloadAsync(Uri url, string path, LauncherUpdatePayload payload, IProgress<double>? progress, CancellationToken ct)
    {
        using var response = await api.OpenFileAsync(url, 0, null, null, authorize: false, ct);
        await using var body = await response.Content.ReadAsStreamAsync(ct);
        await using var file = new FileStream(path, FileMode.CreateNew);
        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        var buffer = new byte[131072];
        long done = 0;
        using var stall = CancellationTokenSource.CreateLinkedTokenSource(ct);
        while (true)
        {
            stall.CancelAfter(TimeSpan.FromSeconds(40));
            int n;
            try { n = await body.ReadAsync(buffer, stall.Token); }
            catch (Exception e) when (e is IOException || e is OperationCanceledException && !ct.IsCancellationRequested) { throw Failures.Offline(e); }
            if (n == 0) break;
            if ((done += n) > payload.Size) break;
            hash.AppendData(buffer, 0, n);
            await file.WriteAsync(buffer.AsMemory(0, n), ct);
            progress?.Report((double)done / payload.Size);
        }
        if (done != payload.Size || !Hex.Same(Convert.ToHexStringLower(hash.GetHashAndReset()), payload.Sha256))
            throw new JockstarException("bad_update", "The update did not arrive correctly. The present version stays. Try again later.");
    }

    /// <summary>Runs a copy of the updater, because the installer replaces the one in the program folder.</summary>
    internal static void StartUpdater(string appDir, string jobFile)
    {
        var source = Path.Combine(appDir, "JockstarUpdater.exe");
        if (!File.Exists(source)) throw new JockstarException("updater_missing", "JockstarUpdater.exe is missing. Install the launcher again.");
        if (File.Exists(Path.Combine(appDir, "JockstarUpdater.dll"))) throw new JockstarException("dev_build", "This is a development build. It cannot update itself.");
        var copy = Path.Combine(Path.GetDirectoryName(jobFile)!, "JockstarUpdater.exe");
        File.Copy(source, copy);
        using var p = Process.Start(new ProcessStartInfo(copy) { ArgumentList = { "--job", jobFile }, UseShellExecute = false, WorkingDirectory = Path.GetDirectoryName(copy)! });
    }
}

public sealed class DiagnosticsService(JockstarPaths paths, ApiClient api, Installs installs, DownloadService downloads, SettingsService settings, CoreTuning tuning) : IDiagnosticsService
{
    public string LogFolder => paths.Logs;

    public string RuntimeInfo => $"""
        Jockstar Launcher {tuning.Version}
        {RuntimeInformation.FrameworkDescription}, {RuntimeInformation.ProcessArchitecture}
        {RuntimeInformation.OSDescription}
        WebView2 {WebView2Version() ?? "not found"}
        """;

    static string? WebView2Version()
    {
        if (!OperatingSystem.IsWindows()) return null;
        const string client = @"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}";
        return Registry.GetValue(@"HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node\" + client, "pv", null) as string ?? Registry.GetValue(@"HKEY_CURRENT_USER\Software\" + client, "pv", null) as string;
    }

    public async Task ExportAsync(string filePath, CancellationToken ct = default)
    {
        var temp = filePath + ".tmp";
        try
        {
            await using (var file = new FileStream(temp, FileMode.Create))
            await using (var zip = new ZipArchive(file, ZipArchiveMode.Create))
            {
                var s = settings.Current;
                await AddAsync(zip, "system.txt", $"""
                    {RuntimeInfo}
                    Server {(api.Online ? "online" : "offline")}, signed in: {api.SignedIn}, channel: {api.Channel}, development files: {paths.DevOverride}
                    Library folders: {s.LibraryFolders.Count}, free space: {string.Join(", ", s.LibraryFolders.Select(f => Directory.Exists(f) ? $"{tuning.FreeSpace(f) >> 20} MB" : "folder missing"))}
                    Bandwidth limit: {s.BandwidthLimitKBps} KB/s, download hours: {s.DownloadFromHour}-{s.DownloadToHour}, pause while playing: {s.PauseDownloadsWhilePlaying}
                    {string.Join("\n", installs.All.Select(i => $"Installed: {i.GameId} {i.Release.Version} {i.BuildId}, needs repair: {i.NeedsRepair}, rollback: {i.CanRollback}"))}
                    {string.Join("\n", downloads.Items.Select(d => $"Download: {d.GameId} {d.Version} {d.State} {d.BytesDone}/{d.BytesTotal} {d.Error}"))}
                    """, ct);
                if (Directory.Exists(paths.Logs))
                    foreach (var log in Directory.GetFiles(paths.Logs, "*.log"))
                    {
                        using var reader = new StreamReader(new FileStream(log, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete));
                        await AddAsync(zip, "logs/" + Path.GetFileName(log), await reader.ReadToEndAsync(ct), ct);
                    }
            }
            File.Move(temp, filePath, overwrite: true);
        }
        finally { File.Delete(temp); }
    }

    async Task AddAsync(ZipArchive zip, string name, string text, CancellationToken ct)
    {
        text = Redactor.Clean(text);
        foreach (var personal in (string?[])[api.Username, api.UserId, Environment.UserName, Environment.MachineName])
            if (personal is { Length: > 2 }) text = text.Replace(personal, "[removed]", StringComparison.OrdinalIgnoreCase);
        await using var entry = zip.CreateEntry(name).Open();
        await entry.WriteAsync(Encoding.UTF8.GetBytes(text), ct);
    }

    public Task ClearCacheAsync(CancellationToken ct = default) => Task.Run(() =>
    {
        Disk.DeleteFolder(paths.ArtCache);
        var used = downloads.StagingInUse();
        foreach (var library in settings.Current.LibraryFolders)
        {
            var staging = Path.Combine(library, ".staging");
            if (!Directory.Exists(staging)) continue;
            foreach (var folder in Directory.GetDirectories(staging)) if (!used.Contains(folder)) Disk.DeleteFolder(folder);
        }
    }, ct);
}

/// <summary>Keeps the library, licenses, achievements, and saves current without the UI asking for it.</summary>
public sealed class BackgroundSync : IDisposable
{
    readonly ApiClient api;
    readonly AccountService account;
    readonly LibraryService library;
    readonly AchievementService achievements;
    readonly SaveService saves;
    readonly Licenses licenses;
    readonly Installs installs;
    readonly CoreTuning tuning;
    readonly ILogger<BackgroundSync> log;
    readonly CancellationTokenSource closing = new();
    readonly SemaphoreSlim wake = new(0, 1);
    volatile bool syncing;

    public BackgroundSync(ApiClient api, AccountService account, LibraryService library, AchievementService achievements, SaveService saves, Licenses licenses, Installs installs,
        CoreTuning tuning, ILogger<BackgroundSync> log)
    {
        (this.api, this.account, this.library, this.achievements, this.saves, this.licenses, this.installs, this.tuning, this.log) = (api, account, library, achievements, saves, licenses, installs, tuning, log);
        if (!tuning.Background) return;
        api.SessionChanged += Wake;
        api.OnlineChanged += OnOnline;
        LoopAsync(closing.Token).Forget(log);
    }

    void Wake()
    {
        try { wake.Release(); }
        catch (SemaphoreFullException) { }
    }
    void OnOnline() { if (api.Online && !syncing) Wake(); } // a running sync is often the one that found the server

    async Task LoopAsync(CancellationToken ct)
    {
        await Task.Yield();
        while (true)
        {
            syncing = true;
            var complete = api.SignedIn && await SyncAsync(ct);
            syncing = false;
            // Offline: ask for a small answer now and then. The first one that arrives raises OnlineChanged, which starts a full sync.
            while (!await wake.WaitAsync(complete ? tuning.FullSync : tuning.OfflineProbe, ct))
            {
                if (complete) break;
                if (api.SignedIn && !api.Online) await api.ProbeAsync(ct);
                else if (api.SignedIn) break;
            }
        }
    }

    /// <summary>False when the server was not reachable.</summary>
    async Task<bool> SyncAsync(CancellationToken ct)
    {
        Func<Task>[] steps =
        [
            () => library.RefreshAsync(ct),
            () => achievements.SyncAsync(ct),
            () => licenses.RenewAsync(installs.All, ct),
            async () => { foreach (var i in installs.All) await saves.SyncAsync(i.GameId, ct); },
            () => account.ReloadAsync(ct)
        ];
        foreach (var step in steps)
            try { await step(); }
            catch (JockstarException e) when (e.Code is "offline" or "sign_in") { return false; }
            catch (JockstarException e) { log.LogWarning("Background sync: {Code} {Message}", e.Code, e.Message); }
            catch (Exception e) when (e is not OperationCanceledException) { log.LogError(e, "Background sync failed"); }
        return true;
    }

    public void Dispose()
    {
        api.SessionChanged -= Wake;
        api.OnlineChanged -= OnOnline;
        closing.Cancel();
    }
}
