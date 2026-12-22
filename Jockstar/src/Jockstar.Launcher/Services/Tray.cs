using System.Runtime.InteropServices;

namespace Jockstar.Launcher;

public sealed record TrayItem(string Text, Action Run, bool Enabled = true, bool Default = false);

/// <summary>Notification area icon with a native menu. Lives as long as the window it is attached to.</summary>
sealed class Tray : IDisposable
{
    const uint Callback = 0x8001, WM_LBUTTONUP = 0x202, WM_RBUTTONUP = 0x205, NIN_BALLOONUSERCLICK = 0x405;
    readonly nint _hwnd;
    readonly Native.SubclassProc _proc;
    readonly uint _taskbarCreated = Native.RegisterWindowMessageW("TaskbarCreated");
    readonly Func<IEnumerable<TrayItem?>> _menu;
    readonly Action _open;
    Native.NOTIFYICONDATA _data;
    Action? _balloonClick;

    public Tray(nint hwnd, string iconPath, string tip, Action open, Func<IEnumerable<TrayItem?>> menu)
    {
        (_hwnd, _open, _menu) = (hwnd, open, menu);
        _proc = OnMessage;
        Native.SetWindowSubclass(hwnd, _proc, 7001, 0);
        _data = new()
        {
            cbSize = Marshal.SizeOf<Native.NOTIFYICONDATA>(), hWnd = hwnd, uID = 1, uFlags = 1 | 2 | 4, uCallbackMessage = Callback,
            hIcon = Native.LoadImageW(0, iconPath, 1, 0, 0, 0x10 | 0x40), szTip = tip, szInfo = "", szInfoTitle = ""
        };
        Native.Shell_NotifyIconW(0, ref _data);
    }

    public void Notify(string title, string text, Action? click)
    {
        _balloonClick = click;
        var d = _data;
        d.uFlags |= 0x10;
        d.szInfoTitle = title.Length > 60 ? title[..60] : title;
        d.szInfo = text.Length > 250 ? text[..250] : text;
        d.dwInfoFlags = 0x10; // no sound, the launcher icon is used
        Native.Shell_NotifyIconW(1, ref d);
    }

    nint OnMessage(nint hwnd, uint msg, nint w, nint l, nuint id, nint data)
    {
        if (msg == Callback)
        {
            var e = (uint)(l & 0xFFFF);
            if (e == WM_LBUTTONUP) _open();
            else if (e == WM_RBUTTONUP) ShowMenu();
            else if (e == NIN_BALLOONUSERCLICK) { _open(); _balloonClick?.Invoke(); }
            return 0;
        }
        if (msg == _taskbarCreated) Native.Shell_NotifyIconW(0, ref _data);
        return Native.DefSubclassProc(hwnd, msg, w, l);
    }

    void ShowMenu()
    {
        var menu = Native.CreatePopupMenu();
        var items = _menu().ToList();
        for (var i = 0; i < items.Count; i++)
        {
            if (items[i] is not { } it) { Native.AppendMenuW(menu, 0x800, 0, null); continue; }
            Native.AppendMenuW(menu, it.Enabled ? 0u : 1u, (nuint)(i + 1), it.Text);
            if (it.Default) Native.SetMenuDefaultItem(menu, (uint)(i + 1), 0);
        }
        Native.GetCursorPos(out var p);
        Native.SetForegroundWindow(_hwnd);
        var picked = Native.TrackPopupMenuEx(menu, 0x100 | 0x80, p.X, p.Y, _hwnd, 0);
        Native.PostMessageW(_hwnd, 0, 0, 0);
        Native.DestroyMenu(menu);
        if (picked > 0) items[(int)picked - 1]?.Run();
    }

    public void Dispose() => Native.Shell_NotifyIconW(2, ref _data);
}

/// <summary>Download progress on the taskbar button.</summary>
sealed class TaskbarProgress(nint hwnd)
{
    readonly Native.ITaskbarList3? _list = Create();

    static Native.ITaskbarList3? Create()
    {
        try { var l = (Native.ITaskbarList3)new Native.TaskbarList(); l.HrInit(); return l; }
        catch (COMException) { return null; }
    }

    /// <summary>value null hides the bar.</summary>
    public void Set(double? value, bool paused = false, bool error = false)
    {
        if (_list == null) return;
        try
        {
            _list.SetProgressState(hwnd, value == null ? 0 : error ? 4 : paused ? 8 : 2);
            if (value is { } v) _list.SetProgressValue(hwnd, (ulong)(v * 1000), 1000);
        }
        catch (COMException) { }
    }
}
