using System.Text.RegularExpressions;
using Microsoft.Extensions.Logging;

namespace Jockstar.Core;

public sealed partial class AccountService : IAccountService
{
    const string ProfileKey = "profile";
    readonly Db db;
    readonly ApiClient api;
    readonly ProgressStore store;
    readonly CoreTuning tuning;
    readonly ILogger<AccountService> log;
    volatile Profile? current;

    public Profile? Current => current;
    public bool Online => api.Online;
    public bool DevOverride { get; }
    public event Action? Changed;

    [GeneratedRegex("^[a-zA-Z0-9_]{3,20}$")] private static partial Regex UsernamePattern();

    public AccountService(Db db, ApiClient api, ProgressStore store, JockstarPaths paths, CoreTuning tuning, ILogger<AccountService> log)
    {
        (this.db, this.api, this.store, this.tuning, this.log) = (db, api, store, tuning, log);
        DevOverride = paths.DevOverride;
        api.OnlineChanged += () => Changed?.Invoke();
        api.SessionChanged += () => { if (!api.SignedIn) Set(null); };
    }

    void Set(Profile? profile)
    {
        current = profile;
        db.SetJson(ProfileKey, profile);
        Changed?.Invoke();
    }

    /// <summary>Reads the own profile again, for example after a game changed the statistics.</summary>
    internal async Task ReloadAsync(CancellationToken ct)
    {
        var id = api.UserId;
        var profile = await api.GetAsync<Profile>("me", ct);
        if (id != null && id == api.UserId) Set(profile);
    }

    public async Task<bool> RestoreAsync(CancellationToken ct = default)
    {
        if (!api.SignedIn) return false;
        try { await ReloadAsync(ct); }
        catch (JockstarException e)
        {
            if (!api.SignedIn) return false; // the server ended the session
            log.LogInformation("Using the saved profile: {Message}", e.Message);
            if (db.GetJson<Profile>(ProfileKey) is not { } saved || saved.Id != api.UserId) return false;
            current = saved;
            Changed?.Invoke();
        }
        return true;
    }

    static string CheckUsername(string username)
    {
        username = username.Trim();
        return UsernamePattern().IsMatch(username) ? username : throw new JockstarException("bad_username", "A username has 3 to 20 letters, digits, or underscores.");
    }

    static void CheckPassword(string password)
    {
        if (password.Length < 8) throw new JockstarException("weak_password", "Use a password with at least 8 characters.");
        if (password.Length > 200) throw new JockstarException("bad_password", "The password is too long.");
    }

    Task<string> Key(string username, string password) => PasswordKey.DeriveAsync(username, password, tuning.PasswordIterations);

    async Task<Session> EnterAsync(string path, object body, CancellationToken ct)
    {
        var session = await api.AuthenticateAsync(path, body, ct);
        Set(session.User);
        return session;
    }

    public async Task<IReadOnlyList<string>> RegisterAsync(string username, string displayName, string password, CancellationToken ct = default)
    {
        username = CheckUsername(username);
        CheckPassword(password);
        displayName = string.IsNullOrWhiteSpace(displayName) ? username : displayName.Trim();
        var session = await EnterAsync("auth/register", new { username, displayName, authKey = await Key(username, password), deviceId = api.DeviceId, deviceName = api.DeviceName }, ct);
        return session.RecoveryCodes ?? [];
    }

    public async Task LoginAsync(string username, string password, CancellationToken ct = default)
    {
        username = CheckUsername(username);
        await EnterAsync("auth/login", new { username, authKey = await Key(username, password), deviceId = api.DeviceId, deviceName = api.DeviceName }, ct);
    }

    public async Task RecoverAsync(string username, string recoveryCode, string newPassword, CancellationToken ct = default)
    {
        username = CheckUsername(username);
        CheckPassword(newPassword);
        await EnterAsync("auth/recover", new { username, recoveryCode = recoveryCode.Trim(), newAuthKey = await Key(username, newPassword), deviceId = api.DeviceId, deviceName = api.DeviceName }, ct);
    }

    string Me => api.Username ?? throw Failures.SignIn();

    public async Task ChangePasswordAsync(string password, string newPassword, CancellationToken ct = default)
    {
        CheckPassword(newPassword);
        await api.SendAsync(HttpMethod.Post, "auth/password", new { authKey = await Key(Me, password), newAuthKey = await Key(Me, newPassword) }, ct);
    }

    public async Task LogoutAsync()
    {
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(5));
        try { await api.SendAsync(HttpMethod.Post, "auth/logout", null, timeout.Token); }
        catch (Exception e) when (e is JockstarException or OperationCanceledException) { log.LogInformation("The server was not told about the sign-out: {Message}", e.Message); }
        api.ClearSession();
    }

    public async Task DeleteAccountAsync(string password, CancellationToken ct = default)
    {
        var id = api.UserId ?? throw Failures.SignIn();
        await api.SendAsync(HttpMethod.Delete, "me", new { authKey = await Key(Me, password) }, ct);
        store.DeleteUser(id);
        api.ClearSession();
    }

    public async Task<Profile> UpdateProfileAsync(ProfilePatch patch, CancellationToken ct = default)
    {
        var profile = await api.SendAsync<Profile>(HttpMethod.Patch, "me", patch, ct);
        Set(profile);
        return profile;
    }

    public Task<Profile> GetProfileAsync(string username, CancellationToken ct = default) => api.GetAsync<Profile>("users/" + Uri.EscapeDataString(username), ct);
    public async Task<IReadOnlyList<SessionInfo>> GetSessionsAsync(CancellationToken ct = default) => await api.ListAsync<SessionInfo>("auth/sessions", ct);
    public Task RevokeSessionAsync(string id, CancellationToken ct = default) => api.SendAsync(HttpMethod.Delete, "auth/sessions/" + Uri.EscapeDataString(id), null, ct);
}
