using System.Net.Http;

namespace Jockstar.Core.Tests;

public class InstallTests
{
    static int Blocks(Build b) => b.Payload.Package.Blocks.Count;

    [Fact]
    public async Task Installs_and_reads_back_after_a_restart()
    {
        var b = Writer.Build();
        using var server = new FakeServer(b) { Owned = false };
        using var core = await new Core(server).SignInAsync();
        Assert.Equal(GameState.NotInstalled, core.Entry().State);
        await core.InstallAsync();
        var e = core.Entry();
        Assert.Equal((GameState.Ready, "1.0.0", b.Package.Length, false), (e.State, e.InstalledVersion, e.InstalledSize, e.CanRollback));
        Assert.Equal(b.Package, File.ReadAllBytes(Path.Combine(core.GameFolder, "package.jgame")));
        Assert.False(Directory.Exists(core.Folder["data/Games/.staging/test-game-" + b.BuildId]));
        Assert.True(server.Owned); // a free game is claimed on the way
        core.Restart();
        Assert.Equal("1.0.0", core.Entry().InstalledVersion);
        Assert.Equal(DownloadState.Completed, core.Item()!.State);
        core.Downloads.ClearCompleted();
        Assert.Empty(core.Downloads.Items);
    }

    [Fact]
    public async Task Pause_keeps_the_bytes_and_resume_asks_for_the_rest()
    {
        var b = Writer.Build(size: 60_000);
        using var server = new FakeServer(b) { PackageFault = _ => new(DelayMs: 5) };
        using var core = await new Core(server).SignInAsync();
        await core.Downloads.EnqueueAsync("test-game");
        await Wait.For(() => core.Item()!.BytesDone > 10_000);
        core.Downloads.Pause("test-game");
        await Wait.For(() => core.Item()!.State == DownloadState.Paused);
        var kept = core.Item()!.BytesDone;
        Assert.InRange(kept, 10_000, b.Package.Length - 1);
        Assert.Equal(GameState.Paused, core.Entry().State);

        core.Restart(); // also survives closing the launcher
        Assert.Equal((DownloadState.Paused, kept), (core.Item()!.State, core.Item()!.BytesDone));
        server.PackageFault = null;
        core.Downloads.Resume("test-game");
        await Wait.For(() => core.Item()!.State == DownloadState.Completed);
        var last = server.PackageRequests.Last();
        Assert.Equal($"bytes={kept}-", last.Range);
        Assert.Equal($"\"{b.Payload.Package.Sha256}\"", last.IfRange);
    }

    [Fact]
    public async Task An_interrupted_launcher_continues_by_itself()
    {
        var b = Writer.Build(size: 60_000);
        using var server = new FakeServer(b) { PackageFault = _ => new(DelayMs: 5) };
        using var core = await new Core(server).SignInAsync();
        await core.Downloads.EnqueueAsync("test-game");
        await Wait.For(() => core.Item()!.BytesDone > 20_000);
        server.PackageFault = null;
        core.Restart();
        await Wait.For(() => core.Item()!.State == DownloadState.Completed);
        Assert.StartsWith("bytes=", server.PackageRequests.Last().Range);
    }

    [Fact]
    public async Task Dropped_connections_are_continued()
    {
        var b = Writer.Build(size: 50_000);
        using var server = new FakeServer(b) { PackageFault = n => n <= 6 ? new(DropAfter: 7000) : new() };
        using var core = await new Core(server).SignInAsync();
        await core.InstallAsync();
        Assert.Equal(7, server.PackageRequests.Count);
        Assert.InRange(server.PackageBytes, b.Package.Length, b.Package.Length + 6 * 7000);
    }

    [Fact]
    public async Task Only_a_damaged_block_is_loaded_again()
    {
        var b = Writer.Build();
        using var server = new FakeServer(b) { PackageFault = n => new(CorruptAt: n == 1 ? 3 * Writer.BlockSize + 5 : null) };
        using var core = await new Core(server).SignInAsync();
        await core.InstallAsync();
        Assert.Equal(2, server.PackageRequests.Count);
        Assert.Equal($"bytes={3 * Writer.BlockSize}-{4 * Writer.BlockSize - 1}", server.PackageRequests.Last().Range);
    }

