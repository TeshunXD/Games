using System.Diagnostics;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;

namespace Jockstar.Core;

// Everything the launcher and the player agree on (docs/CONTRACTS.md sections 5 and 6), and the parts of the player that need no window.

public sealed record PlayerIdentity(string Id, string DisplayName);
public sealed record PlayerWindow(string Mode, int Width, int Height);

/// <summary>The start message. ArtPath and ReduceMotion are optional additions to the contract.</summary>
public sealed record PlayerStart(string GameId, string Title, string PackagePath, Envelope Release, Envelope License, string ContentKey, string TrustPath,
    string DataDir, PlayerIdentity Player, string Language, PlayerWindow Window, double Volume, string NotificationCorner, bool Toasts,
    string? ArtPath = null, bool ReduceMotion = false)
{
    public string T => "start";
}

/// <summary>Any message from the player. Fields that do not belong to its kind are null. Code is a number in "state" and text in "error".</summary>
public sealed record PlayerMessage(string T, int? Pid = null, string? State = null, JsonElement? Code = null, string? Message = null, string? Id = null,
    int? Progress = null, bool? Unlocked = null, string? Text = null, string? Slot = null);

/// <summary>One JSON object per line over a pipe.</summary>
public sealed class PipeChannel(Stream pipe) : IDisposable
{
    const int MaxLine = 4 * 1024 * 1024;
    readonly SemaphoreSlim writing = new(1, 1);
    readonly byte[] buffer = new byte[16384];
    int start, end;

    public async Task SendAsync(object message, CancellationToken ct = default)
    {
        var line = JsonSerializer.SerializeToUtf8Bytes(message, message.GetType(), Json.Options);
        Array.Resize(ref line, line.Length + 1);
        line[^1] = (byte)'\n';
        await writing.WaitAsync(ct);
        try
        {
            await pipe.WriteAsync(line, ct);
            await pipe.FlushAsync(ct);
        }
        finally { writing.Release(); }
    }

    /// <summary>The next line, or null when the other side is gone.</summary>
    public async Task<string?> ReadLineAsync(CancellationToken ct = default)
    {
        using var line = new MemoryStream();
        while (true)
        {
            var newline = Array.IndexOf(buffer, (byte)'\n', start, end - start);
            var stop = newline < 0 ? end : newline;
            line.Write(buffer, start, stop - start);
            start = newline < 0 ? end : newline + 1;
            if (newline >= 0) return Encoding.UTF8.GetString(line.GetBuffer(), 0, (int)line.Length);
            if (line.Length > MaxLine) throw new InvalidDataException("The message is too long.");
            try { end = await pipe.ReadAsync(buffer, ct); }
            catch (Exception e) when (e is IOException or ObjectDisposedException) { end = 0; }
            start = 0;
            if (end == 0) return null;
        }
    }

    public void Dispose() => pipe.Dispose();
}

public interface IPlayerProcess : IDisposable
{
    int Id { get; }
    Task<int> Exited { get; }
    /// <summary>Asks the window to close, for a player whose pipe is gone.</summary>
    void Close();
    void Kill();
}

public sealed class PlayerProcess : IPlayerProcess
{
    readonly Process process;
    public int Id { get; }
    public Task<int> Exited { get; }

    PlayerProcess(Process process)
    {
        this.process = process;
        Id = process.Id;
        Exited = WaitAsync();
    }

    async Task<int> WaitAsync()
    {
        await process.WaitForExitAsync();
        try { return process.ExitCode; }
        catch (InvalidOperationException) { return 0; } // a process that this launcher did not start hides its exit code
    }

    public static IPlayerProcess Start(string appDir, string pipe)
    {
        var exe = Path.Combine(appDir, OperatingSystem.IsWindows() ? "JockstarPlayer.exe" : "JockstarPlayer");
        if (!File.Exists(exe)) throw new JockstarException("player_missing", $"{Path.GetFileName(exe)} is missing. Install the launcher again.");
        return new PlayerProcess(Process.Start(new ProcessStartInfo(exe) { ArgumentList = { "--pipe", pipe }, UseShellExecute = false, WorkingDirectory = appDir })
            ?? throw new JockstarException("player_start", "The game player could not start."));
    }

