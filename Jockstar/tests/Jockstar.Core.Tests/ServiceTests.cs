using System.IO.Compression;
using System.Net.WebSockets;
using System.Text;
using System.Text.Json;

namespace Jockstar.Core.Tests;

public class ServiceTests
{
    [Fact]
    public async Task Many_requests_share_one_refresh()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await new Core(server).SignInAsync();
        server.ExpireAccess();
        await Task.WhenAll(Enumerable.Range(0, 20).Select(_ => core.Get<ApiClient>().GetAsync<Profile>("me")));
        Assert.Equal(1, server.Refreshes);
        core.Restart(); // the stored token is the new one
        Assert.True(await core.Get<IAccountService>().RestoreAsync());
        Assert.Equal("player_one", core.Get<IAccountService>().Current!.Username);
    }

    [Fact]
    public async Task A_refresh_that_fails_or_is_canceled_keeps_the_session()
    {
        using var server = new FakeServer(Writer.Build()) { DropRefresh = n => n == 1 };
        using var core = await new Core(server).SignInAsync();
        var api = core.Get<ApiClient>();
        server.ExpireAccess();
        Assert.Equal("offline", (await Assert.ThrowsAsync<JockstarException>(() => api.GetAsync<Profile>("me"))).Code);
        Assert.True(api.SignedIn);
        await api.GetAsync<Profile>("me");

        server.ExpireAccess();
        using var cancel = new CancellationTokenSource();
        var call = api.GetAsync<Profile>("me", cancel.Token);
        await Wait.For(() => server.Refreshes == 3);
        cancel.Cancel();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => call);
        await api.GetAsync<Profile>("me"); // the token from the canceled call was stored, so nothing was used twice
        Assert.Equal(3, server.Refreshes);
    }

    [Fact]
    public async Task A_session_ended_by_the_server_signs_out()
    {
        using var server = new FakeServer(Writer.Build()) { DropRefresh = _ => false };
        using var core = await new Core(server).SignInAsync();
        server.ExpireAccess();
        await core.Get<ApiClient>().GetAsync<Profile>("me");
        // Another client uses the old token, and the server ends the session.
        using var http = new HttpClient();
        await http.PostAsync(server.Url + "/v1/auth/refresh", new StringContent("{\"refreshToken\":\"refresh1\"}", Encoding.UTF8, "application/json"));
        server.ExpireAccess();
        Assert.Equal("sign_in", (await Assert.ThrowsAsync<JockstarException>(() => core.Library.RefreshAsync())).Code);
        Assert.Null(core.Get<IAccountService>().Current);
        Assert.False(await core.Get<IAccountService>().RestoreAsync());
    }

    [Fact]
    public async Task Offline_the_library_and_licensed_games_still_work()
    {
        using var server = new FakeServer(Writer.Build(), Writer.Build("other-game"));
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        server.Down = true;
        core.Restart();
        Assert.True(await core.Get<IAccountService>().RestoreAsync());
        Assert.False(core.Get<IAccountService>().Online);
        Assert.Equal((GameState.Ready, GameState.Offline), (core.Entry().State, core.Entry("other-game").State));
        core.Player.Script = async (pipe, start) =>
        {
            using var content = GameContent.Open(start, DateTimeOffset.UtcNow);
            Assert.Equal(200, content.Serve("GET", GameContent.Origin + "/index.html").Status);
            await FakePlayer.RunUntilStopped(pipe);
            return 0;
        };
        await core.Get<IGameLauncher>().PlayAsync("test-game");
        await core.Get<IGameLauncher>().StopAsync();

        core.Get<Db>().Exec("DELETE FROM licenses");
        core.Restart();
        await core.Get<IAccountService>().RestoreAsync();
        Assert.Equal(GameState.LicenseRequired, core.Entry().State);
        Assert.Equal("license_required", (await Assert.ThrowsAsync<JockstarException>(() => core.Get<IGameLauncher>().PlayAsync("test-game"))).Code);
        Assert.Null(core.Get<IGameLauncher>().RunningGameId);
    }

    [Fact]
    public async Task Licenses_are_renewed_early_and_stored_encrypted()
    {
        var b = Writer.Build();
        using var server = new FakeServer(b) { OfflineUntil = DateTimeOffset.UtcNow.AddDays(10) };
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        server.OfflineUntil = null;
        var licenses = core.Get<Licenses>();
        await licenses.RenewAsync(core.Get<Installs>().All, default);
        Assert.True(licenses.Find("test-game", b.BuildId)!.Payload.OfflineUntil > DateTimeOffset.UtcNow.AddDays(29));
        var count = server.Requests.Count;
        await licenses.RenewAsync(core.Get<Installs>().All, default);
        Assert.Equal(count, server.Requests.Count);
        core.Restart();
        foreach (var file in Directory.GetFiles(core.Folder["data"], "jockstar.db*"))
        {
            using var s = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
            var data = new byte[s.Length];
            s.ReadExactly(data);
            Assert.Equal(-1, data.AsSpan().IndexOf(b.Key));
            Assert.Equal(-1, data.AsSpan().IndexOf(Encoding.UTF8.GetBytes(Convert.ToBase64String(b.Key))));
            Assert.Equal(-1, data.AsSpan().IndexOf("refresh1"u8));
        }
    }

    [Fact]
    public async Task Saves_go_up_come_down_and_conflict()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await new Core(server).SignInAsync();
        var saves = core.Get<ISaveService>();
        void Set(string v) => core.Store.SetSaveValue(core.UserId, "test-game", "score", v);
        string Local() => core.Store.SaveValues(core.UserId, "test-game")["score"];

        Set("1");
        Assert.Equal(SaveSyncState.Pending, saves.GetStatus("test-game").State);
        await saves.SyncAsync("test-game");
        Assert.Equal(SaveSyncState.Synced, saves.GetStatus("test-game").State);
        Assert.Equal("""{"score":"1"}""", Encoding.UTF8.GetString(server.Saves["test-game"][^1].Data));

        server.AddSave("test-game", """{"score":"2"}""");
        await saves.SyncAsync("test-game");
        Assert.Equal("2", Local());

        server.AddSave("test-game", """{"score":"cloud"}""");
        Set("local");
        await saves.SyncAsync("test-game");
        var status = saves.GetStatus("test-game");
        Assert.Equal((SaveSyncState.Conflict, "local", 3), (status.State, Local(), status.Cloud!.Version));
        Assert.Equal(3, server.Saves["test-game"].Count);

        await saves.ResolveAsync("test-game", keepLocal: true);
        Assert.Equal((SaveSyncState.Synced, 4, "local"), (saves.GetStatus("test-game").State, server.Saves["test-game"].Count, Local()));
        server.AddSave("test-game", """{"score":"cloud2"}""");
        Set("local2");
        await saves.SyncAsync("test-game");
        await saves.ResolveAsync("test-game", keepLocal: false);
        Assert.Equal("cloud2", Local());
        // Both losing copies are still on this PC.
        var history = Directory.GetFiles(core.Folder[$"data/saves/{core.UserId}/test-game"]).Select(File.ReadAllText).ToList();
        Assert.Contains("""{"score":"cloud"}""", history);
        Assert.Contains("""{"score":"local2"}""", history);

        await saves.ExportAsync("test-game", core.Folder["out.json"]);
        Assert.Equal("""{"score":"cloud2"}""", File.ReadAllText(core.Folder["out.json"]));
        core.Get<ISettingsService>().SetGameOptions("test-game", new(CloudSync: false));
        Assert.Equal(SaveSyncState.LocalOnly, saves.GetStatus("test-game").State);
    }

    [Fact]
    public async Task A_running_game_keeps_its_save()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await new Core(server).SignInAsync();
        server.AddSave("test-game", """{"score":"cloud"}""");
        core.Get<Activity>().Set("test-game", false);
        await core.Get<ISaveService>().SyncAsync("test-game");
        Assert.Empty(core.Store.SaveValues(core.UserId, "test-game"));
        Assert.Throws<JockstarException>(() => core.Store.SetSaveValue(core.UserId, "test-game", "big", new string('x', ProgressStore.SaveLimit)));
    }

    [Fact]
    public async Task Achievements_merge_to_the_best_of_both()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await new Core(server).SignInAsync();
        var early = new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero);
        server.Achievements.AddRange([new("test-game", "first-win", 1, early), new("test-game", "walker", 30, null)]);
        var (win, walker) = (Writer.Achievements[0], Writer.Achievements[1]);
        Assert.True(core.Store.Report(core.UserId, "test-game", win, 0, true).UnlockedNow);
        Assert.False(core.Store.Report(core.UserId, "test-game", win, 0, true).Changed);
        core.Store.Report(core.UserId, "test-game", walker, 70, false);
        Assert.Equal(70, core.Store.Report(core.UserId, "test-game", walker, 20, false).Row.Progress);
        var session = core.Store.BeginSession(core.UserId, "test-game", 1);
        core.Store.TouchSession(session, TimeSpan.FromSeconds(90), end: true);
        Assert.Equal(90, core.Store.Playtime(core.UserId)["test-game"].Seconds);

        await core.Get<IAchievementService>().SyncAsync();
        await core.Get<IAchievementService>().SyncAsync();
        var all = await core.Get<IAchievementService>().GetAsync("test-game");
        Assert.Equal((early, 25.0), (all[0].UnlockedAt, all[0].GlobalPercent));
        Assert.Equal((70, null), (all[1].Progress, all[1].UnlockedAt));
        Assert.Equal(70, server.Achievements.Single(a => a.Id == "walker").Progress);
        Assert.Empty(core.Store.DirtyAchievements(core.UserId));
        Assert.Single(server.PlaySessions);
        Assert.Equal((90, 1), (core.Entry().PlaySeconds, core.Entry().AchievementsUnlocked));
        Assert.True(core.Store.Report(core.UserId, "test-game", walker, 500, false).UnlockedNow);
    }

    [Fact]
    public async Task The_player_protocol_reports_everything()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        var launcher = core.Get<IGameLauncher>();
        PlayerStart? seen = null;
        core.Player.Script = async (pipe, start) =>
        {
            seen = start;
            await pipe.SendAsync(new { t = "state", state = "loading" });
            var session = core.Store.BeginSession(start.Player.Id, start.GameId, core.Player.LastPid);
            core.Store.TouchSession(session, TimeSpan.FromSeconds(42)); // never ended, as after a crash
            core.Store.Report(start.Player.Id, start.GameId, Writer.Achievements[0], 0, true);
            await pipe.SendAsync(new { t = "state", state = "running" });
            await pipe.SendAsync(new { t = "nonsense" });
            await pipe.SendAsync(new { t = "achievement", id = "first-win", progress = 1, unlocked = true });
            while (await pipe.ReadLineAsync() is { } line && !line.Contains("\"stop\"")) { }
            await pipe.SendAsync(new { t = "state", state = "exited", code = 0 });
            return 0;
        };
        var reported = new TaskCompletionSource<(string, string, bool)>();
        launcher.AchievementReported += (g, a, u) => reported.TrySetResult((g, a.Id, u));
        core.Get<ISettingsService>().SetGameOptions("test-game", new(WindowMode: "borderless", Volume: 0.25));
        await launcher.PlayAsync("test-game");
        Assert.Equal(GameState.Running, core.Entry().State);
        Assert.Equal("already_running", (await Assert.ThrowsAsync<JockstarException>(() => launcher.PlayAsync("test-game"))).Code);
        await Assert.ThrowsAsync<JockstarException>(() => core.Library.UninstallAsync("test-game", true));
        Assert.Equal(("test-game", "first-win", true), await reported.Task.WaitAsync(TimeSpan.FromSeconds(5)));
        Assert.Equal(("borderless", 480, 0.25, "Title of test-game"), (seen!.Window.Mode, seen.Window.Width, seen.Volume, seen.Title));
        Assert.True(File.Exists(seen.ArtPath));
        await launcher.StopAsync();
        await Wait.For(() => launcher.RunningGameId == null && server.PlaySessions.Count == 1 && server.Achievements.Count == 1);
        Assert.False(core.Player.Killed);
    }

    [Fact]
    public async Task A_crashing_player_does_not_hurt_the_launcher()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        var launcher = core.Get<IGameLauncher>();
        var crash = new TaskCompletionSource<string>();
        launcher.Crashed += (_, m) => crash.TrySetResult(m);
        var die = new TaskCompletionSource();
        core.Player.Script = async (pipe, _) =>
        {
            await pipe.SendAsync(new { t = "state", state = "running" });
            await die.Task;
            return 3;
        };
        await launcher.PlayAsync("test-game");
        die.SetResult();
        Assert.Contains("unexpectedly", await crash.Task.WaitAsync(TimeSpan.FromSeconds(5)));
        Assert.Equal(GameState.Ready, core.Entry().State);

        core.Player.Script = async (pipe, _) =>
        {
            await pipe.SendAsync(new { t = "error", code = "package_damaged", message = "The game package is damaged." });
            return 1;
        };
        Assert.Equal("package_damaged", (await Assert.ThrowsAsync<JockstarException>(() => launcher.PlayAsync("test-game"))).Code);
        Assert.Equal(GameState.NeedsRepair, core.Entry().State);
        Assert.Contains("package_damaged", File.ReadAllText(core.Folder["data/logs/launcher.log"]));
        await core.InstallAsync(); // every block is good, so the repair ends at once
        Assert.Equal(GameState.Ready, core.Entry().State);

        core.Player.WrongPid = 1;
        Assert.Equal("player_start", (await Assert.ThrowsAsync<JockstarException>(() => launcher.PlayAsync("test-game"))).Code);
        core.Player.WrongPid = null;
        core.Player.Script = async (pipe, _) => { await pipe.SendAsync(new { t = "state", state = "running" }); await Task.Delay(-1); return 0; };
        await launcher.PlayAsync("test-game");
        await launcher.StopAsync(); // does not listen, so it is ended
        Assert.True(core.Player.Killed);
        await Wait.For(() => launcher.RunningGameId == null);
    }

    [Fact]
    public async Task The_player_side_checks_everything_again()
    {
        var b = Writer.Build();
        using var server = new FakeServer(b);
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        PlayerStart? start = null;
        core.Player.Script = async (pipe, s) => { start = s; await FakePlayer.RunUntilStopped(pipe); return 0; };
        await core.Get<IGameLauncher>().PlayAsync("test-game");
        await core.Get<IGameLauncher>().StopAsync();
        var now = DateTimeOffset.UtcNow;
        string Code(PlayerStart s, DateTimeOffset at) => Assert.Throws<JockstarException>(() => GameContent.Open(s, at)).Code;
        Assert.Equal("bad_license", Code(start! with { ContentKey = Convert.ToBase64String(new byte[32]) }, now));
        Assert.Equal("license_expired", Code(start!, now.AddDays(31)));
        Assert.Equal("clock", Code(start!, now.AddDays(-2)));
        Assert.Equal("bad_license", Code(start! with { Player = new("someone", "x") }, now));
        Assert.Equal("bad_signature", Code(start! with { Release = start.License }, now));
        Assert.Equal("bad_signature", Code(start! with { License = start.Release }, now));
        Assert.Equal("package_unreadable", Code(start! with { PackagePath = core.Folder["none"] }, now));

        using var content = GameContent.Open(start!, now);
        var page = content.Serve("GET", GameContent.Origin + "/");
        Assert.Equal((200, "<!doctype html>1.0.0"), (page.Status, Encoding.UTF8.GetString(page.Body)));
        Assert.Contains("Cache-Control: no-store", page.Headers);
        Assert.Contains("connect-src 'self' blob: data:;", page.Headers);
        Assert.DoesNotContain("allow-pointer-lock", page.Headers);
        Assert.Equal(9000, content.Serve("GET", GameContent.Origin + "/text.js?x=1#y").Body.Length);
        Assert.Equal(404, content.Serve("GET", GameContent.Origin + "/../../etc/passwd").Status);
        Assert.Equal(403, content.Serve("GET", "https://example.com/index.html").Status);
        Assert.Equal(403, content.Serve("GET", "https://game.jockstar.local.evil.com/index.html").Status);
        Assert.Equal(403, content.Serve("GET", "http://game.jockstar.local/index.html").Status);
        Assert.Equal(405, content.Serve("POST", GameContent.Origin + "/index.html").Status);
    }

    [Fact]
    public void The_bridge_trusts_nothing()
    {
        using var t = new TempFolder();
        var paths = new JockstarPaths(new(t.Path, t["data"]));
        var store = new ProgressStore(new Db(paths.Database), paths);
        var release = Writer.Build().Payload;
        var start = new PlayerStart("test-game", "T", "", null!, null!, "", "", "", new("me", "Me"), "en-US", new("windowed", 0, 0), 1, "bottomRight", true);
        long now = 1000;
        var bridge = new PlayerBridge(start, release, store, () => now);
        var unlocked = new List<(string, int, bool)>();
        bridge.Achievement += (a, p, u) => unlocked.Add((a.Id, p, u));
        string? presence = null;
        bridge.Presence += p => presence = p;
        JsonElement Send(string op, object args)
        {
            now += 100;
            return Json.Read<JsonElement>(bridge.Handle(GameContent.Origin + "/index.html", JsonSerializer.Serialize(new { v = 1, id = 5, op, args }))!);
        }
        bool Ok(string op, object args) => Send(op, args).GetProperty("ok").GetBoolean();
        string Fails(string op, object args) => Send(op, args).GetProperty("error").GetProperty("code").GetString()!;

        Assert.True(Ok("save", new { key = "best", value = "7 é" }));
        Assert.True(Ok("progress", new { id = "walker", value = 40.9 }));
        Assert.True(Send("progress", new { id = "walker", value = 100 }).GetProperty("result").GetProperty("unlocked").GetBoolean());
        Assert.True(Ok("unlock", new { id = "first-win" }));
        Assert.True(Ok("unlock", new { id = "first-win" }));
        Assert.Equal([("walker", 40, false), ("walker", 100, true), ("first-win", 1, true)], unlocked);
        Assert.True(Ok("presence", new { text = "In\nmenu " + new string('x', 100) }));
        Assert.Equal(80, presence!.Length);
        var init = Send("init", new { }).GetProperty("result");
        Assert.Equal(("Me", "en-US", "7 é", true), (init.GetProperty("player").GetProperty("displayName").GetString(), init.GetProperty("language").GetString(),
            init.GetProperty("saves").GetProperty("best").GetString(), init.GetProperty("achievements")[0].GetProperty("unlocked").GetBoolean()));
        Assert.True(Ok("clearSave", new { key = "best" }));
        Assert.Empty(store.SaveValues("me", "test-game"));

        Assert.Equal("unknown_achievement", Fails("unlock", new { id = "nope" }));
        Assert.Equal("bad_request", Fails("save", new { key = new string('k', 65), value = "" }));
        Assert.Equal("bad_request", Fails("save", new { key = "k", value = 5 }));
        Assert.Equal("too_large", Fails("save", new { key = "k", value = new string('v', 200 * 1024 + 1) }));
        Assert.Equal("bad_request", Fails("progress", new { id = "walker", value = "x" }));
        Assert.Equal("unknown_op", Fails("eval", new { }));
        for (var i = 0; i < 2; i++) Assert.True(Ok("save", new { key = "k" + i, value = new string('v', 200 * 1024) }));
        Assert.Equal("save_full", Fails("save", new { key = "k2", value = new string('v', 200 * 1024) }));

        Assert.Null(bridge.Handle("https://evil.example/", """{"v":1,"id":1,"op":"init"}"""));
        foreach (var junk in (string[])["", "[]", "5", "{}", """{"v":2,"id":1,"op":"init"}""", """{"v":1,"id":"a","op":"init"}""", """{"v":1,"id":1,"op":7}"""]) Assert.Null(bridge.Handle(GameContent.Origin, junk));

        now += 5000;
        var replies = Enumerable.Range(0, 70).Select(_ => bridge.Handle(GameContent.Origin, """{"v":1,"id":1,"op":"init"}""")!).ToList();
        Assert.Equal(60, replies.Count(r => r.Contains("\"ok\":true")));

        var closed = new PlayerBridge(start, release with { Runtime = release.Runtime with { Permissions = [] } }, store);
        foreach (var op in (string[])["save", "unlock", "presence"]) Assert.Contains("not_allowed", closed.Handle(GameContent.Origin, $$"""{"v":1,"id":1,"op":"{{op}}","args":{"id":"first-win","key":"a","value":"b","text":"c"} }"""));
        Assert.Contains("\"id\":\"local\"", closed.Handle(GameContent.Origin, """{"v":1,"id":1,"op":"init"}"""));
    }

    [Fact]
    public async Task Settings_and_library_choices_are_kept()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await new Core(server).SignInAsync();
        var settings = core.Get<ISettingsService>();
        Assert.Equal([Path.GetFullPath(core.Folder["data/Games"])], settings.Current.LibraryFolders);
        settings.Update(s => (s.Volume, s.AccentColor, s.WindowBounds, s.StartPage, s.NotificationCorner) = (7, "#112233", [1, 2, 3, 4], "games", "middle"));
        settings.SetGameOptions("test-game", new("borderless", 0.5, AutoUpdate: false));
        core.Library.SetFavorite("test-game", true);
        core.Library.CreateCollection("Best");
        Assert.Throws<JockstarException>(() => core.Library.CreateCollection("best"));
        core.Library.SetInCollection("test-game", "Best", true);
        core.Restart();
        settings = core.Get<ISettingsService>();
        Assert.Equal((1.0, "#112233", "games", "bottomRight"), (settings.Current.Volume, settings.Current.AccentColor, settings.Current.StartPage, settings.Current.NotificationCorner));
        Assert.Equal([1, 2, 3, 4], settings.Current.WindowBounds!);
        Assert.Equal(new GameOptions("borderless", 0.5, false), settings.GetGameOptions("test-game"));
        Assert.True(core.Entry().Favorite);
        Assert.Equal(["Best"], core.Entry().Collections);
        core.Library.DeleteCollection("Best");
        Assert.Empty(core.Entry().Collections);
    }

    [Fact]
    public async Task Launcher_updates_must_be_signed_newer_and_whole()
    {
        var data = Encoding.UTF8.GetBytes(new string('i', 5000));
        using var server = new FakeServer { Installer = data };
        string? jobFile = null;
        using var core = new Core(server, startUpdater: (_, job) => jobFile = job);
        var updates = core.Get<ILauncherUpdateService>();
        LauncherUpdatePayload Payload(string version, string? sha = null) => new("launcher-update", version, "stable", DateTimeOffset.UtcNow, "New", "/v1/installer", "..\\evil.exe", data.Length, sha ?? Hex.Sha256(data));
        Assert.Null(await updates.CheckAsync());
        server.Update = Keys.Update.Sign(Payload("1.0.0"));
        Assert.Null(await updates.CheckAsync());
        server.Update = Keys.Release.Sign(Payload("1.1.0"));
        await Assert.ThrowsAsync<JockstarException>(() => updates.CheckAsync());
        server.Update = Keys.Update.Sign(Payload("1.1.0", new string('0', 64)));
        Assert.Equal("1.1.0", (await updates.CheckAsync())!.Version);
        Assert.Equal("bad_update", (await Assert.ThrowsAsync<JockstarException>(() => updates.ApplyAsync())).Code);
        Assert.Null(jobFile);
        server.Update = Keys.Update.Sign(Payload("1.1.0"));
        await updates.CheckAsync();
        await updates.ApplyAsync();
        var job = Json.Read<UpdateJob>(File.ReadAllText(jobFile!))!;
        Assert.Equal("JockstarSetup.exe", Path.GetFileName(job.InstallerPath));
        Assert.Equal(data, File.ReadAllBytes(job.InstallerPath));
        Assert.Equal("1.1.0", TrustStore.Load(job.TrustPath).Verify<LauncherUpdatePayload>(job.Update, KeyUsage.LauncherUpdate).Version);
        Directory.Delete(Path.GetDirectoryName(jobFile)!, true);
    }

    [Fact]
    public async Task Presence_reconnects_and_messages_arrive()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await new Core(server, background: true).SignInAsync();
        var social = core.Get<ISocialService>();
        await Wait.For(() => social.List.Friends.Count == 1 && server.Presence.Any(p => p.Contains("inLauncher")));
        async Task Push(object m) => await server.Sockets.First(s => s.State == WebSocketState.Open).SendAsync(JsonSerializer.SerializeToUtf8Bytes(m), WebSocketMessageType.Text, true, default);
        await Push(new { t = "presence", userId = "id-friend", state = "playing", gameId = "test-game", text = "Level 2" });
        await Wait.For(() => social.List.Friends[0].Presence is { State: "playing", Text: "Level 2" });
        var received = new TaskCompletionSource<string>();
        social.MessageReceived += (m, from) => received.TrySetResult(from.Username + ":" + m.Text);
        await Push(new { t = "message", message = new { id = "1", fromUserId = "id-friend", text = "hi", sentAt = DateTimeOffset.UtcNow } });
        Assert.Equal("friend:hi", await received.Task.WaitAsync(TimeSpan.FromSeconds(5)));
        foreach (var s in server.Sockets) try { s.Abort(); } catch (ObjectDisposedException) { }
        await Wait.For(() => server.Sockets.Count >= 2 && server.Presence.Count >= 2);
    }

    [Fact]
    public async Task Diagnostics_hide_the_player()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await (await new Core(server).SignInAsync("harriet_99")).InstallAsync();
        File.AppendAllText(core.Folder["data/logs/launcher.log"], "harriet_99 used Bearer abcdef\n");
        Assert.NotNull(await core.Library.GetArtAsync("/v1/assets/a.png"));
        await core.Get<IDiagnosticsService>().ExportAsync(core.Folder["d.zip"]);
        using (var zip = ZipFile.OpenRead(core.Folder["d.zip"]))
        {
            var text = string.Concat(zip.Entries.Select(e => new StreamReader(e.Open()).ReadToEnd()));
            Assert.Contains("Installed: test-game 1.0.0", text);
            Assert.DoesNotContain("harriet", text);
            Assert.DoesNotContain("abcdef", text);
        }
        await core.Get<IDiagnosticsService>().ClearCacheAsync();
        Assert.False(Directory.Exists(core.Folder["data/artcache"]));
        Assert.Equal(GameState.Ready, core.Entry().State);
    }

    [Fact]
    public async Task Password_key_matches_the_contract()
    {
        // Computed with Python hashlib.pbkdf2_hmac("sha256", b"correct horse", b"jockstar:v1:player_one", 600000, 32).
        Assert.Equal("nFQnb7N69AJaJbEK1LMw+kmWrhVPpVoAzTQptIV/dBQ=", await PasswordKey.DeriveAsync("Player_One", "correct horse"));
    }
}
