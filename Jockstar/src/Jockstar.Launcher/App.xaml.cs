using Jockstar.Core;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.UI.Dispatching;
using Microsoft.UI.Xaml;

namespace Jockstar.Launcher;

public partial class App : Application
{
    readonly string[] _args;

    public static MainWindow Window { get; private set; } = null!;
    public static DispatcherQueue Queue { get; private set; } = null!;

    public App(string[] args)
    {
        _args = args;
        Queue = DispatcherQueue.GetForCurrentThread();
        var services = new ServiceCollection();
#if FIXTURES
        if (Environment.GetEnvironmentVariable("JOCKSTAR_FIXTURES") != "1") throw new InvalidOperationException("This build only runs with JOCKSTAR_FIXTURES=1.");
        Fixtures.FixtureServices.Add(services);
#else
        services.AddJockstarCore(new JockstarOptions(AppContext.BaseDirectory, Environment.GetEnvironmentVariable("JOCKSTAR_DATA")));
#endif
        Svc.Provider = services.BuildServiceProvider();
        InitializeComponent();
        UnhandledException += (_, e) =>
        {
            Log.Write("unhandled", e.Exception);
#if FIXTURES
            Environment.Exit(3);
#endif
            e.Handled = true;
            Toasts.Error(e.Exception is JockstarException j ? j.Message : "Something went wrong. Details are in the launcher log.");
        };
        AppDomain.CurrentDomain.UnhandledException += (_, e) => Log.Write("fatal", e.ExceptionObject as Exception);
        TaskScheduler.UnobservedTaskException += (_, e) => { Log.Write("task", e.Exception); e.SetObserved(); };
    }

    protected override void OnLaunched(LaunchActivatedEventArgs args)
    {
        Native.SetCurrentProcessExplicitAppUserModelID("Jockstar.Launcher");
        Theme.Apply();
        Window = new MainWindow(_args);
        Window.Start();
    }
}
