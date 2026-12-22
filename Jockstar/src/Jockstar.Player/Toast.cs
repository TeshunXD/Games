using System.Diagnostics;
using System.Drawing.Drawing2D;

namespace Jockstar.Player;

/// <summary>Shows achievement notifications one after another, on the screen of the game.</summary>
sealed class ToastQueue(Form game, string corner, bool reduceMotion) : IDisposable
{
    readonly Queue<(string Name, string Text, Image? Icon)> waiting = new();
    ToastWindow? current;

    public void Show(string name, string text, Image? icon)
    {
        waiting.Enqueue((name, text, icon));
        if (current == null) Next();
    }

    void Next()
    {
        current = null;
        if (!waiting.TryDequeue(out var t)) return;
        current = new ToastWindow(t.Name, t.Text, t.Icon, corner, reduceMotion, Screen.FromControl(game).Bounds, game.DeviceDpi / 96f);
        current.FormClosed += (_, _) => Next();
        current.Show();
    }

    public void Dispose()
    {
        waiting.Clear();
        current?.Dispose();
    }
}

/// <summary>Never takes the focus and lets every click through to the game.</summary>
sealed class ToastWindow : Form
{
    const int SlideMs = 260, StayMs = 5000;
    readonly string name, text;
    readonly Image? icon;
    readonly bool still, fromRight;
    readonly float scale;
    readonly Point rest;
    readonly int travel;
    readonly Stopwatch clock = new();
    readonly System.Windows.Forms.Timer timer = new() { Interval = 15 };

    public ToastWindow(string name, string text, Image? icon, string corner, bool still, Rectangle screen, float scale)
    {
        (this.name, this.text, this.icon, this.still, this.scale) = (name, text, icon, still, scale);
        AutoScaleMode = AutoScaleMode.None;
        FormBorderStyle = FormBorderStyle.None;
        StartPosition = FormStartPosition.Manual;
        ShowInTaskbar = false;
        DoubleBuffered = true;
        BackColor = Color.FromArgb(0x17, 0x17, 0x1B);
        Size = new Size(S(340), S(84));
        fromRight = corner.EndsWith("Right", StringComparison.Ordinal);
        var margin = S(16);
        rest = new Point(fromRight ? screen.Right - Width - margin : screen.Left + margin, corner.StartsWith("top", StringComparison.Ordinal) ? screen.Top + margin : screen.Bottom - Height - margin);
        travel = S(48);
        Opacity = still ? 1 : 0;
        Location = still ? rest : At(0);
        timer.Tick += (_, _) => Step();
        AccessibleRole = AccessibleRole.Alert;
        AccessibleName = $"Achievement unlocked: {name}";
    }

    int S(float v) => (int)Math.Round(v * scale);
    protected override bool ShowWithoutActivation => true;

    protected override CreateParams CreateParams
    {
        get
        {
            const int WS_EX_TOPMOST = 0x8, WS_EX_TRANSPARENT = 0x20, WS_EX_TOOLWINDOW = 0x80, WS_EX_LAYERED = 0x80000, WS_EX_NOACTIVATE = 0x8000000;
            var p = base.CreateParams;
            // TopMost as a property would activate the window, so it is set here.
            p.ExStyle |= WS_EX_TOPMOST | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_LAYERED | WS_EX_NOACTIVATE;
            return p;
        }
    }

    protected override void OnShown(EventArgs e)
    {
        base.OnShown(e);
        clock.Start();
        timer.Start();
    }

    Point At(double shown) => new(rest.X + (int)((fromRight ? 1 : -1) * travel * (1 - shown)), rest.Y);

    void Step()
    {
        var t = clock.ElapsedMilliseconds;
        if (t >= StayMs + (still ? 0 : SlideMs))
        {
            timer.Stop();
            Close();
            return;
        }
        if (still) return;
        var linear = t < StayMs ? Math.Min(1, t / (double)SlideMs) : 1 - (t - StayMs) / (double)SlideMs;
        var eased = 1 - Math.Pow(1 - linear, 3);
        Opacity = eased;
        Location = At(eased);
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.InterpolationMode = InterpolationMode.HighQualityBicubic;
        using var gold = new SolidBrush(Color.FromArgb(0xFF, 0xB7, 0x2B));
        using var border = new Pen(Color.FromArgb(0x33, 0x33, 0x3A));
        g.DrawRectangle(border, 0, 0, Width - 1, Height - 1);
        g.FillRectangle(gold, 0, 0, S(3), Height);
        var box = new Rectangle(S(15), S(14), S(56), S(56));
        if (icon != null) g.DrawImage(icon, box);
        else DrawTrophy(g, box, gold);
        using var heading = new Font("Segoe UI Semibold", S(11), GraphicsUnit.Pixel);
        using var title = new Font("Segoe UI Semibold", S(16), GraphicsUnit.Pixel);
        using var body = new Font("Segoe UI", S(12), GraphicsUnit.Pixel);
        var (x, width) = (S(84), Width - S(96));
        const TextFormatFlags flags = TextFormatFlags.EndEllipsis | TextFormatFlags.SingleLine | TextFormatFlags.NoPrefix | TextFormatFlags.NoPadding;
        TextRenderer.DrawText(g, "Achievement unlocked", heading, new Rectangle(x, S(13), width, S(16)), gold.Color, flags);
        TextRenderer.DrawText(g, name, title, new Rectangle(x, S(29), width, S(23)), Color.White, flags);
        TextRenderer.DrawText(g, text, body, new Rectangle(x, S(53), width, S(18)), Color.FromArgb(170, 170, 176), flags);
    }

    static void DrawTrophy(Graphics g, Rectangle box, Brush fill)
    {
        PointF P(float x, float y) => new(box.X + x * box.Width, box.Y + y * box.Height);
        using var cup = new GraphicsPath();
        cup.AddLines([P(.28f, .16f), P(.72f, .16f), P(.68f, .46f), P(.55f, .6f), P(.55f, .74f), P(.68f, .84f), P(.32f, .84f), P(.45f, .74f), P(.45f, .6f), P(.32f, .46f)]);
        cup.CloseFigure();
        g.FillPath(fill, cup);
        using var handle = new Pen(fill, box.Width * .06f);
        g.DrawArc(handle, box.X + .14f * box.Width, box.Y + .2f * box.Height, .24f * box.Width, .24f * box.Height, 80, 200);
        g.DrawArc(handle, box.X + .62f * box.Width, box.Y + .2f * box.Height, .24f * box.Width, .24f * box.Height, 260, 200);
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            timer.Dispose();
            icon?.Dispose();
        }
        base.Dispose(disposing);
    }
}
