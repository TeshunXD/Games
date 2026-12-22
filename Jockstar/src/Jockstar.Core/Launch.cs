using System.Globalization;
using System.IO.Pipes;
using System.Text.Json;
using Microsoft.Extensions.Logging;

namespace Jockstar.Core;

/// <summary>Starts games in their own player process and follows them. A crash of a game never touches the launcher.</summary>
public sealed class GameLauncher : IGameLauncher, IDisposable
{
    readonly JockstarPaths paths;
    readonly ApiClient api;
    readonly Installs installs;
    readonly Licenses licenses;
    readonly Catalog catalog;
    readonly SettingsService settings;
    readonly AccountService account;
    readonly AchievementService achievements;
    readonly SaveService saves;
    readonly LibraryService library;
    readonly ProgressStore store;
    readonly SocialService social;
    readonly Activity activity;
    readonly CoreTuning tuning;
    readonly ILogger<GameLauncher> log;
    readonly SemaphoreSlim starting = new(1, 1);
    volatile IPlayerProcess? process;
    volatile PipeChannel? channel;

    public string? RunningGameId => activity.GameId;
    public event Action? Changed;
    public event Action<string, AchievementDef, bool>? AchievementReported;
    public event Action<string, string>? Crashed;

    public GameLauncher(JockstarPaths paths, ApiClient api, Installs installs, Licenses licenses, Catalog catalog, SettingsService settings, AccountService account, AchievementService achievements,
        SaveService saves, LibraryService library, ProgressStore store, SocialService social, Activity activity, CoreTuning tuning, ILogger<GameLauncher> log)
    {
        (this.paths, this.api, this.installs, this.licenses, this.catalog, this.settings, this.account, this.achievements, this.saves, this.library, this.store, this.social, this.activity, this.tuning, this.log) =
            (paths, api, installs, licenses, catalog, settings, account, achievements, saves, library, store, social, activity, tuning, log);
        activity.Changed += OnActivity;
        // A game can still run from before the launcher was closed.
        if (store.RunningPlayer(pid => (process = PlayerProcess.Attach(pid)) != null) is { } old)
        {
            activity.Set(old.GameId, false);
            FollowOrphanAsync(old.GameId, process!).Forget(log);
        }
    }

    void OnActivity() => Changed?.Invoke();

    async Task FollowOrphanAsync(string gameId, IPlayerProcess player)
    {
        await player.Exited;
        Finish(gameId, player);
    }

    public async Task PlayAsync(string gameId, CancellationToken ct = default)
    {
        await starting.WaitAsync(ct);
        try
        {
            if (activity.GameId != null) throw new JockstarException("already_running", "A game is already running.");
            var user = account.Current ?? throw Failures.SignIn();
            var install = installs.Find(gameId) ?? throw new JockstarException("not_installed", "This game is not installed.");
            if (install.NeedsRepair) throw new JockstarException("needs_repair", "The game files are damaged. Repair the game first.");
            activity.Set(gameId, true);
            try { await StartAsync(install, user, ct); }
            catch (Exception e)
            {
                if (e is JockstarException j) log.LogWarning("{Game} did not start: {Code} {Message}", gameId, j.Code, j.Message);
                if (process == null) activity.Set(null, false);
                throw;
            }
        }
        finally { starting.Release(); }
    }

    async Task StartAsync(Install install, Profile user, CancellationToken ct)
    {
        var gameId = install.GameId;
        var license = await licenses.GetAsync(gameId, install.BuildId, ct);
        await SyncSaveBeforeAsync(gameId, ct);

        var game = catalog.Find(gameId);
        var options = settings.GetGameOptions(gameId);
        var current = settings.Current;
        var runtime = install.Release.Runtime;
        var start = new PlayerStart(gameId, game?.Title ?? gameId, install.PackagePath, install.ReleaseEnvelope, license.Envelope, Convert.ToBase64String(license.ContentKey),
            paths.TrustFile, paths.DataDir, new(user.Id, user.DisplayName), CultureInfo.CurrentUICulture.Name is { Length: > 0 } name ? name : "en-US",
            new(options.WindowMode ?? (runtime.FullscreenDefault ? "borderless" : current.WindowMode), runtime.StageWidth, runtime.StageHeight),
            Math.Clamp(options.Volume ?? current.Volume, 0, 1), current.NotificationCorner, current.AchievementToasts, await FindArtAsync(game), current.ReduceMotion);

        var pipeName = "jockstar-" + Guid.NewGuid().ToString("N");
        var pipe = new NamedPipeServerStream(pipeName, PipeDirection.InOut, 1, PipeTransmissionMode.Byte, PipeOptions.Asynchronous | PipeOptions.CurrentUserOnly);
        IPlayerProcess player;
        try { player = tuning.StartPlayer(paths.AppDir, pipeName); }
        catch
        {
            pipe.Dispose();
            throw;
        }
        var link = new PipeChannel(pipe);
        try
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct);
            var hello = HelloAsync();
            if (await Task.WhenAny(hello, player.Exited, Task.Delay(tuning.PlayerConnect, ct)) != hello)
            {
                await timeout.CancelAsync();
                await ((Task)hello).ConfigureAwait(ConfigureAwaitOptions.SuppressThrowing);
                ct.ThrowIfCancellationRequested();
                throw new JockstarException("player_start", "The game player could not start.");
            }
            if (await hello is not { T: "hello" } message || message.Pid != player.Id) throw new JockstarException("player_start", "The game player did not answer correctly.");
            await link.SendAsync(start, ct);

