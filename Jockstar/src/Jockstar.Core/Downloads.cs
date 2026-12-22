using System.Collections;
using System.Diagnostics;
using System.Net;
using System.Text.Json;
using Microsoft.Extensions.Logging;
using Microsoft.Win32.SafeHandles;

namespace Jockstar.Core;

/// <summary>
/// The download queue. One package loads at a time, block by block into a staging folder. Every block is checked against the
/// signed release while it arrives, and an installed build is only replaced after the whole new package was verified.
/// </summary>
public sealed class DownloadService : IDownloadService, IDisposable
{
    /// <summary>The saved part of a queue entry.</summary>
    sealed class Job
    {
        public required string GameId { get; init; }
        public required string Title { get; set; }
        public required string BuildId { get; set; }
        public required string Version { get; set; }
        public bool IsUpdate { get; set; }
        public DownloadState State { get; set; }
        public long BytesTotal { get; set; }
        public string? Library { get; set; }
        public Envelope? Release { get; set; }
        public string? ETag { get; set; }
        /// <summary>The block that was cut off by a pause, and how many of its bytes are already on disk.</summary>
        public int PartialBlock { get; set; } = -1;
        public int PartialBytes { get; set; }
        public double Peak { get; set; }
        public string? Error { get; set; }
        /// <summary>Failed only because the server was not reachable, so it goes on by itself later.</summary>
        public bool WaitsForServer { get; set; }
        /// <summary>The player asked to load now, outside the download hours.</summary>
        public bool Now { get; set; }
        public DateTimeOffset UpdatedAt { get; set; } = DateTimeOffset.UtcNow;

        internal BitArray Blocks = new(0);
        internal long BytesDone;
        internal double Speed, DiskSpeed;
        internal TimeSpan? Remaining;
        internal CancellationTokenSource? Running;
        internal DownloadState StopAs = DownloadState.Queued;
    }

    const long SpareSpace = 64 * 1024 * 1024;
    const int ReadSize = 64 * 1024;

    readonly Db db;
    readonly ApiClient api;
    readonly Catalog catalog;
    readonly Installs installs;
    readonly Licenses licenses;
    readonly TrustStore trust;
    readonly SettingsService settings;
    readonly Activity activity;
    readonly CoreTuning tuning;
    readonly TimeProvider clock;
    readonly ILogger<DownloadService> log;

    readonly Lock gate = new();
    readonly List<Job> jobs = []; // in queue order
    readonly Queue<double> history = new();
    readonly SemaphoreSlim wake = new(0);
    readonly CancellationTokenSource closing = new();
    readonly Task loop;
    Job? current;
    long netBytes, diskBytes;
    double throttleUntil;

    public event Action? Changed;

    public DownloadService(Db db, ApiClient api, Catalog catalog, Installs installs, Licenses licenses, TrustStore trust, SettingsService settings,
        Activity activity, CoreTuning tuning, TimeProvider clock, ILogger<DownloadService> log)
    {
        (this.db, this.api, this.catalog, this.installs, this.licenses, this.trust, this.settings, this.activity, this.tuning, this.clock, this.log) =
            (db, api, catalog, installs, licenses, trust, settings, activity, tuning, clock, log);
        foreach (var (json, blocks) in db.Query("SELECT json, blocks FROM downloads ORDER BY position", r => (r.GetString(0), r.IsDBNull(1) ? [] : r.GetFieldValue<byte[]>(1))))
        {
            if (Json.Read<Job>(json) is not { } job) continue;
            job.Blocks = new BitArray(blocks);
            // The launcher was closed or crashed in the middle of this one.
            if (job.State is DownloadState.Preparing or DownloadState.Downloading or DownloadState.Verifying or DownloadState.Installing) job.State = DownloadState.Queued;
            if (job.Release != null) try { Measure(job, trust.VerifyRelease(job.Release).Package); } catch (JockstarException) { job.Release = null; }
            if (job.State == DownloadState.Completed) job.BytesDone = job.BytesTotal;
            jobs.Add(job);
        }
        api.SessionChanged += Wake;
        api.OnlineChanged += OnOnline;
        settings.Changed += OnRules;
        activity.Changed += OnRules;
        loop = Task.Run(LoopAsync);
    }

