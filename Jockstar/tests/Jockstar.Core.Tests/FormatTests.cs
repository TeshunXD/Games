using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Jockstar.Core.Tests;

public class FormatTests
{
    static readonly string Fixtures = FindFixtures();
    static string FindFixtures()
    {
        for (var d = new DirectoryInfo(AppContext.BaseDirectory); d != null; d = d.Parent)
            if (Directory.Exists(Path.Combine(d.FullName, "studio", "test", "fixtures"))) return Path.Combine(d.FullName, "studio", "test", "fixtures");
        throw new DirectoryNotFoundException("studio/test/fixtures");
    }
    static T Fixture<T>(string name) => Json.Read<T>(File.ReadAllText(Path.Combine(Fixtures, name)))!;
    sealed record KeyFile(string KeyId, string ContentKey, string ContentKeySha256, JgameFile[] Files);

    static JockstarException Rejects(byte[] package, byte[] key)
    {
        using var t = new TempFolder();
        File.WriteAllBytes(t["p.jgame"], package);
        return Assert.Throws<JockstarException>(() =>
        {
            using var r = JgameReader.Open(t["p.jgame"], key);
            r.VerifyAll();
        });
    }

    [Fact]
    public async Task Reads_the_package_that_studio_wrote()
    {
        var trust = TrustStore.Load(Path.Combine(Fixtures, "trust.json"));
        var release = trust.VerifyRelease(Fixture<Envelope>("small.release.json"));
        var keys = Fixture<KeyFile>("small.key.json");
        var path = Path.Combine(Fixtures, "small.jgame");
        Assert.Empty(await Installs.FindBadBlocksAsync(path, release.Package, null, default));
        Assert.Equal(release.Package.Sha256, await Hex.Sha256FileAsync(path));
        using var reader = JgameReader.Open(path, Convert.FromBase64String(keys.ContentKey));
        reader.VerifyAll();
        Assert.Equal((release.GameId, release.BuildId, release.Version, keys.KeyId), (reader.Header.GameId, reader.Header.BuildId, reader.Header.Version, reader.Header.KeyId));
        Assert.Equal(keys.Files.Length, reader.Files.Count);
        foreach (var f in keys.Files) Assert.Equal(f.Sha256, Hex.Sha256(reader.ReadFile(f.Path)));
    }

    [Fact]
    public void Checks_the_license_and_update_that_studio_signed()
    {
        var trust = TrustStore.Load(Path.Combine(Fixtures, "trust.json"));
        var key = Convert.FromBase64String(Fixture<KeyFile>("small.key.json").ContentKey);
        var license = Fixture<Envelope>("small.license.json");
        LicensePayload At(string time, byte[]? k = null, string user = "test-user") => Licenses.Check(trust, license, k ?? key, "tiny-test", "3f0c2b7e-5b0d-4c55-9a51-7c1d3c0f9a10", user, DateTimeOffset.Parse(time));
        Assert.Equal("test-device", At("2026-01-15T00:00:00Z").DeviceId);
        Assert.Equal("license_expired", Assert.Throws<JockstarException>(() => At("2026-02-01T00:00:00Z")).Code);
        Assert.Equal("clock", Assert.Throws<JockstarException>(() => At("2025-12-30T00:00:00Z")).Code);
        Assert.Equal("bad_license", Assert.Throws<JockstarException>(() => At("2026-01-15T00:00:00Z", new byte[32])).Code);
        Assert.Equal("bad_license", Assert.Throws<JockstarException>(() => At("2026-01-15T00:00:00Z", user: "another")).Code);
        Assert.Equal("1.0.1", trust.Verify<LauncherUpdatePayload>(Fixture<Envelope>("small.update.json"), KeyUsage.LauncherUpdate).Version);
    }

