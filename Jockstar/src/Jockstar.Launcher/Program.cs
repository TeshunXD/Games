using System.IO.Pipes;
using Microsoft.UI.Dispatching;
using Microsoft.UI.Xaml;

namespace Jockstar.Launcher;

static class Program
{
    static readonly string InstanceName = "JockstarLauncher." + Environment.UserName + Environment.GetEnvironmentVariable("JOCKSTAR_INSTANCE");

    /// <summary>Arguments forwarded by a second start (shortcut or tray), raised on a worker thread.</summary>
    public static event Action<string[]>? Activated;

    [STAThread]
    static int Main(string[] args)
    {
        using var mutex = new Mutex(true, "Local\\" + InstanceName, out var first);
        if (!first)
        {
            ForwardToFirst(args);
            return 0;
        }
        _ = Task.Run(ListenAsync);
        WinRT.ComWrappersSupport.InitializeComWrappers();
        Application.Start(_ =>
        {
            SynchronizationContext.SetSynchronizationContext(new DispatcherQueueSynchronizationContext(DispatcherQueue.GetForCurrentThread()));
            new App(args);
        });
        return Environment.ExitCode;
    }

    static void ForwardToFirst(string[] args)
    {
        try
        {
            using var pipe = new NamedPipeClientStream(".", InstanceName, PipeDirection.Out, PipeOptions.CurrentUserOnly);
            pipe.Connect(3000);
            // Lets the running window take the foreground.
            Native.AllowSetForegroundWindow(-1);
            using var writer = new StreamWriter(pipe);
            foreach (var a in args) writer.WriteLine(a);
        }
        catch (Exception e) when (e is IOException or TimeoutException or UnauthorizedAccessException) { }
    }

    static async Task ListenAsync()
    {
        while (true)
        {
            try
            {
                using var pipe = new NamedPipeServerStream(InstanceName, PipeDirection.In, 1, PipeTransmissionMode.Byte, PipeOptions.CurrentUserOnly | PipeOptions.Asynchronous);
                await pipe.WaitForConnectionAsync();
                using var reader = new StreamReader(pipe);
                var text = await reader.ReadToEndAsync();
                Activated?.Invoke(text.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries));
            }
            catch (IOException) { await Task.Delay(500); }
        }
    }
}
