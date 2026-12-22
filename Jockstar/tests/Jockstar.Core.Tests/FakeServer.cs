using System.Collections.Concurrent;
using System.Net.WebSockets;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Hosting.Server;
using Microsoft.AspNetCore.Hosting.Server.Features;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;

namespace Jockstar.Core.Tests;

/// <summary>An in-process server with the routes that the tests need, and switches that make it misbehave.</summary>
sealed class FakeServer : IDisposable
{
    readonly WebApplication app;
    readonly Lock gate = new();
    readonly Dictionary<string, (string User, bool Used)> refreshTokens = [];
    readonly Dictionary<string, string> accessTokens = [];
    int tokens;

    public string Url { get; }
    /// <summary>Newest first per game, as the channel lists them.</summary>
    public Dictionary<string, List<Build>> Games { get; } = [];
    public bool Owned { get; set; } = true;
    public bool Down { get; set; }
    public int AccessSeconds { get; set; } = 900;
    public ConcurrentQueue<string> Requests { get; } = new();
    public ConcurrentQueue<(string? Range, string? IfRange, string? Authorization, string Path)> PackageRequests { get; } = new();
    /// <summary>Called for each package request. Returns how to misbehave.</summary>
    public Func<int, Fault>? PackageFault { get; set; }
    public string? RedirectPackagesTo { get; set; }
    public long PackageBytes;
    public int Refreshes;
    public Func<int, bool>? DropRefresh { get; set; }
    public List<AchievementProgress> Achievements { get; } = [];
    public Dictionary<string, JsonElement> PlaySessions { get; } = [];
    public Dictionary<string, List<(int Version, byte[] Data, DateTimeOffset Time)>> Saves { get; } = [];
    public object? Update { get; set; }
    public byte[]? Installer { get; set; }
    public ConcurrentQueue<string> Presence { get; } = new();
    public ConcurrentBag<WebSocket> Sockets { get; } = [];
    public DateTimeOffset? OfflineUntil { get; set; }

    public sealed record Fault(int? DropAfter = null, int? CorruptAt = null, int DelayMs = 0, bool IgnoreRange = false, int? Status = null);

    public FakeServer(params Build[] builds)
    {
        foreach (var g in builds.GroupBy(b => b.GameId)) Games[g.Key] = [.. g];
        var builder = WebApplication.CreateSlimBuilder();
        builder.WebHost.UseUrls("http://127.0.0.1:0");
        builder.Logging.ClearProviders();
        app = builder.Build();
        app.UseWebSockets();
        app.Run(HandleAsync);
        app.StartAsync().GetAwaiter().GetResult();
        Url = app.Services.GetRequiredService<IServer>().Features.Get<IServerAddressesFeature>()!.Addresses.First();
    }

    object Profile(string user) => new { id = "id-" + user, username = user, displayName = user.ToUpperInvariant(), level = 1, isDeveloper = false };

    object Session(string user)
    {
        lock (gate)
        {
            var (access, refresh) = ("access" + ++tokens, "refresh" + tokens);
            accessTokens.Clear();
            accessTokens[access] = user;
            refreshTokens[refresh] = (user, false);
            return new { accessToken = access, accessExpiresAt = DateTimeOffset.UtcNow.AddSeconds(AccessSeconds), refreshToken = refresh, user = Profile(user) };
        }
    }

    public void ExpireAccess() { lock (gate) accessTokens.Clear(); }

    static Task Error(HttpContext c, int status, string code, object? current = null)
    {
        c.Response.StatusCode = status;
        return c.Response.WriteAsJsonAsync(new { error = new { code, message = "Server says " + code }, current }, Json.Options);
    }

    static Task Reply(HttpContext c, object value) => c.Response.WriteAsJsonAsync(value, Json.Options);
    static Task Items(HttpContext c, object items) => Reply(c, new { items, nextCursor = (string?)null });