    [Fact]
    public void Envelopes_are_bound_to_key_usage_and_type()
    {
        var release = Writer.Build().Release;
        Assert.Equal("test-game", Keys.Trust.VerifyRelease(release).GameId);
        void Bad(Envelope? e, string usage = KeyUsage.Release) => Assert.Equal("bad_signature", Assert.Throws<JockstarException>(() => Keys.Trust.Verify<ReleasePayload>(e, usage)).Code);
        var payload = Convert.FromBase64String(release.Payload);
        payload[20] ^= 1;
        Bad(null);
        Bad(release, KeyUsage.License);                                   // right signature, key without that usage
        Bad(Keys.License.Sign(new { type = "release", gameId = "x" }));  // license key signs a release
        Bad(Keys.Release.Sign(new { type = "license" }));                // allowed key, wrong type
        Bad(Keys.Release.Sign(new { gameId = "x" }));                    // no type at all
        Bad(Keys.Release.Sign(new[] { 1 }));
        Bad(Keys.Stranger.Sign(new { type = "release" }));
        Bad(release with { Payload = Convert.ToBase64String(payload) });
        Bad(release with { Alg = "none" });
        Bad(release with { Signature = "" });
        Bad(release with { Signature = "not base64!" });
        Bad(release with { Payload = null! });
        var b = Writer.Build();
        Assert.Throws<JockstarException>(() => Keys.Trust.VerifyRelease(Keys.Release.Sign(b.Payload with { GameId = "../up" })));
        Assert.Throws<JockstarException>(() => Keys.Trust.VerifyRelease(Keys.Release.Sign(b.Payload with { BuildId = "..\\x" })));
        Assert.Throws<JockstarException>(() => Keys.Trust.VerifyRelease(Keys.Release.Sign(b.Payload with { Package = b.Payload.Package with { Size = 1 } })));
    }

    [Fact]
    public void Any_changed_byte_is_rejected()
    {
        var b = Writer.Build(size: 6000);
        var random = new Random(7);
        foreach (var at in Enumerable.Range(0, 40).Select(_ => random.Next(b.Package.Length)).Concat([0, 8, 11, 14, b.Package.Length - 1]))
        {
            var copy = (byte[])b.Package.Clone();
            copy[at] ^= 0x10;
            Assert.StartsWith("package_", Rejects(copy, b.Key).Code);
        }
        Rejects(b.Package[..^1], b.Key);
        Rejects([.. b.Package, 0], b.Key);
        Rejects(b.Package[..10], b.Key);
        Rejects([], b.Key);
        Rejects(b.Package, new byte[32]);
    }

    [Theory]
    [InlineData("/abs"), InlineData("../up"), InlineData("a/../b"), InlineData("a\\b"), InlineData("C:/x"), InlineData("a//b"), InlineData("./a"), InlineData(""), InlineData("a\0b")]
    public void Unsafe_paths_are_rejected(string path)
    {
        var (p, k) = Writer.Package("test-game", "b", "1", [("index.html", [1]), ("x", [2])], index: (f, _) => f[1].path = path);
        Rejects(p, k);
    }

    [Fact]
    public void Broken_indexes_are_rejected()
    {
        void Bad(Action<List<Writer.Entry>, List<int>> change)
        {
            var (p, k) = Writer.Package("test-game", "b", "1", [("index.html", RandomNumberGenerator.GetBytes(4000)), ("x", RandomNumberGenerator.GetBytes(2000))], index: change);
            Rejects(p, k);
        }
        Bad((f, _) => f[1].path = "index.html");
        Bad((f, _) => f[0].path = "start.html");
        Bad((f, _) => f[1].firstChunk = 0);
        Bad((f, _) => f.RemoveAt(1));
        Bad((f, _) => f[1].chunkCount = 1);
        Bad((f, _) => f[1].chunkCount = int.MaxValue);
        Bad((f, _) => f[1].chunkCount = -1);
        Bad((f, _) => f[1].size = long.MaxValue);
        Bad((f, _) => f[1].size--);
        Bad((f, _) => f[1].sha256 = new string('0', 64));
        Bad((f, _) => f[1].compression = "zip");
        Bad((f, _) => f[1].compression = "br");
        Bad((_, c) => c[0]--);
        Bad((_, c) => (c[0], c[1]) = (c[0] - 1, c[1] + 1));
        Bad((_, c) => c[^1] = 0);
        Bad((_, c) => c.RemoveAt(0));
        foreach (var change in (Func<object, object>[])[
            h => With(h, "format", 2), h => With(h, "chunkSize", 9_000_000), h => With(h, "chunkCount", 7), h => With(h, "indexLen", 5), h => With(h, "indexLen", int.MaxValue),
            h => With(h, "noncePrefix", "AAA="), h => With(h, "noncePrefix", "%"), h => With(h, "gameId", new string('a', 70000))])
        {
            var (p, k) = Writer.Package("test-game", "b", "1", [("index.html", new byte[3000])], header: change);
            Rejects(p, k);
        }
    }

