using System.Net.WebSockets;
using System.Text.Json;
using Microsoft.Extensions.Logging;

namespace Jockstar.Core;

/// <summary>Friends, messages, and presence. Keeps one WebSocket open while the user is signed in.</summary>
public sealed class SocialService : ISocialService, IDisposable
{
    static readonly FriendsList Empty = new([], [], [], []);
    static readonly TimeSpan PresenceGap = TimeSpan.FromSeconds(2);

    sealed record Incoming(string? T, string? UserId = null, string? State = null, string? GameId = null, string? Text = null, ChatMessage? Message = null);

    readonly ApiClient api;
    readonly Activity activity;
    readonly CoreTuning tuning;
    readonly ILogger<SocialService> log;
    readonly CancellationTokenSource closing = new();
    readonly SemaphoreSlim presenceChanged = new(0, 1);
    readonly Lock gate = new();
    FriendsList list = Empty;
    CancellationTokenSource? connection;
    string? gameText;

    public FriendsList List => list;
    public event Action? Changed;
    public event Action<ChatMessage, UserSummary>? MessageReceived;

    public SocialService(ApiClient api, Activity activity, CoreTuning tuning, ILogger<SocialService> log)
    {
        (this.api, this.activity, this.tuning, this.log) = (api, activity, tuning, log);
        api.SessionChanged += OnSession;
        activity.Changed += OnActivity;
        if (tuning.Background) OnSession();
    }

    void OnSession()
    {
        if (!tuning.Background) return;
        lock (gate)
        {
            connection?.Cancel();
            connection = null;
            if (api.SignedIn && !closing.IsCancellationRequested)
            {
                connection = CancellationTokenSource.CreateLinkedTokenSource(closing.Token);
                ConnectAsync(connection.Token).Forget(log);
                return;
            }
        }
        list = Empty;
        Changed?.Invoke();
    }

    void OnActivity()
    {
        if (activity.GameId == null) gameText = null;
        SendPresence();
    }

    internal void SetGameText(string? text)
    {
        gameText = string.IsNullOrWhiteSpace(text) ? null : text;
        SendPresence();
    }

    void SendPresence()
    {
        try { presenceChanged.Release(); }
        catch (SemaphoreFullException) { } // one is already waiting to be sent, and it will carry the newest state
    }

    async Task ConnectAsync(CancellationToken ct)
    {
        for (var attempt = 0; ; attempt++)
        {
            if (attempt > 0)
            {
                var wait = Math.Min(tuning.RetryMax.TotalSeconds, tuning.RetryBase.TotalSeconds * Math.Pow(2, Math.Min(attempt - 1, 10)));
                await Task.Delay(TimeSpan.FromSeconds(wait * (0.5 + Random.Shared.NextDouble() / 2)), ct);
            }
            try
            {
                using var socket = await api.OpenSocketAsync(ct);
                attempt = 0;
                RefreshAsync(ct).Forget(log); // changes during the gap were missed
                using var stop = CancellationTokenSource.CreateLinkedTokenSource(ct);
                var send = SendLoopAsync(socket, stop.Token);
                try { await ReceiveLoopAsync(socket, ct); }
                finally
                {
                    await stop.CancelAsync();
                    await send.ConfigureAwait(ConfigureAwaitOptions.SuppressThrowing);
                }
            }
            catch (JockstarException e) when (e.Code == "sign_in") { return; }
            catch (Exception e) when (!ct.IsCancellationRequested && e is WebSocketException or JockstarException or IOException or OperationCanceledException or JsonException)
            {
                if (ct.IsCancellationRequested) return;
                log.LogInformation("Presence is offline: {Message}", e.Message);
            }
        }
    }

    async Task SendLoopAsync(ClientWebSocket socket, CancellationToken ct)
    {
        while (true)
        {
            var game = activity.GameId;
            var text = game == null ? null : gameText;
            await socket.SendAsync(JsonSerializer.SerializeToUtf8Bytes(new { t = "presence", state = game == null ? "inLauncher" : "playing", gameId = game, text }, Json.Options), WebSocketMessageType.Text, true, ct);
            await Task.Delay(PresenceGap, ct); // the server closes connections that talk too much
            await presenceChanged.WaitAsync(ct);
        }
    }

