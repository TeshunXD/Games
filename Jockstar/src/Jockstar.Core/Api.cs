using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Net.WebSockets;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Logging;

namespace Jockstar.Core;

public sealed record Session(string AccessToken, DateTimeOffset AccessExpiresAt, string RefreshToken, Profile User, IReadOnlyList<string>? RecoveryCodes = null);
public sealed record PlaytimeEntry(string GameId, long Seconds, DateTimeOffset? LastPlayedAt);
public sealed record LicenseGrant(Envelope License, string ContentKey);
public sealed record SaveDownload(string Slot, int Version, long Size, string Sha256, DateTimeOffset ModifiedAt, string DeviceName, string? Summary, string Data);
public sealed record AchievementStats(int Players, IReadOnlyList<AchievementPercent>? Items);
public sealed record AchievementPercent(string Id, double Percent);
sealed record Page<T>(IReadOnlyList<T>? Items, string? NextCursor = null);
sealed record StoredSession(string AccessToken, string RefreshToken, string UserId, string Username);

/// <summary>HTTP client for docs/CONTRACTS.md section 4. Owns the session tokens and keeps them current.</summary>
public sealed class ApiClient : IDisposable
{
    const string SessionKey = "session";
    readonly Db db;
    readonly ISecretProtector protector;
    readonly ILogger<ApiClient> log;
    readonly HttpClient http;
    readonly SemaphoreSlim refreshing = new(1, 1);
    readonly Lock gate = new();
    StoredSession? session;
    long accessGoodUntil; // Environment.TickCount64, so a wrong clock on this PC does not matter
    bool online;
    (long At, Exception Error)? lastFailure;

    public Uri Server { get; }
    public string Channel { get; }
    public string DeviceId { get; }
    public string DeviceName { get; } = Environment.MachineName.Length is > 0 and <= 60 ? Environment.MachineName : "Windows PC";
    public string? UserId { get { lock (gate) return session?.UserId; } }
    public string? Username { get { lock (gate) return session?.Username; } }
    public bool SignedIn => UserId != null;
    public bool Online => online;
    public event Action? OnlineChanged;
    /// <summary>The user signed in, signed out, or the server ended the session.</summary>
    public event Action? SessionChanged;

    public ApiClient(LauncherConfig config, Db db, ISecretProtector protector, CoreTuning tuning, ILogger<ApiClient> log)
    {
        (this.db, this.protector, this.log) = (db, protector, log);
        Server = config.Server;
        Channel = string.IsNullOrEmpty(config.Channel) ? "stable" : config.Channel;
        // Redirects are followed by hand, so the access token can never reach another host.
        http = new HttpClient(new SocketsHttpHandler
        {
            AllowAutoRedirect = false,
            ConnectTimeout = TimeSpan.FromSeconds(15),
            PooledConnectionLifetime = TimeSpan.FromMinutes(10),
            AutomaticDecompression = DecompressionMethods.None
        }) { Timeout = Timeout.InfiniteTimeSpan };
        http.DefaultRequestHeaders.UserAgent.Add(new ProductInfoHeaderValue("JockstarLauncher", tuning.Version));
        DeviceId = db.Get("deviceId") ?? "";
        if (DeviceId == "") db.Set("deviceId", DeviceId = Guid.NewGuid().ToString());
        Load();
    }

    void Load()
    {
        if (db.Get(SessionKey) is not { } text) return;
        try { session = Json.Read<StoredSession>(protector.Unprotect(Convert.FromBase64String(text))); }
        catch (Exception e) when (e is CryptographicException or FormatException or JsonException)
        {
            log.LogWarning("The saved session could not be read. Sign-in is needed.");
            db.Set(SessionKey, null);
        }
    }

    void SetOnline(bool value)
    {
        if (online == value) return;
        online = value;
        OnlineChanged?.Invoke();
    }