    [Fact]
    public async Task A_server_that_stays_broken_ends_in_a_clear_error()
    {
        using var server = new FakeServer(Writer.Build()) { PackageFault = _ => new(CorruptAt: 10) };
        using var core = await new Core(server).SignInAsync();
        await core.Downloads.EnqueueAsync("test-game");
        await Wait.For(() => core.Item()!.State == DownloadState.Failed);
        Assert.Contains("damaged", core.Item()!.Error);
        Assert.Equal(4, server.PackageRequests.Count);
        Assert.False(File.Exists(Path.Combine(core.GameFolder, "package.jgame")));
    }

    [Fact]
    public async Task A_server_without_ranges_still_works()
    {
        var b = Writer.Build();
        using var server = new FakeServer(b) { PackageFault = n => n == 1 ? new(DropAfter: 9000) : new(IgnoreRange: true) };
        using var core = await new Core(server).SignInAsync();
        await core.InstallAsync();
        Assert.Equal(b.Package, File.ReadAllBytes(Path.Combine(core.GameFolder, "package.jgame")));
    }

    [Fact]
    public async Task Redirects_do_not_carry_the_token()
    {
        var b = Writer.Build();
        using var host = new FakeServer(b);
        using var server = new FakeServer(b) { RedirectPackagesTo = host.Url };
        using var core = await new Core(server).SignInAsync();
        await core.InstallAsync();
        Assert.All(host.PackageRequests, r => Assert.Null(r.Authorization));
        Assert.NotEmpty(host.PackageRequests);
    }

    [Fact]
    public async Task Goes_on_when_the_server_comes_back()
    {
        using var server = new FakeServer(Writer.Build()) { PackageFault = _ => new(Status: 503) };
        using var core = await new Core(server, background: true).SignInAsync();
        await core.Downloads.EnqueueAsync("test-game");
        await Wait.For(() => server.PackageRequests.Count > 2);
        server.Down = true;
        await Wait.For(() => core.Item()!.State == DownloadState.Failed);
        server.PackageFault = null;
        server.Down = false;
        await Wait.For(() => core.Item()!.State == DownloadState.Completed);
    }

    [Fact]
    public async Task An_update_keeps_the_old_build_until_the_new_one_ran()
    {
        Build one = Writer.Build(), two = Writer.Build(version: "1.1.0");
        using var server = new FakeServer(one);
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        server.Games["test-game"].Insert(0, two);
        core.Get<ISettingsService>().Update(s => s.AutoUpdateGames = false);
        await core.Library.RefreshAsync();
        Assert.Equal(GameState.UpdateAvailable, core.Entry().State);
        await core.InstallAsync();
        Assert.Equal((GameState.Ready, "1.1.0", true), (core.Entry().State, core.Entry().InstalledVersion, core.Entry().CanRollback));

        await core.Library.RollbackAsync("test-game");
        Assert.Equal(("1.0.0", GameState.UpdateAvailable, false), (core.Entry().InstalledVersion, core.Entry().State, core.Entry().CanRollback));
        Assert.Equal(one.Package, File.ReadAllBytes(Path.Combine(core.GameFolder, "package.jgame")));
        core.Get<ISettingsService>().Update(s => s.AutoUpdateGames = true);
        await core.Library.RefreshAsync();
        Assert.Equal(GameState.UpdateAvailable, core.Entry().State); // the version that was rolled back is not installed again by itself

        await core.InstallAsync();
        Assert.Equal("1.1.0", core.Entry().InstalledVersion);
        core.Player.Script = async (pipe, _) => { await FakePlayer.RunUntilStopped(pipe); return 0; };
        await core.Get<IGameLauncher>().PlayAsync("test-game");
        await core.Get<IGameLauncher>().StopAsync();
        await Wait.For(() => !core.Entry().CanRollback);
        Assert.False(File.Exists(Path.Combine(core.GameFolder, "package.prev.jgame")));
    }