    public static IPlayerProcess? Attach(int pid)
    {
        try
        {
            var p = Process.GetProcessById(pid);
            if (p.ProcessName == "JockstarPlayer" && !p.HasExited) return new PlayerProcess(p); // Windows gives old numbers to new processes
            p.Dispose();
        }
        catch (Exception e) when (e is ArgumentException or InvalidOperationException or System.ComponentModel.Win32Exception) { }
        return null;
    }

    public void Close()
    {
        try
        {
            if (OperatingSystem.IsWindows()) process.CloseMainWindow();
            else if (!process.HasExited) SendSignal(Id, 15); // SIGTERM
        }
        catch (InvalidOperationException) { }
    }

    [DllImport("libc", EntryPoint = "kill")]
    static extern int SendSignal(int pid, int signal);

    public void Kill() { try { process.Kill(entireProcessTree: true); } catch (Exception e) when (e is InvalidOperationException or System.ComponentModel.Win32Exception) { } }
    public void Dispose() => process.Dispose();
}

public sealed record ContentResponse(int Status, string Reason, string Headers, byte[] Body);

/// <summary>A verified, opened game: checks the release and the license again and serves the files of the package.</summary>
public sealed class GameContent : IDisposable
{
    public const string Origin = "https://game.jockstar.local";
    readonly JgameReader package;
    readonly string policy;

    public ReleasePayload Release { get; }

    GameContent(JgameReader package, ReleasePayload release)
    {
        (this.package, Release) = (package, release);
        // TurboWarp compiles projects with new Function and starts workers from blob URLs. "sandbox" blocks popups, downloads, and leaving the page.
        policy = "default-src 'self' blob: data:; script-src 'self' 'unsafe-eval' 'unsafe-inline' blob: data:; style-src 'self' 'unsafe-inline' blob: data:; "
            + "worker-src 'self' blob: data:; connect-src 'self' blob: data:; object-src 'none'; frame-src blob: data:; base-uri 'self'; form-action 'none'; frame-ancestors 'none'; "
            + "sandbox allow-scripts allow-same-origin allow-modals" + (release.Runtime.MouseLock ? " allow-pointer-lock" : "");
    }

    public static GameContent Open(PlayerStart start, DateTimeOffset now)
    {
        var trust = TrustStore.Load(start.TrustPath);
        var release = trust.VerifyRelease(start.Release);
        if (release.GameId != start.GameId) throw new JockstarException("bad_signature", "The release belongs to another game.");
        byte[] key;
        try { key = Convert.FromBase64String(start.ContentKey); }
        catch (FormatException e) { throw new JockstarException("bad_license", "The license does not match its key.", e); }
        var license = Licenses.Check(trust, start.License, key, release.GameId, release.BuildId, start.Player.Id, now);
        var package = JgameReader.Open(start.PackagePath, key);
        var h = package.Header;
        if (h.GameId == release.GameId && h.BuildId == release.BuildId && h.Version == release.Version && h.KeyId == license.KeyId) return new(package, release);
        package.Dispose();
        throw new JockstarException("package_wrong_release", "The game package belongs to another release.");
    }

    public byte[]? ReadFile(string? path) => path != null && package.Contains(path) ? package.ReadFile(path) : null;

    public ContentResponse Serve(string method, string url)
    {
        if (!Uri.TryCreate(url, UriKind.Absolute, out var uri) || uri.GetLeftPart(UriPartial.Authority) != Origin) return Refuse(403, "Forbidden");
        if (method is not ("GET" or "HEAD")) return Refuse(405, "Method Not Allowed");
        var path = Uri.UnescapeDataString(uri.AbsolutePath).TrimStart('/');
        if (path == "") path = "index.html";
        if (!package.Contains(path)) return Refuse(404, "Not Found");
        var body = package.ReadFile(path);
        return new(200, "OK", Headers(MimeType(path)) + $"\r\nContent-Length: {body.Length}", method == "HEAD" ? [] : body);
    }

    ContentResponse Refuse(int status, string reason) => new(status, reason, Headers("text/plain"), []);