    public IReadOnlyList<DownloadItem> Items
    {
        get
        {
            lock (gate)
                return [.. jobs.OrderBy(j => j.State switch
                {
                    DownloadState.Queued => 1, DownloadState.Paused => 2, DownloadState.Failed => 3, DownloadState.Completed or DownloadState.Canceled => 4, _ => 0
                }).Select(j => new DownloadItem(j.GameId, j.BuildId, j.Title, j.Version, j.IsUpdate, j.State, Math.Min(j.BytesDone, j.BytesTotal), j.BytesTotal,
                    j.Speed, j.Peak, j.DiskSpeed, j.Remaining, j.Error, j.UpdatedAt))];
        }
    }

    public IReadOnlyList<double> SpeedHistory { get { lock (gate) return [.. history]; } }

    void Wake() => wake.Release();

    void OnOnline()
    {
        if (api.Online) RetryWaiting();
    }

    void RetryWaiting()
    {
        lock (gate)
            foreach (var j in jobs.Where(j => j is { State: DownloadState.Failed, WaitsForServer: true })) SetState(j, DownloadState.Queued);
        Wake();
    }

    /// <summary>A setting or the running game changed. Stops the active download when it may not run now.</summary>
    void OnRules()
    {
        lock (gate)
            if (current is { State: DownloadState.Preparing or DownloadState.Downloading } c && !MayRun(c)) Stop(c, DownloadState.Queued);
        Wake();
    }

    bool MayRun(Job job) => api.SignedIn && !(settings.Current.PauseDownloadsWhilePlaying && activity.GameId != null) && (job.Now || InWindow());

    bool InWindow()
    {
        if (settings.Current is not { DownloadFromHour: { } from, DownloadToHour: { } to } || from == to) return true;
        var hour = clock.GetLocalNow().Hour;
        return from < to ? hour >= from && hour < to : hour >= from || hour < to;
    }

    void SetState(Job job, DownloadState state, string? error = null)
    {
        lock (gate)
        {
            (job.State, job.Error, job.UpdatedAt) = (state, error, DateTimeOffset.UtcNow);
            if (state != DownloadState.Failed) job.WaitsForServer = false;
            if (state != DownloadState.Downloading) (job.Speed, job.DiskSpeed, job.Remaining) = (0, 0, null);
            Save(job);
        }
        Notify();
    }

    void Notify() => Changed?.Invoke();

    void Save(Job job)
    {
        lock (gate)
        {
            if (!jobs.Contains(job)) return;
            var blocks = new byte[(job.Blocks.Count + 7) / 8];
            job.Blocks.CopyTo(blocks, 0);
            db.Exec("INSERT INTO downloads VALUES (?1, ?2, ?3, ?4) ON CONFLICT (gameId) DO UPDATE SET position = ?2, json = ?3, blocks = ?4", job.GameId, jobs.IndexOf(job), Json.Write(job), blocks);
        }
    }

    Job? Find(string gameId) => jobs.FirstOrDefault(j => j.GameId == gameId);
    static bool IsActive(Job j) => j.State is DownloadState.Preparing or DownloadState.Downloading or DownloadState.Verifying or DownloadState.Installing;

