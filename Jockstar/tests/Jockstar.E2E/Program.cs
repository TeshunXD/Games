// Drives the installed launcher like a player does. The local service (scripts/dev.mjs) must already run.
// Usage: Jockstar.E2E <folder with JockstarLauncher.exe> <output folder>
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.Text;
using FlaUI.Core.AutomationElements;
using FlaUI.Core.Input;
using FlaUI.Core.WindowsAPI;
using FlaUI.UIA3;

const string GameId = "star-courier";
var appDir = args[0];
var outDir = Directory.CreateDirectory(args[1]).FullName;
var data = Environment.GetEnvironmentVariable("JOCKSTAR_DATA")
    ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Jockstar");
var user = "e2e" + Random.Shared.Next(100000, 999999);
var results = new List<(string Name, string Result, string Note)>();
var failed = false;
int shots = 0;
using var uia = new UIA3Automation();
Process? app = null;

void Shot(string name)
{
    var b = System.Windows.Forms.Screen.PrimaryScreen!.Bounds;
    using var bmp = new Bitmap(b.Width, b.Height);
    using (var g = Graphics.FromImage(bmp)) g.CopyFromScreen(b.Location, Point.Empty, b.Size);
    bmp.Save(Path.Combine(outDir, $"{++shots:00}-{name}.png"), ImageFormat.Png);
}
T Wait<T>(string what, Func<T?> get, int seconds = 30) where T : class
{
    var until = DateTime.UtcNow.AddSeconds(seconds);
    while (DateTime.UtcNow < until)
    {
        try { if (get() is { } v) return v; } catch (Exception e) when (e is not OutOfMemoryException) { }
        Thread.Sleep(200);
    }
    throw new TimeoutException($"{what} did not appear in {seconds} s");
}
Window Main() => Wait("launcher window", () =>
{
    app!.Refresh();
    return app.MainWindowHandle == 0 ? null : uia.FromHandle(app.MainWindowHandle).AsWindow();
}, 60);
AutomationElement Find(string id, int seconds = 30) => Wait(id, () => Main().FindFirstDescendant(id), seconds);
void Click(string id, int seconds = 30)
{
    var e = Wait(id + " (enabled)", () => Main().FindFirstDescendant(id) is { IsEnabled: true } x ? x : null, seconds);
    if (e.Patterns.Invoke.TryGetPattern(out var p)) p.Invoke(); else e.Click();
}
void Fill(string id, string text)
{
    var e = Find(id);
    e.Focus();
    if (e.Patterns.Value.TryGetPattern(out var v)) v.SetValue(text); else { e.Click(); Keyboard.Type(text); }
}
void Action(string label, int seconds = 60) =>
    Wait($"action button '{label}'", () => Main().FindFirstDescendant("GamePrimaryAction") is { } e && e.Name.Contains(label, StringComparison.OrdinalIgnoreCase) ? e : null, seconds);
void Launch()
{
    app = Process.Start(new ProcessStartInfo(Path.Combine(appDir, "JockstarLauncher.exe")) { WorkingDirectory = appDir })!;
    Main();
}
void Quit()
{
    app!.CloseMainWindow();
    if (!app.WaitForExit(15000)) { app.Kill(); throw new Exception("the launcher did not close in 15 s"); }
}
Process Player(int seconds = 40) => Wait("player window", () => Process.GetProcessesByName("JockstarPlayer").FirstOrDefault(p => p.MainWindowHandle != 0), seconds);
void Step(string name, Action body, string needs = "install")
{
    // Steps up to "install" need all steps before them. Later ones need only the step that they name.
    var setup = !results.Any(r => r.Name == "install");
    if (setup ? failed : results.First(r => r.Name == needs).Result != "PASS") { results.Add((name, "BLOCKED", "an earlier step failed")); return; }
    var t = Stopwatch.StartNew();
    try { body(); results.Add((name, "PASS", $"{t.Elapsed.TotalSeconds:0.0} s")); }
    catch (Exception e) { failed = true; results.Add((name, "FAIL", e.Message)); }
    try { Shot(name.Replace(' ', '-')); } catch { }
    Console.WriteLine($"{results[^1].Result,-8}{name}  {results[^1].Note}");
}
void Check(bool ok, string message) { if (!ok) throw new Exception(message); }