    string Headers(string type) => $"Content-Type: {type}\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\nContent-Security-Policy: {policy}";

    static string MimeType(string path) => Path.GetExtension(path).ToLowerInvariant() switch
    {
        ".html" => "text/html; charset=utf-8", ".js" or ".mjs" => "text/javascript; charset=utf-8", ".css" => "text/css; charset=utf-8", ".json" => "application/json",
        ".svg" => "image/svg+xml", ".png" => "image/png", ".jpg" or ".jpeg" => "image/jpeg", ".gif" => "image/gif", ".webp" => "image/webp", ".bmp" => "image/bmp", ".ico" => "image/x-icon",
        ".wav" => "audio/wav", ".mp3" => "audio/mpeg", ".ogg" => "audio/ogg", ".m4a" => "audio/mp4", ".mp4" => "video/mp4", ".webm" => "video/webm",
        ".woff" => "font/woff", ".woff2" => "font/woff2", ".ttf" => "font/ttf", ".otf" => "font/otf", ".wasm" => "application/wasm", ".txt" => "text/plain; charset=utf-8",
        _ => "application/octet-stream"
    };

    public void Dispose() => package.Dispose();
}

/// <summary>Answers messages of the game page. The page is not trusted: origin, permission, ids, sizes, and rate are checked here.</summary>
public sealed class PlayerBridge(PlayerStart start, ReleasePayload release, ProgressStore store, Func<long>? ticks = null)
{
    const int KeyLimit = 64, ValueLimit = 200 * 1024, PresenceLimit = 80, PerSecond = 60;
    readonly Func<long> ticks = ticks ?? (() => Environment.TickCount64);
    readonly HashSet<string> permissions = [.. release.Runtime.Permissions ?? []];
    readonly Dictionary<string, AchievementDef> achievements = (release.Achievements ?? []).ToDictionary(a => a.Id);
    double budget = PerSecond;
    long lastTick;

    /// <summary>The achievement, its progress, and whether it unlocked just now.</summary>
    public event Action<AchievementDef, int, bool>? Achievement;
    public event Action<string>? Presence;
    public event Action<string>? Saved;

    /// <summary>Set while the page flushes its queue at the end, which may be a short burst.</summary>
    public bool Closing { get; set; }

    /// <summary>Returns the reply, or null when the message deserves none.</summary>
    public string? Handle(string source, string json)
    {
        if (!Uri.TryCreate(source, UriKind.Absolute, out var from) || from.GetLeftPart(UriPartial.Authority) != GameContent.Origin) return null;
        long id;
        string op;
        JsonElement args;
        try
        {
            if (json.Length > ValueLimit * 6 + 4096) return null;
            var root = Json.Read<JsonElement>(json);
            if (root.ValueKind != JsonValueKind.Object || root.GetProperty("v").GetInt32() != 1) return null;
            id = root.GetProperty("id").GetInt64();
            op = root.GetProperty("op").GetString() ?? "";
            args = root.TryGetProperty("args", out var a) ? a : default;
        }
        catch (Exception e) when (e is JsonException or KeyNotFoundException or InvalidOperationException or FormatException) { return null; }

        try
        {
            if (!TakeBudget()) throw new JockstarException("rate_limited", "Too many messages.");
            return Json.Write(new { v = 1, id, ok = true, result = Run(op, args) });
        }
        catch (JockstarException e) { return Json.Write(new { v = 1, id, ok = false, error = new { code = e.Code, message = e.Message } }); }
    }

    bool TakeBudget()
    {
        if (Closing) return true;
        var now = ticks();
        budget = Math.Min(PerSecond, budget + (now - lastTick) * PerSecond / 1000.0);
        lastTick = now;
        if (budget < 1) return false;
        budget--;
        return true;
    }

    void Need(string permission)
    {
        if (!permissions.Contains(permission)) throw new JockstarException("not_allowed", $"This game has no permission for {permission}.");
    }

    static string Text(JsonElement args, string name, int maxBytes)
    {
        if (args.ValueKind != JsonValueKind.Object || !args.TryGetProperty(name, out var v) || v.ValueKind != JsonValueKind.String) throw new JockstarException("bad_request", $"{name} must be text.");
        var text = v.GetString()!;
        return Encoding.UTF8.GetByteCount(text) <= maxBytes ? text : throw new JockstarException("too_large", $"{name} is too long.");
    }

