import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json, threading, time, queue, sys, os
from pathlib import Path
from validation import normalize_steps, validate_start
import cv2
import numpy as np
import pyautogui as pg
from pynput import keyboard
from PIL import ImageTk, Image, ImageDraw
import uuid
from datetime import datetime, timedelta
from emission import uncertain_window
from animated_ui import Aurora, rounded_styles, VisualSettings
if sys.platform == "win32":
    import ctypes
    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass

ROOT=Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent
CONFIG=Path(os.environ.get('LOCALAPPDATA', str(ROOT))) / 'StashAssistant' / 'cycle_settings.json'
CONFIG.parent.mkdir(parents=True, exist_ok=True)
pg.FAILSAFE=True
pg.PAUSE=.1
DEFAULT={'mode':'images','confidence':0.85,'delay':1.0,'timeout':60,'open_key':'f','loot_key':'x','repeat':True,'interval':300,'window_title':'STALZONE','steps':[], 'telegram_enabled':False, 'telegram_chat':'', 'telegram_token':'', 'telegram_errors':True, 'emission_enabled':False, 'emission_at':'', 'emission_lead':'40', 'emission_duration':'10', 'emission_last':''}

class App:
    ACTIONS={'click':'Нажать кнопку по скриншоту','find':'Найти изображение','open':'Открыть тайник','loot':'Собрать лут','press':'Нажать клавишу','hold':'Удерживать клавишу','wait':'Ожидание'}
    def __init__(self,root):
        self.root=root; root.title('Stash Assistant 18.0 · STALZONE'); root.geometry('1280x880'); root.minsize(1160,800)
        self.closing=False; self.stop=threading.Event(); self.worker=None; self.events=queue.Queue(); self.steps=[]; self.deadline=None; self.cycles=0; self.phase='Готов к запуску'
        self.vars={k:tk.BooleanVar(value=v) if isinstance(v,bool) else tk.StringVar(value=str(v)) for k,v in DEFAULT.items() if k!='steps'}
        bg='#09070D'; panel='#131019'; fg='#F3EEFB'; muted='#9F93B8'; accent='#9B6DFF'
        root.configure(bg=bg); root.option_add('*Font',('Segoe UI',10)); root.option_add('*Toplevel.background',bg)
        st=ttk.Style(root); st.theme_use('clam'); st.configure('.',background=bg,foreground=fg,font=('Segoe UI',10)); st.configure('TFrame',background=bg); st.configure('TLabel',background=bg,foreground=fg); st.configure('Muted.TLabel',foreground=muted); st.configure('Title.TLabel',font=('Segoe UI',23,'bold')); st.configure('Section.TLabel',font=('Segoe UI',13,'bold')); st.configure('TButton',background=panel,foreground=fg,padding=(12,8),borderwidth=0); st.map('TButton',background=[('active','#20192B'),('disabled',bg)]); st.configure('Accent.TButton',background=accent,foreground='#FFFFFF',font=('Segoe UI',11,'bold')); st.map('Accent.TButton',foreground=[('disabled','#8B7CA8'),('!disabled','#FFFFFF')],background=[('disabled','#2C2340'),('active','#7E4FFF')]); st.configure('Stop.TButton',background='#241A27',foreground='#E9D6FF'); st.map('Stop.TButton',background=[('active','#35233A'),('disabled',panel)]); st.configure('TEntry',fieldbackground=panel,foreground=fg,insertcolor=fg,bordercolor='#2C2338',padding=8); st.configure('TCombobox',fieldbackground=panel,foreground=fg,arrowcolor=fg,padding=6); st.map('TCombobox',fieldbackground=[('readonly',panel)],foreground=[('readonly',fg)],selectbackground=[('readonly',panel)],selectforeground=[('readonly',fg)]); root.option_add('*TCombobox*Listbox.background',panel); root.option_add('*TCombobox*Listbox.foreground',fg)
        st.configure('TNotebook',background=bg,borderwidth=0); st.configure('TNotebook.Tab',background=panel,foreground=muted,padding=(20,11)); st.map('TNotebook.Tab',background=[('selected','#20162D')],foreground=[('selected',fg)]); st.configure('Treeview',background=panel,fieldbackground=panel,foreground=fg,rowheight=34,borderwidth=0); st.configure('Treeview.Heading',background='#191420',foreground='#CFC3E5',padding=8,relief='flat'); st.map('Treeview',background=[('selected','#9B6DFF')],foreground=[('selected','#FFFFFF')]); st.configure('TCheckbutton',background=bg,foreground=fg); st.map('TCheckbutton',background=[('active',bg)])
        st.configure('Title.TLabel',font=('Segoe UI',24,'bold'))
        st.configure('Section.TLabel',font=('Segoe UI',15,'bold'))
        st.configure('TButton',padding=(13,10))
        st.configure('Treeview',rowheight=max(32, round(24*float(root.tk.call('tk','scaling')))))
        st.configure('TScrollbar',background='#241D30',troughcolor=bg,bordercolor=bg,arrowcolor=muted,relief='flat',width=12)
        st.configure('TSeparator',background='#241D30')
        st.map('Nav.TButton',background=[('active','#171122')],foreground=[('active',fg)])
        st.map('Selected.Nav.TButton',background=[('active','#32214D')],foreground=[('active','#B899FF')])
        st.configure('Treeview.Heading',padding=(10,10))
        st.configure('TButton',relief='flat',borderwidth=0); st.configure('TEntry',lightcolor='#312541',darkcolor='#312541'); st.map('TEntry',bordercolor=[('focus','#8B5CF6')]); st.configure('Side.TFrame',background='#0F0B15')
        st.configure('Side.TLabel',background='#0F0B15',foreground=muted,font=('Segoe UI',10))
        st.configure('Brand.TLabel',background='#0F0B15',foreground='#D8C9FF',font=('Segoe UI',16,'bold'))
        st.configure('Nav.TButton',background='#0F0B15',foreground=muted,anchor='w',padding=(18,14))
        st.configure('Selected.Nav.TButton',background='#241A34',foreground='#E7DBFF',anchor='w',padding=(18,14))
        st.configure('Card.TFrame',background='#15101B')
        st.configure('Card.TLabel',background='#15101B',foreground=muted,font=('Segoe UI',10))
        st.configure('Value.TLabel',background='#15101B',foreground=fg,font=('Segoe UI',15,'bold'))
        st.configure('Green.Value.TLabel',background='#15101B',foreground='#BEA6FF',font=('Segoe UI',15,'bold'))
        st.layout('Hidden.TNotebook.Tab',[])
        st.configure('Hidden.TNotebook',background=bg,borderwidth=0,tabmargins=0)
        self.visual = VisualSettings(root, st, CONFIG.parent / 'appearance.json')
        rounded_styles(root,st,self.visual)
        outer=ttk.Frame(root); outer.pack(fill='both',expand=True)
        sidebar=ttk.Frame(outer,style='Side.TFrame',padding=(18,20)); sidebar.pack(side='left',fill='y'); sidebar.configure(width=248); sidebar.pack_propagate(False)
        brand=ttk.Frame(sidebar,style='Side.TFrame'); brand.pack(fill='x',pady=(2,18))
        ttk.Label(brand,text='Stash Assistant',style='Brand.TLabel').pack(anchor='w',padx=10)
        ttk.Label(brand,text='STALZONE  /  v18.0',style='Side.TLabel').pack(anchor='w',padx=10,pady=(3,0))
        ttk.Separator(sidebar).pack(fill='x',pady=(0,18))
        ttk.Label(sidebar,text='НАВИГАЦИЯ',style='Side.TLabel',font=('Segoe UI',8)).pack(anchor='w',padx=10,pady=(0,8))
        shell=ttk.Frame(outer,padding=(26,22)); shell.pack(side='left',fill='both',expand=True)
        self.page_title=tk.StringVar(value='Маршрут')
        top=ttk.Frame(shell); top.pack(fill='x',pady=(0,18))
        top.columnconfigure(0,weight=5)
        top.columnconfigure(1,weight=3)
        header=ttk.Frame(top); header.grid(row=0,column=0,sticky='nsew',padx=(0,14))
        hero=Aurora(header,self.page_title,bg,self.visual); hero.pack(fill='x'); self.hero=hero
        controls_card=ttk.Frame(top,style='Card.TFrame',padding=(16,16)); controls_card.grid(row=0,column=1,sticky='nsew')
        ttk.Label(controls_card,text='УПРАВЛЕНИЕ',style='Card.TLabel').pack(anchor='w')
        ttk.Label(controls_card,text='Быстрый запуск цикла и аварийная остановка',style='Muted.TLabel',wraplength=260).pack(anchor='w',pady=(6,12))
        self.start_btn=ttk.Button(controls_card,text='▶  Запустить',style='Accent.TButton',command=self.start)
        self.start_btn.pack(fill='x')
        self.stop_btn=ttk.Button(controls_card,text='■  Остановить · F8',style='Stop.TButton',command=self.halt,state='disabled')
        self.stop_btn.pack(fill='x',pady=(8,0))
        self.state=tk.StringVar(value='●  Готов к запуску'); self.count=tk.StringVar(value='0 шагов'); self.quick_info=tk.StringVar(value='Ожидание запуска')
        metrics=ttk.Frame(shell); metrics.pack(fill='x',pady=(0,16))
        for i in range(3): metrics.columnconfigure(i,weight=1,uniform='m')
        card=ttk.Frame(metrics,style='Card.TFrame',padding=(16,14)); card.grid(row=0,column=0,sticky='nsew',padx=(0,10)); ttk.Label(card,text='СОСТОЯНИЕ',style='Card.TLabel').pack(anchor='w'); ttk.Label(card,textvariable=self.state,style='Green.Value.TLabel',wraplength=280).pack(anchor='w',pady=(6,2)); ttk.Label(card,text='Текущая фаза маршрута и пауза между циклами',style='Muted.TLabel',wraplength=280).pack(anchor='w')
        card2=ttk.Frame(metrics,style='Card.TFrame',padding=(16,14)); card2.grid(row=0,column=1,sticky='nsew',padx=(0,10)); ttk.Label(card2,text='ПРОГРЕСС',style='Card.TLabel').pack(anchor='w'); ttk.Label(card2,textvariable=self.count,style='Value.TLabel').pack(anchor='w',pady=(6,2)); ttk.Label(card2,text='Количество шагов и завершённых циклов',style='Muted.TLabel',wraplength=280).pack(anchor='w')
        card3=ttk.Frame(metrics,style='Card.TFrame',padding=(16,14)); card3.grid(row=0,column=2,sticky='nsew'); ttk.Label(card3,text='СЕССИЯ',style='Card.TLabel').pack(anchor='w'); ttk.Label(card3,textvariable=self.quick_info,style='Value.TLabel').pack(anchor='w',pady=(6,2)); ttk.Label(card3,text='Окно игры, режим ожидания и активный сценарий',style='Muted.TLabel',wraplength=280).pack(anchor='w')
        content_card=ttk.Frame(shell,style='Card.TFrame',padding=(18,18)); content_card.pack(fill='both',expand=True)
        tabs=ttk.Notebook(content_card,style='Hidden.TNotebook'); tabs.pack(fill='both',expand=True)
        route=ttk.Frame(tabs,padding=(2,4)); settings=ttk.Frame(tabs,padding=(4,6)); journal=ttk.Frame(tabs,padding=(4,6)); telegram=ttk.Frame(tabs,padding=(4,6)); emission=ttk.Frame(tabs,padding=(4,6))
        appearance=ttk.Frame(tabs,padding=(4,6))
        pages=[('Маршрут',route),('Настройки',settings),('Защита от выброса',emission),('Telegram',telegram),('Внешний вид',appearance),('Журнал',journal)]
        nav=[]
        def select(i):
            tabs.select(i); self.page_title.set(pages[i][0])
            for j,button in enumerate(nav):button.configure(style='Selected.Nav.TButton' if i==j else 'Nav.TButton')
        for i,(name,page) in enumerate(pages):
            tabs.add(page,text=name); button=ttk.Button(sidebar,text=name,style='Nav.TButton',command=lambda i=i:select(i)); button.pack(fill='x',pady=3); nav.append(button)
        select(0)
        ttk.Separator(sidebar).pack(side='bottom',fill='x',pady=(8,10)); ttk.Label(sidebar,text='F8  /  Аварийный стоп',style='Side.TLabel').pack(side='bottom',anchor='w',padx=10,pady=(0,8))
        ttk.Label(emission,text='Защита от выброса',style='Section.TLabel').pack(anchor='w')
        ttk.Checkbutton(emission,text='Включить защиту',variable=self.vars['emission_enabled']).pack(anchor='w',pady=10)
        for k,label in [('emission_last','Последний подтверждённый выброс (ГГГГ-ММ-ДД ЧЧ:ММ)'),('emission_lead','Запас до выброса, минут (30–50)'),('emission_duration','Ожидание после поздней границы, минут')]:
            ttk.Label(emission,text=label).pack(anchor='w',pady=(10,3)); ttk.Entry(emission,textvariable=self.vars[k],width=35).pack(anchor='w')
        ttk.Label(emission,text='Начинайте из главного меню. Программа не начнёт цикл, если он может пересечь защитный интервал. Интервал 3–4 часа. После поздней границы + 10 минут цикл возобновится. Без нового подтверждения диапазон расширяется; при пересечении окон вход блокируется до обновления времени.',wraplength=650,style='Muted.TLabel').pack(anchor='w',pady=15)
        ttk.Label(telegram,text='Уведомления Telegram',style='Section.TLabel').pack(anchor='w',pady=(0,15))
        ttk.Checkbutton(telegram,text='Уведомлять после действия сбора',variable=self.vars['telegram_enabled']).pack(anchor='w')
        for k,label in [('telegram_token','Токен от @BotFather'),('telegram_chat','Chat ID')]:
            ttk.Label(telegram,text=label).pack(anchor='w',pady=(12,4)); ttk.Entry(telegram,textvariable=self.vars[k],show='*' if k=='telegram_token' else '',width=65).pack(anchor='w')
        ttk.Checkbutton(telegram,text='Уведомлять об ошибках маршрута',variable=self.vars['telegram_errors']).pack(anchor='w',pady=12)
        ttk.Button(telegram,text='Отправить тестовое сообщение',command=self.telegram_test).pack(anchor='w')
        ttk.Label(telegram,text='Токен хранится только в локальных настройках (без шифрования). Не публикуйте их. Сбор предметов не подтверждается игрой: сообщение означает выполнение клавиши сбора.',wraplength=650,style='Muted.TLabel').pack(anchor='w',pady=15)
        ttk.Label(route,text='Маршрут и сценарий',style='Section.TLabel').pack(anchor='w'); ttk.Label(route,text='Соберите действия в нужном порядке. Двойной щелчок по строке — быстрое редактирование.',style='Muted.TLabel').pack(anchor='w',pady=(3,14))
        edit=ttk.Frame(route); edit.pack(fill='x',pady=(0,10));
        for n,(t,fn) in enumerate([('Добавить шаг',lambda:self.edit()),('Изменить',lambda:self.edit(True)),('Удалить',self.delete),('↑',lambda:self.move(-1)),('↓',lambda:self.move(1)),('Цикл тайника',self.example),('Тест шаблона',self.test_template)]): ttk.Button(edit,text=t,command=fn,style='Accent.TButton' if n==0 else 'TButton').grid(row=n//4,column=n%4,sticky='ew',padx=(0,6),pady=(0,6))
        for col in range(4):edit.columnconfigure(col,weight=1)
        table=ttk.Frame(route); table.pack(fill='both',expand=True,pady=(4,0)); self.tree=ttk.Treeview(table,columns=('action','image','xy','key','seconds'),show='headings',selectmode='browse'); scroll=ttk.Scrollbar(table,orient='vertical',command=self.tree.yview); self.tree.configure(yscrollcommand=scroll.set); scroll.pack(side='right',fill='y'); self.tree.pack(fill='both',expand=True)
        for c,t,w in [('action','Действие',220),('image','Шаблон изображения',155),('xy','X / Y',100),('key','Клавиша',85),('seconds','Секунды',85)]: self.tree.heading(c,text=t); self.tree.column(c,width=w,minwidth=60,stretch=c in ('action','image'))
        self.tree.tag_configure('even',background='#17111F'); self.tree.tag_configure('odd',background='#1B1525'); self.tree.bind('<Double-1>',lambda e:self.edit(True))
        ttk.Label(route,text='Добавь шаг или загрузи пример. Для поиска укажи обрезанный скриншот нужного объекта.',style='Muted.TLabel',wraplength=740).pack(anchor='w',pady=(10,0))
        ttk.Label(settings,text='Распознавание и управление',style='Section.TLabel').grid(row=0,column=0,columnspan=2,sticky='w',pady=(4,15))
        self.mode_label=tk.StringVar(); modes={'По изображениям':'images','По координатам':'coordinates'}
        self.mode_label.set('По изображениям'); self.mode_label.trace_add('write',lambda *_:self.vars['mode'].set(modes.get(self.mode_label.get(),'images'))); self.vars['mode'].trace_add('write',lambda *_:self.mode_label.set(next((k for k,v in modes.items() if v==self.vars['mode'].get()),'По изображениям')) if self.mode_label.get() not in modes or modes[self.mode_label.get()]!=self.vars['mode'].get() else None)
        for i,(key,label,hint) in enumerate([('confidence','Точность (0–1)','0.85 = 85% совпадения'),('delay','Задержка, сек','Пауза между шагами'),('timeout','Таймаут, сек','Максимальное ожидание шаблона'),('open_key','Открыть тайник','По умолчанию F'),('loot_key','Собрать лут','По умолчанию X')],1):
            ttk.Label(settings,text=label).grid(row=i,column=0,sticky='w',pady=7); w=ttk.Combobox(settings,textvariable=self.mode_label,values=list(modes),state='readonly',width=23) if key=='mode' else ttk.Entry(settings,textvariable=self.vars[key],width=25); w.grid(row=i,column=1,sticky='ew',padx=16); ttk.Label(settings,text=hint,style='Muted.TLabel').grid(row=i,column=2,sticky='w')
        ttk.Label(settings,text='Пауза в главном меню, сек').grid(row=8,column=0,sticky='w',pady=7); ttk.Entry(settings,textvariable=self.vars['interval'],width=25).grid(row=8,column=1,sticky='ew',padx=16); ttk.Label(settings,text='300 = 5 минут',style='Muted.TLabel').grid(row=8,column=2,sticky='w')
        ttk.Label(settings,text='Заголовок окна игры').grid(row=9,column=0,sticky='w',pady=7); ttk.Entry(settings,textvariable=self.vars['window_title'],width=25).grid(row=9,column=1,sticky='ew',padx=16); ttk.Label(settings,text='Часть заголовка окна Windows',style='Muted.TLabel').grid(row=9,column=2,sticky='w')
        ttk.Checkbutton(settings,text='Повторять маршрут автоматически',variable=self.vars['repeat']).grid(row=7,column=0,columnspan=3,sticky='w',pady=15)
        ttk.Label(journal,text='Журнал выполнения',style='Section.TLabel').pack(anchor='w',pady=(4,10)); lf=ttk.Frame(journal); lf.pack(fill='both',expand=True); self.log=tk.Text(lf,height=9,state='disabled',bg='#14101B',fg=fg,insertbackground=fg,relief='flat',padx=12,pady=12,font=('Consolas',10),wrap='word'); ls=ttk.Scrollbar(lf,command=self.log.yview); self.log.configure(yscrollcommand=ls.set); ls.pack(side='right',fill='y'); self.log.pack(fill='both',expand=True)
        footer=ttk.Frame(shell); footer.pack(fill='x',pady=(14,0)); ttk.Button(footer,text='Сохранить настройки',command=self.save).pack(side='left'); ttk.Button(footer,text='Загрузить настройки',command=self.load).pack(side='left',padx=8); ttk.Label(footer,text='STASH ASSISTANT  /  18.0',style='Muted.TLabel').pack(side='right')
        self.visual.build(appearance, hero, self.log)
        self.listener=None
        try:
            self.listener=keyboard.Listener(on_press=self.hotkey); self.listener.start()
        except Exception:
            self.listener=None; self.events.put('Глобальная F8 недоступна; используйте кнопку остановки')
        root.bind('<F8>',lambda e:self.halt()); root.after(150,self.poll); root.protocol('WM_DELETE_WINDOW',self.close)
        if CONFIG.exists(): self.load(CONFIG)
        if not self.steps and not CONFIG.exists(): self.example()
    def notify(self,d,message):
        from telegram_notify import send
        def task():
            try:
                send(d['telegram_token'].strip(),d['telegram_chat'].strip(),message)
                self.events.put('Telegram: сообщение отправлено')
            except Exception as e:self.events.put(str(e))
        threading.Thread(target=task,daemon=True).start()
    def telegram_test(self):
        self.notify({k:self.vars[k].get() for k in ('telegram_token','telegram_chat')},'Stash Assistant: тестовое уведомление')
    def hotkey(self,key):
        if key==keyboard.Key.f8: self.stop.set(); self.events.put('F8: остановка запрошена')
    def poll(self):
        batch=[]
        for _ in range(200):
            try: batch.append(time.strftime('%H:%M:%S  ')+self.events.get_nowait()+'\n')
            except queue.Empty: break
        if batch:
            at_bottom=self.log.yview()[1]>=0.995
            self.log.configure(state='normal'); self.log.insert('end',''.join(batch))
            if int(self.log.index('end-1c').split('.')[0])>2000:self.log.delete('1.0','501.0')
            if at_bottom:self.log.see('end')
            self.log.configure(state='disabled')
        running=bool(self.worker and self.worker.is_alive()); deadline=self.deadline
        self.hero.set_paused(running)
        remaining=max(0,int(deadline-time.monotonic()+0.999)) if deadline is not None else 0
        state=('●  Остановка…' if self.stop.is_set() else f'●  Меню: {remaining//60:02d}:{remaining%60:02d}' if deadline is not None else '●  '+self.phase) if running else '●  '+self.phase
        count=f'Шагов: {len(self.steps)}\nЦиклов: {self.cycles}'
        quick=f"Окно: {self.vars['window_title'].get() or '—'}" if not running and deadline is None else (f"Пауза: {remaining//60:02d}:{remaining%60:02d}" if deadline is not None else 'Маршрут активен')
        for var,value in ((self.state,state),(self.count,count),(self.quick_info,quick)):
            if var.get()!=value:var.set(value)
        for btn,value in ((self.start_btn,'disabled' if running or self.closing else 'normal'),(self.stop_btn,'normal' if running else 'disabled')):
            if str(btn.cget('state'))!=value:btn.configure(state=value)
        self.root.after(150,self.poll)
    def selected(self):
        s=self.tree.selection(); return int(s[0]) if s else None
    def refresh(self):
        selected=self.tree.selection(); position=self.tree.yview()[0]
        self.tree.delete(*self.tree.get_children())
        for i,s in enumerate(self.steps): self.tree.insert('', 'end',iid=str(i),tags=('even' if i%2==0 else 'odd',),values=(f"{i+1:02d}  {self.ACTIONS.get(s['action'],s['action'])}",Path(s['image']).name if s.get('image') else '—',f"{s.get('x','')}, {s.get('y','')}" if s.get('x') and s.get('y') else '—',s.get('key',''),s.get('seconds','')))
        if selected and self.tree.exists(selected[0]):self.tree.selection_set(selected[0])
        self.tree.yview_moveto(position)
        self.count.set(f'Шагов: {len(self.steps)}\nЦиклов: {self.cycles}')
        if hasattr(self,'quick_info'): self.quick_info.set(f"Окно: {self.vars['window_title'].get() or '—'}")
    def edit(self,existing=False):
        idx=self.selected() if existing else None
        if existing and idx is None:return
        s=self.steps[idx].copy() if idx is not None else {'action':'click','image':'','x':'','y':'','key':'w','seconds':'1'}
        win=tk.Toplevel(self.root); win.title('Настройка шага'); win.resizable(False,False); win.transient(self.root); win.grab_set()
        v={k:tk.StringVar(value=str(s.get(k,''))) for k in ['action','image','x','y','key','seconds']}
        action_label=tk.StringVar(value=self.ACTIONS.get(v['action'].get(), 'Нажать кнопку по скриншоту')); reverse={label:key for key,label in self.ACTIONS.items()}; action_label.trace_add('write',lambda *_:v['action'].set(reverse[action_label.get()]))
        for i,(k,label) in enumerate([('action','Действие'),('image','Скриншот шаблона'),('x','X экрана'),('y','Y экрана'),('key','Клавиша'),('seconds','Секунды')]):
            ttk.Label(win,text=label).grid(row=i,column=0,padx=8,pady=5,sticky='w')
            w=ttk.Combobox(win,textvariable=action_label,values=list(self.ACTIONS.values()),state='readonly',width=37) if k=='action' else ttk.Entry(win,textvariable=v[k],width=40)
            w.grid(row=i,column=1,padx=8,pady=5)
        def browse():
            p=filedialog.askopenfilename(parent=win,filetypes=[('Images','*.png *.jpg *.jpeg *.bmp')]);
            if p:v['image'].set(p)
        ttk.Button(win,text='Загрузить PNG / JPG',command=browse).grid(row=1,column=2)
        def screenshot():
            if self.worker and self.worker.is_alive():
                messagebox.showwarning('Захват','Сначала остановите бота',parent=win);return
            win.grab_release(); win.withdraw(); self.root.withdraw()
            def take():
                try: shot=pg.screenshot()
                except Exception as e:
                    restore(); messagebox.showerror('Ошибка',str(e),parent=win);return
                overlay=tk.Toplevel(self.root); overlay.attributes('-fullscreen',True); overlay.attributes('-topmost',True)
                sw,sh=overlay.winfo_screenwidth(),overlay.winfo_screenheight()
                preview=ImageTk.PhotoImage(shot.resize((sw,sh)))
                canvas=tk.Canvas(overlay,width=sw,height=sh,highlightthickness=0,cursor='crosshair');canvas.pack(fill='both',expand=True)
                canvas.create_image(0,0,image=preview,anchor='nw');canvas.image=preview
                canvas.create_text(sw//2,25,text='Выделите кнопку мышью • Esc — отмена',fill='white',font=('Segoe UI',16,'bold'))
                start=[]; rect=[None]
                def down(e):
                    start[:]=[e.x,e.y]
                    if rect[0]:canvas.delete(rect[0])
                    rect[0]=canvas.create_rectangle(e.x,e.y,e.x,e.y,outline='#8B5CF6',width=3)
                def drag(e):
                    if start:canvas.coords(rect[0],*start,e.x,e.y)
                def cancel(e=None):overlay.destroy();restore()
                def up(e):
                    if not start:return
                    x1,x2=sorted((start[0],e.x));y1,y2=sorted((start[1],e.y))
                    if x2-x1<8 or y2-y1<8:return
                    try:
                        folder=CONFIG.parent/'templates';folder.mkdir(exist_ok=True)
                        path=folder/(uuid.uuid4().hex+'.png')
                        shot.crop((round(x1*shot.width/sw),round(y1*shot.height/sh),round(x2*shot.width/sw),round(y2*shot.height/sh))).save(path)
                        v['image'].set(str(path));v['x'].set('');v['y'].set('')
                    except Exception as exc:
                        cancel();messagebox.showerror('Ошибка',str(exc),parent=win);return
                    cancel()
                canvas.bind('<ButtonPress-1>',down);canvas.bind('<B1-Motion>',drag);canvas.bind('<ButtonRelease-1>',up);overlay.bind('<Escape>',cancel);overlay.focus_force()
            def restore():
                self.root.deiconify();win.deiconify();win.grab_set();win.lift()
            self.root.after(3000,take)
        ttk.Button(win,text='Снять кнопку через 3 сек',command=screenshot).grid(row=7,column=1,pady=8)
        ttk.Label(win,text='Переключитесь в игру, затем выделите кнопку. XY не нужны.',style='Muted.TLabel').grid(row=8,column=0,columnspan=3,padx=8,pady=8)
        def capture():
            win.grab_release(); win.withdraw(); self.root.withdraw()
            def done():
                x,y=pg.position();v['x'].set(str(x));v['y'].set(str(y));v['image'].set('');self.root.deiconify();win.deiconify();win.grab_set();win.lift()
            self.root.after(3000,done)
        ttk.Button(win,text='Взять XY через 3 сек',command=capture).grid(row=2,column=2,rowspan=2)
        def commit():
            item={k:a.get() for k,a in v.items()}
            try:
                if item['seconds'] and (not __import__('math').isfinite(float(item['seconds'])) or float(item['seconds'])<0):raise ValueError()
                for k in ('x','y'):
                    if item[k]:int(item[k])
            except ValueError:messagebox.showerror('Ошибка','Проверьте координаты и секунды',parent=win);return
            if idx is None:self.steps.append(item)
            else:self.steps[idx]=item
            self.refresh();win.destroy()
        ttk.Button(win,text='Сохранить шаг',style='Accent.TButton',command=commit).grid(row=6,column=1,pady=10)
    def delete(self):
        i=self.selected()
        if i is not None:self.steps.pop(i);self.refresh()
    def move(self,d):
        i=self.selected()
        if i is not None and 0<=i+d<len(self.steps):self.steps[i],self.steps[i+d]=self.steps[i+d],self.steps[i];self.refresh();self.tree.selection_set(str(i+d))
    def example(self):
        if self.steps and not messagebox.askyesno('Пример','Заменить текущий маршрут?'):return
        self.steps=[{'action':a,'image':'','x':'','y':'','key':k,'seconds':s} for a,k,s in [('click','','0'),('find','','0'),('open','','0'),('find','','0'),('loot','','0'),('press','esc','0'),('click','','0'),('find','','0')]];self.vars['repeat'].set(True);self.refresh()
    def settings(self):
        d={k:v.get() for k,v in self.vars.items()};d['confidence']=float(d['confidence']);d['delay']=float(d['delay']);d['timeout']=float(d['timeout']);d['steps']=normalize_steps(self.steps);d['interval']=float(d['interval'])
        import math
        if not math.isfinite(d['interval']) or d['interval']<1:raise ValueError('Интервал должен быть не менее 1 секунды')
        if not all(math.isfinite(d[k]) for k in ('confidence','delay','timeout')) or not 0<d['confidence']<=1 or d['delay']<0 or d['timeout']<=0:raise ValueError('Некорректные параметры')
        if not d['window_title'].strip():raise ValueError('Укажите заголовок окна игры')
        for k in ('open_key','loot_key'):
            if d[k].lower() not in pg.KEYBOARD_KEYS:raise ValueError('Неизвестная клавиша: '+d[k])
        if d['emission_enabled']:
            datetime.strptime(d['emission_last'],'%Y-%m-%d %H:%M')
            if not 30<=int(d['emission_lead'])<=50 or not 1<=int(d['emission_duration'])<=180:raise ValueError('Проверьте интервал защиты от выброса')
        return d
    def save(self):
        try:
            tmp=CONFIG.with_suffix('.tmp');tmp.write_text(json.dumps(self.settings(),ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(CONFIG);self.events.put('Настройки сохранены');return True
        except Exception as e:messagebox.showerror('Ошибка',str(e));return False
    def load(self,path=None):
        try:
            d=json.loads((Path(path) if path else CONFIG).read_text(encoding='utf-8'))
            if not isinstance(d,dict):raise ValueError('Неверный формат настроек')
            steps=normalize_steps(d.get('steps',[]))
            for k in self.vars:
                val=d.get(k,DEFAULT[k])
                if isinstance(DEFAULT[k],bool) and not isinstance(val,bool):raise ValueError('Неверный параметр: '+k)
                if not isinstance(val,(str,int,float,bool)):raise ValueError('Неверный параметр: '+k)
            for k,v in self.vars.items():v.set(d.get(k,DEFAULT[k]))
            self.steps=steps;self.refresh();self.events.put('Настройки загружены')
        except Exception as e:messagebox.showerror('Ошибка',str(e))
    def foreground(self,d):
        if sys.platform != 'win32':raise RuntimeError('Запуск игрового сценария поддерживается только на Windows')
        from ctypes import wintypes
        u=ctypes.windll.user32
        u.GetForegroundWindow.restype=wintypes.HWND
        hwnd=u.GetForegroundWindow(); buf=ctypes.create_unicode_buffer(1024)
        u.GetWindowTextW(hwnd,buf,len(buf))
        if d['window_title'].casefold() not in buf.value.casefold():raise RuntimeError('Окно игры не активно: '+buf.value)
        return hwnd
    def test_template(self):
        if self.closing or (self.worker and self.worker.is_alive()):return
        i=self.selected()
        if i is None or not self.steps[i].get('image'):
            messagebox.showwarning('Тест','Выберите шаг со скриншотом');return
        try:d=self.settings();s=self.steps[i].copy()
        except Exception as e:messagebox.showerror('Ошибка',str(e));return
        self.stop.clear();self.phase='Тест без нажатий'
        def task():
            try:
                self.events.put('Тест: переключитесь в игру за 3 секунды')
                if self.stop.wait(3):return
                self.foreground(d);pos=self.locate(s,d)
                if pos:self.phase='Шаблон найден';self.events.put('Тест успешен, нажатий не было')
            except Exception as e:self.phase='Ошибка теста';self.events.put(str(e))
            finally:
                if self.stop.is_set():self.phase='Тест остановлен'
        self.worker=threading.Thread(target=task,daemon=True);self.worker.start()
    def start(self):
        if self.closing or (self.worker and self.worker.is_alive()):return
        try:
            d=self.settings()
            validate_start(d,pg.KEYBOARD_KEYS)
        except Exception as e:messagebox.showerror('Ошибка',str(e));return
        if not self.save():return
        self.stop.clear();self.cycles=0;self.phase='Подготовка';self.worker=threading.Thread(target=self.run,args=(d,),daemon=True);self.worker.start()
    def halt(self):self.stop.set();self.events.put('Остановка запрошена')
    def locate(self,s,d):
        template=cv2.imdecode(np.fromfile(s['image'],dtype=np.uint8),cv2.IMREAD_GRAYSCALE)
        if template is None:raise ValueError('Не удалось открыть изображение')
        h,w=template.shape
        if template.std()<1:raise ValueError('Шаблон слишком однотонный')
        until=time.monotonic()+d['timeout']; previous=None
        while not self.stop.is_set() and time.monotonic()<until:
            self.foreground(d)
            screen=cv2.cvtColor(np.asarray(pg.screenshot()),cv2.COLOR_RGB2GRAY)
            if h>screen.shape[0] or w>screen.shape[1]:raise ValueError('Шаблон больше экрана')
            from matching import unique_match
            score,x,y=unique_match(screen,template)
            if score>=d['confidence']:
                cx,cy=x+w//2,y+h//2
                if previous is not None and abs(previous[0]-cx)<=4 and abs(previous[1]-cy)<=4:
                    self.events.put(f'Найдено: {score:.2f}; X={cx}, Y={cy}');return cx,cy
                previous=(cx,cy)
            else:previous=None
            self.stop.wait(.25)
        if self.stop.is_set():return None
        raise TimeoutError('Шаблон не найден: '+s['image'])
    def run(self,d):
        self.events.put('Старт через 3 секунды — переключитесь в игру')
        try:
            if self.stop.wait(3):return
            while not self.stop.is_set():
                if d['emission_enabled']:
                    at=datetime.strptime(d['emission_last'],'%Y-%m-%d %H:%M'); lead=int(d['emission_lead']); duration=int(d['emission_duration'])
                    # Conservative upper bound for the configured cycle, including image searches and exit.
                    budget=sum(d['delay']+3+(d['timeout'] if step['action']=='find' or (step['action']=='click' and step.get('image')) else 0)+(float(step.get('seconds') or 0) if step['action'] in ('wait','hold') else 0) for step in d['steps'])+60
                    now=datetime.now(); unsafe=uncertain_window(now,at,lead,duration,budget)
                    if unsafe:
                        _, end=unsafe
                        self.phase='Защита от выброса — ожидание в меню'
                        msg='Защита: оставайтесь в главном меню. '+('Вход разрешён не раньше '+end.strftime('%H:%M') if end else 'Обновите время последнего выброса: интервалы пересекаются.')
                        self.events.put(msg)
                        if d['telegram_enabled']:self.notify(d,'STALZONE: '+msg)
                        if end is None:return
                        seconds=max(0,(end-datetime.now()).total_seconds())
                        self.deadline=time.monotonic()+seconds
                        if self.stop.wait(seconds):return
                        self.deadline=None
                        continue
                for i,s in enumerate(d['steps'],1):
                    if self.stop.is_set():break
                    self.foreground(d)
                    a=s['action'];self.phase=f'Шаг {i}: {self.ACTIONS.get(a,a)}';secs=float(s.get('seconds') or 0);self.events.put(f'Шаг {i}: {a}')
                    if a in ('find','click'):
                        pos=self.locate(s,d) if a=='find' or s.get('image') else (int(s['x']),int(s['y']))
                        if pos is None or self.stop.is_set():break
                        if a=='click':
                            self.foreground(d)
                            if not pg.onScreen(*pos):raise ValueError('Координаты вне основного экрана')
                            if not self.stop.is_set():pg.click(*pos)
                    elif a in ('open','loot','press') and not self.stop.is_set():pg.press((d['open_key'] if a=='open' else d['loot_key'] if a=='loot' else s['key']).lower())
                    elif a=='hold' and not self.stop.is_set():
                        key=s['key'].lower();pg.keyDown(key)
                        try:self.stop.wait(secs)
                        finally:pg.keyUp(key)
                    elif a=='wait':self.stop.wait(secs)
                    if self.stop.wait(d['delay']):break
                    if a=='loot' and d['telegram_enabled']:
                        self.notify(d,f'STALZONE • Цикл {self.cycles+1}\nКоманда сбора выполнена в {time.strftime("%H:%M:%S")}\nПолучение предметов не подтверждено.')
                if self.stop.is_set():break
                self.cycles+=1;self.events.put(f'Цикл {self.cycles} завершён')
                if not d['repeat']:break
                self.deadline=time.monotonic()+d['interval'];self.events.put(f'Ожидание в меню: {d["interval"]:g} сек')
                if self.stop.wait(d['interval']):break
                self.deadline=None
        except Exception as e:
            self.phase='Ошибка — см. журнал';self.events.put('Ошибка: '+str(e))
            if d['telegram_enabled'] and d['telegram_errors']:self.notify(d,'STALZONE: маршрут остановлен из-за ошибки. Подробности в журнале.')
        finally:
            self.deadline=None
            if not self.phase.startswith(('Ошибка','Защита')):self.phase='Остановлено' if self.stop.is_set() else 'Завершено'
            self.events.put('Маршрут остановлен / завершён')
    def close(self):
        if self.closing:return
        self.closing=True
        self.stop.set()
        if self.listener:self.listener.stop()
        def finish():
            if self.worker and self.worker.is_alive():self.root.after(100,finish)
            else:self.root.destroy()
        finish()

if __name__=='__main__':
    root=tk.Tk();App(root);root.mainloop()