    void Store(Session s, DateTimeOffset? serverTime)
    {
        var stored = new StoredSession(s.AccessToken, s.RefreshToken, s.User.Id, s.User.Username);
        lock (gate)
        {
            // The old refresh token is dead now. Write the new one to disk before anything can use it.
            db.Set(SessionKey, Convert.ToBase64String(protector.Protect(JsonSerializer.SerializeToUtf8Bytes(stored, Json.Options))));
            session = stored;
            var life = s.AccessExpiresAt - (serverTime ?? DateTimeOffset.UtcNow);
            accessGoodUntil = Environment.TickCount64 + (long)Math.Clamp(life.TotalMilliseconds, 0, 3_600_000);
        }
    }

    public void ClearSession()
    {
        lock (gate)
        {
            if (session == null) return;
            session = null;
            db.Set(SessionKey, null);
        }
        SessionChanged?.Invoke();
    }

    /// <summary>Signs in through one of the /auth routes that return a session.</summary>
    public async Task<Session> AuthenticateAsync(string path, object body, CancellationToken ct)
    {
        using var response = await SendRawAsync(HttpMethod.Post, path, body, null, ct);
        var s = await ReadAsync<Session>(response, ct);
        Store(s, response.Headers.Date);
        SessionChanged?.Invoke();
        return s;
    }

    /// <summary>Returns an access token that is still good. Many callers can ask at once, and only one refresh is sent.</summary>
    public async Task<string> AccessTokenAsync(string? rejected = null, CancellationToken ct = default)
    {
        var asked = Environment.TickCount64;
        await refreshing.WaitAsync(ct);
        Task<string> work;
        try
        {
            StoredSession? s;
            lock (gate)
            {
                s = session ?? throw Failures.SignIn();
                if (s.AccessToken != rejected && accessGoodUntil - Environment.TickCount64 > 20_000) return s.AccessToken;
            }
            // The refresh this call waited for just failed. Asking again would only make the caller wait for a second timeout.
            if (lastFailure is { } f && f.At > asked) throw new JockstarException("offline", f.Error.Message, f.Error);
            // Not cancelable by the caller: giving up halfway would lose the new refresh token and end the session.
            work = RefreshAsync(s);
            await ((Task)work).ConfigureAwait(ConfigureAwaitOptions.SuppressThrowing);
            if (work.Exception?.InnerException is JockstarException { Code: "offline" } error) lastFailure = (Environment.TickCount64, error);
        }
        finally { refreshing.Release(); }
        return await work;
    }

