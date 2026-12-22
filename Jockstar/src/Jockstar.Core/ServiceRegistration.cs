using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;

namespace Jockstar.Core;

public static class ServiceRegistration
{
    public static IServiceCollection AddJockstarCore(this IServiceCollection services, JockstarOptions options)
    {
        services.AddSingleton(options);
        services.AddSingleton<JockstarPaths>();
        services.AddLogging();
        services.AddSingleton<ILoggerProvider>(sp => new FileLoggerProvider(sp.GetRequiredService<JockstarPaths>().Logs, "launcher"));
        services.TryAddSingleton<CoreTuning>();
        services.TryAddSingleton(TimeProvider.System);
        services.TryAddSingleton(sp => SecretProtector.Create(sp.GetRequiredService<JockstarPaths>()));
        services.AddSingleton(sp => LauncherConfig.Load(sp.GetRequiredService<JockstarPaths>().LauncherFile));
        services.AddSingleton(sp => TrustStore.Load(sp.GetRequiredService<JockstarPaths>().TrustFile));
        services.AddSingleton(sp => new Db(sp.GetRequiredService<JockstarPaths>().Database));
        services.AddSingleton<ApiClient>();
        services.AddSingleton<Activity>();
        services.AddSingleton<Catalog>();
        services.AddSingleton<Installs>();
        services.AddSingleton<Licenses>();
        services.AddSingleton<ProgressStore>();
        services.AddSingleton<BackgroundSync>();

        services.AddSingleton<SettingsService>();
        services.AddSingleton<AccountService>();
        services.AddSingleton<DownloadService>();
        services.AddSingleton<LibraryService>();
        services.AddSingleton<AchievementService>();
        services.AddSingleton<SaveService>();
        services.AddSingleton<SocialService>();
        services.AddSingleton<GameLauncher>();

        services.AddSingleton<ISettingsService>(sp => sp.GetRequiredService<SettingsService>());
        services.AddSingleton<IDownloadService>(sp => sp.GetRequiredService<DownloadService>());
        services.AddSingleton<ILibraryService>(sp => sp.GetRequiredService<LibraryService>());
        services.AddSingleton<IAchievementService>(sp => sp.GetRequiredService<AchievementService>());
        services.AddSingleton<ISaveService>(sp => sp.GetRequiredService<SaveService>());
        services.AddSingleton<ISocialService>(sp => sp.GetRequiredService<SocialService>());
        services.AddSingleton<IGameLauncher>(sp => sp.GetRequiredService<GameLauncher>());
        services.AddSingleton<ILauncherUpdateService, LauncherUpdateService>();
        services.AddSingleton<IDiagnosticsService, DiagnosticsService>();
        services.AddSingleton<IAccountService>(sp =>
        {
            // The account is the first service every launcher asks for, so the background work begins with it.
            sp.GetRequiredService<BackgroundSync>();
            return sp.GetRequiredService<AccountService>();
        });
        return services;
    }
}
