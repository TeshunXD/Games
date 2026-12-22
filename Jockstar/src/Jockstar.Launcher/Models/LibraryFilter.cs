using Jockstar.Core;

namespace Jockstar.Launcher;

/// <summary>The filters above the sidebar list. The grid view follows the same ones.</summary>
public static class LibraryFilter
{
    public static string Search { get; set; } = "";
    public static string Show { get; set; } = "all"; // all | installed | notInstalled | favorites | updates
    public static bool Recent { get; set; }
    public static bool InstalledOnly { get; set; }
    public static HashSet<string> Genres { get; } = [];
    public static HashSet<string> Inputs { get; } = [];
    public static bool CloudOnly { get; set; }
    public static bool UnplayedOnly { get; set; }

    public static event Action? Changed;
    public static void Raise() => Changed?.Invoke();

    public static int AdvancedCount => Genres.Count + Inputs.Count + (CloudOnly ? 1 : 0) + (UnplayedOnly ? 1 : 0);
    public static void ClearAdvanced() { Genres.Clear(); Inputs.Clear(); CloudOnly = UnplayedOnly = false; }

    public static bool Match(GameVm g) =>
        g.Owned
        && (Search.Length == 0 || g.Title.Contains(Search, StringComparison.CurrentCultureIgnoreCase))
        && (!InstalledOnly || g.Installed)
        && Show switch
        {
            "installed" => g.Installed,
            "notInstalled" => !g.Installed,
            "favorites" => g.Favorite,
            "updates" => g.State == GameState.UpdateAvailable,
            _ => true
        }
        && (Genres.Count == 0 || g.Game.Genres.Any(Genres.Contains))
        && (Inputs.Count == 0 || g.Game.Input.Any(Inputs.Contains))
        && (!CloudOnly || g.Game.CloudSaves)
        && (!UnplayedOnly || g.Entry.PlaySeconds == 0);

    public static IEnumerable<GameVm> Sorted(IEnumerable<GameVm> games) => Recent
        ? games.OrderByDescending(g => g.Entry.LastPlayedAt ?? g.Entry.InstalledAt ?? DateTimeOffset.MinValue).ThenBy(g => g.Title, StringComparer.CurrentCultureIgnoreCase)
        : games.OrderBy(g => g.Title, StringComparer.CurrentCultureIgnoreCase);
}