    static object With(object source, string name, object value)
    {
        var d = JsonSerializer.Deserialize<Dictionary<string, object>>(JsonSerializer.Serialize(source))!;
        d[name] = value;
        return d;
    }

    [Fact]
    public void Chunks_cannot_change_places()
    {
        var (p, k) = Writer.Package("test-game", "b", "1", [("index.html", RandomNumberGenerator.GetBytes(3000))]);
        var swapped = (byte[])p.Clone();
        Buffer.BlockCopy(p, p.Length - 1516, swapped, p.Length - 3032, 1516);
        Buffer.BlockCopy(p, p.Length - 3032, swapped, p.Length - 1516, 1516);
        Rejects(swapped, k);
    }

    [Theory]
    [InlineData("1.0.1", "1.0.0", 1), InlineData("1.10.0", "1.9.9", 1), InlineData("1.0.0-beta.1", "1.0.0", -1), InlineData("1.0.0-beta.2", "1.0.0-beta.10", -1), InlineData("1.0.0+a", "1.0.0", 0), InlineData("junk", "0.0.0", -1), InlineData("2.0", "2.0.0", 0)]
    public void Versions_are_ordered(string a, string b, int order)
    {
        Assert.Equal(order, Math.Sign(SemVer.Compare(a, b)));
        Assert.Equal(-order, Math.Sign(SemVer.Compare(b, a)));
    }

    [Fact]
    public void Logs_hold_no_secrets()
    {
        var key = Convert.ToBase64String(SHA256.HashData("k"u8));
        var text = Redactor.Clean($$"""
            Authorization: Bearer abc.def-123
            {"accessToken":"AAA111","refresh_token": "BBB222", "contentKey":"{{key}}", "recoveryCodes":["CCC333","DDD444"]} loose {{key}}
            C:\Users\Harriet\AppData /home/harriet/x mail harriet@example.com
            {"error":{"code":"package_damaged"} } GET /v1/games/test-game/builds/3f0c2b7e-5b0d-4c55-9a51-7c1d3c0f9a10/package 0f91ce6760dc709d19549f9e854a50d70e12779112a20d26d7a60d114c954cfd
            Player error in test-game: package_damaged The game package is damaged.
            """);
        foreach (var secret in (string[])["abc.def", "AAA111", "BBB222", "CCC333", "DDD444", key, "arriet"]) Assert.DoesNotContain(secret, text);
        Assert.Contains("/v1/games/test-game/builds/3f0c2b7e", text);
        Assert.Contains("0f91ce67", text);
        Assert.Contains("test-game: package_damaged The", text);
    }

    [Fact]
    public void Log_files_roll_over()
    {
        using var t = new TempFolder();
        using var logs = new FileLoggerProvider(t.Path, "launcher", maxBytes: 2000, keep: 3);
        var log = logs.CreateLogger("Jockstar.Core.X");
        for (var i = 0; i < 200; i++) log.Log(Microsoft.Extensions.Logging.LogLevel.Information, 0, $"line {i}", null, (s, _) => s);
        Assert.Equal(["launcher.1.log", "launcher.2.log", "launcher.log"], Directory.GetFiles(t.Path).Select(Path.GetFileName).Order(StringComparer.Ordinal));
        Assert.Contains("line 199", File.ReadAllText(t["launcher.log"]));
    }

    [Fact]
    public void Stage_window_keeps_its_shape_and_fits_the_screen()
    {
        Assert.Equal((1080, 810), WindowSizing.Fit(480, 360, 1920, 1040));
        foreach (var (w, h) in ((int, int)[])[(480, 360), (960, 540), (1920, 1080), (4000, 300)])
        {
            var (x, y) = WindowSizing.Fit(w, h, 1366, 728);
            Assert.True(x <= 1366 && y <= 728 && Math.Abs((double)x / y - (double)w / h) < 0.02 * w / h);
        }
    }
}