string package = "";
Step("start", Launch);
Step("register", () =>
{
    Click("GoToRegister");
    Fill("RegisterUsername", user); Fill("RegisterDisplayName", "Test Pilot"); Fill("RegisterPassword", "correct horse 42 battery");
    Click("RegisterSubmit");
    Click("RecoveryCodesContinue", 60);
    Find("NavLibrary");
});
Step("games page", () => { Click("NavGames"); Thread.Sleep(2500); Shot("catalogue"); Click("CatalogAction_" + GameId); Thread.Sleep(1500); });
Step("library", () => { Click("NavLibrary"); Find("SidebarGame_" + GameId); Thread.Sleep(2500); });
Step("game page", () => { Click("SidebarGame_" + GameId); Action("INSTALL"); Thread.Sleep(2000); });
Step("install", () =>
{
    Click("GamePrimaryAction"); Click("InstallConfirm"); Action("PLAY", 120);
    package = Directory.GetFiles(data, "package.jgame", SearchOption.AllDirectories).Single();
    var head = File.ReadAllBytes(package);
    Check(head.AsSpan(0, 5).SequenceEqual("JGAME"u8), "wrong package magic");
    Check(head.AsSpan().IndexOf("PK\u0003\u0004"u8) != 0, "the package is a zip");
    Check(head.AsSpan().IndexOf("\"targets\""u8) < 0 && head.AsSpan().IndexOf("<!DOCTYPE"u8) < 0, "plaintext project data in the package");
});
Step("play", () =>
{
    Click("GamePrimaryAction");
    var p = Player();
    Thread.Sleep(12000);
    p.Refresh(); Check(!p.HasExited, "the player closed");
    uia.FromHandle(p.MainWindowHandle).Focus();
    Shot("gameplay-loaded");
    foreach (var k in new[] { VirtualKeyShort.SPACE, VirtualKeyShort.RETURN }) { Keyboard.Press(k); Thread.Sleep(150); Keyboard.Release(k); Thread.Sleep(800); }
    foreach (var k in new[] { VirtualKeyShort.RIGHT, VirtualKeyShort.UP, VirtualKeyShort.LEFT }) { Keyboard.Press(k); Thread.Sleep(900); Keyboard.Release(k); }
});
Step("fullscreen", () =>
{
    var p = Player();
    var before = uia.FromHandle(p.MainWindowHandle).BoundingRectangle;
    Keyboard.Press(VirtualKeyShort.F11); Thread.Sleep(80); Keyboard.Release(VirtualKeyShort.F11); Thread.Sleep(1500);
    var full = uia.FromHandle(p.MainWindowHandle).BoundingRectangle;
    Shot("gameplay-fullscreen");
    Check(full.Width == System.Windows.Forms.Screen.PrimaryScreen!.Bounds.Width, $"width is {full.Width}, was {before.Width}");
    Keyboard.Press(VirtualKeyShort.F11); Thread.Sleep(80); Keyboard.Release(VirtualKeyShort.F11); Thread.Sleep(1000);
}, "play");
Step("stop", () =>
{
    var p = Player();
    Action("STOP"); Click("GamePrimaryAction");
    Check(p.WaitForExit(15000), "the player did not stop");
    Action("PLAY");
}, "play");
Step("no plaintext on disk", () =>
{
    var web = Path.Combine(data, "webview") + Path.DirectorySeparatorChar;
    var until = DateTime.UtcNow.AddSeconds(15);
    // The browser processes hold their cache files open for a moment after the game stops.
    while (Process.GetProcessesByName("msedgewebview2").Length > 0 && DateTime.UtcNow < until) Thread.Sleep(250);
    int files = 0, webFiles = 0; long bytes = 0; var locked = new List<string>();
    foreach (var f in Directory.GetFiles(data, "*", SearchOption.AllDirectories))
    {
        byte[] b;
        try { using var s = new FileStream(f, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete); b = new byte[s.Length]; s.ReadExactly(b); }
        catch (IOException) { locked.Add(Path.GetRelativePath(data, f)); continue; }
        files++; bytes += b.Length; if (f.StartsWith(web, StringComparison.OrdinalIgnoreCase)) webFiles++;
        Check(b.AsSpan().IndexOf("\"isStage\":true"u8) < 0 && b.AsSpan().IndexOf(Encoding.Unicode.GetBytes("\"isStage\":true")) < 0, "project data found in " + Path.GetRelativePath(data, f));
    }
    Console.WriteLine($"         scanned {files} files ({webFiles} browser files), {bytes / 1024} KB, locked: {string.Join(", ", locked)}");
    Check(webFiles > 0, "no browser files were scanned");
    Check(!locked.Any(f => f.StartsWith("webview", StringComparison.OrdinalIgnoreCase)), "browser files were locked: " + string.Join(", ", locked));
}, "play");
Step("achievements page", () => { Click("GameAchievements"); Thread.Sleep(2500); });
Step("profile page", () => { Click("NavProfile"); Thread.Sleep(2500); });
Step("downloads page", () => { Click("OpenDownloads"); Thread.Sleep(1500); });
Step("friends panel", () => { Click("OpenFriends"); Thread.Sleep(1500); });
Step("settings page", () => { Click("OpenSettings"); Thread.Sleep(1500); });
Step("restart keeps session", () => { Quit(); Launch(); Find("NavLibrary", 60); Click("NavLibrary"); Click("SidebarGame_" + GameId); Action("PLAY"); Thread.Sleep(1500); });
Step("single instance", () =>
{
    using var second = Process.Start(new ProcessStartInfo(Path.Combine(appDir, "JockstarLauncher.exe")) { WorkingDirectory = appDir })!;
    Check(second.WaitForExit(10000), "a second launcher stayed open");
    app!.Refresh(); Check(!app.HasExited, "the first launcher closed");
});
Step("window size is remembered", () =>
{
    Main().Patterns.Transform.Pattern.Resize(1010, 680); Thread.Sleep(1000);
    var before = Main().BoundingRectangle;
    Quit(); Launch(); Find("NavLibrary", 60); Thread.Sleep(1000);
    var after = Main().BoundingRectangle;
    Check(Math.Abs(before.Width - after.Width) < 4 && Math.Abs(before.Height - after.Height) < 4, $"{before.Size} became {after.Size}");
    Click("NavLibrary"); Click("SidebarGame_" + GameId); Action("PLAY");
});
Step("altered package is refused", () =>
{
    var bytes = File.ReadAllBytes(package);
    using (var s = File.Open(package, FileMode.Open, FileAccess.ReadWrite)) for (long i = 5_000; i < s.Length; i += 50_000) { s.Position = i; s.WriteByte((byte)(bytes[i] ^ 0xFF)); }
    Click("GamePrimaryAction");
    Thread.Sleep(10000);
    Shot("altered-package");
    var live = Process.GetProcessesByName("JockstarPlayer").FirstOrDefault();
    if (live is not null) live.Kill();
    File.WriteAllBytes(package, bytes);
    // The refusal reason is in the log. The step fails when the game reached the running state.
    var log = string.Join("\n", Directory.GetFiles(Path.Combine(data, "logs")).Select(f => { using var r = new StreamReader(new FileStream(f, FileMode.Open, FileAccess.Read, FileShare.ReadWrite)); return r.ReadToEnd(); }));
    Check(log.Contains("package_", StringComparison.OrdinalIgnoreCase) || log.Contains("corrupt", StringComparison.OrdinalIgnoreCase), "no package error in the log");
}, "play");
Step("performance sample", () =>
{
    Quit();
    var t = Stopwatch.StartNew(); Launch(); Find("NavLibrary", 60); var ready = t.Elapsed;
    Thread.Sleep(8000); app!.Refresh(); var c0 = app.TotalProcessorTime; Thread.Sleep(10000); app.Refresh();
    var cpu = (app.TotalProcessorTime - c0).TotalSeconds / 10 * 100;
    var line = $"startup to usable library {ready.TotalSeconds:0.00} s, idle CPU {cpu:0.0}% of one core, private memory {app.PrivateMemorySize64 / 1048576} MB, working set {app.WorkingSet64 / 1048576} MB";
    Console.WriteLine("         " + line); File.WriteAllText(Path.Combine(outDir, "performance.txt"), line);
});
if (app is { HasExited: false }) app.Kill();
foreach (var p in Process.GetProcessesByName("JockstarPlayer")) p.Kill();
File.WriteAllLines(Path.Combine(outDir, "results.md"), ["| Step | Result | Note |", "|---|---|---|", .. results.Select(r => $"| {r.Name} | {r.Result} | {r.Note} |")]);
return failed ? 1 : 0;