    public Task EnqueueAsync(string gameId, string? libraryFolder = null, CancellationToken ct = default)
    {
        var game = catalog.Find(gameId) ?? throw new JockstarException("not_found", "This game is not available.");
        var install = installs.Find(gameId);
        if (game.Latest == null && install == null) throw new JockstarException("not_released", "This game is not out yet.");
        lock (gate)
        {
            if (Find(gameId) is { } old)
            {
                if (IsActive(old) || old.State == DownloadState.Queued) return Task.CompletedTask;
                if (old.State != DownloadState.Completed)
                {
                    Resume(gameId);
                    return Task.CompletedTask;
                }
                jobs.Remove(old);
            }
            var job = new Job
            {
                GameId = gameId, Title = game.Title, BuildId = game.Latest?.BuildId ?? install!.BuildId, Version = game.Latest?.Version ?? install!.Release.Version,
                IsUpdate = install != null, BytesTotal = game.Latest?.Size ?? install!.Release.Package.Size, Library = libraryFolder, State = DownloadState.Queued
            };
            jobs.Add(job);
            foreach (var j in jobs) Save(j);
        }
        Notify();
        Wake();
        return Task.CompletedTask;
    }

    void Stop(Job job, DownloadState state)
    {
        job.StopAs = state;
        _ = job.Running?.CancelAsync(); // not Cancel, which would run the download's own cleanup on this thread, inside the lock
    }

    public void Pause(string gameId)
    {
        lock (gate)
        {
            if (Find(gameId) is not { } job) return;
            if (job == current) Stop(job, DownloadState.Paused);
            else if (job.State == DownloadState.Queued) SetState(job, DownloadState.Paused);
        }
    }

    public void Resume(string gameId)
    {
        lock (gate)
        {
            if (Find(gameId) is not { } job) return;
            job.Now = true;
            if (job == current) job.StopAs = DownloadState.Queued; // resumed before the pause was finished
            else if (job.State is DownloadState.Paused or DownloadState.Failed or DownloadState.Queued) SetState(job, DownloadState.Queued);
        }
        Wake();
    }

    public void Cancel(string gameId) => CancelAndWaitAsync(gameId, default).Forget(log);

    internal async Task CancelAndWaitAsync(string gameId, CancellationToken ct)
    {
        while (true)
        {
            lock (gate)
            {
                if (Find(gameId) is not { } job) return;
                if (job != current)
                {
                    Drop(job);
                    break;
                }
                Stop(job, DownloadState.Canceled);
            }
            await Task.Delay(20, ct);
        }
        Notify();
    }

