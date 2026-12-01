using System.Drawing;
using System.Runtime.InteropServices;
using System.Text.Json;
using System.Windows.Forms;

static class Program {
 [STAThread] static void Main() { ApplicationConfiguration.Initialize(); Application.Run(new BotForm()); }
}
public record Config(string Text, int Mode, int Interval, int Delay, int Hold);
sealed class BotForm : Form {
 [DllImport("user32.dll", SetLastError=true)] static extern bool RegisterHotKey(IntPtr h,int id,uint mod,uint key);
 [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr h,int id);
 [DllImport("user32.dll",SetLastError=true)] static extern uint SendInput(uint count,INPUT[] inputs,int size);
 [StructLayout(LayoutKind.Sequential)] struct INPUT {public uint type;public Union data;}
 [StructLayout(LayoutKind.Explicit)] struct Union {[FieldOffset(0)] public Keyboard key; [FieldOffset(0)] public Mouse mouse;}
 [StructLayout(LayoutKind.Sequential)] struct Keyboard {public ushort vk,scan;public uint flags,time;public UIntPtr extra;}
 [StructLayout(LayoutKind.Sequential)] struct Mouse {public int x,y;public uint data,flags,time;public UIntPtr extra;}
 static void Key(ushort vk,bool up=false) {var i=new INPUT{type=1,data=new Union{key=new Keyboard{vk=vk,flags=(up?2u:0u)|(vk==0x26?1u:0u)}}}; if(SendInput(1,new[]{i},Marshal.SizeOf<INPUT>())!=1) throw new InvalidOperationException("Windows отклонила нажатие (SendInput). Код: "+Marshal.GetLastWin32Error());}
 readonly TextBox msg=new(){Multiline=true,Height=88,Text="Скуплю артефакты. Цены в ЛС!"};
 readonly ComboBox mode=new(){DropDownStyle=ComboBoxStyle.DropDownList};
 readonly NumericUpDown interval=new(){Minimum=1,Maximum=3600,Value=120}, delay=new(){Minimum=50,Maximum=3000,Value=500}, hold=new(){Minimum=30,Maximum=1000,Value=150};
 readonly Label status=new(){Height=58,Text="Откройте нужное окно и нажмите F6."};
 readonly Button start=new(){Text="Запуск через 3 секунды / F6",Height=38},stop=new(){Text="Стоп / F7",Height=38};
 readonly string path=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"StalzoneBot","lite.json");
 CancellationTokenSource? run; bool closing; int attempts;
 public BotForm(){Text="STALZONE Bot 3.1 Lite";ClientSize=new Size(490,510);MinimumSize=new Size(506,549);StartPosition=FormStartPosition.CenterScreen;Font=new Font("Segoe UI",10);BackColor=Color.FromArgb(20,24,30);ForeColor=Color.WhiteSmoke;
 var panel=new FlowLayoutPanel{Dock=DockStyle.Fill,Padding=new Padding(18),FlowDirection=FlowDirection.TopDown,WrapContents=false,AutoScroll=true};Controls.Add(panel);
 void Add(Control c){c.Width=430;c.Margin=new Padding(3,3,3,6);panel.Controls.Add(c);} void Label(string s)=>Add(new Label{Text=s,Height=23});
 Add(new Label{Text="STALZONE / CHAT BOT",Font=new Font("Segoe UI",17,FontStyle.Bold),ForeColor=Color.LightGreen,Height=40});
 mode.Items.AddRange(new object[]{"Ctrl+V — вставка текста","↑ — повтор последнего сообщения"});mode.SelectedIndex=0;Label("Способ отправки");Add(mode);Label("Объявление");Add(msg);Label("Пауза после отправки (секунды)");Add(interval);Label("Задержка между действиями (мс)");Add(delay);Label("Удержание клавиши (мс)");Add(hold);Add(start);Add(stop);Add(status);
 foreach(var b in new[]{start,stop}){b.FlatStyle=FlatStyle.Flat;b.BackColor=Color.FromArgb(42,57,48);b.ForeColor=Color.White;}
 start.Click+=(_,_)=>Start(true);stop.Click+=(_,_)=>Stop();mode.SelectedIndexChanged+=(_,_)=>msg.Enabled=run==null&&mode.SelectedIndex==0;
 try{if(File.Exists(path)&&JsonSerializer.Deserialize<Config>(File.ReadAllText(path)) is Config c){msg.Text=c.Text;mode.SelectedIndex=Math.Clamp(c.Mode,0,1);interval.Value=Math.Clamp(c.Interval,1,3600);delay.Value=Math.Clamp(c.Delay,50,3000);hold.Value=Math.Clamp(c.Hold,30,1000);}}catch(Exception e){status.Text="Настройки: "+e.Message;}
 }
 void Save(){try{Directory.CreateDirectory(Path.GetDirectoryName(path)!);File.WriteAllText(path,JsonSerializer.Serialize(new Config(msg.Text,mode.SelectedIndex,(int)interval.Value,(int)delay.Value,(int)hold.Value)));}catch(Exception e){status.Text="Настройки: "+e.Message;}}
 protected override void OnShown(EventArgs e){base.OnShown(e);var failed=new List<string>();foreach(var k in new[]{(1,0x75u,"F6"),(2,0x76u,"F7"),(3,0x77u,"F8")})if(!RegisterHotKey(Handle,k.Item1,0x4000,k.Item2))failed.Add(k.Item3);if(failed.Count>0)status.Text="Клавиши заняты: "+string.Join(", ",failed)+". Используйте кнопки.";}
 protected override void WndProc(ref Message m){if(m.Msg==0x312){switch(m.WParam.ToInt32()){case 1:Start(false);break;case 2:Stop();break;case 3:Close();break;}}base.WndProc(ref m);}
 void Stop(){if(run!=null){run.Cancel();status.Text="Остановка…";}}
 async void Start(bool countdown){if(run!=null||closing)return;var text=msg.Text;var paste=mode.SelectedIndex==0;int pause=(int)interval.Value,wait=(int)delay.Value,press=(int)hold.Value;if(paste&&string.IsNullOrWhiteSpace(text)){status.Text="Введите объявление.";return;}Save();using var cts=new CancellationTokenSource();run=cts;var t=cts.Token;attempts=0;start.Enabled=mode.Enabled=msg.Enabled=interval.Enabled=delay.Enabled=hold.Enabled=false;try{if(countdown){status.Text="Переключитесь в нужное окно: 3 секунды";await Task.Delay(3000,t);}else await Task.Delay(250,t);while(true){t.ThrowIfCancellationRequested();if(paste)Clipboard.SetDataObject(text,true,5,100);await Tap(0x0D,press,t);await Task.Delay(wait,t);if(paste){t.ThrowIfCancellationRequested();Key(0xA2);try{await Task.Delay(press,t);await Tap(0x56,press,t);await Task.Delay(press,t);}finally{Key(0xA2,true);}}else await Tap(0x26,press,t);await Task.Delay(wait,t);await Tap(0x0D,press,t);status.Text=$"Попыток: {++attempts} | {DateTime.Now:HH:mm:ss} | F7 — стоп";await Task.Delay(TimeSpan.FromSeconds(pause),t);}}catch(OperationCanceledException){status.Text="Остановлено. Попыток: "+attempts;}catch(Exception e){status.Text="Ошибка: "+e.Message;}finally{run=null;start.Enabled=mode.Enabled=interval.Enabled=delay.Enabled=hold.Enabled=true;msg.Enabled=mode.SelectedIndex==0;if(closing)BeginInvoke(new Action(Close));}}
 static async Task Tap(ushort key,int press,CancellationToken t){t.ThrowIfCancellationRequested();Key(key);try{await Task.Delay(press,t);}finally{Key(key,true);}}
 protected override void OnFormClosing(FormClosingEventArgs e){if(run!=null){e.Cancel=true;closing=true;Stop();return;}Save();for(int i=1;i<=3;i++)UnregisterHotKey(Handle,i);base.OnFormClosing(e);}
}