    async Task ReceiveLoopAsync(ClientWebSocket socket, CancellationToken ct)
    {
        var buffer = new byte[16384];
        using var data = new MemoryStream();
        while (true)
        {
            var part = await socket.ReceiveAsync(buffer.AsMemory(), ct);
            if (part.MessageType == WebSocketMessageType.Close) return;
            if (data.Length + part.Count > 256 * 1024) return;
            data.Write(buffer, 0, part.Count);
            if (!part.EndOfMessage) continue;
            var message = Json.Read<Incoming>(data.GetBuffer().AsSpan(0, (int)data.Length));
            data.SetLength(0);
            if (message != null) Receive(message);
        }
    }

    void Receive(Incoming m)
    {
        switch (m.T)
        {
            case "presence" when m.UserId != null:
                lock (gate)
                    list = list with { Friends = [.. list.Friends.Select(f => f.Id == m.UserId ? f with { Presence = new(m.State ?? "offline", m.GameId, m.Text) } : f)] };
                Changed?.Invoke();
                break;
            case "message" when m.Message is { } message:
                // Messages of the own account from another PC arrive here too.
                if (message.FromUserId != api.UserId && list.Friends.FirstOrDefault(f => f.Id == message.FromUserId) is { } sender) MessageReceived?.Invoke(message, sender);
                break;
            case "friends":
                RefreshAsync(closing.Token).Forget(log);
                break;
        }
    }

    public async Task RefreshAsync(CancellationToken ct = default)
    {
        var l = await api.GetAsync<FriendsList>("friends", ct);
        lock (gate) list = new(l.Friends ?? [], l.Incoming ?? [], l.Outgoing ?? [], l.Blocked ?? []);
        Changed?.Invoke();
    }

    async Task ChangeAsync(HttpMethod method, string path, object? body, CancellationToken ct)
    {
        await api.SendAsync(method, path, body, ct);
        await RefreshAsync(ct);
    }

    static string E(string id) => Uri.EscapeDataString(id);

    public async Task<IReadOnlyList<UserSummary>> SearchAsync(string query, CancellationToken ct = default) =>
        query.Trim().Length < 2 ? [] : await api.ListAsync<UserSummary>("users?q=" + E(query.Trim()), ct, maxPages: 1);
    public Task SendRequestAsync(string username, CancellationToken ct = default) => ChangeAsync(HttpMethod.Post, "friends/requests", new { username = username.Trim() }, ct);
    public Task RespondAsync(string requestId, bool accept, CancellationToken ct = default) => ChangeAsync(HttpMethod.Post, $"friends/requests/{E(requestId)}/{(accept ? "accept" : "decline")}", null, ct);
    public Task CancelRequestAsync(string requestId, CancellationToken ct = default) => ChangeAsync(HttpMethod.Delete, "friends/requests/" + E(requestId), null, ct);
    public Task RemoveAsync(string userId, CancellationToken ct = default) => ChangeAsync(HttpMethod.Delete, "friends/" + E(userId), null, ct);
    public Task SetBlockedAsync(string userId, bool blocked, CancellationToken ct = default) => ChangeAsync(blocked ? HttpMethod.Put : HttpMethod.Delete, "blocks/" + E(userId), null, ct);

    /// <summary>Newest first. "before" is the id of the oldest message that is already shown.</summary>
    public async Task<IReadOnlyList<ChatMessage>> GetMessagesAsync(string userId, string? before = null, CancellationToken ct = default) =>
        (await api.GetAsync<Page<ChatMessage>>($"messages/{E(userId)}" + (before == null ? "" : "?cursor=" + E(before)), ct)).Items ?? [];
    public Task<ChatMessage> SendMessageAsync(string userId, string text, CancellationToken ct = default) => api.SendAsync<ChatMessage>(HttpMethod.Post, "messages/" + E(userId), new { text }, ct);

    public void Dispose()
    {
        api.SessionChanged -= OnSession;
        activity.Changed -= OnActivity;
        closing.Cancel();
    }
}
