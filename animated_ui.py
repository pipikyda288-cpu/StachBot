import math, time
import tkinter as tk
from PIL import Image, ImageDraw, ImageTk
import numpy as np

class Aurora(tk.Canvas):
    """Animated, double-buffered dark purple gradient header."""
    def __init__(self, parent, title, bg):
        super().__init__(parent, height=128, bg=bg, highlightthickness=0, bd=0)
        self.title, self.bg = title, bg
        self.epoch = time.monotonic()
        self.photo = None
        self.mask = None
        self.size = None
        self.job = None
        self.image_id = self.create_image(0,0,anchor='nw')
        self.create_text(30,24,anchor='nw',text='STALZONE   /   РАБОЧАЯ ПАНЕЛЬ',fill='#C7B3FF',font=('Segoe UI',10,'bold'))
        self.title_id = self.create_text(30,53,anchor='nw',text=title.get(),fill='#F4EEFF',font=('Segoe UI',25,'bold'))
        self.trace = title.trace_add('write', self.change_title)
        self.bind('<Destroy>', self.cleanup, add='+')
        self.tick()

    def change_title(self,*_):
        self.itemconfigure(self.title_id,text=self.title.get())

    def tick(self):
        if self.winfo_viewable():
            w,h=self.winfo_width(),self.winfo_height()
            if w>2 and h>2:
                if self.size!=(w,h):
                    self.size=(w,h)
                    mask=Image.new('L',(w*2,h*2))
                    ImageDraw.Draw(mask).rounded_rectangle((0,0,w*2-1,h*2-1),radius=46,fill=255)
                    self.mask=mask.resize((w,h),Image.Resampling.LANCZOS)
                    self.base=Image.new('RGB',(w,h),self.bg)
                t=(time.monotonic()-self.epoch)*2*math.pi/14.0
                x=np.linspace(0,1,320)[None,:]
                y=np.linspace(0,1,80)[:,None]
                g1=np.exp(-((x-(0.18+0.11*math.sin(t)))**2/0.030 + (y-(0.30+0.04*math.cos(t*0.8)))**2/0.18))
                g2=np.exp(-((x-(0.72+0.10*math.cos(t*0.9)))**2/0.040 + (y-(0.72+0.05*math.sin(t*0.7)))**2/0.22))
                g3=np.exp(-((x-(0.48+0.08*math.sin(t*0.6+1.3)))**2/0.060 + (y-(0.12+0.03*math.cos(t*0.7)))**2/0.16))
                base=np.array([15.0,11.0,22.0])
                rgb=(base + g1[...,None]*np.array([38.0,15.0,96.0]) + g2[...,None]*np.array([64.0,26.0,132.0]) + g3[...,None]*np.array([28.0,12.0,72.0]))
                vignette=(0.92 + 0.08*np.cos((x-0.5)*math.pi))[...,None]
                rgb=np.clip(rgb*vignette,0,255).astype('uint8')
                gradient=Image.fromarray(rgb).resize((w,h),Image.Resampling.BILINEAR)
                photo=ImageTk.PhotoImage(Image.composite(gradient,self.base,self.mask),master=self)
                self.itemconfigure(self.image_id,image=photo)
                self.photo=photo
        self.job=self.after(33,self.tick)

    def cleanup(self,event):
        if event.widget is not self:
            return
        if self.job is not None:
            self.after_cancel(self.job)
        self.title.trace_remove('write',self.trace)


def rounded_styles(root, st):
    root._ui_images=[]
    specs=[
        ('TButton','#17121F','#1D1629','#120F18','#14101B'),
        ('Accent.TButton','#7B4CF1','#8960F7','#6536DA','#2A2140'),
        ('Stop.TButton','#241421','#2E1728','#1A101A','#15111A'),
        ('Nav.TButton','#110C17','#161022','#1C1430','#110C17'),
        ('Selected.Nav.TButton','#261A38','#2C1E44','#201532','#261A38'),
    ]
    for n,normal,hover,pressed,disabled in specs:
        imgs=[]
        for color in (normal,hover,pressed,disabled):
            im=Image.new('RGBA',(80,80))
            ImageDraw.Draw(im).rounded_rectangle((0,0,79,79),radius=23,fill=color)
            imgs.append(ImageTk.PhotoImage(im.resize((40,40),Image.Resampling.LANCZOS),master=root))
        root._ui_images.extend(imgs)
        el='Rounded'+n.replace('.','')
        st.element_create(el,'image',imgs[0],('disabled',imgs[3]),('pressed',imgs[2]),('active',imgs[1]),border=13,sticky='nsew')
        st.layout(n,[(el,{'sticky':'nsew','children':[('Button.padding',{'sticky':'nsew','children':[('Button.label',{'sticky':'nsew'})]})]})])
    st.layout('Hidden.TNotebook',[('Notebook.client',{'sticky':'nsew'})])
    st.configure('Treeview',borderwidth=0,relief='flat',lightcolor='#17111F',darkcolor='#17111F',bordercolor='#17111F')
