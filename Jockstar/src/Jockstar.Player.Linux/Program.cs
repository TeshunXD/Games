using System.IO.Pipes;
using System.Runtime.InteropServices;
using System.Security.Principal;
using System.Text.Json;
using Jockstar.Core;
using Jockstar.Player;
using Microsoft.Extensions.Logging;

// WebKit falls back to software drawing on some drivers when it shares buffers through DMA-BUF. A value that the player set wins.
[DllImport("libc")] static extern int setenv(string name, string value, int overwrite);
setenv("WEBKIT_DISABLE_DMABUF_RENDERER", "1", 0);

if (args is not ["--pipe", { Length: > 0 } pipeName])
{
    Console.Error.WriteLine("Start your games from the Jockstar Launcher.");
    return 1;
}
PipeChannel channel;
PlayerStart start;
try
{
    var pipe = new NamedPipeClientStream(".", pipeName, PipeDirection.InOut, PipeOptions.Asynchronous | PipeOptions.CurrentUserOnly, TokenImpersonationLevel.Identification);
    pipe.Connect(15_000);
    channel = new PipeChannel(pipe);
    using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(30));
    await channel.SendAsync(new { t = "hello", pid = Environment.ProcessId }, timeout.Token);
    var line = await channel.ReadLineAsync(timeout.Token) ?? throw new IOException("The launcher closed the connection.");
    var message = Json.Read<JsonElement>(line);
    if (message.GetProperty("t").GetString() != "start") throw new InvalidDataException("The launcher sent something else than a start message.");
    start = message.Deserialize<PlayerStart>(Json.Options)!;
}
catch (Exception e) when (e is IOException or TimeoutException or OperationCanceledException or UnauthorizedAccessException or JsonException or KeyNotFoundException or InvalidDataException)
{
    Console.Error.WriteLine("The connection to the Jockstar Launcher did not work: " + e.Message);
    return 1;
}
using var connection = channel;
var paths = new JockstarPaths(new JockstarOptions(AppContext.BaseDirectory, start.DataDir));
using var logs = new FileLoggerProvider(paths.Logs, "player");
var log = logs.CreateLogger("Player");
AppDomain.CurrentDomain.UnhandledException += (_, e) => log.LogCritical(e.ExceptionObject as Exception, "The player crashed");
var window = new GameWindow(start, channel, paths, log);
var code = 1;
// GTK needs one thread for all calls. After the awaits above, this code can be on any pool thread.
var ui = new Thread(() =>
{
    try { code = window.Run(); }
    catch (Exception e)
    {
        var missing = e is DllNotFoundException;
        log.LogError(e, "player_start");
        channel.SendAsync(new { t = "error", code = missing ? "webkit_missing" : "player_start", message = missing ? "WebKitGTK is missing on this PC. Install the package libwebkit2gtk-4.1-0 (Debian, Ubuntu, Mint), webkit2gtk4.1 (Fedora), or webkit2gtk-4.1 (Arch)." : "The game could not start." }).Wait(2000);
    }
});
ui.Start();
ui.Join();
return code;
