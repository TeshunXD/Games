using System.Diagnostics;
using Jockstar.Core;

namespace Jockstar.Updater;

static class Program
{
    [STAThread]
    static int Main(string[] args)
    {
        ApplicationConfiguration.Initialize();
        if (args is not ["--job", { Length: > 0 } jobFile])
        {
            MessageBox.Show("This program is started by the Jockstar Launcher when there is an update.", "Jockstar Updater", MessageBoxButtons.OK, MessageBoxIcon.Information);
            return 1;
        }
        using var form = new UpdateForm(jobFile);
        Application.Run(form);
        return form.Failed ? 1 : 0;
    }
}

sealed class UpdateForm : Form
{
    readonly string jobFile;
    readonly Label status = new() { AutoSize = false, Dock = DockStyle.Top, ForeColor = Color.White, TextAlign = ContentAlignment.MiddleLeft };
    bool done;

    public bool Failed { get; private set; }

    public UpdateForm(string jobFile)
    {
        this.jobFile = jobFile;
        Text = "Jockstar Update";
        AutoScaleDimensions = new SizeF(96, 96);
        AutoScaleMode = AutoScaleMode.Dpi;
        ClientSize = new Size(380, 104);
        Padding = new Padding(24, 18, 24, 24);
        BackColor = Color.FromArgb(0x11, 0x11, 0x14);
        Font = new Font("Segoe UI", 10);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        StartPosition = FormStartPosition.CenterScreen;
        MaximizeBox = MinimizeBox = ControlBox = false;
        try { Icon = Icon.ExtractAssociatedIcon(Environment.ProcessPath!); } catch (Exception e) when (e is IOException or ArgumentException) { }
        status.Height = 34;
        Controls.Add(new ProgressBar { Dock = DockStyle.Bottom, Height = 6, Style = ProgressBarStyle.Marquee, MarqueeAnimationSpeed = 25 });
        Controls.Add(status);
        status.Text = "Waiting for the launcher to close...";
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        e.Cancel = !done && e.CloseReason == CloseReason.UserClosing;
        base.OnFormClosing(e);
    }

    protected override async void OnShown(EventArgs e)
    {
        base.OnShown(e);
        UpdateJob? job = null;
        try
        {
            job = Json.Read<UpdateJob>(await File.ReadAllTextAsync(jobFile)) ?? throw new InvalidDataException();
            await RunAsync(job);
        }
        catch (Exception ex)
        {
            Failed = true;
            var reason = ex is JockstarException ? ex.Message : "The installer could not be started.";
            MessageBox.Show(this, $"{reason}\n\nNothing was changed. You can keep using the present version and try the update again later.", "The update did not work", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }
        if (job != null) StartLauncher(job.LauncherPath);
        done = true;
        Close();
    }

    async Task RunAsync(UpdateJob job)
    {
        await WaitForLauncherAsync(job);
        status.Text = "Checking the update...";
        var update = TrustStore.Load(job.TrustPath).Verify<LauncherUpdatePayload>(job.Update, KeyUsage.LauncherUpdate);
        if (SemVer.Compare(update.Version, job.CurrentVersion) <= 0) throw new JockstarException("old_version", "The update is not newer than the present version.");

        int code;
        // The file stays open without write sharing from the check until the installer ends, so nobody can swap it in between.
        await using (var guard = new FileStream(job.InstallerPath, FileMode.Open, FileAccess.Read, FileShare.Read))
        {
            if (guard.Length != update.Size || !Hex.Same(Convert.ToHexString(await System.Security.Cryptography.SHA256.HashDataAsync(guard)), update.Sha256))
                throw new JockstarException("bad_update", "The update file is damaged.");
            status.Text = $"Installing version {update.Version}...";
            using var installer = Process.Start(new ProcessStartInfo(job.InstallerPath) { ArgumentList = { "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/UPDATE=1" }, UseShellExecute = false })
                ?? throw new JockstarException("bad_update", "The installer could not be started.");
            await installer.WaitForExitAsync();
            code = installer.ExitCode;
        }
        if (code != 0) throw new JockstarException("installer_failed", $"The installer stopped with code {code}.");
        File.Delete(job.InstallerPath);
    }

    static async Task WaitForLauncherAsync(UpdateJob job)
    {
        try
        {
            using var launcher = Process.GetProcessById(job.LauncherPid);
            if (!launcher.ProcessName.Equals(Path.GetFileNameWithoutExtension(job.LauncherPath), StringComparison.OrdinalIgnoreCase)) return; // the number was given to another program
            await launcher.WaitForExitAsync().WaitAsync(TimeSpan.FromSeconds(60));
        }
        catch (ArgumentException) { } // it is already closed
        catch (TimeoutException) { throw new JockstarException("launcher_open", "The launcher did not close."); }
    }

    static void StartLauncher(string path)
    {
        try { using var p = Process.Start(new ProcessStartInfo(path) { UseShellExecute = false, WorkingDirectory = Path.GetDirectoryName(path)! }); }
        catch (Exception e) when (e is System.ComponentModel.Win32Exception or IOException)
        {
            MessageBox.Show("Start the Jockstar Launcher again from the Start menu.", "Jockstar Update", MessageBoxButtons.OK, MessageBoxIcon.Information);
        }
    }
}
