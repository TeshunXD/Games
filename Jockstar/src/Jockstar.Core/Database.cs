using System.Text.Json;
using Microsoft.Data.Sqlite;

namespace Jockstar.Core;

/// <summary>jockstar.db in WAL mode. The launcher and the player both use it, each call with its own pooled connection.</summary>
public sealed class Db
{
    static readonly string[] Migrations =
    [
        """
        CREATE TABLE kv (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
        CREATE TABLE games (id TEXT PRIMARY KEY, position INTEGER NOT NULL, listed INTEGER NOT NULL, json TEXT NOT NULL) WITHOUT ROWID;
        CREATE TABLE library (gameId TEXT PRIMARY KEY, favorite INTEGER NOT NULL DEFAULT 0, channel TEXT, options TEXT, latest TEXT, heldBuild TEXT) WITHOUT ROWID;
        CREATE TABLE collections (name TEXT PRIMARY KEY COLLATE NOCASE) WITHOUT ROWID;
        CREATE TABLE collection_games (name TEXT NOT NULL COLLATE NOCASE REFERENCES collections(name) ON DELETE CASCADE, gameId TEXT NOT NULL, PRIMARY KEY (name, gameId)) WITHOUT ROWID;
        CREATE TABLE installs (gameId TEXT PRIMARY KEY, folder TEXT NOT NULL, needsRepair INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID;
        CREATE TABLE downloads (gameId TEXT PRIMARY KEY, position INTEGER NOT NULL, json TEXT NOT NULL, blocks BLOB) WITHOUT ROWID;
        CREATE TABLE licenses (userId TEXT NOT NULL, gameId TEXT NOT NULL, buildId TEXT NOT NULL, license TEXT NOT NULL, contentKey BLOB NOT NULL, PRIMARY KEY (userId, buildId)) WITHOUT ROWID;
        CREATE TABLE achievements (userId TEXT NOT NULL, gameId TEXT NOT NULL, id TEXT NOT NULL, progress INTEGER NOT NULL, unlockedAt TEXT, dirty INTEGER NOT NULL, PRIMARY KEY (userId, gameId, id)) WITHOUT ROWID;
        CREATE TABLE play_sessions (id TEXT PRIMARY KEY, userId TEXT NOT NULL, gameId TEXT NOT NULL, startedAt TEXT NOT NULL, endedAt TEXT NOT NULL, seconds INTEGER NOT NULL, pid INTEGER, synced INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID;
        CREATE TABLE playtime (userId TEXT NOT NULL, gameId TEXT NOT NULL, seconds INTEGER NOT NULL, lastPlayedAt TEXT, PRIMARY KEY (userId, gameId)) WITHOUT ROWID;
        CREATE TABLE saves (userId TEXT NOT NULL, gameId TEXT NOT NULL, data BLOB NOT NULL, sha256 TEXT NOT NULL, modifiedAt TEXT NOT NULL,
            baseVersion INTEGER NOT NULL DEFAULT 0, baseSha TEXT, lastSyncAt TEXT, cloud TEXT, conflict INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (userId, gameId));
        CREATE TABLE news_read (id TEXT PRIMARY KEY) WITHOUT ROWID;
        """
    ];

    readonly string connectionString;

    public Db(string path)
    {
        connectionString = new SqliteConnectionStringBuilder { DataSource = path, ForeignKeys = true, DefaultTimeout = 15 }.ToString();
        using var c = Open();
        Command(c, "PRAGMA journal_mode = WAL").ExecuteNonQuery();
        using var tx = c.BeginTransaction(deferred: false); // the launcher and the player can start at the same time
        var version = Convert.ToInt32(Command(c, "PRAGMA user_version").ExecuteScalar());
        if (version > Migrations.Length) throw new JockstarException("newer_data", "Your Jockstar data was made by a newer version. Update the launcher to continue.");
        for (; version < Migrations.Length; version++)
        {
            Command(c, Migrations[version]).ExecuteNonQuery();
            Command(c, $"PRAGMA user_version = {version + 1}").ExecuteNonQuery();
        }
        tx.Commit();
    }

    public SqliteConnection Open()
    {
        var c = new SqliteConnection(connectionString);
        c.Open();
        return c;
    }

    public static SqliteCommand Command(SqliteConnection c, string sql, params ReadOnlySpan<object?> args)
    {
        var cmd = c.CreateCommand();
        cmd.CommandText = sql;
        for (var i = 0; i < args.Length; i++) cmd.Parameters.AddWithValue("?" + (i + 1), args[i] switch
        {
            null => DBNull.Value,
            DateTimeOffset t => Text(t),
            var v => v
        });
        return cmd;
    }

    public int Exec(string sql, params ReadOnlySpan<object?> args)
    {
        using var c = Open();
        return Command(c, sql, args).ExecuteNonQuery();
    }

    public List<T> Query<T>(string sql, Func<SqliteDataReader, T> map, params ReadOnlySpan<object?> args)
    {
        using var c = Open();
        using var r = Command(c, sql, args).ExecuteReader();
        var list = new List<T>();
        while (r.Read()) list.Add(map(r));
        return list;
    }

    public T? One<T>(string sql, Func<SqliteDataReader, T> map, params ReadOnlySpan<object?> args) => Query(sql, map, args).FirstOrDefault();

    /// <summary>Runs the work under a write lock, so reads inside it cannot go stale before the write.</summary>
    public T Write<T>(Func<SqliteConnection, T> work)
    {
        using var c = Open();
        using var tx = c.BeginTransaction(deferred: false);
        var result = work(c);
        tx.Commit();
        return result;
    }

    public void Write(Action<SqliteConnection> work) => Write(c => { work(c); return 0; });

    public string? Get(string key) => One("SELECT value FROM kv WHERE key = ?1", r => r.GetString(0), key);
    public void Set(string key, string? value)
    {
        if (value == null) Exec("DELETE FROM kv WHERE key = ?1", key);
        else Exec("INSERT INTO kv VALUES (?1, ?2) ON CONFLICT (key) DO UPDATE SET value = ?2", key, value);
    }

    /// <summary>Reads a stored value. A damaged one counts as missing.</summary>
    public T? GetJson<T>(string key)
    {
        try { return Get(key) is { } text ? Json.Read<T>(text) : default; }
        catch (JsonException) { return default; }
    }
    public void SetJson<T>(string key, T? value) => Set(key, value == null ? null : Json.Write(value));

    public static string Text(DateTimeOffset t) => t.UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'");
}

static class ReaderExtensions
{
    public static string? Str(this SqliteDataReader r, int i) => r.IsDBNull(i) ? null : r.GetString(i);
    public static DateTimeOffset Time(this SqliteDataReader r, int i) => DateTimeOffset.Parse(r.GetString(i), System.Globalization.CultureInfo.InvariantCulture);
    public static DateTimeOffset? TimeOrNull(this SqliteDataReader r, int i) => r.IsDBNull(i) ? null : r.Time(i);
}