    async Task HandleAsync(HttpContext c)
    {
        if (Down) { c.Abort(); return; }
        var path = c.Request.Path.Value!["/v1/".Length..];
        var route = $"{c.Request.Method} {path}";
        Requests.Enqueue(route);
        var body = c.Request.ContentLength > 0 ? await c.Request.ReadFromJsonAsync<JsonElement>() : default;

        switch (route)
        {
            case "GET health": await Reply(c, new { ok = true }); return;
            case "POST auth/login": await Reply(c, Session(body.GetProperty("username").GetString()!)); return;
            case "POST auth/refresh":
                var n = Interlocked.Increment(ref Refreshes);
                var token = body.GetProperty("refreshToken").GetString()!;
                await Task.Delay(20);
                object? session = null;
                lock (gate)
                    if (refreshTokens.TryGetValue(token, out var t) && !t.Used)
                    {
                        if (DropRefresh?.Invoke(n) != true)
                        {
                            refreshTokens[token] = (t.User, true);
                            session = Session(t.User);
                        }
                        else { c.Abort(); return; }
                    }
                    else refreshTokens.Clear();
                await (session != null ? Reply(c, session) : Error(c, 401, "invalid_refresh"));
                return;
            case "GET launcher/update":
                if (Update == null) c.Response.StatusCode = 204;
                else await Reply(c, Update);
                return;
        }
        if (path == "installer") { await c.Response.Body.WriteAsync(Installer); return; }
        if (path.StartsWith("assets/"))
        {
            c.Response.ContentType = "image/png";
            await c.Response.Body.WriteAsync(new byte[] { 1, 2, 3 });
            return;
        }

        if (path.StartsWith("external/")) { await PackageAsync(c, path); return; }

        string? user;
        lock (gate) user = c.Request.Headers.Authorization.ToString() is { Length: > 7 } a ? accessTokens.GetValueOrDefault(a[7..]) : null;
        if (user == null) { await Error(c, 401, "unauthorized"); return; }

        var parts = path.Split('/');
        switch (parts)
        {
            case ["ws"]:
                var socket = await c.WebSockets.AcceptWebSocketAsync();
                Sockets.Add(socket);
                var buffer = new byte[4096];
                try
                {
                    while (await socket.ReceiveAsync(buffer, c.RequestAborted) is { MessageType: WebSocketMessageType.Text } r) Presence.Enqueue(Encoding.UTF8.GetString(buffer, 0, r.Count));
                }
                catch (Exception e) when (e is WebSocketException or OperationCanceledException) { }
                return;
            case ["me"] when c.Request.Method == "GET": await Reply(c, Profile(user)); return;
            case ["friends"]: await Reply(c, new { friends = new[] { new { id = "id-friend", username = "friend", displayName = "Friend", presence = new { state = "offline" } } }, incoming = Array.Empty<object>() }); return;
            case ["games"]:
                await Items(c, Games.Select(g => new
                {
                    id = g.Key, slug = g.Key, title = "Title of " + g.Key, status = "released", free = true, owned = Owned, cloudSaves = true, art = new { hero = "/v1/assets/hero.png" },
                    latest = g.Value.Count == 0 ? null : new { buildId = g.Value[0].BuildId, version = g.Value[0].Version, size = g.Value[0].Package.Length, releasedAt = g.Value[0].Payload.ReleasedAt },
                    achievements = Writer.Achievements
                }));
                return;
            case ["games", _, "claim"]: Owned = true; c.Response.StatusCode = 204; return;
            case ["games", var id, "releases"]: await Items(c, Games[id].Select(b => b.Release)); return;
            case ["games", var id, "achievement-stats"]: await Reply(c, new { players = 4, items = new[] { new { id = "first-win", percent = 25.0 } } }); return;
            case ["games", _, "builds", _, "package"]:
                if (RedirectPackagesTo is { } to) c.Response.Redirect(to + "/v1/external/" + parts[1] + "/" + parts[3]);
                else await PackageAsync(c, $"external/{parts[1]}/{parts[3]}");
                return;
            case ["games", var id, "builds", var build, "license"]:
                if (!Owned) { await Error(c, 403, "not_owned"); return; }
                var b = Games[id].Single(x => x.BuildId == build);
                var license = new LicensePayload("license", Guid.NewGuid().ToString(), "id-" + user, body.GetProperty("deviceId").GetString()!, id, build, build, Hex.Sha256(b.Key), DateTimeOffset.UtcNow, OfflineUntil ?? DateTimeOffset.UtcNow.AddDays(30));
                await Reply(c, new { license = Keys.License.Sign(license), contentKey = Convert.ToBase64String(b.Key) });
                return;
            case ["me", "achievements"]:
                lock (Achievements)
                    if (c.Request.Method == "PUT")
                        foreach (var i in body.GetProperty("items").Deserialize<AchievementProgress[]>(Json.Options)!)
                        {
                            var old = Achievements.FirstOrDefault(x => x.GameId == i.GameId && x.Id == i.Id);
                            if (old != null) Achievements.Remove(old);
                            Achievements.Add(i with { Progress = Math.Max(i.Progress, old?.Progress ?? 0), UnlockedAt = new[] { i.UnlockedAt, old?.UnlockedAt }.Min() });
                        }
                await Items(c, Achievements.ToArray());
                return;
            case ["me", "play-sessions"]:
                lock (PlaySessions) PlaySessions[body.GetProperty("id").GetString()!] = body;
                c.Response.StatusCode = 204;
                return;
            case ["me", "playtime"]:
                await Items(c, PlaySessions.Values.GroupBy(s => s.GetProperty("gameId").GetString()).Select(g => new { gameId = g.Key, seconds = g.Sum(s => s.GetProperty("seconds").GetInt64()), lastPlayedAt = g.Max(s => s.GetProperty("endedAt").GetDateTimeOffset()) }));
                return;
            case ["saves", var id]: await Items(c, Saves.TryGetValue(id, out var list) && list.Count > 0 ? new[] { Meta(list[^1]) } : []); return;
            case ["saves", var id, "main"] when c.Request.Method == "GET":
                var wanted = Saves[id].Single(s => s.Version == int.Parse(c.Request.Query["version"]!));
                await Reply(c, new SaveDownload("main", wanted.Version, wanted.Data.Length, Hex.Sha256(wanted.Data), wanted.Time, "Other PC", null, Convert.ToBase64String(wanted.Data)));
                return;
            case ["saves", var id, "main"]:
                SaveSlotMeta? stored = null;
                lock (Saves)
                {
                    if (!Saves.TryGetValue(id, out var versions)) versions = Saves[id] = [];
                    var current = versions.LastOrDefault().Version;
                    if (body.GetProperty("baseVersion").GetInt32() == current)
                    {
                        versions.Add((current + 1, body.GetProperty("data").GetBytesFromBase64(), body.GetProperty("modifiedAt").GetDateTimeOffset()));
                        stored = Meta(versions[^1]);
                    }
                }
                await (stored != null ? Reply(c, stored) : Error(c, 409, "save_conflict", Meta(Saves[id][^1])));
                return;
        }
        await Error(c, 404, "not_found");
    }