    async Task<string> RefreshAsync(StoredSession s)
    {
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(40));
        try
        {
            using var response = await SendRawAsync(HttpMethod.Post, "auth/refresh", new { refreshToken = s.RefreshToken }, null, timeout.Token);
            var fresh = await ReadAsync<Session>(response, timeout.Token);
            Store(fresh, response.Headers.Date);
            return fresh.AccessToken;
        }
        catch (JockstarException e) when (e.InnerException is ApiFailure { Status: HttpStatusCode.Unauthorized or HttpStatusCode.Forbidden })
        {
            log.LogWarning("The server ended the session.");
            ClearSession();
            throw Failures.SignIn();
        }
    }

    public Task<T> GetAsync<T>(string path, CancellationToken ct = default) => SendAsync<T>(HttpMethod.Get, path, null, ct);

    public async Task<T> SendAsync<T>(HttpMethod method, string path, object? body, CancellationToken ct = default)
    {
        using var response = await SendAuthorizedAsync(method, path, body, ct);
        return await ReadAsync<T>(response, ct);
    }

    public async Task SendAsync(HttpMethod method, string path, object? body = null, CancellationToken ct = default)
    {
        using var response = await SendAuthorizedAsync(method, path, body, ct);
    }

    /// <summary>For public routes that can answer 204. Works without signing in.</summary>
    public async Task<T?> GetPublicAsync<T>(string path, CancellationToken ct = default) where T : class
    {
        using var response = await SendRawAsync(HttpMethod.Get, path, null, null, ct);
        return response.StatusCode == HttpStatusCode.NoContent ? null : await ReadAsync<T>(response, ct);
    }

    public async Task<List<T>> ListAsync<T>(string path, CancellationToken ct = default, int maxPages = 50)
    {
        var all = new List<T>();
        string? cursor = null;
        for (var page = 0; page < maxPages; page++)
        {
            var result = await GetAsync<Page<T>>(cursor == null ? path : $"{path}{(path.Contains('?') ? '&' : '?')}cursor={Uri.EscapeDataString(cursor)}", ct);
            all.AddRange(result.Items ?? []);
            if ((cursor = result.NextCursor) == null) break;
        }
        return all;
    }

    async Task<HttpResponseMessage> SendAuthorizedAsync(HttpMethod method, string path, object? body, CancellationToken ct)
    {
        var token = await AccessTokenAsync(null, ct);
        try { return await SendRawAsync(method, path, body, token, ct); }
        catch (JockstarException e) when (e.InnerException is ApiFailure { Status: HttpStatusCode.Unauthorized })
        {
            return await SendRawAsync(method, path, body, await AccessTokenAsync(token, ct), ct);
        }
    }

    async Task<HttpResponseMessage> SendRawAsync(HttpMethod method, string path, object? body, string? token, CancellationToken ct)
    {
        using var request = new HttpRequestMessage(method, new Uri(Server, "v1/" + path));
        if (body != null) request.Content = new ByteArrayContent(JsonSerializer.SerializeToUtf8Bytes(body, body.GetType(), Json.Options)) { Headers = { ContentType = new("application/json") } };
        if (token != null) request.Headers.Authorization = new("Bearer", token);
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct);
        timeout.CancelAfter(TimeSpan.FromSeconds(30));
        HttpResponseMessage response;
        try { response = await http.SendAsync(request, HttpCompletionOption.ResponseContentRead, timeout.Token).ConfigureAwait(false); }
        catch (Exception e) when (Failures.IsNetwork(e) || e is OperationCanceledException && !ct.IsCancellationRequested)
        {
            SetOnline(false);
            throw Failures.Offline(e);
        }
        SetOnline(true);
        if (response.IsSuccessStatusCode) return response;
        using (response) throw await ErrorAsync(response, ct);
    }

    sealed record ErrorBody(ErrorDetail? Error);
    sealed record ErrorDetail(string? Code, string? Message);

    static async Task<JockstarException> ErrorAsync(HttpResponseMessage response, CancellationToken ct)
    {
        ErrorDetail? detail = null;
        try { detail = (await response.Content.ReadFromJsonAsync<ErrorBody>(Json.Options, ct))?.Error; }
        catch (Exception e) when (e is JsonException or InvalidOperationException) { }
        var retry = response.Headers.RetryAfter is { } r ? r.Delta ?? r.Date - DateTimeOffset.UtcNow : null;
        return new JockstarException(detail?.Code ?? "http_" + (int)response.StatusCode,
            detail?.Message ?? ((int)response.StatusCode >= 500 ? "The Jockstar server has a problem. Try again in a moment." : "The server refused the request."),
            new ApiFailure(response.StatusCode, retry));
    }

    static async Task<T> ReadAsync<T>(HttpResponseMessage response, CancellationToken ct)
    {
        try { return await response.Content.ReadFromJsonAsync<T>(Json.Options, ct) ?? throw new JsonException(); }
        catch (Exception e) when (e is JsonException or InvalidOperationException or NotSupportedException)
        {
            throw new JockstarException("bad_response", "The server sent an answer that the launcher does not understand.", e);
        }
    }

    /// <summary>
    /// Opens a file for streaming and follows redirects. The access token goes only to the Jockstar server itself.
    /// Success is 200 or 206. Network errors come through as they are, so the caller can decide about retries.
    /// </summary>
    public async Task<HttpResponseMessage> OpenFileAsync(Uri url, long from, long? to, string? etag, bool authorize, CancellationToken ct)
    {
        string? rejected = null;
        for (var hop = 0; hop < 8; hop++)
        {
            if (!IsAllowed(url)) throw new JockstarException("bad_url", "The server pointed to an address that is not secure.");
            using var request = new HttpRequestMessage(HttpMethod.Get, url);
            if (from > 0 || to != null) request.Headers.Range = new RangeHeaderValue(from, to);
            if (from > 0 && etag != null && EntityTagHeaderValue.TryParse(etag, out var tag) && !tag.IsWeak) request.Headers.IfRange = new(tag);
            string? token = null;
            if (authorize && SameOrigin(url, Server))
                request.Headers.Authorization = new("Bearer", token = await AccessTokenAsync(rejected, ct));
            var response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, ct).ConfigureAwait(false);
            if (response.StatusCode is HttpStatusCode.OK or HttpStatusCode.PartialContent) return response;
            using (response)
            {
                if ((int)response.StatusCode is 301 or 302 or 303 or 307 or 308 && response.Headers.Location is { } location) url = new Uri(url, location);
                else if (response.StatusCode == HttpStatusCode.Unauthorized && token != null && rejected == null) rejected = token;
                else throw await ErrorAsync(response, ct);
            }
        }
        throw new JockstarException("bad_url", "The download address redirects too many times.");
    }

    static bool SameOrigin(Uri a, Uri b) => a.Scheme == b.Scheme && a.Port == b.Port && string.Equals(a.Host, b.Host, StringComparison.OrdinalIgnoreCase);

    /// <summary>Everything uses https. Plain http is only for a development server on this PC.</summary>
    bool IsAllowed(Uri url) => url.Scheme == Uri.UriSchemeHttps || SameOrigin(url, Server) || (url.Scheme == Uri.UriSchemeHttp && url.IsLoopback && Server.IsLoopback);

    public async Task<bool> ProbeAsync(CancellationToken ct)
    {
        try
        {
            using var r = await SendRawAsync(HttpMethod.Get, "health", null, null, ct);
            return true;
        }
        catch (JockstarException e) { return e.Code != "offline"; }
    }

    public async Task<ClientWebSocket> OpenSocketAsync(CancellationToken ct)
    {
        var socket = new ClientWebSocket();
        try
        {
            socket.Options.SetRequestHeader("Authorization", "Bearer " + await AccessTokenAsync(null, ct));
            socket.Options.KeepAliveInterval = TimeSpan.FromSeconds(30);
            socket.Options.KeepAliveTimeout = TimeSpan.FromSeconds(20);
            var url = new UriBuilder(new Uri(Server, "v1/ws")) { Scheme = Server.Scheme == Uri.UriSchemeHttps ? "wss" : "ws" }.Uri;
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct);
            timeout.CancelAfter(TimeSpan.FromSeconds(20));
            await socket.ConnectAsync(url, timeout.Token);
            return socket;
        }
        catch
        {
            socket.Dispose();
            throw;
        }
    }

    public void Dispose() => http.Dispose();
}

/// <summary>The server's answer behind a JockstarException that came from an error status.</summary>
sealed class ApiFailure(HttpStatusCode status, TimeSpan? retryAfter) : Exception($"HTTP {(int)status}")
{
    public HttpStatusCode Status { get; } = status;
    public TimeSpan? RetryAfter { get; } = retryAfter;
    public bool Transient => (int)Status >= 500 || Status is HttpStatusCode.TooManyRequests or HttpStatusCode.RequestTimeout;
}

public static class PasswordKey
{
    public static async Task<string> DeriveAsync(string username, string password, int iterations = 600_000)
    {
        var salt = Encoding.UTF8.GetBytes("jockstar:v1:" + username.ToLowerInvariant());
        return Convert.ToBase64String(await Task.Run(() => Rfc2898DeriveBytes.Pbkdf2(password, salt, iterations, HashAlgorithmName.SHA256, 32)));
    }
}