    [Fact]
    public async Task Updates_start_by_themselves()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        server.Games["test-game"].Insert(0, Writer.Build(version: "2.0.0"));
        await core.Library.RefreshAsync();
        await Wait.For(() => core.Entry().InstalledVersion == "2.0.0");
    }

    [Fact]
    public async Task A_failed_update_leaves_the_old_build_playable()
    {
        var one = Writer.Build();
        // Signed correctly, but the package inside belongs to another build.
        var other = Writer.Build(version: "9.9.9");
        var payload = other.Payload with { BuildId = Guid.NewGuid().ToString(), Version = "1.1.0" };
        var bad = other with { BuildId = payload.BuildId, Payload = payload, Release = Keys.Release.Sign(payload) };
        using var server = new FakeServer(one);
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        server.Games["test-game"].Insert(0, bad);
        await core.Library.RefreshAsync();
        await Wait.For(() => core.Item()!.State == DownloadState.Failed);
        Assert.Equal("1.0.0", core.Entry().InstalledVersion);
        Assert.True(await core.Library.VerifyAsync("test-game"));
        core.Player.Script = async (pipe, _) => { await FakePlayer.RunUntilStopped(pipe); return 0; };
        await core.Get<IGameLauncher>().PlayAsync("test-game");
        await core.Get<IGameLauncher>().StopAsync();

        // A release that is not signed by a trusted key does not even start.
        server.Games["test-game"][0] = bad with { Release = Keys.Stranger.Sign(payload) };
        core.Downloads.Resume("test-game");
        await Wait.For(() => core.Item()!.State == DownloadState.Failed && core.Item()!.Error!.Contains("trusted"));
        Assert.Equal("1.0.0", core.Entry().InstalledVersion);
        Assert.Contains("package_wrong_release", File.ReadAllText(core.Folder["data/logs/launcher.log"]));
    }

    [Fact]
    public async Task Repair_loads_only_bad_blocks()
    {
        var b = Writer.Build(size: 80_000);
        using var server = new FakeServer(b);
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        var file = Path.Combine(core.GameFolder, "package.jgame");
        var data = File.ReadAllBytes(file);
        data[2 * Writer.BlockSize + 1] ^= 1;
        data[7 * Writer.BlockSize + 1] ^= 1;
        File.WriteAllBytes(file, data);
        Assert.False(await core.Library.VerifyAsync("test-game"));
        Assert.Equal(GameState.NeedsRepair, core.Entry().State);
        Assert.Equal("needs_repair", (await Assert.ThrowsAsync<JockstarException>(() => core.Get<IGameLauncher>().PlayAsync("test-game"))).Code);
        server.PackageBytes = 0;
        await core.InstallAsync();
        Assert.Equal(2 * Writer.BlockSize, server.PackageBytes);
        Assert.Equal(GameState.Ready, core.Entry().State);
        Assert.Equal(b.Package, File.ReadAllBytes(file));

        File.Delete(file);
        core.Restart();
        Assert.Equal(GameState.NeedsRepair, core.Entry().State);
        await core.InstallAsync();
        Assert.True(await core.Library.VerifyAsync("test-game"));
    }

    [Theory]
    [InlineData(0), InlineData(1), InlineData(2), InlineData(3), InlineData(4), InlineData(5)]
    public async Task A_crash_during_activation_never_loses_the_game(int completedMoves)
    {
        Build one = Writer.Build(), two = Writer.Build(version: "2.0.0");
        using var server = new FakeServer(one);
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        string P(string n) => Path.Combine(core.GameFolder, n);
        File.WriteAllBytes(P("stage.jgame"), two.Package);
        File.WriteAllText(P("stage.json"), Json.Write(two.Release));
        // The moves of Installs.Activate, stopped after some of them.
        (string From, string To)[] moves = [("stage.json", Installs.NewRelease), ("stage.jgame", Installs.NewPackage), (Installs.Package, Installs.PrevPackage), (Installs.Release, Installs.PrevRelease), (Installs.NewPackage, Installs.Package)];
        foreach (var (from, to) in moves.Take(completedMoves)) File.Move(P(from), P(to));
        core.Restart();
        var version = completedMoves < 2 ? "1.0.0" : "2.0.0";
        Assert.Equal((version, completedMoves >= 2), (core.Entry().InstalledVersion, core.Entry().CanRollback));
        Assert.True(await core.Library.VerifyAsync("test-game"));
        Assert.False(File.Exists(P(Installs.NewRelease)) || File.Exists(P(Installs.NewPackage)));
    }

    [Fact]
    public async Task Uninstall_removes_only_its_own_files()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        File.WriteAllText(Path.Combine(core.GameFolder, "my-notes.txt"), "keep");
        File.WriteAllText(core.Folder["data/Games/other.txt"], "keep");
        core.Store.SetSaveValue(core.UserId, "test-game", "a", "1");
        await core.Library.UninstallAsync("test-game", keepSaves: true);
        Assert.Equal(["my-notes.txt"], Directory.GetFileSystemEntries(core.GameFolder).Select(Path.GetFileName));
        Assert.True(File.Exists(core.Folder["data/Games/other.txt"]));
        Assert.Equal(GameState.NotInstalled, core.Entry().State);
        Assert.Single(core.Store.SaveValues(core.UserId, "test-game"));

        await core.InstallAsync();
        File.Delete(Path.Combine(core.GameFolder, "my-notes.txt"));
        await core.Library.UninstallAsync("test-game", keepSaves: false);
        Assert.False(Directory.Exists(core.GameFolder));
        Assert.Empty(core.Store.SaveValues(core.UserId, "test-game"));
    }

    [Fact]
    public async Task Cancel_and_full_drive_leave_nothing_behind()
    {
        using var server = new FakeServer(Writer.Build()) { PackageFault = _ => new(DelayMs: 20) };
        long free = 1000;
        using var core = await new Core(server, freeSpace: _ => free).SignInAsync();
        await core.Downloads.EnqueueAsync("test-game");
        await Wait.For(() => core.Item()!.State == DownloadState.Failed);
        Assert.Contains("free space", core.Item()!.Error);
        Assert.Empty(server.PackageRequests);
        free = long.MaxValue;
        core.Downloads.Resume("test-game");
        await Wait.For(() => core.Item()!.BytesDone > 3000);
        core.Downloads.Cancel("test-game");
        await Wait.For(() => core.Item() == null);
        Assert.Empty(Directory.GetDirectories(core.Folder["data/Games/.staging"]));
        Assert.Equal(GameState.NotInstalled, core.Entry().State);
    }

    [Fact]
    public async Task Order_limit_and_pause_while_playing()
    {
        using var server = new FakeServer(Writer.Build("game-a", size: 30_000), Writer.Build("game-b"), Writer.Build("game-c")) { PackageFault = _ => new(DelayMs: 10) };
        using var core = await new Core(server).SignInAsync();
        core.Get<ISettingsService>().Update(s => s.BandwidthLimitKBps = 40);
        foreach (var g in (string[])["game-a", "game-b", "game-c"]) await core.Downloads.EnqueueAsync(g);
        await Wait.For(() => core.Item("game-a")!.State == DownloadState.Downloading && core.Item("game-a")!.BytesDone > 0);
        core.Downloads.MoveToTop("game-c");
        await Wait.For(() => core.Item("game-c")!.State is DownloadState.Downloading && core.Item("game-a")!.State == DownloadState.Queued);
        Assert.Equal("game-c", core.Downloads.Items[0].GameId);

        core.Get<Activity>().Set("other", false);
        await Wait.For(() => core.Downloads.Items.All(i => i.State == DownloadState.Queued));
        core.Get<Activity>().Set(null, false);
        await Wait.For(() => core.Downloads.SpeedHistory.Any(s => s > 0));
        Assert.All(core.Downloads.SpeedHistory, s => Assert.InRange(s, 0, 60 * 1024));
        core.Get<ISettingsService>().Update(s => s.BandwidthLimitKBps = 0);
        server.PackageFault = null;
        await Wait.For(() => core.Downloads.Items.All(i => i.State == DownloadState.Completed));
    }

    [Fact]
    public async Task Download_hours_hold_the_queue_until_the_player_insists()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await new Core(server).SignInAsync();
        var hour = DateTime.Now.Hour;
        core.Get<ISettingsService>().Update(s => (s.DownloadFromHour, s.DownloadToHour) = ((hour + 2) % 24, (hour + 3) % 24));
        await core.Downloads.EnqueueAsync("test-game");
        await Task.Delay(150);
        Assert.Equal(DownloadState.Queued, core.Item()!.State);
        core.Downloads.Resume("test-game");
        await Wait.For(() => core.Item()!.State == DownloadState.Completed);
    }

    [Fact]
    public async Task A_new_database_finds_existing_installs()
    {
        using var server = new FakeServer(Writer.Build());
        using var core = await (await new Core(server).SignInAsync()).InstallAsync();
        using var second = new Core(server);
        second.Get<ISettingsService>().Update(s => s.LibraryFolders = [core.Folder["data/Games"]]);
        await second.SignInAsync();
        Assert.Equal(1, await second.Library.DiscoverAsync());
        Assert.Equal(0, await second.Library.DiscoverAsync());
        Assert.Equal((GameState.Ready, "1.0.0"), (second.Entry().State, second.Entry().InstalledVersion));
    }
}
