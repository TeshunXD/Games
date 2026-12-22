using System.Text;

namespace Jockstar.Core.Tests;

/// <summary>Runs only against a real local backend: JOCKSTAR_LIVE_SERVER is its address, JOCKSTAR_LIVE_TRUST its trust.json. A game must be published there.</summary>
sealed class LiveFactAttribute : FactAttribute
{
    public static readonly string? Server = Environment.GetEnvironmentVariable("JOCKSTAR_LIVE_SERVER"), TrustFile = Environment.GetEnvironmentVariable("JOCKSTAR_LIVE_TRUST");
    public LiveFactAttribute() { if (Server == null || TrustFile == null) Skip = "Set JOCKSTAR_LIVE_SERVER and JOCKSTAR_LIVE_TRUST."; }
}

public class LiveTests
{
    static Core Client(bool background = false) => new(null, background: background, serverUrl: LiveFactAttribute.Server, trust: File.ReadAllText(LiveFactAttribute.TrustFile!));

    [LiveFact]
    public async Task The_whole_core_works_with_the_real_backend()
    {
        var tag = Guid.NewGuid().ToString("N")[..8];
        string ann = "ann_" + tag, bob = "bob_" + tag;
        using var a = Client(background: true);
        using var b = Client(background: true);
        var (accountA, accountB) = (a.Get<IAccountService>(), b.Get<IAccountService>());
        var codes = await accountA.RegisterAsync(ann, "Ann", "a good password 1");
        Assert.NotEmpty(codes);
        await accountB.RegisterAsync(bob, "Bob", "a good password 2");
        Assert.Equal(ann, accountA.Current!.Username);

        // Profile: only the named fields change, an empty text clears.
        await accountA.UpdateProfileAsync(new(StatusText: "Hello", AccentColor: "#112233"));
        var changed = await accountA.UpdateProfileAsync(new(DisplayName: "Annie"));
        Assert.Equal(("Annie", "Hello", "#112233"), (changed.DisplayName, changed.StatusText, changed.AccentColor));
        Assert.True(string.IsNullOrEmpty((await accountA.UpdateProfileAsync(new(StatusText: ""))).StatusText));
        await accountA.UpdateProfileAsync(new(Privacy: new("private", "private", "private", "private")));
        Assert.Null((await accountB.GetProfileAsync(ann)).Stats);
        Assert.Empty(await b.Get<IAchievementService>().GetForUserAsync(ann));
        await accountA.UpdateProfileAsync(new(Privacy: new("friends", "friends", "friends", "friends")));

        // Friends, presence, and messages over the live connection.
        var (socialA, socialB) = (a.Get<ISocialService>(), b.Get<ISocialService>());
        Assert.Contains(await socialA.SearchAsync(bob[..8]), u => u.Username == bob);
        await socialA.SendRequestAsync(bob);
        await socialB.RefreshAsync();
        await socialB.RespondAsync(socialB.List.Incoming.Single().Id, true);
        await Wait.For(() => socialA.List.Friends.Count == 1 && socialB.List.Friends.Count == 1);
        var got = new TaskCompletionSource<ChatMessage>();
        socialB.MessageReceived += (m, _) => got.TrySetResult(m);
        for (var i = 0; i < 3; i++) await socialA.SendMessageAsync(accountB.Current!.Id, "message " + i);
        await got.Task.WaitAsync(TimeSpan.FromSeconds(10));
        var messages = await socialB.GetMessagesAsync(accountA.Current!.Id);
        Assert.Equal(3, messages.Count);
        Assert.DoesNotContain(await socialB.GetMessagesAsync(accountA.Current.Id, messages.MaxBy(m => m.SentAt)!.Id), m => m.Text == "message 2");

        // Install, play, progress.
        await a.Library.RefreshAsync();
        var game = a.Library.Entries.First(e => e.Game.Latest != null).Game;
        await a.InstallAsync(game.Id);
        Assert.True(await a.Library.VerifyAsync(game.Id));
        Assert.NotNull(await a.Library.GetArtAsync(game.Art!.Hero ?? game.Art.Portrait));
        a.Player.Script = async (pipe, start) =>
        {
            using var content = GameContent.Open(start, DateTimeOffset.UtcNow);
            Assert.Equal(200, content.Serve("GET", GameContent.Origin + "/index.html").Status);
            var session = a.Store.BeginSession(start.Player.Id, start.GameId, 0);
            a.Store.TouchSession(session, TimeSpan.FromSeconds(1), end: true);
            if (content.Release.Achievements is [var first, ..]) a.Store.Report(start.Player.Id, start.GameId, first, 0, true);
            a.Store.SetSaveValue(start.Player.Id, start.GameId, "level", "7");
            await FakePlayer.RunUntilStopped(pipe);
            return 0;
        };
        await a.Get<IGameLauncher>().PlayAsync(game.Id);
        await Wait.For(() => socialB.List.Friends.Single().Presence?.State == "playing", () => socialB.List.Friends.Single().Presence?.ToString());
        await a.Get<IGameLauncher>().StopAsync();
        await a.Get<IAchievementService>().SyncAsync();
        await a.Get<ISaveService>().SyncAsync(game.Id);
        if (game.CloudSaves) await Wait.For(() => a.Get<ISaveService>().GetStatus(game.Id).State == SaveSyncState.Synced);

        // The same player on a second PC.
        using var pc2 = Client();
        await pc2.Get<IAccountService>().LoginAsync(ann, "a good password 1");
        await pc2.Library.RefreshAsync();
        await pc2.Get<IAchievementService>().SyncAsync();
        Assert.Equal(1, pc2.Entry(game.Id).AchievementsUnlocked);
        if (game.CloudSaves)
        {
            var saves = pc2.Get<ISaveService>();
            await saves.SyncAsync(game.Id);
            Assert.Equal("7", pc2.Store.SaveValues(pc2.UserId, game.Id)["level"]);
            pc2.Store.SetSaveValue(pc2.UserId, game.Id, "level", "8");
            await saves.SyncAsync(game.Id);
            a.Store.SetSaveValue(a.UserId, game.Id, "level", "9");
            await a.Get<ISaveService>().SyncAsync(game.Id);
            Assert.Equal(SaveSyncState.Conflict, a.Get<ISaveService>().GetStatus(game.Id).State);
            await a.Get<ISaveService>().ResolveAsync(game.Id, keepLocal: true);
            await saves.SyncAsync(game.Id);
            Assert.Equal("9", pc2.Store.SaveValues(pc2.UserId, game.Id)["level"]);
        }
        await pc2.Library.GetNewsAsync();
        Assert.Null(await pc2.Get<ILauncherUpdateService>().CheckAsync());

        // Sessions: restart uses the stored token, a password change signs out the other PC.
        pc2.Restart();
        Assert.True(await pc2.Get<IAccountService>().RestoreAsync());
        Assert.Equal(2, (await accountA.GetSessionsAsync()).Count);
        await accountA.ChangePasswordAsync("a good password 1", "a good password 3");
        Assert.Equal("sign_in", (await Assert.ThrowsAsync<JockstarException>(() => pc2.Library.RefreshAsync())).Code);
        await a.Library.RefreshAsync();
        await accountA.LogoutAsync();
        Assert.Equal("invalid_credentials", (await Assert.ThrowsAsync<JockstarException>(() => accountA.LoginAsync(ann, "a good password 1"))).Code);
        await accountA.RecoverAsync(ann, codes[0], "a good password 4");
        await accountA.DeleteAccountAsync("a good password 4");
        Assert.Null(accountA.Current);
        await accountB.DeleteAccountAsync("a good password 2");
    }
}
