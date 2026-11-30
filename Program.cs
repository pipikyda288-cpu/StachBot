using System.Runtime.InteropServices;
using System.Windows.Forms;

static class Program
{
    [STAThread]
    static void Main() { ApplicationConfiguration.Initialize(); Application.Run(new BotForm()); }
}

sealed class BotForm : Form
{
    [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr h, int id, uint mod, uint key);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr h, int id);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool IsWindow(IntPtr h);
    [DllImport("user32.dll", SetLastError = true)]
    static extern uint SendInput(uint count, INPUT[] inputs, int size);
    [StructLayout(LayoutKind.Sequential)]
    struct INPUT { public uint type; public InputUnion data; }
    [StructLayout(LayoutKind.Explicit)]
    struct InputUnion {
        [FieldOffset(0)] public KEYBDINPUT keyboard;
        [FieldOffset(0)] public MOUSEINPUT mouse;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct KEYBDINPUT { public ushort vk, scan; public uint flags, time; public UIntPtr extra; }
    [StructLayout(LayoutKind.Sequential)]
    struct MOUSEINPUT { public int dx, dy; public uint mouseData, flags, time; public UIntPtr extra; }
    static void Key(ushort vk, bool up = false)
    {
        var input = new INPUT { type = 1, data = new InputUnion { keyboard = new KEYBDINPUT { vk = vk, flags = up ? 2u : 0u } } };
        if (SendInput(1, new[] { input }, Marshal.SizeOf<INPUT>()) != 1)
            throw new InvalidOperationException("Windows не приняла нажатие клавиши (SendInput).");
    }
    async Task PasteAsync(CancellationToken token)
    {
        const ushort Ctrl = 0xA2, V = 0x56;
        Check(token); Key(Ctrl);
        try {
            await Task.Delay(150, token); Check(token); Key(V);
            try { await Task.Delay(100, token); }
            finally { Key(V, true); }
            await Task.Delay(100, token);
        }
        finally { Key(Ctrl, true); }
    }
    readonly TextBox message = new() { Multiline = true, Height = 100, Dock = DockStyle.Top, Text = "Скуплю артефакты и ресурсы. Цены в ЛС!" };
    readonly NumericUpDown interval = new() { Minimum = 1, Maximum = 3600, Value = 120, Dock = DockStyle.Top };
    readonly Label status = new() { AutoSize = false, Height = 70, Dock = DockStyle.Top, Text = "Открой игру и нажми F6 для запуска." };
    readonly System.Windows.Forms.Timer timer = new();
    CancellationTokenSource? run;
    IntPtr target;
    bool busy;
    public BotForm()
    {
        Text = "STALZONE Bot — C#"; Width = 540; Height = 365; StartPosition = FormStartPosition.CenterScreen;
        var panel = new Panel { Dock = DockStyle.Fill, Padding = new Padding(14) }; Controls.Add(panel);
        var stop = new Button { Text = "Остановить (F7)", Dock = DockStyle.Top, Height = 34 };
        stop.Click += (_, _) => Stop("Остановлено.");
        panel.Controls.Add(stop); panel.Controls.Add(status);
        panel.Controls.Add(new Label { Text = "F6 — запуск в игре | F7 — стоп | F8 — выход", Dock = DockStyle.Top, Height = 30 });
        panel.Controls.Add(interval); panel.Controls.Add(new Label { Text = "Пауза после отправки (секунды)", Dock = DockStyle.Top, Height = 24 });
        panel.Controls.Add(message); panel.Controls.Add(new Label { Text = "Текст объявления", Dock = DockStyle.Top, Height = 24 });
        timer.Tick += async (_, _) => await SendMessageAsync();
    }
    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        bool a = RegisterHotKey(Handle, 1, 0x4000, 0x75), b = RegisterHotKey(Handle, 2, 0x4000, 0x76), c = RegisterHotKey(Handle, 3, 0x4000, 0x77);
        if (!(a && b && c)) { UnregisterHotKey(Handle,1); UnregisterHotKey(Handle,2); UnregisterHotKey(Handle,3); status.Text = "Горячие клавиши заняты. Закрой другие программы и перезапусти бот."; }
    }
    protected override void OnHandleDestroyed(EventArgs e)
    {
        Stop("Остановлено."); for (int i=1;i<=3;i++) UnregisterHotKey(Handle,i); base.OnHandleDestroyed(e);
    }
    protected override void WndProc(ref Message m)
    {
        if (m.Msg == 0x0312) { switch (m.WParam.ToInt32()) { case 1: Start(); break; case 2: Stop("Остановлено."); break; case 3: Close(); break; } }
        base.WndProc(ref m);
    }
    async void Start()
    {
        if (run != null || busy) return;
        var window = GetForegroundWindow();
        if (window == IntPtr.Zero || window == Handle || string.IsNullOrWhiteSpace(message.Text)) { status.Text = "Задай текст, открой окно игры и нажми F6."; return; }
        target = window; run = new CancellationTokenSource(); message.Enabled = interval.Enabled = false;
        timer.Interval = (int)interval.Value * 1000;
        await SendMessageAsync();
    }
    void Stop(string reason)
    {
        timer.Stop(); var old = run; run = null; old?.Cancel(); old?.Dispose(); message.Enabled = interval.Enabled = true; status.Text = reason;
    }
    void Check(CancellationToken token)
    {
        token.ThrowIfCancellationRequested();
        if (!IsWindow(target) || GetForegroundWindow() != target) throw new InvalidOperationException("Окно изменилось. Автоотправка остановлена.");
    }
    async Task SendMessageAsync()
    {
        if (busy || run == null) return;
        timer.Stop(); busy = true; var token = run.Token;
        try
        {
            Check(token); Clipboard.SetText(message.Text.Trim());
            Check(token); SendKeys.SendWait("{ENTER}"); await Task.Delay(500, token);
            Check(token); await PasteAsync(token); await Task.Delay(500, token);
            Check(token); SendKeys.SendWait("{ENTER}");
            status.Text = $"Последняя попытка отправки: {DateTime.Now:HH:mm:ss}. Интервал: {interval.Value} сек.";
        }
        catch (OperationCanceledException) { }
        catch (Exception ex) { Stop(ex.Message); }
        finally { busy = false; if (run != null && !token.IsCancellationRequested) timer.Start(); }
    }
}
