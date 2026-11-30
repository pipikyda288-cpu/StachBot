import math, time, json
import tkinter as tk
from tkinter import ttk, font, messagebox
from PIL import Image, ImageDraw, ImageTk, ImageColor
import numpy as np

DEFAULT_VISUAL = dict(font='Segoe UI Variable Text', size=11, accent='Фиолетовый', motion=True, speed='Медленно', glass=True, radius='Мягкие', performance='Экономичный')
COLORS={'Фиолетовый':'#9B6DFF','Лавандовый':'#B08BFF','Индиго':'#7681FF','Аметист':'#C06DCC'}

def mix(a,b,t):
    a,b=ImageColor.getrgb(a),ImageColor.getrgb(b)
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))

class VisualSettings:
    def __init__(self,root,style,path):
        self.root,self.style,self.path=root,style,path
        d=DEFAULT_VISUAL.copy()
        try:
            raw=json.loads(path.read_text(encoding='utf-8'))
            if isinstance(raw,dict): d.update({k:raw[k] for k in d if k in raw})
        except (OSError,ValueError): pass
        self.families=sorted(set(font.families(root)))
        if not isinstance(d['font'],str) or d['font'] not in self.families: d['font']=next((f for f in ('Segoe UI Variable Text','Segoe UI','DejaVu Sans','Arial') if f in self.families),'TkDefaultFont')
        if type(d['size']) is not int or not 9<=d['size']<=13:d['size']=11
        for k,options in [('accent',COLORS),('speed',('Медленно','Средне','Быстро')),('radius',('Мягкие','Сильные','Малые')),('performance',('Экономичный','Плавный','Статичный'))]:
            if not isinstance(d[k],str) or d[k] not in options:d[k]=DEFAULT_VISUAL[k]
        for k in ('motion','glass'):
            if type(d[k]) is not bool:d[k]=True
        self.v={k:tk.BooleanVar(root,value=x) if isinstance(x,bool) else tk.IntVar(root,value=x) if isinstance(x,int) else tk.StringVar(root,value=x) for k,x in d.items()}
        self.images={}; self.hero=None; self.log=None; self.pending=None; self.card_image=None
    def get(self,k): return self.v[k].get()
    def build(self,page,hero,log):
        self.hero,self.log=hero,log
        ttk.Label(page,text='Персонализация',style='Section.TLabel').pack(anchor='w')
        ttk.Label(page,text='Изменения видны сразу. Настройки оформления сохраняются отдельно.',style='Muted.TLabel').pack(anchor='w',pady=(4,15))
        grid=ttk.Frame(page); grid.pack(fill='x'); grid.columnconfigure(1,weight=1)
        for i,(k,label,values) in enumerate([('font','Шрифт',self.families),('size','Размер текста',list(range(9,14))),('accent','Акцент',list(COLORS)),('radius','Скругление',['Малые','Мягкие','Сильные']),('speed','Скорость градиента',['Медленно','Средне','Быстро']),('performance','Производительность',['Экономичный','Плавный','Статичный'])]):
            ttk.Label(grid,text=label).grid(row=i,column=0,sticky='w',pady=6,padx=(0,20))
            ttk.Combobox(grid,textvariable=self.v[k],values=values,state='readonly',width=26).grid(row=i,column=1,sticky='w',pady=6)
        ttk.Checkbutton(page,text='Анимация градиента',variable=self.v['motion']).pack(anchor='w',pady=(12,4))
        ttk.Checkbutton(page,text='Стеклянный эффект',variable=self.v['glass']).pack(anchor='w',pady=4)
        row=ttk.Frame(page);row.pack(fill='x',pady=14)
        ttk.Button(row,text='Сохранить оформление',style='Accent.TButton',command=self.save).pack(side='left')
        ttk.Button(row,text='Сбросить',command=self.reset).pack(side='left',padx=8)
        for v in self.v.values():v.trace_add('write',self.schedule)
        self.apply()
    def schedule(self,*_):
        if self.pending is not None:self.root.after_cancel(self.pending)
        self.pending=self.root.after_idle(self.apply)
    def apply(self):
        self.pending=None; f=self.get('font'); n=self.get('size'); st=self.style
        for name,delta,weight in [('.',0,'normal'),('TLabel',0,'normal'),('TButton',0,'normal'),('Accent.TButton',0,'bold'),('Section.TLabel',4,'bold'),('Title.TLabel',12,'bold'),('Brand.TLabel',5,'bold'),('Side.TLabel',-1,'normal'),('Card.TLabel',-1,'normal'),('Value.TLabel',3,'bold'),('Green.Value.TLabel',3,'bold'),('Treeview',0,'normal'),('Treeview.Heading',0,'bold'),('TEntry',0,'normal'),('TCombobox',0,'normal'),('TCheckbutton',0,'normal')]:
            st.configure(name,font=(f,n+delta,weight))
        self.root.option_add('*Font',(f,n)); st.configure('Treeview',rowheight=max(34,round((n+15)*float(self.root.tk.call('tk','scaling')))))
        accent=COLORS[self.get('accent')]; st.configure('Green.Value.TLabel',foreground=accent); st.configure('Brand.TLabel',foreground=accent); st.configure('Selected.Nav.TButton',foreground='#E2D5FF'); st.map('Treeview',background=[('selected',accent)])
        if self.log:self.log.configure(font=(f,n))
        if self.hero:self.hero.restyle()
        update_images(self)
        if self.card_image: self.card_image.paste(render_tile('#17111F',{'Малые':8,'Мягкие':14,'Сильные':20}[self.get('radius')],self.get('glass')))
    def save(self):
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True); tmp=self.path.with_suffix('.tmp');tmp.write_text(json.dumps({k:v.get() for k,v in self.v.items()},ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(self.path)
        except OSError as e:messagebox.showerror('Оформление',str(e));return
        messagebox.showinfo('Оформление','Настройки сохранены')
    def reset(self):
        for k,v in DEFAULT_VISUAL.items():self.v[k].set(v if k!='font' or v in self.families else next((f for f in ('Segoe UI','DejaVu Sans','Arial') if f in self.families),'TkDefaultFont'))

class Aurora(tk.Canvas):
    """Cache geometry and keep a single Tk image. Suspend rendering when inactive."""
    def __init__(self,parent,title,bg,visual):
        super().__init__(parent,height=128,bg=bg,highlightthickness=0,bd=0)
        self.title,self.bg,self.visual=title,bg,visual
        self.epoch=time.monotonic(); self.photo=None; self.job=None; self.last=None
        self.geometry_key=None; self.paused=False; self.rendered_frames=0
        self.x=np.linspace(0,1,192,dtype=np.float32)[None,:]
        self.y=np.linspace(0,1,40,dtype=np.float32)[:,None]
        self.gloss=np.exp(-self.y*7)[...,None]*9
        self.image_id=self.create_image(0,0,anchor='nw')
        self.sub=self.create_text(30,24,anchor='nw',text='STALZONE   /   РАБОЧАЯ ПАНЕЛЬ',fill='#B9A8D7')
        self.title_id=self.create_text(30,53,anchor='nw',text=title.get(),fill='#ECE5F7')
        self.trace=title.trace_add('write',lambda *_:self.itemconfigure(self.title_id,text=title.get()))
        self.bind('<Destroy>',self.cleanup,add='+'); self.restyle(); self.tick()
    def restyle(self):
        f=self.visual.get('font'); n=self.visual.get('size')
        self.itemconfigure(self.sub,font=(f,n-1,'bold')); self.itemconfigure(self.title_id,font=(f,n+13,'bold')); self.last=None
    def set_paused(self,value):
        self.paused=bool(value)
    def tick(self):
        delay=300
        if self.winfo_viewable():
            w,h=self.winfo_width(),self.winfo_height()
            mode=self.visual.get('performance')
            motion=self.visual.get('motion') and mode!='Статичный' and not self.paused
            key=(w,h,self.visual.get('accent'),self.visual.get('glass'),self.visual.get('radius'))
            delay=83 if mode=='Экономичный' else 40 if mode=='Плавный' else 300
            if not motion: delay=300
            if w>2 and h>2 and (motion or key!=self.last):
                geom=(w,h,key[4])
                if geom!=self.geometry_key:
                    mask=Image.new('L',(w*2,h*2)); r={'Малые':12,'Мягкие':20,'Сильные':28}[key[4]]
                    ImageDraw.Draw(mask).rounded_rectangle((0,0,w*2-1,h*2-1),radius=r*2,fill=255)
                    self.mask=mask.resize((w,h),Image.Resampling.LANCZOS)
                    self.base=Image.new('RGB',(w,h),self.bg)
                    self.geometry_key=geom
                t=(time.monotonic()-self.epoch)*2*math.pi/({'Медленно':24,'Средне':15,'Быстро':8}[self.visual.get('speed')])
                x,y=self.x,self.y
                a=np.exp(-((x-(.23+.12*math.sin(t)))**2/.13+(y-.18)**2/.55))
                b=np.exp(-((x-(.80+.10*math.cos(t)))**2/.12+(y-.85)**2/.6))
                tint=np.array(ImageColor.getrgb(COLORS[key[2]]),dtype=np.float32)
                rgb=np.array([13.,9.,20.],dtype=np.float32)+a[...,None]*tint*.38+b[...,None]*tint*.25
                if key[3]:rgb+=self.gloss
                im=Image.fromarray(np.clip(rgb,0,255).astype('uint8')).resize((w,h),Image.Resampling.BILINEAR)
                frame=Image.composite(im,self.base,self.mask)
                if self.photo is None or self.photo.width()!=w or self.photo.height()!=h:
                    self.photo=ImageTk.PhotoImage(frame,master=self); self.itemconfigure(self.image_id,image=self.photo)
                else:self.photo.paste(frame)
                self.last=key; self.rendered_frames+=1
        self.job=self.after(delay,self.tick)
    def cleanup(self,event):
        if event.widget is self:
            if self.job is not None:self.after_cancel(self.job)
            self.title.trace_remove('write',self.trace)

def render_tile(color,r,glass,pressed=False):
    im=Image.new('RGBA',(96,96)); mask=Image.new('L',im.size); d=ImageDraw.Draw(mask); d.rounded_rectangle((2,2,93,93),radius=r*2,fill=255); layer=Image.new('RGB',im.size);draw=ImageDraw.Draw(layer)
    for y in range(96):draw.line((0,y,96,y),fill=mix(color,'#C5A9EE',(.10*(1-y/95) if glass and not pressed else 0)))
    im.paste(layer,(0,0),mask); d=ImageDraw.Draw(im);d.rounded_rectangle((2,2,93,93),radius=r*2,outline=mix(color,'#B39ACC',.22 if glass else .10)+(255,),width=2); return im.resize((48,48),Image.Resampling.LANCZOS)

def specs(v):
    a=COLORS[v.get('accent')]; return [('TButton','#1B1526','#30243E','#110D19','#15111C'),('Accent.TButton',a,'#AB86E0','#57347D','#292039'),('Stop.TButton','#2D1C2B','#44273D','#1D111C','#15111C'),('Nav.TButton','#110C17','#251A33','#171021','#110C17'),('Selected.Nav.TButton','#302141','#403054','#22172F','#302141')]

def update_images(v):
    r={'Малые':8,'Мягкие':14,'Сильные':20}[v.get('radius')]
    for name,*colors in specs(v):
        for i,c in enumerate(colors):
            if (name,i) in v.images:v.images[name,i].paste(render_tile(c,r,v.get('glass'),i==2))

def rounded_styles(root,st,v):
    for name,*colors in specs(v):
        imgs=[]
        for i,c in enumerate(colors):
            # PIL PhotoImage supports replacement without rebuilding ttk elements.
            img=ImageTk.PhotoImage(render_tile(c,14,True,i==2),master=root);v.images[name,i]=img;imgs.append(img)
        el='Glass'+name.replace('.','');st.element_create(el,'image',str(imgs[0]),('disabled',str(imgs[3])),('pressed',str(imgs[2])),('active',str(imgs[1])),border=22,sticky='nsew');st.layout(name,[(el,{'sticky':'nsew','children':[('Button.padding',{'sticky':'nsew','children':[('Button.label',{'sticky':'nsew'})]})]})]);st.map(name,padding=[('pressed',(13,11,13,7)),('!pressed',(13,9,13,9))])
    v.card_image=ImageTk.PhotoImage(render_tile('#17111F',14,True),master=root)
    st.element_create('GlassCard','image',str(v.card_image),border=22,sticky='nsew')
    st.layout('Card.TFrame',[('GlassCard',{'sticky':'nsew','children':[('Frame.padding',{'sticky':'nsew'})]})])
    st.layout('Hidden.TNotebook',[('Notebook.client',{'sticky':'nsew'})]);st.configure('Treeview',borderwidth=0,relief='flat',lightcolor='#17111F',darkcolor='#17111F',bordercolor='#17111F')
