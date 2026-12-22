namespace Jockstar.Launcher;

/// <summary>Moves between pages. A route is "library", "game:grand-seas", "profile:name", and so on.</summary>
public static class Nav
{
    static readonly List<string> Stack = [];
    static int _at = -1;

    public static string Current => _at >= 0 ? Stack[_at] : "";
    public static bool CanBack => _at > 0;
    public static bool CanForward => _at < Stack.Count - 1;
    /// <summary>Route and whether the move goes back.</summary>
    public static event Action<string, bool>? Moved;

    public static void To(string route)
    {
        if (route == Current) return;
        Stack.RemoveRange(_at + 1, Stack.Count - _at - 1);
        Stack.Add(route);
        if (Stack.Count > 60) Stack.RemoveAt(0);
        _at = Stack.Count - 1;
        Moved?.Invoke(route, false);
    }

    public static void Back() { if (CanBack) { _at--; Moved?.Invoke(Current, true); } }
    public static void Forward() { if (CanForward) { _at++; Moved?.Invoke(Current, false); } }
    public static void Reset() { Stack.Clear(); _at = -1; }

    public static void Game(string id) => To("game:" + id);
    public static void Achievements(string id) => To("achievements:" + id);
    public static void Profile(string? username = null) => To(username == null || username == Svc.Account.Current?.Username ? "profile" : "profile:" + username);

    /// <summary>The part after the colon, or null.</summary>
    public static string? Arg(string route) => route.IndexOf(':') is >= 0 and var i ? route[(i + 1)..] : null;
}
