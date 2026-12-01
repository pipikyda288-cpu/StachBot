using System.Drawing;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text.Json;
using System.Media;
using System.Windows.Forms;

static class Program {
 [STAThread] static void Main() { ApplicationConfiguration.Initialize(); Application.Run(new BotForm()); }
}
public class Profile { public string Name {get;set;}="Скупка"; public string Text {get;set;}="Скуплю артефакты. Цены в ЛС!"; public int Mode {get;set;} public int Interval {get;set;}=120; public override string ToString()=>Name; }
public class Settings { public List<Profile> Profiles {get;set;}=new(){new()}; public int Selected {get;set;} public string Process {get;set;}=""; public int Delay {get;set;}=500; public int Hold {get;set;}=150; public int Minutes {get;set;} public int Limit {get;set;} public int Start {get;set;}=117; public int Stop {get;set;}=118; public int Exit {get;set;}=119; public bool Sound {get;set;}=true; public bool Tray {get;set;}=true; }
sealed class BotForm : Form {
 [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr h,int id,uint mod,uint key);
 [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr h,int id);
 [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
 [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
 [DllImport("user32.dll",SetLastError=true)] static extern uint SendInput(uint count,INPUT[] inputs,int size);
 [StructLayout(LayoutKind.Sequential)] struct INPUT {public uint type;public Union data;}
 [StructLayout(LayoutKind.Explicit)] struct Union {[FieldOffset(0)] public Keyboard key; [FieldOffset(0)] public Mouse mouse;}
 [StructLayout(LayoutKind.Sequential)] struct Keyboard {public ushort vk,scan;public uint flags,time;public UIntPtr extra;}
 [StructLayout(LayoutKind.Sequential)] struct Mouse {public int x,y;public uint data,flags,time;public UIntPtr extra;}
 static void Key(ushort vk,bool up=false) {var i=new INPUT{type=1,data=new Union{key=new Keyboard{vk=vk,flags=(up?2u:0u)|(vk==0x26?1u:0u)}}}; if(SendInput(1,new[]{i},Marshal.SizeOf<INPUT>())!=1) throw new InvalidOperationException("SendInput: Windows отклонила нажатие");}
 static readonly Color Bg=Color.FromArgb(17,21,27), Card=Color.FromArgb(32,39,48), Ink=Color.FromArgb(235,240,245), Accent=Color.FromArgb(147,215,119);
 readonly string folder=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"StalzoneBot");
 Settings cfg=new(); readonly Panel body=new(){Dock=DockStyle.Fill}; readonly Dictionary<string,Panel> pages=new();
 readonly Label state=new(), stats=new(), next=new(); readonly TextBox log=new(){Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Dock=DockStyle.Fill};
 readonly ComboBox profiles=new(){DropDownStyle=ComboBoxStyle.DropDownList}, mode=new(){DropDownStyle=ComboBoxStyle.DropDownList};
 readonly TextBox msg=new(){Multiline=true,Height=100}, proc=new(), item=new(), price=new(), qty=new();
 readonly NumericUpDown interval=Num(1,3600), delay=Num(50,3000), hold=Num(30,1000), minutes=Num(0,1440), limit=Num(0,10000);
 readonly ComboBox startKey=new(){DropDownStyle=ComboBoxStyle.DropDownList}, stopKey=new(){DropDownStyle=ComboBoxStyle.DropDownList}, exitKey=new(){DropDownStyle=ComboBoxStyle.DropDownList};
 readonly CheckBox sound=new(){Text="Звуковые уведомления"}, trayOption=new(){Text="Сворачивать в трей"};
 readonly NotifyIcon tray=new(){Icon=SystemIcons.Application,Text="STALZONE Bot v3.0"};
 readonly System.Windows.Forms.Timer monitor=new(){Interval=200}; CancellationTokenSource? run; IntPtr target; uint pid; bool busy, loading, keysOk, closing; int attempts, errors; DateTime started, due; TimeSpan elapsed;
 static NumericUpDown Num(int a,int b)=>new(){Minimum=a,Maximum=b};
 public BotForm(){Text="STALZONE / CHAT ASSISTANT 3.0"; ClientSize=new Size(880,650); MinimumSize=new Size(760,560); StartPosition=FormStartPosition.CenterScreen; Font=new Font("Segoe UI",10); BackColor=Bg; ForeColor=Ink;
  try {Directory.CreateDirectory(folder); var path=Path.Combine(folder,"settings.json"); if(File.Exists(path))cfg=JsonSerializer.Deserialize<Settings>(File.ReadAllText(path))??new();}catch(Exception e){Log(e.Message);}
  if(cfg.Profiles==null||cfg.Profiles.Count==0)cfg.Profiles=new(){new()};
  var nav=new FlowLayoutPanel{Dock=DockStyle.Left,Width=205,FlowDirection=FlowDirection.TopDown,WrapContents=false,Padding=new Padding(12),BackColor=Card}; Controls.Add(body); Controls.Add(nav);
  nav.Controls.Add(new Label{Text="STALZONE\nCHAT BOT  /  3.0",ForeColor=Accent,Width=180,Height=78,Font=new Font("Segoe UI",15,FontStyle.Bold)});
  foreach(var name in new[]{"Главная","Объявления","Конструктор","Статистика","Настройки","Журнал"}){var p=new Panel{Dock=DockStyle.Fill,Visible=false,Padding=new Padding(24),AutoScroll=true};pages[name]=p;body.Controls.Add(p);var b=Btn(name,()=>ShowPage(name));b.Width=180;nav.Controls.Add(b);}
  var home=Stack("Главная","Управление отправкой"); Add(home,state); Add(home,next); Add(home,Btn("Запуск — переключитесь в игру и нажмите горячую клавишу",()=>{state.Text="Переключитесь в выбранную игру и нажмите "+(Keys)cfg.Start;})); Add(home,Btn("Остановить",()=>Stop("Остановлено"))); Add(home,Btn("Свернуть в трей",()=>{tray.Visible=true;Hide();}));
  var ads=Stack("Объявления","Профили и текст"); Add(ads,profiles); Add(ads,Btn("Новый профиль",()=>{if(run!=null)return; CaptureProfile(); cfg.Profiles.Add(new Profile{Name="Профиль "+(cfg.Profiles.Count+1)});ReloadProfiles(cfg.Profiles.Count-1);Save();})); var rename=new TextBox(); Add(ads,rename,"Название профиля"); Add(ads,Btn("Переименовать",()=>{if(run!=null||string.IsNullOrWhiteSpace(rename.Text))return;CaptureProfile();cfg.Profiles[cfg.Selected].Name=rename.Text.Trim();ReloadProfiles(cfg.Selected);Save();})); Add(ads,Btn("Удалить профиль",()=>{if(run!=null||cfg.Profiles.Count<=1)return;cfg.Profiles.RemoveAt(cfg.Selected);ReloadProfiles(0);Save();}));
  mode.Items.AddRange(new object[]{"Ctrl+V — вставка текста","↑ — повтор последнего сообщения"}); Add(ads,mode,"Режим"); Add(ads,msg,"Текст объявления"); Add(ads,interval,"Пауза после отправки (сек.)"); Add(ads,Btn("Сохранить профиль",()=>{if(run==null){CaptureProfile();Save();}}));
  profiles.SelectedIndexChanged+=(_,_)=>{if(loading||profiles.SelectedIndex<0)return;CaptureProfile();cfg.Selected=profiles.SelectedIndex;LoadProfile();Save();}; mode.SelectedIndexChanged+=(_,_)=>msg.Enabled=run==null&&mode.SelectedIndex==0;
  var builder=Stack("Конструктор","Составление объявления");Add(builder,item,"Предмет");Add(builder,qty,"Количество");Add(builder,price,"Цена");Add(builder,Btn("Сформировать текст",()=>{if(run!=null)return;msg.Text=$"Скуплю {item.Text.Trim()} | Количество: {qty.Text.Trim()} | Цена: {price.Text.Trim()} | ЛС";mode.SelectedIndex=0;CaptureProfile();Save();ShowPage("Объявления");}));
  var stat=Stack("Статистика","Текущий сеанс");Add(stat,stats);
  var settings=Stack("Настройки","Игра, клавиши и безопасность"); Add(settings,proc,"Имя процесса игры без .exe (обязательно)"); Add(settings,Btn("Выбрать запущенный процесс",PickProcess)); Add(settings,delay,"Задержка между действиями (мс)");Add(settings,hold,"Удержание клавиши (мс)");Add(settings,minutes,"Автостоп через N минут (0 — нет)");Add(settings,limit,"Лимит попыток (0 — нет)");foreach(var k in new[]{startKey,stopKey,exitKey})for(int i=112;i<=123;i++)k.Items.Add((Keys)i); Add(settings,startKey,"Запуск");Add(settings,stopKey,"Стоп");Add(settings,exitKey,"Выход");Add(settings,sound);Add(settings,trayOption);Add(settings,Btn("Применить настройки",Apply));
  var lp=pages["Журнал"];lp.Controls.Add(log);var open=Btn("Открыть папку журнала",()=>{try{Process.Start(new ProcessStartInfo(folder){UseShellExecute=true});}catch(Exception e){Log(e.Message);}});open.Dock=DockStyle.Bottom;lp.Controls.Add(open);
  proc.Text=cfg.Process;Set(delay,cfg.Delay);Set(hold,cfg.Hold);Set(minutes,cfg.Minutes);Set(limit,cfg.Limit);startKey.SelectedItem=(Keys)cfg.Start;stopKey.SelectedItem=(Keys)cfg.Stop;exitKey.SelectedItem=(Keys)cfg.Exit; sound.Checked=cfg.Sound;trayOption.Checked=cfg.Tray;ReloadProfiles(Math.Clamp(cfg.Selected,0,cfg.Profiles.Count-1));
  var menu=new ContextMenuStrip();menu.Items.Add("Открыть",null,(_,_)=>Restore());menu.Items.Add("Остановить",null,(_,_)=>Stop("Остановлено"));menu.Items.Add("Выход",null,(_,_)=>Close());tray.ContextMenuStrip=menu;tray.DoubleClick+=(_,_)=>Restore();Resize+=(_,_)=>{if(WindowState==FormWindowState.Minimized&&cfg.Tray){tray.Visible=true;Hide();}};
  monitor.Tick+=(_,_)=>{if(run!=null){try{Check(run.Token);if(cfg.Minutes>0&&DateTime.Now-started>=TimeSpan.FromMinutes(cfg.Minutes))Stop("Таймер завершён");}catch(Exception e){Fail(e);}}UpdateStats();}; monitor.Start();state.Text="Остановлено";ShowPage("Главная");UpdateStats();
 }
 void Restore(){Show();WindowState=FormWindowState.Normal;Activate();tray.Visible=false;}
 void ShowPage(string n){foreach(var p in pages.Values)p.Visible=false;pages[n].Visible=true;pages[n].BringToFront();}
 FlowLayoutPanel Stack(string n,string heading){var f=new FlowLayoutPanel{Dock=DockStyle.Fill,FlowDirection=FlowDirection.TopDown,WrapContents=false,AutoScroll=true};pages[n].Controls.Add(f);f.Controls.Add(new Label{Text=heading,Width=490,Height=48,Font=new Font("Segoe UI",20,FontStyle.Bold),ForeColor=Accent});return f;}
 Button Btn(string t,Action a){var b=new Button{Text=t,Height=42,FlatStyle=FlatStyle.Flat,BackColor=Card,ForeColor=Ink,Cursor=Cursors.Hand};b.FlatAppearance.BorderColor=Color.FromArgb(65,75,85);b.Click+=(_,_)=>a();return b;}
 void Add(FlowLayoutPanel p,Control c,string? label=null){if(label!=null)p.Controls.Add(new Label{Text=label,Width=490,Height=25,ForeColor=Accent});c.Width=490;if(c is Label)c.Height=100;else if(c is not TextBox {Multiline:true}&&c is not Button)c.Height=32;c.Margin=new Padding(3,3,3,9);if(c is TextBox or ComboBox or NumericUpDown){c.BackColor=Card;c.ForeColor=Ink;}p.Controls.Add(c);}
 static void Set(NumericUpDown n,int v)=>n.Value=Math.Clamp(v,(int)n.Minimum,(int)n.Maximum);
 void ReloadProfiles(int index){loading=true;profiles.Items.Clear();foreach(var p in cfg.Profiles)profiles.Items.Add(p);cfg.Selected=index;profiles.SelectedIndex=index;loading=false;LoadProfile();}
 void LoadProfile(){var p=cfg.Profiles[cfg.Selected];msg.Text=p.Text;mode.SelectedIndex=Math.Clamp(p.Mode,0,1);Set(interval,p.Interval);}
 void CaptureProfile(){var p=cfg.Profiles[cfg.Selected];p.Text=msg.Text;p.Mode=mode.SelectedIndex;p.Interval=(int)interval.Value;}
 void Save(){try{Directory.CreateDirectory(folder);File.WriteAllText(Path.Combine(folder,"settings.json"),JsonSerializer.Serialize(cfg,new JsonSerializerOptions{WriteIndented=true}));}catch(Exception e){Log("Сохранение: "+e.Message);}}
 void Log(string s){string line=$"[{DateTime.Now:HH:mm:ss}] {s}";log.AppendText(line+Environment.NewLine);try{Directory.CreateDirectory(folder);File.AppendAllText(Path.Combine(folder,"journal.log"),line+Environment.NewLine);}catch{}}
 void PickProcess(){using var f=new Form{Text="Выберите процесс",Size=new Size(500,500),StartPosition=FormStartPosition.CenterParent};var l=new ListBox{Dock=DockStyle.Fill};foreach(var p in Process.GetProcesses()){using(p){try{if(p.MainWindowHandle!=IntPtr.Zero&&p.Id!=Environment.ProcessId)l.Items.Add(p.ProcessName);}catch{}}}var b=new Button{Text="Выбрать",Dock=DockStyle.Bottom,DialogResult=DialogResult.OK};f.Controls.Add(l);f.Controls.Add(b);if(f.ShowDialog(this)==DialogResult.OK&&l.SelectedItem is string s)proc.Text=s;}
 void Apply(){if(run!=null){MessageBox.Show("Сначала остановите бота");return;}if(startKey.SelectedItem is not Keys a||stopKey.SelectedItem is not Keys b||exitKey.SelectedItem is not Keys c||a==b||a==c||b==c){MessageBox.Show("Выберите три разные клавиши");return;}cfg.Start=(int)a;cfg.Stop=(int)b;cfg.Exit=(int)c;cfg.Process=Path.GetFileNameWithoutExtension(proc.Text.Trim());cfg.Delay=(int)delay.Value;cfg.Hold=(int)hold.Value;cfg.Minutes=(int)minutes.Value;cfg.Limit=(int)limit.Value;cfg.Sound=sound.Checked;cfg.Tray=trayOption.Checked;CaptureProfile();Save();Register();state.Text=keysOk?"Настройки сохранены":"Ошибка регистрации клавиш";}
 void Register(){for(int i=1;i<=3;i++)UnregisterHotKey(Handle,i);keysOk=RegisterHotKey(Handle,1,0x4000,(uint)cfg.Start)&RegisterHotKey(Handle,2,0x4000,(uint)cfg.Stop)&RegisterHotKey(Handle,3,0x4000,(uint)cfg.Exit);if(!keysOk){for(int i=1;i<=3;i++)UnregisterHotKey(Handle,i);Log("Горячие клавиши заняты; выберите другие");}}
 protected override void OnShown(EventArgs e){base.OnShown(e);Register();}
 protected override void WndProc(ref Message m){if(m.Msg==0x312&&keysOk){switch(m.WParam.ToInt32()){case 1:Start();break;case 2:Stop("Остановлено");break;case 3:Close();break;}}base.WndProc(ref m);}
 void Check(CancellationToken t){t.ThrowIfCancellationRequested();if(GetForegroundWindow()!=target||IsIconic(target)||GetWindowThreadProcessId(target,out uint current)==0||current!=pid)throw new InvalidOperationException("Игровое окно потеряло фокус");}
 void Beep(){if(cfg.Sound)SystemSounds.Asterisk.Play();}
 void Fail(Exception e){errors++;Log("Ошибка: "+e.Message);Stop(e.Message);}
 void Stop(string reason){if(run==null)return;elapsed=DateTime.Now-started;run.Cancel();run=null;profiles.Enabled=mode.Enabled=interval.Enabled=true;msg.Enabled=mode.SelectedIndex==0;state.Text=reason;Log(reason);Beep();}
 void UpdateStats(){var time=run==null?elapsed:DateTime.Now-started;stats.Text=$"Попыток отправки: {attempts}\nОшибок: {errors}\nВремя работы: {time:hh\\:mm\\:ss}";next.Text=run==null?"Ожидание запуска":$"Следующая попытка: {Math.Max(0,(int)Math.Ceiling((due-DateTime.Now).TotalSeconds))} сек.";}
 async void Start(){if(run!=null||busy||closing)return;CaptureProfile();Save();var p=cfg.Profiles[cfg.Selected];target=GetForegroundWindow();GetWindowThreadProcessId(target,out pid);try{using var process=Process.GetProcessById((int)pid);if(string.IsNullOrWhiteSpace(cfg.Process)||!string.Equals(process.ProcessName,cfg.Process,StringComparison.OrdinalIgnoreCase)||pid==(uint)Environment.ProcessId)throw new Exception("Выберите процесс игры в настройках и активируйте его окно");if(p.Mode==0&&string.IsNullOrWhiteSpace(p.Text))throw new Exception("Введите объявление");}catch(Exception e){state.Text=e.Message;Log(e.Message);return;}
  using var cts=new CancellationTokenSource();run=cts;busy=true;attempts=errors=0;started=DateTime.Now;profiles.Enabled=mode.Enabled=interval.Enabled=msg.Enabled=false;state.Text="● Автоотправка активна";Log("Запуск: "+p.Name);Beep();var t=cts.Token;
  try{while(true){Check(t);if(p.Mode==0)Clipboard.SetText(p.Text);await Tap(0x0D,t);await Task.Delay(cfg.Delay,t);if(p.Mode==0){Check(t);Key(0xA2);try{await Task.Delay(cfg.Hold,t);await Tap(0x56,t);await Task.Delay(cfg.Hold,t);}finally{Key(0xA2,true);}}else await Tap(0x26,t);await Task.Delay(cfg.Delay,t);await Tap(0x0D,t);attempts++;Log("Попытка отправки #"+attempts);if(cfg.Limit>0&&attempts>=cfg.Limit){Stop("Лимит достигнут");break;}due=DateTime.Now.AddSeconds(p.Interval);await Task.Delay(TimeSpan.FromSeconds(p.Interval),t);}}
  catch(OperationCanceledException){}catch(Exception e){Fail(e);}finally{if(run==cts)Stop("Остановлено");busy=false;if(closing)BeginInvoke(new Action(Close));}
 }
 async Task Tap(ushort key,CancellationToken t){Check(t);Key(key);try{await Task.Delay(cfg.Hold,t);}finally{Key(key,true);}}
 protected override void OnFormClosing(FormClosingEventArgs e){if(busy){e.Cancel=true;closing=true;Stop("Выход");return;}CaptureProfile();Save();monitor.Stop();tray.Dispose();for(int i=1;i<=3;i++)UnregisterHotKey(Handle,i);base.OnFormClosing(e);}
}
