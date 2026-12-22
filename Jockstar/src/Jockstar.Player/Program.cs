using System.IO.Pipes;
using System.Security.Principal;
using System.Text.Json;
using Jockstar.Core;
using Microsoft.Extensions.Logging;

namespace Jockstar.Player;

static class Program
{
    [STAThread]
    static int Main(string[] args)
    {
        ApplicationConfiguration.Initialize();
        // WinForms refuses this call after the first control exists.
        Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
        if (args is not ["--pipe", { Length: > 0 } pipeName])
        {
            Dialogs.Error("Jockstar Player", "Start your games from the Jockstar Launcher.");
            return 1;
        }

        PipeChannel channel;
        PlayerStart start;
        try
        {
            var pipe = new NamedPipeClientStream(".", pipeName, PipeDirection.InOut, PipeOptions.Asynchronous | PipeOptions.CurrentUserOnly, TokenImpersonationLevel.Identification);
            pipe.Connect(15_000);
            channel = new PipeChannel(pipe);
            // No window exists yet, so blocking here is fine.
            start = Task.Run(async () =>
            {
                using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(30));
                await channel.SendAsync(new { t = "hello", pid = Environment.ProcessId }, timeout.Token);
                var line = await channel.ReadLineAsync(timeout.Token) ?? throw new IOException("The launcher closed the connection.");
                var message = Json.Read<JsonElement>(line);
                if (message.GetProperty("t").GetString() != "start") throw new InvalidDataException("The launcher sent something else than a start message.");
                return message.Deserialize<PlayerStart>(Json.Options)!;
            }).GetAwaiter().GetResult();
        }
        catch (Exception e) when (e is IOException or TimeoutException or OperationCanceledException or UnauthorizedAccessException or JsonException or KeyNotFoundException or InvalidDataException)
        {
            Dialogs.Error("Jockstar Player", "The connection to the Jockstar Launcher did not work. Start the game again from the launcher.");
            return 1;
        }

        using var _ = channel;
        var paths = new JockstarPaths(new JockstarOptions(AppContext.BaseDirectory, start.DataDir));
        using var logs = new FileLoggerProvider(paths.Logs, "player");
        var log = logs.CreateLogger("Player");
        AppDomain.CurrentDomain.UnhandledException += (_, e) => log.LogCritical(e.ExceptionObject as Exception, "The player crashed");
        using var form = new GameForm(start, channel, paths, log);
        Application.ThreadException += (_, e) => form.Fail("player_crash", "The game stopped because of an unexpected error.", e.Exception);
        Application.Run(form);
        return form.ExitCode;
    }
}

static class Dialogs
{
    public static void Error(string title, string message, IWin32Window? owner = null)
    {
        var page = new TaskDialogPage { Caption = title, Heading = title, Text = message, Icon = TaskDialogIcon.Error, Buttons = { TaskDialogButton.Close }, EnableLinks = false };
        if (owner == null) TaskDialog.ShowDialog(page);
        else TaskDialog.ShowDialog(owner, page);
    }
}