    static SaveSlotMeta Meta((int Version, byte[] Data, DateTimeOffset Time) s) => new("main", s.Version, s.Data.Length, Hex.Sha256(s.Data), s.Time, "Other PC", null);
    public void AddSave(string gameId, string json)
    {
        if (!Saves.TryGetValue(gameId, out var list)) list = Saves[gameId] = [];
        list.Add((list.LastOrDefault().Version + 1, Encoding.UTF8.GetBytes(json), DateTimeOffset.UtcNow));
    }

    async Task PackageAsync(HttpContext c, string path)
    {
        var parts = path.Split('/');
        var build = Games[parts[1]].Single(b => b.BuildId == parts[2]);
        PackageRequests.Enqueue((c.Request.Headers.Range, c.Request.Headers.IfRange, c.Request.Headers.Authorization, path));
        var fault = PackageFault?.Invoke(PackageRequests.Count) ?? new();
        if (fault.Status is { } status) { await Error(c, status, "broken"); return; }
        var etag = $"\"{build.Payload.Package.Sha256}\"";
        c.Response.Headers.ETag = etag;
        long from = 0, to = build.Package.Length - 1;
        if (!fault.IgnoreRange && c.Request.Headers.Range.ToString() is { Length: > 0 } range && c.Request.Headers.IfRange.ToString() is var ifRange && (ifRange == "" || ifRange == etag))
        {
            var ends = range["bytes=".Length..].Split('-');
            from = long.Parse(ends[0]);
            if (ends[1] != "") to = long.Parse(ends[1]);
            c.Response.StatusCode = 206;
            c.Response.Headers.ContentRange = $"bytes {from}-{to}/{build.Package.Length}";
        }
        c.Response.ContentLength = to - from + 1;
        var sent = 0;
        for (var at = from; at <= to;)
        {
            var piece = build.Package[(int)at..(int)Math.Min(to + 1, at + 1000)];
            if (fault.DropAfter is { } drop && sent + piece.Length > drop)
            {
                await c.Response.Body.WriteAsync(piece.AsMemory(0, drop - sent));
                await c.Response.Body.FlushAsync();
                Interlocked.Add(ref PackageBytes, drop - sent);
                await Task.Delay(20); // lets the bytes leave before the connection is cut
                c.Abort();
                return;
            }
            if (fault.CorruptAt is { } bad && bad >= at && bad < at + piece.Length) piece[bad - at] ^= 0xFF;
            await c.Response.Body.WriteAsync(piece);
            Interlocked.Add(ref PackageBytes, piece.Length);
            if (fault.DelayMs > 0)
            {
                await c.Response.Body.FlushAsync();
                await Task.Delay(fault.DelayMs);
            }
            sent += piece.Length;
            at += piece.Length;
        }
    }

    public void Dispose()
    {
        foreach (var s in Sockets) try { s.Abort(); } catch (ObjectDisposedException) { }
        using var now = new CancellationTokenSource(0);
        try { app.StopAsync(now.Token).Wait(3000); } catch (AggregateException) { }
        app.DisposeAsync().AsTask().Wait(3000);
    }
}
