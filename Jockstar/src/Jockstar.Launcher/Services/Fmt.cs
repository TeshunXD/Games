using System.Globalization;

namespace Jockstar.Launcher;

public static class Fmt
{
    static readonly CultureInfo C = CultureInfo.InvariantCulture;

    public static string Size(long bytes) => bytes switch
    {
        < 1024 => bytes + " B",
        < 1024 * 1024 => (bytes / 1024d).ToString("0", C) + " KB",
        < 1024L * 1024 * 1024 => (bytes / 1048576d).ToString(bytes < 100 * 1048576 ? "0.0" : "0", C) + " MB",
        _ => (bytes / 1073741824d).ToString("0.00", C) + " GB"
    };

    public static string Speed(double bytesPerSecond) => bytesPerSecond <= 0 ? "0 KB/s" : bytesPerSecond < 1048576
        ? (bytesPerSecond / 1024).ToString("0", C) + " KB/s" : (bytesPerSecond / 1048576).ToString("0.0", C) + " MB/s";

    public static string Hours(long seconds) => seconds switch
    {
        <= 0 => "0 minutes",
        < 60 => "Under a minute",
        < 3600 => Count((int)(seconds / 60), "minute"),
        _ => (seconds / 3600d).ToString(seconds < 360000 ? "#,0.0" : "#,0", C) + " hours"
    };

    public static string HoursShort(long seconds) => seconds < 60 ? "0 min" : seconds < 3600 ? seconds / 60 + " min" : (seconds / 3600d).ToString("#,0.0", C) + " h";

    public static string Day(DateTimeOffset? t)
    {
        if (t is not { } v) return "Never";
        var days = (DateTime.Now.Date - v.LocalDateTime.Date).Days;
        return days switch
        {
            <= 0 => "Today", 1 => "Yesterday", < 7 => days + " days ago", < 14 => "Last week",
            < 31 => days / 7 + " weeks ago", _ => Date(v)
        };
    }

    /// <summary>Shelf heading for recent games.</summary>
    public static string Bucket(DateTimeOffset? t)
    {
        if (t is not { } v) return "Not played yet";
        var days = (DateTime.Now.Date - v.LocalDateTime.Date).Days;
        return days <= 0 ? "Today" : days == 1 ? "Yesterday" : days < 7 ? "This week" : days < 14 ? "Last week" : days < 31 ? "This month" : "Earlier";
    }

    public static string Date(DateTimeOffset? t) => t?.LocalDateTime.ToString("d MMM yyyy", C) ?? "";
    public static string DateTime_(DateTimeOffset? t) => t?.LocalDateTime.ToString("d MMM yyyy, HH:mm", C) ?? "";
    public static string Time(DateTimeOffset t) => t.LocalDateTime.Date == DateTime.Now.Date ? t.LocalDateTime.ToString("HH:mm", C) : t.LocalDateTime.ToString("d MMM, HH:mm", C);

    public static string Ago(DateTimeOffset? t)
    {
        if (t is not { } v) return "Never";
        var s = DateTimeOffset.UtcNow - v;
        return s.TotalMinutes < 1 ? "Just now" : s.TotalHours < 1 ? Count((int)s.TotalMinutes, "minute") + " ago" : s.TotalDays < 1 ? Count((int)s.TotalHours, "hour") + " ago" : Day(t);
    }

    public static string Eta(TimeSpan? t) => t is not { } v ? "" : v.TotalSeconds < 60 ? $"{Math.Max(1, (int)v.TotalSeconds)} s left"
        : v.TotalHours < 1 ? $"{(int)v.TotalMinutes} min left" : $"{(int)v.TotalHours} h {v.Minutes} min left";

    public static string Percent(double v) => v.ToString("0.#", C) + "%";
    public static string Count(int n, string word) => n.ToString("#,0", C) + " " + word + (n == 1 ? "" : "s");
    public static string Number(long n) => n.ToString("#,0", C);
}