            async Task<PlayerMessage?> HelloAsync()
            {
                await pipe.WaitForConnectionAsync(timeout.Token);
                return await link.ReadLineAsync(timeout.Token) is { } line ? Json.Read<PlayerMessage>(line) : null;
            }
        }
        catch (Exception e)
        {
            link.Dispose();
            player.Kill();
            player.Dispose();
            if (e is JockstarException or OperationCanceledException) throw;
            throw new JockstarException("player_start", "The game player could not start.", e);
        }
        (process, channel) = (player, link);
        var running = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        FollowAsync(gameId, player, link, running).Forget(log);
        await running.Task;
    }

    async Task<string?> FindArtAsync(Game? game)
    {
        using var timeout = new CancellationTokenSource(2000);
        try { return await library.GetArtAsync(game?.Art.Hero ?? game?.Art.Landscape, timeout.Token); }
        catch (OperationCanceledException) { return null; }
    }

    /// <summary>Gets the newest save before the game reads it. Being offline is fine, but an open conflict must be decided first.</summary>
    async Task SyncSaveBeforeAsync(string gameId, CancellationToken ct)
    {
        if (api.Online)
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct);
            timeout.CancelAfter(TimeSpan.FromSeconds(10));
            // The game counts as running from here on, but it has not read its save yet.
            try { await saves.SyncAsync(gameId, beforeStart: true, timeout.Token); }
            catch (Exception e) when (e is JockstarException || e is OperationCanceledException && !ct.IsCancellationRequested) { log.LogInformation("Playing {Game} without a save sync: {Message}", gameId, e.Message); }
        }
        if (saves.GetStatus(gameId).State == SaveSyncState.Conflict)
            throw new JockstarException("save_conflict", "The save on this PC and the cloud save are different. Choose which one to keep first.");
    }

    async Task FollowAsync(string gameId, IPlayerProcess player, PipeChannel link, TaskCompletionSource running)
    {
        var defs = (installs.Find(gameId)?.Release.Achievements ?? []).ToDictionary(a => a.Id);
        (string Code, string Message)? error = null;
        var ran = false;
        try
        {
            while (await link.ReadLineAsync() is { } line)
            {
                PlayerMessage? m;
                try { m = Json.Read<PlayerMessage>(line); }
                catch (JsonException) { continue; }
                switch (m?.T)
                {
                    case "state" when m.State == "running" && !ran:
                        ran = true;
                        activity.Set(gameId, false);
                        running.TrySetResult();
                        break;
                    case "error":
                        error = (m.Code?.ToString() is { Length: > 0 } c ? c : "game_error", m.Message ?? "The game stopped with an error.");
                        log.LogError("Player error in {Game}: {Code} {Message}", gameId, error.Value.Code, error.Value.Message);
                        break;
                    case "achievement" when m.Id != null && defs.TryGetValue(m.Id, out var def):
                        library.Touch(gameId);
                        AchievementReported?.Invoke(gameId, def, m.Unlocked == true);
                        break;
                    case "presence": social.SetGameText(m.Text); break;
                    case "saved": saves.LocalChanged(gameId); break;
                }
            }
        }
        catch (InvalidDataException e) { log.LogWarning("The player sent something unreadable: {Message}", e.Message); }

        var code = await player.Exited;
        log.LogInformation("{Game} ended with exit code {ExitCode}", gameId, code);
        if (code != 0) error ??= ran ? ("game_crashed", "The game stopped unexpectedly.") : ("game_start", "The game could not start.");
        if (ran && error == null) installs.MarkLaunched(gameId);
        // The player found damaged files, so offer a repair instead of the same error again.
        if (error?.Code.StartsWith("package_") == true) installs.SetNeedsRepair(gameId, true);
        Finish(gameId, player);
        if (ran && error != null) Crashed?.Invoke(gameId, error.Value.Message);
        else if (!ran && error != null) running.TrySetException(new JockstarException(error.Value.Code, error.Value.Message));
        else running.TrySetCanceled(); // closed while the game was loading
    }

    void Finish(string gameId, IPlayerProcess player)
    {
        store.RunningPlayer(pid => pid != player.Id); // ends the play session of a player that crashed
        channel?.Dispose();
        (process, channel) = (null, null);
        player.Dispose();
        activity.Set(null, false);
        library.Touch(gameId);
        if (api.SignedIn) SyncAfterAsync(gameId).Forget(log);
    }

    async Task SyncAfterAsync(string gameId)
    {
        await achievements.SyncAsync();
        await saves.SyncAsync(gameId);
    }

    public async Task StopAsync()
    {
        var (player, link) = (process, channel);
        if (player == null) return;
        try
        {
            if (link != null) await link.SendAsync(new { t = "stop" }).WaitAsync(TimeSpan.FromSeconds(2));
            else player.Close();
        }
        catch (Exception e) when (e is IOException or ObjectDisposedException or TimeoutException) { player.Close(); }
        try { await player.Exited.WaitAsync(tuning.PlayerStop); }
        catch (TimeoutException)
        {
            log.LogWarning("The player did not close in time and was ended");
            player.Kill();
            await player.Exited;
        }
    }

    // The player keeps running when the launcher closes. Only the pipe ends.
    public void Dispose()
    {
        activity.Changed -= OnActivity;
        channel?.Dispose();
    }
}