    void Drop(Job job)
    {
        jobs.Remove(job);
        db.Exec("DELETE FROM downloads WHERE gameId = ?1", job.GameId);
        if (job.State == DownloadState.Completed) return;
        try { Disk.DeleteFolder(Staging(job)); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { log.LogWarning("Staging files were left behind: {Message}", e.Message); }
    }

    public void MoveToTop(string gameId)
    {
        lock (gate)
        {
            if (Find(gameId) is not { } job || job == current) return;
            jobs.Remove(job);
            jobs.Insert(0, job);
            foreach (var j in jobs) Save(j);
            if (job.State != DownloadState.Queued) SetState(job, DownloadState.Queued);
            if (current is { State: DownloadState.Preparing or DownloadState.Downloading } c) Stop(c, DownloadState.Queued);
        }
        Notify();
        Wake();
    }

    public void ClearCompleted()
    {
        lock (gate)
            foreach (var j in jobs.Where(j => j.State == DownloadState.Completed).ToList()) Drop(j);
        Notify();
    }

    string Library(Job job) => installs.Find(job.GameId) is { } i ? Path.GetDirectoryName(i.Folder)! : job.Library ?? settings.Current.LibraryFolders[0];
    string Staging(Job job) => Path.Combine(Library(job), ".staging", $"{job.GameId}-{job.BuildId}");

    /// <summary>Folders below .staging that a queue entry still needs.</summary>
    internal HashSet<string> StagingInUse() { lock (gate) return [.. jobs.Where(j => j.State != DownloadState.Completed).Select(Staging)]; }

    async Task LoopAsync()
    {
        while (!closing.IsCancellationRequested)
        {
            Job? job;
            CancellationTokenSource? stop = null;
            lock (gate)
            {
                job = current = jobs.FirstOrDefault(j => j.State == DownloadState.Queued && MayRun(j));
                if (job != null)
                {
                    job.StopAs = DownloadState.Queued;
                    job.Running = stop = CancellationTokenSource.CreateLinkedTokenSource(closing.Token);
                }
            }
            if (job == null)
            {
                bool queued, failed;
                lock (gate) (queued, failed) = (jobs.Any(j => j.State == DownloadState.Queued), jobs.Any(j => j.WaitsForServer));
                // Two things change without an event: the download hours, and a file host that works again.
                var limit = queued ? TimeSpan.FromSeconds(20) : failed ? tuning.RetryMax * 5 : Timeout.InfiniteTimeSpan;
                try { if (!await wake.WaitAsync(limit, closing.Token) && failed) RetryWaiting(); }
                catch (OperationCanceledException) { return; }
                while (wake.Wait(0)) { }
                continue;
            }

            using var sampler = new Timer(_ => Sample(job), null, 1000, 1000);
            lock (gate) (sampleClock, lastSample) = (Stopwatch.StartNew(), default);
            (DownloadState State, string? Error) result;
            try
            {
                await ProcessAsync(job, stop!.Token);
                result = (DownloadState.Completed, null);
            }
            catch (OperationCanceledException) when (stop!.IsCancellationRequested) { result = (job.StopAs, null); }
            catch (JockstarException e)
            {
                log.LogWarning("Download of {Game} failed: {Code} {Message}", job.GameId, e.Code, e.Message);
                job.WaitsForServer = IsTransient(e);
                result = (DownloadState.Failed, e.Message);
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException)
            {
                log.LogError(e, "Download of {Game} failed", job.GameId);
                var full = (e.HResult & 0xFFFF) is 0x70 or 0x27;
                result = (DownloadState.Failed, full ? "The drive is full." : "The game files could not be written. Check the drive and its free space.");
            }
            catch (Exception e)
            {
                log.LogError(e, "Download of {Game} failed", job.GameId);
                result = (DownloadState.Failed, "Something went wrong with this download. Try again.");
            }

            lock (gate)
            {
                current = null;
                job.Running = null;
                stop!.Dispose();
                if (result.State == DownloadState.Canceled) Drop(job);
                else
                {
                    if (result.State == DownloadState.Completed) (job.Release, job.Blocks, job.PartialBlock, job.Now) = (null, new(0), -1, false);
                    SetState(job, result.State, result.Error);
                }
            }
            Notify();
        }
    }

    // ---- measured speed ----
    Stopwatch sampleClock = Stopwatch.StartNew();
    TimeSpan lastSample;

    void Sample(Job job)
    {
        lock (gate)
        {
            if (job != current) return;
            var now = sampleClock.Elapsed;
            var seconds = Math.Max(0.1, (now - lastSample).TotalSeconds);
            lastSample = now;
            var net = Interlocked.Exchange(ref netBytes, 0) / seconds;
            history.Enqueue(net);
            while (history.Count > 120) history.Dequeue();
            if (job.State != DownloadState.Downloading) return;
            job.Speed = net;
            job.DiskSpeed = Interlocked.Exchange(ref diskBytes, 0) / seconds;
            job.Peak = Math.Max(job.Peak, net);
            var average = history.TakeLast(8).Average();
            job.Remaining = average > 1024 ? TimeSpan.FromSeconds(Math.Min(864_000, (job.BytesTotal - job.BytesDone) / average)) : null;
        }
        Notify();
    }

    static bool IsTransient(Exception e) => e is HttpRequestException or JockstarException { Code: "offline" } or JockstarException { InnerException: ApiFailure { Transient: true } };

    /// <summary>Repeats work that failed because of the network. The wait doubles each time.</summary>
    async Task<T> RetryAsync<T>(Job job, Func<Task<T>> work, CancellationToken ct)
    {
        for (var attempt = 1; ; attempt++)
            try { return await work(); }
            catch (Exception e) when (IsTransient(e))
            {
                if (attempt > tuning.MaxRetries) throw e as JockstarException ?? Failures.Offline(e);
                await BackoffAsync(job, attempt, e, ct);
            }
    }

    async Task BackoffAsync(Job job, int attempt, Exception e, CancellationToken ct)
    {
        var wait = tuning.RetryBase * Math.Pow(2, attempt - 1) * (0.75 + Random.Shared.NextDouble() / 2);
        if (e.InnerException is ApiFailure { RetryAfter: { } asked } && asked > wait) wait = asked;
        if (wait > tuning.RetryMax) wait = tuning.RetryMax;
        log.LogInformation("Download of {Game}: {Message} Next try in {Seconds:0.0} s.", job.GameId, e.Message, wait.TotalSeconds);
        lock (gate) job.Error = "The connection was lost. Trying again.";
        Notify();
        await Task.Delay(wait, ct);
        lock (gate) job.Error = null;
    }

    internal async Task<(Envelope Envelope, ReleasePayload Payload)> LatestReleaseAsync(string gameId, string channel, CancellationToken ct)
    {
        // The first entry is the current build of the channel. An older one after it must not be taken instead.
        var envelope = (await api.GetAsync<Page<Envelope>>($"games/{gameId}/releases?channel={Uri.EscapeDataString(channel)}", ct)).Items?.FirstOrDefault()
            ?? throw new JockstarException("no_release", "There is no version of this game on that channel.");
        var release = trust.VerifyRelease(envelope);
        if (release.GameId != gameId) throw new JockstarException("bad_signature", "The server sent a release of another game.");
        return (envelope, release);
    }

    void Measure(Job job, PackageInfo package)
    {
        if (job.Blocks.Count < package.Blocks.Count || job.Blocks.Count >= package.Blocks.Count + 8) job.Blocks = new BitArray(package.Blocks.Count);
        job.Blocks.Length = package.Blocks.Count;
        job.BytesTotal = package.Size;
        long done = job.PartialBlock >= 0 ? job.PartialBytes : 0;
        for (var i = 0; i < package.Blocks.Count; i++) if (job.Blocks[i]) done += package.BlockLength(i);
        job.BytesDone = done;
    }

    async Task ProcessAsync(Job job, CancellationToken ct)
    {
        SetState(job, DownloadState.Preparing);
        var channel = db.One("SELECT channel FROM library WHERE gameId = ?1", r => r.Str(0), job.GameId) ?? api.Channel;
        var (envelope, release) = await RetryAsync(job, () => LatestReleaseAsync(job.GameId, channel, ct), ct);
        if (catalog.Find(job.GameId) is { Owned: false, Free: true })
        {
            await RetryAsync(job, async () => { await api.SendAsync(HttpMethod.Post, $"games/{job.GameId}/claim", null, ct); return 0; }, ct);
            catalog.SetOwned(job.GameId);
        }

        var install = installs.Find(job.GameId);
        var repair = install?.BuildId == release.BuildId;
        if (repair && (await Installs.FindBadBlocksAsync(install!.PackagePath, release.Package, null, ct)).Count == 0)
        {
            installs.SetNeedsRepair(job.GameId, false);
            (job.BuildId, job.Version, job.BytesTotal, job.BytesDone) = (release.BuildId, release.Version, release.Package.Size, release.Package.Size);
            return;
        }

        if (job.Release == null || job.BuildId != release.BuildId)
        {
            Disk.DeleteFolder(Staging(job));
            (job.Blocks, job.PartialBlock, job.PartialBytes, job.ETag) = (new(0), -1, 0, null);
        }
        lock (gate)
        {
            (job.Release, job.BuildId, job.Version, job.IsUpdate) = (envelope, release.BuildId, release.Version, install != null && !repair);
            Measure(job, release.Package);
        }

        var staging = Staging(job);
        var path = Path.Combine(staging, Installs.Package);
        Directory.CreateDirectory(staging);
        var present = File.Exists(path) ? new FileInfo(path).Length : 0;
        if (present == 0) (job.Blocks, job.PartialBlock) = (new(release.Package.Blocks.Count), -1);
        var missing = release.Package.Size - present;
        if (missing > 0 && tuning.FreeSpace(staging) < missing + SpareSpace)
            throw new JockstarException("disk_full", $"There is not enough free space. This game needs {(missing + SpareSpace) / 1048576.0:0} MB on that drive.");
        if (repair && present == 0) await SeedAsync(job, install!, release.Package, path, ct);
        Measure(job, release.Package);
        Save(job);

        for (var round = 1; ; round++)
        {
            SetState(job, DownloadState.Downloading);
            await FetchAsync(job, release, path, ct);
            SetState(job, DownloadState.Verifying);
            // Read back from the drive: this also finds blocks that were lost in a power cut after they were counted.
            var bad = await Installs.FindBadBlocksAsync(path, release.Package, null, ct);
            if (bad.Count == 0) break;
            if (round == 3) throw new JockstarException("bad_disk", "The drive does not keep the game files correctly. Try another library folder.");
            foreach (var i in bad) job.Blocks[i] = false;
            Measure(job, release.Package);
        }
        try
        {
            if (!Hex.Same(await Hex.Sha256FileAsync(path, ct), release.Package.Sha256)) throw new JockstarException("package_damaged", "The game package does not match its release.");
            var license = await RetryAsync(job, () => licenses.GetAsync(job.GameId, release.BuildId, ct), ct);
            await Task.Run(() =>
            {
                using var reader = JgameReader.Open(path, license.ContentKey);
                var h = reader.Header;
                if (h.GameId != release.GameId || h.BuildId != release.BuildId || h.Version != release.Version || h.KeyId != license.Payload.KeyId)
                    throw new JockstarException("package_wrong_release", "The game package belongs to another release.");
                reader.VerifyAll(null, ct);
            }, ct);
        }
        catch (JockstarException e) when (e.Code.StartsWith("package_"))
        {
            // Every block is as signed, so loading the same file again cannot help.
            Disk.DeleteFolder(staging);
            job.Release = null;
            throw;
        }

        SetState(job, DownloadState.Installing);
        while (activity.GameId == job.GameId) await Task.Delay(500, ct);
        await installs.Mutation.WaitAsync(ct);
        try
        {
            var releasePath = Path.Combine(staging, Installs.Release);
            Disk.WriteAtomic(releasePath, JsonSerializer.SerializeToUtf8Bytes(envelope, Json.Options));
            installs.Activate(job.GameId, Path.Combine(Library(job), job.GameId), path, releasePath, keepPrevious: install is { NeedsRepair: false } && !repair);
            db.Exec("UPDATE library SET heldBuild = NULL WHERE gameId = ?1", job.GameId);
        }
        finally { installs.Mutation.Release(); }
        try { Disk.DeleteFolder(staging); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { log.LogWarning("Staging files were left behind: {Message}", e.Message); }
        log.LogInformation("Installed {Game} {Version}", job.GameId, release.Version);
    }

    /// <summary>A repair starts with the good blocks of the installed package, so only the bad ones are loaded.</summary>
    async Task SeedAsync(Job job, Install install, PackageInfo package, string path, CancellationToken ct)
    {
        if (!File.Exists(install.PackagePath)) return;
        using var from = File.OpenHandle(install.PackagePath, FileMode.Open, FileAccess.Read, FileShare.Read, FileOptions.Asynchronous);
        using var to = File.OpenHandle(path, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.Read, FileOptions.Asynchronous);
        RandomAccess.SetLength(to, package.Size);
        var buffer = new byte[Math.Min(package.BlockSize, package.Size)];
        for (var i = 0; i < package.Blocks.Count; i++)
        {
            var block = buffer.AsMemory(0, package.BlockLength(i));
            var offset = (long)i * package.BlockSize;
            if (await ReadFullAsync(from, block, offset, ct) != block.Length || !Hex.Same(Hex.Sha256(block.Span), package.Blocks[i])) continue;
            await RandomAccess.WriteAsync(to, block, offset, ct);
            job.Blocks[i] = true;
        }
    }

    static async Task<int> ReadFullAsync(SafeFileHandle file, Memory<byte> buffer, long offset, CancellationToken ct)
    {
        var done = 0;
        for (int n; done < buffer.Length && (n = await RandomAccess.ReadAsync(file, buffer[done..], offset + done, ct)) > 0;) done += n;
        return done;
    }

    async Task FetchAsync(Job job, ReleasePayload release, string path, CancellationToken ct)
    {
        var package = release.Package;
        var url = new Uri(api.Server, $"v1/games/{job.GameId}/builds/{release.BuildId}/package");
        using var file = File.OpenHandle(path, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.Read, FileOptions.Asynchronous);
        if (RandomAccess.GetLength(file) != package.Size) RandomAccess.SetLength(file, package.Size);
        var buffer = new byte[Math.Min(package.BlockSize, package.Size)];
        var rejected = new Dictionary<int, int>();
        // The block being filled, and how much of it is in the buffer.
        var (at, filled) = (-1, 0);
        if (job.PartialBlock >= 0 && job.PartialBlock < package.Blocks.Count && !job.Blocks[job.PartialBlock] && job.PartialBytes < package.BlockLength(job.PartialBlock)
            && await ReadFullAsync(file, buffer.AsMemory(0, job.PartialBytes), (long)job.PartialBlock * package.BlockSize, ct) == job.PartialBytes)
            (at, filled) = (job.PartialBlock, job.PartialBytes);
        job.PartialBlock = -1;
        if (at < 0) Measure(job, package);

        var failures = 0;
        try
        {
            while (true)
            {
                var first = at >= 0 && filled > 0 && !job.Blocks[at] ? at : NextMissing(job.Blocks, 0);
                if (first < 0) return;
                if (first != at) (at, filled) = (first, 0);
                var end = first + 1;
                while (end < job.Blocks.Count && !job.Blocks[end]) end++;
                var before = job.BytesDone;
                try
                {
                    await StreamAsync((long)first * package.BlockSize + filled, Math.Min(package.Size, (long)end * package.BlockSize));
                    failures = 0;
                }
                catch (Exception e) when (IsTransient(e))
                {
                    failures = job.BytesDone > before ? 1 : failures + 1;
                    if (failures > tuning.MaxRetries) throw e as JockstarException ?? Failures.Offline(e);
                    await BackoffAsync(job, failures, e, ct);
                }
            }
        }
        finally
        {
            if (filled > 0)
            {
                // No cancellation here: a pause should keep what already arrived.
                await RandomAccess.WriteAsync(file, buffer.AsMemory(0, filled), (long)at * package.BlockSize, CancellationToken.None);
                (job.PartialBlock, job.PartialBytes) = (at, filled);
            }
            Save(job);
        }

        async Task StreamAsync(long start, long stop)
        {
            using var stall = CancellationTokenSource.CreateLinkedTokenSource(ct);
            stall.CancelAfter(TimeSpan.FromSeconds(40));
            try
            {
                using var response = await api.OpenFileAsync(url, start, stop < package.Size ? stop - 1 : null, job.ETag, authorize: true, stall.Token);
                long position = 0; // a server without range support answers 200 with the whole file
                if (response.StatusCode == HttpStatusCode.PartialContent)
                {
                    position = response.Content.Headers.ContentRange?.From ?? -1;
                    if (position != start) throw new HttpRequestException("The server sent another part of the file than asked for.");
                }
                job.ETag = response.Headers.ETag?.ToString();
                await using var body = await response.Content.ReadAsStreamAsync(stall.Token);
                var piece = new byte[ReadSize];
                while (position < stop)
                {
                    stall.CancelAfter(TimeSpan.FromSeconds(40));
                    var limit = settings.Current.BandwidthLimitKBps * 1024L;
                    var n = await ReadAsync(body, piece.AsMemory(0, limit > 0 ? (int)Math.Clamp(limit / 8, 1024, ReadSize) : ReadSize), stall.Token);
                    if (n == 0) throw new HttpRequestException("The connection ended too early.");
                    Interlocked.Add(ref netBytes, n);
                    await StoreAsync(piece.AsMemory(0, n), position, start);
                    position += n;
                    stall.CancelAfter(Timeout.InfiniteTimeSpan);
                    await ThrottleAsync(n, limit);
                }
            }
            catch (OperationCanceledException e) when (!ct.IsCancellationRequested) { throw new HttpRequestException("The server stopped answering.", e); }
        }

        async Task StoreAsync(ReadOnlyMemory<byte> data, long position, long start)
        {
            while (data.Length > 0)
            {
                var block = (int)(position / package.BlockSize);
                if (block >= package.Blocks.Count) return;
                var offset = (int)(position % package.BlockSize);
                var part = data[..Math.Min(data.Length, package.BlockLength(block) - offset)];
                if (part.Length == 0) return;
                data = data[part.Length..];
                position += part.Length;
                if (position <= start || job.Blocks[block]) continue;
                if (position - part.Length < start)
                {
                    var skip = (int)(start - (position - part.Length));
                    (part, offset) = (part[skip..], offset + skip);
                }
                if (offset == 0) (at, filled) = (block, 0);
                part.CopyTo(buffer.AsMemory(offset));
                filled = offset + part.Length;
                lock (gate) job.BytesDone += part.Length;
                if (filled < package.BlockLength(block)) continue;

                var length = filled;
                filled = 0;
                if (Hex.Same(Hex.Sha256(buffer.AsSpan(0, length)), package.Blocks[block]))
                {
                    await RandomAccess.WriteAsync(file, buffer.AsMemory(0, length), (long)block * package.BlockSize, ct);
                    Interlocked.Add(ref diskBytes, length);
                    job.Blocks[block] = true;
                    Save(job);
                    continue;
                }
                lock (gate) job.BytesDone -= length;
                rejected[block] = rejected.GetValueOrDefault(block) + 1;
                log.LogWarning("Block {Block} of {Game} arrived damaged and will be loaded again", block, job.GameId);
                if (rejected[block] >= 4) throw new JockstarException("bad_block", "The server keeps sending damaged data for this game. Try again later.");
            }
        }
    }

    static int NextMissing(BitArray blocks, int from)
    {
        for (var i = from; i < blocks.Count; i++) if (!blocks[i]) return i;
        return -1;
    }

    /// <summary>Tells network errors apart from drive errors, which are both IOException.</summary>
    static async Task<int> ReadAsync(Stream body, Memory<byte> buffer, CancellationToken ct)
    {
        try { return await body.ReadAsync(buffer, ct); }
        catch (IOException e) { throw new HttpRequestException("The connection was lost.", e); }
    }

    async Task ThrottleAsync(int bytes, long limit)
    {
        if (limit <= 0) return;
        var now = Stopwatch.GetTimestamp() * 1000.0 / Stopwatch.Frequency;
        throttleUntil = Math.Max(throttleUntil, now) + bytes * 1000.0 / limit;
        if (throttleUntil - now > 15 && current?.Running is { } running) await Task.Delay(TimeSpan.FromMilliseconds(Math.Min(throttleUntil - now, 5000)), running.Token);
    }

    public void Dispose()
    {
        api.SessionChanged -= Wake;
        api.OnlineChanged -= OnOnline;
        settings.Changed -= OnRules;
        activity.Changed -= OnRules;
        closing.Cancel();
        loop.Wait(TimeSpan.FromSeconds(5));
    }
}
