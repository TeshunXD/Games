#if FIXTURES
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.WindowsRuntime;
using Jockstar.Core;
using Jockstar.Launcher.Dialogs;
using Jockstar.Launcher.Pages;
using Microsoft.UI.Windowing;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;
using Windows.Graphics.Imaging;

namespace Jockstar.Launcher.Fixtures;

/// <summary>Walks through every page and saves what is on the screen, then exits.</summary>
sealed partial class ShotRunner(MainWindow window, nint hwnd, string folder)
{
    [DllImport("user32.dll")] static extern nint GetDC(nint h);
    [DllImport("user32.dll")] static extern int ReleaseDC(nint h, nint dc);
    [DllImport("gdi32.dll")] static extern nint CreateCompatibleDC(nint dc);
    [DllImport("gdi32.dll")] static extern bool DeleteDC(nint dc);
    [DllImport("gdi32.dll")] static extern nint CreateDIBSection(nint dc, ref BITMAPINFO info, uint usage, out nint bits, nint section, uint offset);
    [DllImport("gdi32.dll")] static extern nint SelectObject(nint dc, nint o);
    [DllImport("gdi32.dll")] static extern bool DeleteObject(nint o);
    [DllImport("gdi32.dll")] static extern bool BitBlt(nint d, int x, int y, int w, int h, nint s, int sx, int sy, uint op);
    [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(nint h, int a, out Native.RECT r, int size);
    [StructLayout(LayoutKind.Sequential)] struct BITMAPINFO { public int Size, Width, Height; public short Planes, Bits; public int Compression, Image, X, Y, Used, Important, Extra; }

    readonly FixtureServices _f = FixtureServices.Instance;
    static FrameworkElement Page => (FrameworkElement)((ContentPresenter)((FrameworkElement)App.Window.Content).FindName("PageHost")).Content;

    public async Task Run()
    {
        try
        {
            Directory.CreateDirectory(folder);
            ((OverlappedPresenter)window.AppWindow.Presenter).IsAlwaysOnTop = true;
            await Size(1440, 900);
            await Task.Delay(1500);
            await Pages("1440");
            await Dialogs();
            await Auth();
            await Size(1280, 720);
            await Some("1280");
            await Size(1000, 650);
            await Some("1000");
            await Size(1920, 1080);
            await Some("1920");
            Environment.Exit(0);
        }
        catch (Exception e)
        {
            Log.Write("shots", e);
            await File.WriteAllTextAsync(Path.Combine(folder, "error.txt"), e.ToString());
            Environment.Exit(4);
        }
    }

    async Task Go(string route, string name, int wait = 900) { Nav.To(route); await Task.Delay(wait); await Shot(name); }

    async Task Pages(string size)
    {
        await Go("library", $"{size}-library");
        await Go("grid", $"{size}-library-grid");
        await Go("game:star-courier", $"{size}-game-ready");
        ScrollEnd();
        await Task.Delay(400);
        await Shot($"{size}-game-ready-bottom");
        _f.SetState(0, GameState.Downloading);
        await Go("game:grand-seas", $"{size}-game-downloading");
        foreach (var s in new[] { GameState.NotInstalled, GameState.UpdateAvailable, GameState.Paused, GameState.Verifying, GameState.NeedsRepair, GameState.Running, GameState.ComingSoon, GameState.Offline, GameState.LicenseRequired })
        {
            _f.SetState(0, s);
            await Task.Delay(300);
            await Shot($"state-{s}", 0, 0, 1440, 560);
        }
        _f.SetState(0, GameState.UpdateAvailable);
        await Go("achievements:star-courier", $"{size}-achievements", 1300);
        ScrollEnd();
        await Task.Delay(400);
        await Shot($"{size}-achievements-bottom");
        ((AchievementsPage)Page).ShowGlobal();
        await Task.Delay(400);
        await Shot($"{size}-achievements-global");
        await Go("profile", $"{size}-profile", 1200);
        ScrollEnd();
        await Task.Delay(400);
        await Shot($"{size}-profile-bottom");
        ((ProfilePage)Page).StartEdit();
        Page.FindName("Scroller").As<ScrollViewer>().ChangeView(null, 0, null, true);
        await Task.Delay(700);
        await Shot($"{size}-profile-edit");
        await Go("profile:mira", $"{size}-profile-other", 1200);
        await Go("games", $"{size}-games");
        await Go("downloads", $"{size}-downloads");
        await Go("news", $"{size}-news");
        foreach (var s in new[] { "General", "Library", "Downloads", "Interface", "Gameplay", "Account", "Cloud", "Advanced" }) await Go("settings:" + s, $"{size}-settings-{s.ToLowerInvariant()}", 450);
        Nav.To("library");
        window.ShowFriends(true);
        await Task.Delay(700);
        await Shot($"{size}-friends");
        window.OpenChat(_f.List.Friends[0]);
        await Task.Delay(800);
        await Shot($"{size}-chat");
        window.ShowFriends(false);
        _f.OfferUpdate(true);
        Toasts.Show("Star Courier is ready to play", "Version 1.1.0", "\uE73E", null, false);
        Toasts.Error("Jockstar servers cannot be reached right now.");
        await Task.Delay(500);
        await Shot($"{size}-update-banner");
        _f.OfferUpdate(false);
        _f.SetMany(true);
        Nav.To("games");
        await Go("library", $"{size}-library-1000", 1800);
        await Go("grid", $"{size}-grid-1000", 1500);
        Page.FindName("Scroller").As<ScrollViewer>().ChangeView(null, 9000, null, true);
        await Task.Delay(1500);
        await Shot($"{size}-grid-1000-scrolled");
        _f.SetMany(false);
        await Task.Delay(500);
        _f.SetOnline(false);
        _f.SetState(0, GameState.Offline);
        await Go("library", $"{size}-offline");
        await Go("game:grand-seas", $"{size}-game-offline");
        _f.SetOnline(true);
        _f.SetState(0, GameState.UpdateAvailable);
        _f.SetEmpty(true);
        _f.Downloading(false);
        await Go("library", $"{size}-empty-library");
        await Go("downloads", $"{size}-empty-downloads");
        await Go("games", $"{size}-empty-games");
        _f.SetEmpty(false);
        _f.Downloading(true);
        await Task.Delay(300);
    }

    async Task Dialogs()
    {
        var g = GameStore.Find("star-courier")!;
        Nav.Game(g.Id);
        await Task.Delay(600);
        async Task Capture(Task open, string name) { await Task.Delay(800); await Shot(name); Dialog.CloseOpen(); await open; await Task.Delay(300); }
        await Capture(PropertiesDialog.Show(g), "dialog-properties");
        await Capture(PropertiesDialog.Show(g, "Installed files"), "dialog-properties-files");
        await Capture(PropertiesDialog.Show(g, "Cloud saves"), "dialog-properties-cloud");
        await Capture(InstallDialog.Show(g), "dialog-install");
        await Capture(SaveConflictDialog.Show(g), "dialog-save-conflict");
        if (g.Game.Screenshots.Count > 0) await Capture(ScreenshotViewer.Show(g, 0), "dialog-screenshot");
        await Capture(GameActions.Uninstall(g), "dialog-uninstall");
        await Capture(Dialog.Redeem(), "dialog-redeem");
        var menu = GameActions.Menu(g);
        menu.ShowAt(Page, new Windows.Foundation.Point(300, 200));
        await Task.Delay(600);
        await Shot("menu-game");
        menu.Hide();
    }

    async Task Auth()
    {
        await _f.LogoutAsync();
        await Task.Delay(900);
        await Shot("auth-signin");
        var page = (AuthPage)((ContentPresenter)((FrameworkElement)window.Content).FindName("AuthHost")).Content;
        page.ShowStep("register");
        await Task.Delay(400);
        await Shot("auth-register");
        page.ShowCodes(await _f.RegisterAsync("", "", ""));
        await Task.Delay(400);
        await Shot("auth-codes");
        page.ShowStep("recover");
        await Task.Delay(400);
        await Shot("auth-recover");
        _f.SignedIn = true;
        typeof(MainWindow).GetMethod("Enter", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance)!.Invoke(window, null);
        await Task.Delay(800);
    }

    async Task Some(string size)
    {
        await Go("library", $"{size}-library");
        await Go("game:grand-seas", $"{size}-game");
        await Go("achievements:star-courier", $"{size}-achievements", 1200);
        await Go("profile", $"{size}-profile", 1200);
        await Go("games", $"{size}-games");
        await Go("downloads", $"{size}-downloads");
        _f.SetMany(true);
        await Go("library", $"{size}-library-1000", 1500);
        _f.SetMany(false);
        await Task.Delay(400);
    }

    static void ScrollEnd() { var s = Page.FindName("Scroller").As<ScrollViewer>(); s.ChangeView(null, s.ScrollableHeight, null, true); }

    async Task Size(int w, int h)
    {
        window.AppWindow.MoveAndResize(new(0, 0, w, h));
        await Task.Delay(500);
        // The frame has an invisible border. Correct for it so the visible window has the exact size.
        Native.GetWindowRect(hwnd, out var outer);
        DwmGetWindowAttribute(hwnd, 9, out var seen, 16);
        window.AppWindow.MoveAndResize(new(outer.Left - seen.Left, outer.Top - seen.Top, w + (outer.Right - outer.Left) - (seen.Right - seen.Left), h + (outer.Bottom - outer.Top) - (seen.Bottom - seen.Top)));
        await Task.Delay(700);
    }

    async Task Shot(string name, int x = 0, int y = 0, int w = 0, int h = 0)
    {
        DwmGetWindowAttribute(hwnd, 9, out var r, 16);
        if (w == 0) (w, h) = (r.Right - r.Left, r.Bottom - r.Top);
        var screen = GetDC(0);
        var dc = CreateCompatibleDC(screen);
        var info = new BITMAPINFO { Size = 40, Width = w, Height = -h, Planes = 1, Bits = 32 };
        var bmp = CreateDIBSection(dc, ref info, 0, out var bits, 0, 0);
        var old = SelectObject(dc, bmp);
        BitBlt(dc, 0, 0, w, h, screen, r.Left + x, r.Top + y, 0x00CC0020 | 0x40000000);
        var bytes = new byte[w * h * 4];
        Marshal.Copy(bits, bytes, 0, bytes.Length);
        SelectObject(dc, old);
        DeleteObject(bmp);
        DeleteDC(dc);
        ReleaseDC(0, screen);
        using var file = File.Create(Path.Combine(folder, name + ".png"));
        using var stream = file.AsRandomAccessStream();
        var encoder = await BitmapEncoder.CreateAsync(BitmapEncoder.PngEncoderId, stream);
        encoder.SetPixelData(BitmapPixelFormat.Bgra8, BitmapAlphaMode.Ignore, (uint)w, (uint)h, 96, 96, bytes);
        await encoder.FlushAsync();
    }
}

static class Cast { public static T As<T>(this object o) => (T)o; }
#endif