    static string Key(JsonElement args) => Text(args, "key", KeyLimit * 4) is { Length: >= 1 and <= KeyLimit } key ? key : throw new JockstarException("bad_request", "key must have 1 to 64 characters.");

    AchievementDef Def(JsonElement args) => achievements.GetValueOrDefault(Text(args, "id", 48)) ?? throw new JockstarException("unknown_achievement", "This achievement does not exist.");

    object Run(string op, JsonElement args)
    {
        switch (op)
        {
            case "init":
                var mine = store.Achievements(start.Player.Id, release.GameId).ToDictionary(a => a.Id);
                return new
                {
                    player = permissions.Contains("profile") ? start.Player : new PlayerIdentity("local", "Player"),
                    language = start.Language,
                    achievements = achievements.Keys.Where(_ => permissions.Contains("achievements")).Select(k => mine.GetValueOrDefault(k) is { } a
                        ? new { id = k, progress = a.Progress, unlocked = a.UnlockedAt != null } : new { id = k, progress = 0, unlocked = false }).ToArray(),
                    saves = permissions.Contains("saves") ? store.SaveValues(start.Player.Id, release.GameId) : []
                };
            case "unlock":
                Need("achievements");
                return Report(Def(args), 0, true);
            case "progress":
                Need("achievements");
                var def = Def(args);
                if (!args.TryGetProperty("value", out var v) || v.ValueKind != JsonValueKind.Number || !v.TryGetDouble(out var value)) throw new JockstarException("bad_request", "value must be a number.");
                return Report(def, (int)Math.Clamp(value, 0, int.MaxValue), false);
            case "save":
                Need("saves");
                store.SetSaveValue(start.Player.Id, release.GameId, Key(args), Text(args, "value", ValueLimit));
                Saved?.Invoke("main");
                return new { };
            case "clearSave":
                Need("saves");
                store.SetSaveValue(start.Player.Id, release.GameId, Key(args), null);
                Saved?.Invoke("main");
                return new { };
            case "presence":
                Need("presence");
                var text = Text(args, "text", PresenceLimit * 4);
                Presence?.Invoke(new string([.. text.Where(c => !char.IsControl(c)).Take(PresenceLimit)]));
                return new { };
            default:
                throw new JockstarException("unknown_op", "This operation does not exist.");
        }
    }

    object Report(AchievementDef def, int progress, bool unlock)
    {
        var (row, unlockedNow, changed) = store.Report(start.Player.Id, release.GameId, def, progress, unlock);
        if (changed) Achievement?.Invoke(def, row.Progress, unlockedNow);
        return new { progress = row.Progress, unlocked = row.UnlockedAt != null };
    }
}

public static class PageScript
{
    /// <summary>
    /// Runs before the page: applies the volume, because the browser controls only offer mute, and reports loading progress from the
    /// elements that the TurboWarp packager puts into every page (#loading, #loading-inner, #error, #error-message).
    /// </summary>
    public static string Host(double volume, bool mouseLock) => $$"""
        (() => {
          if (window.top !== window) return;
          const volume = {{Math.Clamp(volume, 0, 1).ToString(CultureInfo.InvariantCulture)}};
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
}

public static class WindowSizing
{
    /// <summary>A comfortable client size with the shape of the stage: up to 80 % of the work area, in quarter steps when the stage is smaller than that.</summary>
    public static (int Width, int Height) Fit(int stageWidth, int stageHeight, int workWidth, int workHeight)
    {
        (stageWidth, stageHeight) = (Math.Max(1, stageWidth), Math.Max(1, stageHeight));
        var scale = Math.Min(workWidth * 0.8 / stageWidth, workHeight * 0.8 / stageHeight);
        if (scale > 1) scale = Math.Floor(scale * 4) / 4;
        return (Math.Max(1, (int)Math.Round(stageWidth * scale)), Math.Max(1, (int)Math.Round(stageHeight * scale)));
    }
}
