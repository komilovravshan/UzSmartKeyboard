"""Local interface and user preferences for UzSmartKeyboard."""
import ctypes as C
import json, os, queue, re, sqlite3, sys, time, winreg
import tkinter as tk
from tkinter import messagebox, filedialog
from pathlib import Path
from file_converter import convert_file as convert_document
import startup

NAME='UzSmartKeyboard'
TITLE='UzSmartKeyboard  ·  R7.7 Professional'
PREFS=r'Software\UzSmartKeyboard'
RUN=r'Software\Microsoft\Windows\CurrentVersion\Run'
GUIDE=[('sh','ş'),('ch','ç'),("o'",'ö'),("g'",'ğ'),('ng','ŋ')]
COLOR=dict(bg='#d9d9d9',card='#f2f5fb',side='#e5ebf5',text='#101828',muted='#475569',blue='#0057ff',accent='#0045e8',line='#b8c5d9',hover='#c4ddff',off='#94a3b8')
DARK=dict(bg='#1a1a1a',card='#242931',side='#313844',text='#f4f7ff',muted='#c1ccde',blue='#165eda',accent='#88baff',line='#455068',hover='#374a65',off='#8493ab')
PAGES=['Umumiy','Harflar','Dasturlar','Luğat','Tezkor tugmalar','Yöriqnoma']
def read(k,default,path=PREFS):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path) as h:return winreg.QueryValueEx(h,k)[0]
    except OSError:return default

def put(k,value,path=PREFS):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,path) as h:
        if value is None:
            try:winreg.DeleteValue(h,k)
            except FileNotFoundError:pass
        else:winreg.SetValueEx(h,k,0,winreg.REG_DWORD if isinstance(value,int) else winreg.REG_SZ,value)

def defaults():
    return dict(night=False,backspace_undo=False,sentence_review=False,strict_off=False,letters_only=False,undo_key='F8',mode='Auto',ken_enabled=True,autocorrect=True,double_space=True,capitalize=True,ng=True,english=True,automatic=True,auto_restore=True,animations=True,
                disabled=[],blocked=[],sites=[],custom={},shortcuts='RKS',groups=[],hemis=True)

def load_preferences(groups):
    p=defaults()
    p['groups']=list(groups)
    try:
        saved=json.loads(read('Options3','{}'))
        if isinstance(saved,dict):
            for k,v in p.items():
                if isinstance(saved.get(k),type(v)):p[k]=saved[k]
        if not saved:
            old=json.loads(read('Options','{}'))
            if isinstance(old.get('custom'),dict):p['custom']=old['custom']
            if isinstance(old.get('blocked'),list):p['blocked']=old['blocked']
    except (ValueError,AttributeError):pass
    p['custom']={k:v for k,v in p['custom'].items() if isinstance(k,str) and isinstance(v,str) and re.fullmatch("[a-z']{1,64}",k) and re.fullmatch("[a-zöğşçŋ']{1,64}",v)}
    if not re.fullmatch('[A-Z]{3}',p['shortcuts']) or (p['shortcuts'][0]=='U' and not read('Version32',0)):
        p['shortcuts']='RKS'
    if p['undo_key'] not in ('F7','F8','F9','F10','OFF'):p['undo_key']='F8'
    for key in ('disabled','blocked','sites','groups'):
        p[key]=[value for value in p[key] if isinstance(value,str)]
    return p

def configure_engine(kb,p,groups):
    kb.revision+=1
    kb.inspector_ready=False
    kb.ready=None
    kb.forget_input()
    kb.undo_vk={'F7':118,'F8':119,'F9':120,'F10':121}.get(p['undo_key'],0)
    kb.engine.letters_only=p['letters_only']
    kb.engine.strict_off=p['strict_off']
    kb.sentence_review=p['sentence_review']
    kb.mode=p['mode']
    kb.double_space=p['double_space']
    kb.backspace_undo=p.get('backspace_undo',False)
    kb.capitalize=p['capitalize']
    kb.engine.ken_enabled=p['ken_enabled']
    kb.engine.autocorrect=p['autocorrect']
    kb.automatic=p['automatic']
    kb.groups=frozenset(groups).intersection(p['groups'])
    kb.blocked=frozenset(p['blocked'])
    kb.sites=tuple(p['sites'])+(() if p['hemis'] else ('hemis',))
    changed=kb.shortcuts!=p['shortcuts']
    kb.shortcuts=p['shortcuts']
    if changed and not kb.active:kb.request_bind()
    kb.engine.ng=p['ng']
    kb.engine.auto_restore=p['auto_restore']
    kb.engine.disabled=frozenset(p['disabled'])
    kb.engine.english=p['english']
    kb.engine.custom=p['custom'].copy()
    kb.refresh.set()

def blend(a,b,t):
    return '#'+''.join('%02x'%round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (1,3,5))

class Panel:
    def __init__(self,root,app,kb,groups,tray,close,preferences=None):
        self.root=root
        self.app=app
        self.kb=kb
        self.engine=kb.engine
        self.groups=groups
        self.tray=tray
        self.close=close
        self.c=COLOR
        self.p=load_preferences(groups) if preferences is None else preferences
        self.c=DARK if self.p['night'] else COLOR
        if preferences is None:self.apply()
        if read('TSF9',0) and os.name=='nt':
            try:
                from tsf9 import Channel
                kb.tsf=Channel(root.winfo_id())
            except Exception:
                kb.tsf=None
                kb.note_skip('tsf_startup')
        for obsolete in ('Theme','TotalWords','TodayWords','Day','Seconds'):
            try:put(obsolete,None)
            except OSError:pass
        self.err=''
        self.win=self.welcome=None
        self.toast=None
        self.busy=False
        limit=min((root.winfo_screenheight()-90)/570,(root.winfo_screenwidth()-30)/660)
        dpi=min(limit,max(1,root.winfo_fpixels('1i')/96))
        self.sc=max([n for n in (.70,.8,.9,1,1.1,1.25,1.5,1.75,2,2.25,2.5) if n<=dpi+.005] or [.70])
        self.scale=lambda x: round(x*self.sc)
        from tkinter import font
        self.family='Inter' if 'Inter' in font.families(root) else 'Manrope'
        # Keep Titanium assets whenever present. Archive-only installations
        # can use the same panel layout without requiring pre-rendered PNGs.
        assets=app.parent/'assets' if app.name=='src' else app
        try:
            self.art=tk.PhotoImage(file=str(assets/('titanium%d.png'%round(self.sc*100))))
            self.icons={k:tk.PhotoImage(file=str(assets/('v4'+k+str(round(self.sc*100))+'.png'))) for k in ['modal','track1_','track0_','thumb0_','mini1_','mini0_','dot0_']+['row%d_'%n for n in range(5)]}
        except tk.TclError:
            self.art=None
            self.icons={}
        self.anim={}
        root.title(TITLE)
        root.resizable(False,False)
        root.configure(bg=self.c['bg'])
        try:root.iconbitmap(default=str((app.parent if app.name=='src' else app)/'Uz.ico'))
        except tk.TclError:pass
        self.canvas=tk.Canvas(root,width=self.scale(660),height=self.scale(570),bd=0,highlightthickness=0,takefocus=True)
        self.canvas.pack()
        self.canvas.bind('<Motion>',self.move)
        self.canvas.bind('<Leave>',lambda e:self.hover(''))
        self.canvas.bind('<ButtonPress-1>',self.press)
        self.canvas.bind('<ButtonRelease-1>',self.release)
        root.bind('<space>',lambda e:self.switch() if e.widget.winfo_toplevel()==root and not self.win and not self.welcome else None)
        root.bind('<Escape>',lambda e:(self.cancel() if self.win else self.hide()) if e.widget.winfo_toplevel()==root else None)
        self.over=self.clicked=''
        self.position=float(kb.active)
        self.center(root,660,570)
        self.menu=tk.Menu(root,tearoff=False)
        for title,func in [('Oynani oçiş',self.show),('Faylni ögiriş…',self.convert_file),('ON / OFF',self.switch),('Sozlamalar',self.settings),('Yöriqnoma',lambda:self.settings(5))]:
            self.menu.add_command(label=title,command=func)
        self.menu.add_separator()
        self.menu.add_command(label='Dasturdan çiqiş',command=self.close)
        if tray:
            tray.menu=self.menu
            tray.reveal=self.show
            tray.color(kb.active,kb.operational)
        root.protocol('WM_DELETE_WINDOW',self.hide)
        root.bind('<Button-3>',lambda e:self.menu.tk_popup(e.x_root,e.y_root) if not self.win else None)
        self.draw()
    def center(self,w,width,height):
        x,y=self.scale(width),self.scale(height)
        w.geometry('%dx%d+%d+%d'%(x,y,max(0,(w.winfo_screenwidth()-x)//2),max(0,(w.winfo_screenheight()-y)//2-20)))
    def font(self,px,weight='normal'):
        return (self.family,-max(9,self.scale(px)),'bold' if weight in ('bold','semi') else 'normal')
    def apply(self):
        self.c=DARK if self.p['night'] else COLOR
        configure_engine(self.kb,self.p,self.groups)
    def convert_file(self):
        if not self.kb.active or self.busy:return
        source=filedialog.askopenfilename(parent=self.root,title='Faylni tanlang',filetypes=[
            ('Word hujjatlari','*.docx *.docm *.dotx *.dotm'),
            ('Office jadvallari','*.xlsx *.xlsm *.xltx *.xltm'),
            ('Taqdimotlar','*.pptx *.pptm *.potx *.potm'),
            ('Matn fayllari','*.txt *.md *.csv'),('Barcha fayllar','*.*')])
        if not source:return
        path=Path(source)
        destination=filedialog.asksaveasfilename(parent=self.root,title='O‘girilgan nusxani saqlash',
            initialdir=str(path.parent),initialfile=path.stem+'_uzsmart'+path.suffix,
            defaultextension=path.suffix,filetypes=[('Asl formatni saqlash','*'+path.suffix)])
        if not destination:return

        if not self.kb.active or self.busy:return
        self.busy=True
        import threading,copy
        engine=copy.copy(self.engine)
        revision=self.kb.revision
        def work():
            try:
                convert_document(path,destination,engine,lambda:self.kb.active and self.kb.revision==revision and not self.kb.stop.is_set())
                self.kb.status.put(('result','Nusxa tayyor. Asl fayl saqlandi.'))
            except Exception:
                self.kb.status.put(('result','Nusxa yaratilmadi. Fayl va ruxsatlarni tekşiriŋ.'))
        threading.Thread(target=work,daemon=True).start()
    def show(self):
        self.root.deiconify()
        self.root.state('normal')
        self.root.lift()
        self.root.attributes('-topmost',True)
        self.root.after(180,lambda:self.root.attributes('-topmost',False))
        self.root.focus_force()
        self.draw()
        for w in (self.win,self.welcome):
            if w and w.winfo_exists():w.lift()
        if not read('WelcomeSeen',0) and not self.welcome:self.root.after(350,self.first_run)
    def hide(self):
        if self.win:self.cancel()
        if self.tray and self.tray.ok:self.root.withdraw()
        else:self.root.iconify()
    def animate(self,key,ms,func):
        if key in self.anim:self.root.after_cancel(self.anim.pop(key))
        begin=time.monotonic()
        def tick():
            t=min(1,(time.monotonic()-begin)*1000/ms) if self.p['animations'] and self.root.winfo_viewable() else 1
            func(1-(1-t)**3)
            if t<1:self.anim[key]=self.root.after(16,tick)
            else:self.anim.pop(key,None)
        tick()
    def switch(self):
        if self.err:
            messagebox.showerror(NAME,self.err,parent=self.root)
            return
        try:put('Enabled',int(not self.kb.active))
        except OSError:
            messagebox.showerror(NAME,'ON/OFF sozlamasi saqlanmadi.',parent=self.root)
            return
        self.kb.toggle()
        if self.tray:self.tray.color(self.kb.active,self.kb.operational)
        old=self.position
        new=float(self.kb.active)
        def paint(t):
            self.position=old+(new-old)*t
            self.draw()
        self.animate('switch',200,paint)
    def hit(self,e):
        x,y=e.x/self.sc,e.y/self.sc
        if 20<x<640:
            if 20<y<198:return 'toggle'
            if 214<y<330:return 'letters'
            if 345<y<429:return 'docs'
            if 445<y<517:
                if x<322:return 'settings'
                if x>338:return 'guide'
        return ''
    def move(self,e):self.hover(self.hit(e))
    def hover(self,key):
        if self.over==key:return
        self.over=key
        self.canvas.config(cursor='hand2' if key else '')
        self.draw()
    def press(self,e):
        self.clicked=self.hit(e)
        self.draw()
    def release(self,e):
        key=self.clicked
        self.clicked=''
        self.draw()
        if self.hit(e)==key:
            func={'guide':lambda:self.settings(5),'toggle':self.switch,'letters':lambda:self.settings(1),'docs':lambda:self.settings(5,True),'settings':self.settings}.get(key)
            if func:func()
    def draw(self):
        c,s=self.canvas,self.scale
        c.delete('all')
        if self.p['night'] or self.art is None:
            c.configure(bg=self.c['bg'])
            def card(x,y,r,b,fill='card',d=15):
                coords=(x+d,y,r-d,y,r,y,r,y+d,r,b-d,r,b,r-d,b,x+d,b,x,b,x,b-d,x,y+d,x,y)
                c.create_polygon(*map(s,coords),smooth=True,fill=self.c[fill],outline=self.c['line'])
            for box in [(20,20,640,200),(20,215,640,332),(20,347,640,432),(20,447,322,517),(338,447,640,517)]:card(*box)
            for x in range(208,453,61):card(x-23,265,x+23,310,'side',9)
            for x,y,t in [(55,242,'ϟ'),(55,385,'≡'),(57,481,'⚙'),(378,481,'?'),(296,481,'›'),(614,481,'›')]:
                c.create_text(s(x),s(y),text=t,fill=self.c['accent'],font=self.font(23,'bold'))
        else:
            c.configure(bg=self.c['bg'])
            c.create_image(0,0,image=self.art,anchor='nw')
        def txt(x,y,v,size=15,w='normal',col='text',a='center',key=None):
            y+=2 if key and self.clicked==key else 0
            color='accent' if key and self.over==key else col
            c.create_text(s(x),s(y),text=v,font=self.font(size,w),fill=self.c.get(color,color),anchor=a)
        active=self.kb.active
        y=73+(2 if self.clicked=='toggle' else 0)
        available=getattr(self.kb,'operational',active)
        track=self.icons.get('track1_' if self.position>=.5 and available else 'track0_')
        if track:
            c.create_image(s(330),s(y),image=track)
        else:
            shade=self.c['blue' if available else 'off']
            c.create_line(s(295),s(y),s(365),s(y),width=s(56),fill=shade,capstyle='round')
        x=295+self.position*70
        if self.position>.7 or self.position<.3:txt(307 if self.position>.7 else 353,y,('ON' if available else '…') if self.position>.7 else 'OFF',21,'bold','white')
        if track:c.create_image(s(x),s(y),image=self.icons['thumb0_'])
        else:c.create_oval(s(x-23),s(y-23),s(x+23),s(y+23),fill='white',outline='')
        stalled=active and getattr(self.kb,'inspection_stalled',False)
        unavailable=active and not available
        txt(330,130,('Ulaniş tiklanmoqda' if unavailable else 'Dastur faol') if active else 'Dastur töxtatilgan',26,'bold')
        txt(330,163,('Matn maydoni javob bermayapti' if stalled else 'Klaviatura bilan aloqa uzildi' if unavailable else ('Mos ilovalarda avtomatik almaştiriş yoqilgan' if self.kb.automatic else 'Faqat belgilangan matn ögiriladi')) if active else 'Davom etiş uçun OFF tugmasini bosiŋ',15,'mid','muted')
        txt(82,242,'Avtomatik almaştiriş',18,'bold','text','w','letters')
        for i,(key,v) in enumerate(GUIDE):
            enabled=available and self.kb.automatic and key not in self.engine.disabled and (key!='ng' or self.engine.ng)
            txt(208+61*i,287,v.upper(),23,'semi','accent' if enabled else 'off')
        txt(110,366,'Hujjatlar bilan işlaş',18,'bold','text','w','docs')
        c.create_rectangle(s(101),s(377),s(244),s(421),fill=self.c['card'],outline='')
        txt(174,398,'Matnni belgilaŋ',14,'semi','text')
        for x,t in zip([253,308,346,380,414,443],['→','Ctrl','+','Alt','+',self.kb.shortcuts[0]]):
            txt(x,398,t,20 if t=='→' else 14,'semi','accent' if t not in '+→' else 'muted')
        txt(615,370,'Word · 500 tadan',12,'normal','muted','e','docs')
        txt(615,399,'Qanday işlaydi?',14,'semi','muted','e','docs')
        txt(97,481,'Sozlamalar',18,'semi','text','w','settings')
        txt(415,481,'Yöriqnoma',18,'semi','text','w','guide')
        txt(330,544,'© Komilov Ravshan',11,'normal','muted')
    def first_run(self):
        if read('WelcomeSeen',0) or self.welcome:return
        c=self.c
        w=self.welcome=tk.Toplevel(self.root,bg=c['card'],padx=self.scale(24),pady=self.scale(24))
        w.title('Xuş kelibsiz')
        w.transient(self.root)
        w.resizable(False,False)
        def finish(guide):
            put('WelcomeSeen',1)
            self.welcome=None
            w.destroy()
            if guide:self.settings(5)
        tk.Label(w,text='UzSmartKeyboard’ga xuş kelibsiz!',font=self.font(21,'bold'),fg=c['text'],bg=c['card']).pack(anchor='w')
        tk.Label(w,text='İşni boşlaşdan oldin qisqa yöriqnomani öqib çiqişni tavsiya qilamiz. Uni keyin ham Sozlamalardan oça olasiz.'.replace('İ','I'),wraplength=self.scale(400),font=self.font(15),justify='left',fg=c['muted'],bg=c['card']).pack(anchor='w',pady=self.scale(12))
        row=tk.Frame(w,bg=c['card'])
        row.pack(fill='x',pady=(self.scale(12),0))
        self.btn(row,'Yöriqnomani öqiş',lambda:finish(True),True).pack(side='left')
        self.btn(row,'Davom etiş',lambda:finish(False)).pack(side='right')
        w.update_idletasks()
        w.geometry('+%d+%d'%((w.winfo_screenwidth()-w.winfo_reqwidth())//2,(w.winfo_screenheight()-w.winfo_reqheight())//2))
        w.protocol('WM_DELETE_WINDOW',lambda:finish(False))
        w.grab_set()
    def btn(self,parent,text,func,primary=False):
        c=self.c
        bg=c['blue'] if primary else c['side']
        b=tk.Button(parent,text=text,command=func,font=self.font(14,'semi'),fg='white' if primary else c['text'],bg=bg,activebackground=c['hover'],activeforeground=c['text'],padx=self.scale(14),pady=self.scale(8),cursor='hand2',bd=0,relief='flat',highlightthickness=0)
        b.bind('<Enter>',lambda e:b.configure(bg=blend(bg,c['accent'],.12)))
        b.bind('<Leave>',lambda e:b.configure(bg=bg))
        return b
    def cancel(self):
        if self.win:
            self.root.unbind('<MouseWheel>')
            self.win.destroy()
            self.win=None
            self.root.focus_force()
    def settings(self,page=0,docs=False):
        if self.welcome:return
        if self.win:
            self.show()
            self.docs=docs
            self.page(page)
            return
        self.show()
        c,s=self.c,self.scale
        w=self.win=tk.Frame(self.root,bg=c['bg'])
        w.place(x=0,y=0,relwidth=1,relheight=1)
        stage=tk.Canvas(w,bg=c['bg'],highlightthickness=0,bd=0)
        stage.place(x=0,y=0,relwidth=1,relheight=1)
        if self.p['night'] or not self.icons:
            for x,y,r,b,col in [(32,25,628,512,'card'),(383,462,496,502,'side'),(506,462,614,502,'blue')]:
                stage.create_rectangle(s(x),s(y),s(r),s(b),fill=c[col],outline=c['line'])
        else:stage.create_image(0,0,anchor='nw',image=self.icons['modal'])
        stage.create_text(s(96),s(60),anchor='w',text='Sozlamalar',font=self.font(25,'bold'),fill=c['text'])
        stage.create_text(s(330),s(524),text='© Komilov Ravshan',font=self.font(11),fill=c['muted'])
        regions=[]
        def activate(e):
            for x,y,r,b,fn in regions:
                if x<=e.x<=r and y<=e.y<=b:
                    fn()
                    return 'break'
        stage.bind('<ButtonRelease-1>',activate)
        def action(x,y,width,height,caption,fn,col,anchor='center'):
            regions.append((s(x),s(y),s(x+width),s(y+height),fn))
            tag='action%d_%d'%(x,y)
            area=stage.create_rectangle(s(x),s(y),s(x+width),s(y+height),outline='',fill='',tags=tag)
            label=stage.create_text(s(x+width/2 if anchor=='center' else x+30),s(y+height/2),anchor=anchor,text=caption,font=self.font(15,'bold'),fill=col,tags=tag)
            def hover(on):
                stage.configure(cursor='hand2' if on else '')
                stage.itemconfigure(label,fill=('#91d4ff' if col=='white' else '#1680ff') if on else col)
            stage.tag_bind(tag,'<Enter>',lambda e:hover(True))
            stage.tag_bind(tag,'<Leave>',lambda e:hover(False))
        action(572,36,45,46,'×' if self.p['night'] or not self.icons else '',self.cancel,c['muted'])
        action(45,462,220,40,'Standartga qaytariş',self.reset_preferences,c['accent'],'w')
        action(383,462,113,40,'Bekor qiliş',self.cancel,c['text'])
        action(506,462,108,40,'Saqlaş',self.save,'white')
        self.docs=docs
        self.keys=[tk.StringVar(w,value=k) for k in self.kb.shortcuts]
        self.draft={k:tk.BooleanVar(w,value=v) for k,v in self.p.items() if type(v)==bool}
        self.draft.update({key:tk.BooleanVar(w,value=key not in self.p['disabled']) for key,_ in GUIDE[:-1]})
        self.draft['auto']=tk.BooleanVar(w,value=bool(read(NAME,'',RUN)))
        self.undo_choice=tk.StringVar(w,value=self.p['undo_key'])
        self.mode=tk.StringVar(w,value=self.kb.mode)
        self.maps=dict(self.engine.custom)
        self.gvars={k:tk.BooleanVar(w,value=k in self.kb.groups) for k in self.groups}
        self.exclusions=set(self.kb.blocked)|set(self.p['sites'])
        self.appvars={a:tk.BooleanVar(w,value=a not in self.exclusions) for group in self.groups.values() for a in group}
        self.tabs=[]
        self.index=page
        for i,(name,begin,end) in enumerate(zip(PAGES,[44,127,205,303,371,510],[127,205,303,371,510,616])):
            b=tk.Button(w,text=name,font=self.font(14,'bold'),bd=0,highlightthickness=0,relief='flat',padx=0,pady=0,activebackground=c['side'],activeforeground=c['accent'],cursor='hand2',command=lambda i=i:self.page(i))
            b.place(x=s(begin),y=s(89),width=s(end-begin),height=s(34))
            self.tabs.append(b)
        self.stage=stage
        self.underline=stage.create_rectangle(0,0,0,0,outline='',fill=c['blue'])
        self.info=tk.Label(w,text='',font=self.font(12,'mid'),bg=c['card'],fg=c['accent'],wraplength=s(136))
        self.info.place(x=s(238),y=s(460),width=s(136),height=s(42))
        scroll=tk.Frame(w,bg=c['card'])
        scroll.place(x=s(45),y=s(134),width=s(571),height=s(310))
        self.v=tk.Canvas(scroll,bg=c['card'],bd=0,highlightthickness=0)
        self.scrollbar=tk.Scrollbar(scroll,orient='vertical',command=self.v.yview)
        self.scrollbar.pack(side='right',fill='y')
        self.v.pack(side='left',fill='both',expand=True)
        self.v.configure(yscrollcommand=self.scrollbar.set)
        self.content=tk.Frame(self.v,bg=c['card'])
        container=self.v.create_window(0,0,anchor='nw',window=self.content)
        self.v.bind('<Configure>',lambda e:self.v.itemconfigure(container,width=e.width))
        self.content.bind('<Configure>',lambda e:self.v.configure(scrollregion=self.v.bbox('all')))
        def wheel(e):
            if not self.win or isinstance(e.widget,(tk.Listbox,tk.Text)):return
            if self.content.winfo_height()>self.v.winfo_height():
                self.v.yview_scroll(-1 if e.delta>0 else 1,'units')
        self.root.bind('<MouseWheel>',wheel)
        w.update_idletasks()
        self.page(page)
        w.focus_set()
        self.animate('settings',180,lambda t:w.place_configure(y=s(26*(1-t))) if self.win is w else None)
    def reset_preferences(self):
        for key,v in defaults().items():
            if isinstance(v,bool):self.draft[key].set(v)
        for k,_ in GUIDE:self.draft[k].set(True)
        for var,key in zip(self.keys,'RKS'):var.set(key)
        self.undo_choice.set('F8')
        self.mode.set('Auto')
        self.draft['auto'].set(True)
        for v in list(self.gvars.values())+list(self.appvars.values()):v.set(True)
        self.exclusions.clear()
        self.page(self.index)
        self.info.config(text='Saqlaşni bosiŋ')
    def page(self,i):
        if not self.win:return
        c=self.c
        for item in self.content.winfo_children():item.destroy()
        for j,b in enumerate(self.tabs):
            b.configure(fg=c['blue'] if i==j else c['muted'],bg=c['card'])
        tab=self.tabs[i]
        x=tab.winfo_x()
        self.stage.coords(self.underline,x,self.scale(123),x+tab.winfo_width(),self.scale(126))
        if not self.scrollbar.winfo_manager():self.scrollbar.pack(side='right',fill='y',before=self.v)
        self.index=i
        self.info.config(text='')
        [self.general,self.letters,self.programs,self.lexicon,self.hotkeys,self.guide][i]()
        self.content.update_idletasks()
        self.v.configure(scrollregion=self.v.bbox('all'))
        self.v.yview_moveto(0)
    def card(self,title):
        c,s=self.c,self.scale
        f=tk.Frame(self.content,bg=c['card'],padx=s(18),pady=s(13),highlightthickness=1,highlightbackground=c['line'])
        f.pack(fill='x',pady=(0,s(9)),padx=(0,s(5)))
        tk.Label(f,text=title,font=self.font(18,'bold'),bg=c['card'],fg=c['text']).pack(anchor='w',pady=(0,s(5)))
        return f
    def note(self,f,text):
        tk.Label(f,text=text,bg=f.cget('bg'),fg=self.c['muted'],font=self.font(14),justify='left',wraplength=self.scale(490),anchor='w').pack(fill='x',pady=self.scale(3))
    def row(self,parent):
        f=tk.Frame(parent,bg=parent.cget('bg'))
        f.pack(fill='x',pady=self.scale(3))
        return f
    def check(self,parent,label,var,icon=None):
        c,s=self.c,self.scale
        if icon is None:row=self.row(parent)
        else:
            row=tk.Frame(parent,bg=c['card'],height=s(49))
            row.pack(fill='x')
            row.pack_propagate(False)
            if self.icons:tk.Label(row,image=self.icons['row%d_'%icon],bg=c['card']).pack(side='left',padx=(0,s(17)))
            tk.Frame(parent,bg='#d3dfef',height=1).pack(fill='x')
        a=tk.Label(row,text=label,font=self.font(16,'bold') if icon is not None else self.font(14),fg=c['text'],bg=c['card'],cursor='hand2')
        a.pack(side='left')
        t=tk.Canvas(row,width=s(54),height=s(32),bg=c['card'],highlightthickness=0,takefocus=True,cursor='hand2')
        t.pack(side='right',padx=s(4))
        def paint(v):
            if not t.winfo_exists():return
            t.delete('all')
            if self.icons:
                t.create_image(s(27),s(16),image=self.icons['mini1_' if v>=.5 else 'mini0_'])
                t.create_image(s(16+v*22),s(16),image=self.icons['dot0_'])
            else:
                t.create_line(s(16),s(16),s(38),s(16),width=s(28),capstyle='round',fill=self.c['blue' if v>=.5 else 'off'])
                t.create_oval(s(5+22*v),s(5),s(27+22*v),s(27),fill='white',outline='')
        paint(int(var.get()))
        def flip(e):
            old=int(var.get())
            var.set(not old)
            self.animate(str(t),160,lambda q:paint(old+(1-2*old)*q))
        for obj in (t,a,row):obj.bind('<Button-1>',flip)
        t.bind('<space>',flip)
    def entry(self,f,width,variable=None):
        return tk.Entry(f,width=width,font=self.font(15),bg=self.c['side'],fg=self.c['text'],insertbackground=self.c['text'],relief='flat',highlightthickness=1,highlightbackground=self.c['line'],highlightcolor=self.c['blue'],textvariable=variable)
    def general(self):
        c,s=self.c,self.scale
        f=self.content
        for key,label in [('automatic','Avtomatik almaştiriş'),('letters_only','Faqat tanlangan harf birikmalarini ögiriş'),('ken_enabled','KenLM  ·  Kontekst böyiça söz tanlaş'),('autocorrect','Aqlli imlo tuzatiş'),('backspace_undo','Backspace bilan qaytariş (Notepad / Edit, 2 soniya)'),('double_space','Ikki probel → nuqta va boş joy'),('capitalize','Gapni katta harf bilan boşlaş'),('auto_restore','Apostrofsiz sözlarni aniqlaş'),('english','Inglizça sözlarni ham ögiriş (IT istisnolari saqlanadi)'),('strict_off','Inglizça öçsa, faqat harf qoidalarini qöllaş'),('sentence_review','Notepad va Edit’da gapni qayta tahlil qiliş (128 sözgaça, xotirada)'),('auto','Windows bilan işga tuşiş'),('animations','Animatsiyalar'),('night','Tungi rejim')]:
            if key=='auto' and (self.app.name=='src' or not (self.app.parent/'UzSmartKeyboard.exe').is_file()):
                self.note(f,'Avtomatik işga tuşiş örnatilgan versiyada sozlanadi.')
                continue
            self.check(f,label,self.draft[key])
        row=self.row(f)
        tk.Label(row,text='Almaştiriş usuli',bg=c['card'],fg=c['muted'],font=self.font(13,'bold')).pack(side='left',padx=s(5))
        for val,title in [('Auto','Avtomatik'),('Unicode','Tez'),('Ctrl+V','Bufer orqali')]:
            tk.Radiobutton(row,text=title,variable=self.mode,value=val,font=self.font(13),bg=c['card'],fg=c['text'],activebackground=c['card'],activeforeground=c['accent'],selectcolor=c['card'],cursor='hand2').pack(side='left',padx=s(6),pady=s(6))
        if os.name=='nt':
            self.btn(f,'TSF sinovi  ·  '+('Öçiriş' if self.kb.tsf else 'Yoqiş'),self.tsf_toggle).pack(anchor='w')
            self.note(f,'TSF ixtiyoriy. Avtomatik usulni tanlaŋ. Win + Space orqali English (US) ostidagi UzSmartKeyboard TSF profiliga ötiŋ. Xato bölsa oddiy usulda davom etiŋ.')
    def tsf_toggle(self):
        import threading
        from tsf9 import configure,Channel
        if getattr(self,"changing_profile",False):return
        enable=self.kb.tsf is None
        if enable and not messagebox.askokcancel('TSF sinovi','Windows’ga UzSmartKeyboard TSF klaviatura profilini qöşasizmi? Uni shu yerdan öçira olasiz.',parent=self.win):return
        self.changing_profile=True
        done=queue.Queue(1)
        owner=self.win
        def worker():
            try:configure(enable)
            except Exception as exc:done.put(str(exc) or type(exc).__name__)
            else:done.put(None)
        def poll():
            try:error=done.get_nowait()
            except queue.Empty:
                self.root.after(80,poll)
                return
            self.changing_profile=False
            try:
                if error:raise OSError(error)
                channel=Channel(self.root.winfo_id()) if enable else None
                put('TSF9',int(enable))
                self.kb.tsf=channel
            except OSError as exc:
                messagebox.showwarning('TSF','Profilni sozlaşda xato. Oddiy rejimni tekşiriŋ. '+str(exc),parent=self.win or self.root)
                return
            if self.win is owner:self.page(0)
            if enable:messagebox.showinfo('TSF','Muharrirni qayta oçiŋ. Win + Space dan UzSmartKeyboard TSF ni tanlaŋ.',parent=self.win or self.root)
        threading.Thread(target=worker,daemon=True).start()
        self.root.after(80,poll)
    def export_report(self):
        from diagnostics8 import export
        path=filedialog.asksaveasfilename(parent=self.win,initialfile='R81-diagnostics.json',
            defaultextension='.json',filetypes=[('JSON','*.json')])
        if not path:return
        try:export(self.kb,path)
        except OSError:
            messagebox.showerror(NAME,'Hisobot saqlanmadi.',parent=self.win)
            return
        messagebox.showinfo(NAME,'Hisobot saqlandi.',parent=self.win)

    def letters(self):
        block=self.card('Harf qoidalari')
        for (a,b),example in zip(GUIDE,['shahar → şahar','choy → çoy',"o'rik → örik","g'isht → ğişt",'yangi → yaŋi']):
            self.check(block,a+'  →  '+b+'         '+example,self.draft[a])
    def hotkeys(self):
        c,s=self.c,self.scale
        block=self.card('Tezkor tugmalar')
        self.note(block,'Word   ·   500 tadan       Ctrl + Z   ·   Bekor qiliş')
        row=self.row(block)
        tk.Label(row,text='Notepad · oxirgi sözni qaytariş (8 s)',font=self.font(14),bg=c['card'],fg=c['text']).pack(side='left')
        tk.OptionMenu(row,self.undo_choice,'F7','F8','F9','F10','OFF').pack(side='right')
        self.note(block,'Ctrl + Alt bilan birga bosiladigan  uçta turli lotin harfini tanlaŋ.')
        for t,var in zip(('Belgilangan matnni ögiriş','ON / OFF','Sozlamalarni oçiş'),self.keys):
            r=self.row(block)
            tk.Label(r,text=t,font=self.font(15),bg=c['card'],fg=c['text']).pack(side='left')
            self.entry(r,5,var).pack(side='right',ipady=s(4))
            tk.Label(r,text='Ctrl + Alt + ',font=self.font(14,'mid'),bg=c['card'],fg=c['muted']).pack(side='right')
    def programs(self):
        f=self.card('Qaysi dasturlarda işlasin?')
        self.check(f,'HEMIS',self.draft['hemis'])
        for g in self.gvars:
            self.check(f,g.replace('Boshqa ilovalar','Boşqa ilovalardagi standart matn maydonlari'),self.gvars[g])
        self.note(f,'HEMIS va sayt istisnolari brauzer oynasi sarlavhasiga qarab aniqlanadi. Brauzer guruhi ham yoqilgan bölişi kerak.')
        def reset():
            for v in list(self.gvars.values())+list(self.appvars.values())+[self.draft['hemis']]:v.set(True)
            self.exclusions.clear()
            self.page(2)
        self.btn(f,'Standart tanlovni tiklaş',reset).pack(anchor='e')
        f=self.card('Alohida ilovalar')
        query=tk.StringVar()
        self.note(f,'Dastur nomini qidiriŋ. Öçirilgan guruhdagi ilovalar faol bölmaydi.')
        self.entry(f,38,query).pack(fill='x',ipady=self.scale(6))
        box=self.row(f)
        names={'winword.exe':'Word','msedge.exe':'Microsoft Edge','chrome.exe':'Google Chrome','powerpnt.exe':'PowerPoint','explorer.exe':'Fayl nomlari','ayugram.exe':'AyuGram','ayugramdesktop.exe':'AyuGram Desktop','browser.exe':'Yandex Browser','ms-teams.exe':'Teams','soffice.bin':'LibreOffice'}
        def populate(*args):
            if not box.winfo_exists():return
            for item in box.winfo_children():item.destroy()
            for app,var in sorted(self.appvars.items()):
                caption=names.get(app,app.split('.')[0].capitalize())+'   ·   '+app
                if query.get().casefold() in caption.casefold():self.check(box,caption,var)
        query.trace_add('write',populate)
        populate()
        f=self.card('Istisnolar')
        self.note(f,'Oyna sarlavhasidagi sayt nomini yoki ilova faylini kiritiŋ. Masalan, YouTube yoki editor.exe.')
        row=self.row(f)
        entry=self.entry(row,26)
        entry.pack(side='left',expand=True,fill='x',ipady=self.scale(6))
        items=self.listbox(f,4)
        def refill():
            items.delete(0,'end')
            for x in sorted(self.exclusions):items.insert('end',x)
        def add():
            val=entry.get().strip().casefold()
            if val:
                self.exclusions.add(val)
                if val in self.appvars:self.appvars[val].set(False)
                self.page(2)
                self.v.yview_moveto(1)
        def remove():
            if items.curselection():
                val=items.get(items.curselection()[0])
                self.exclusions.discard(val)
                if val in self.appvars:self.appvars[val].set(True)
                self.page(2)
                self.v.yview_moveto(1)
        self.btn(row,'Qöşiş',add,True).pack(side='left')
        self.btn(row,'Olib taşlaş',remove).pack(side='left')
        refill()
    def listbox(self,parent,rows):
        row=self.row(parent)
        c=self.c
        b=tk.Listbox(row,height=rows,exportselection=False,font=self.font(14),bg=c['side'],fg=c['text'],bd=0,relief='flat',selectbackground=c['blue'],selectforeground='white',highlightthickness=0)
        sb=tk.Scrollbar(row,command=b.yview)
        b.configure(yscrollcommand=sb.set)
        sb.pack(side='right',fill='y')
        b.pack(side='left',expand=True,fill='x')
        return b
    def lexicon(self):
        f=self.card('Söz va atamalar')
        n=self.engine.stats
        self.note(f,('Özak va asoslar   {:,}    /    Atamalar   {:,}').format(n['uz_base_words'],n['terms']).replace(',',' '))
        self.note(f,('Özbekça söz şakllari   {:,}     /     Inglizça va tibbiy sözlar   {:,}').format(n['expanded_forms'],n['english_and_medical_tokens']).replace(',',' '))
        self.note(f,('{:,} ta noyob yozuv. Qöşimçali şakllar bu songa kirmaydi.').format(n['unique_vocabulary']).replace(',',' '))
        self.note(f,('NLM · MeSH 2026   {:,}     /     OpenAlex   {:,}     /     Özbekça atamalar   {:,}').format(n['mesh_2026_terms'],n['openalex'],n['uz_terms']).replace(',',' '))
        row=self.row(f)
        q=self.entry(row,30)
        q.pack(side='left',fill='x',expand=True,ipady=self.scale(6))
        results=self.listbox(f,4)
        def search(e=None):
            term=q.get().strip().casefold().replace('’',"'").replace('‘',"'")
            results.delete(0,'end')
            if not term:return
            db=sqlite3.connect(self.engine.path.as_uri()+'?mode=ro&immutable=1',uri=True)
            try:
                for name,tag in self.engine.name_search(term):
                    results.insert('end',tag+'   ·   '+name)
                form=self.engine.morph.suggest(term)
                if form and form!=term:
                    results.insert('end','Özak va qöşimça   ·   '+form)
                if self.engine.inflected(term,exact=True):
                    results.insert('end','Özbekça söz şakli   ·   '+term)
                for table,col,caption in [('terminology','term','Atama'),('uz_words','word','Özbekça'),('en_words','word','Inglizça')]:
                    for word, in db.execute('SELECT '+col+' FROM '+table+' WHERE '+col+'>=? AND '+col+'<? ORDER BY '+col+' LIMIT 25',(term,term+chr(0x10ffff))):
                        results.insert('end',caption+'   ·   '+word)
            finally:db.close()
            if not results.size():results.insert('end','Mos yozuv topilmadi.')
        q.bind('<Return>',search)
        self.btn(row,'Qidiriş',search,True).pack(side='right')
        f=self.card('Şaxsiy luğat')
        self.note(f,'Çapga yozadigan söziŋizni, öŋga kerakli natijani kiritiŋ. Söz özgarmasligi uçun ikkala joyga ham bir xil yoziŋ.')
        row=self.row(f)
        left,right=self.entry(row,14),self.entry(row,14)
        left.pack(side='left',ipady=self.scale(5))
        tk.Label(row,text=' → ',bg=self.c['card'],fg=self.c['accent'],font=self.font(18)).pack(side='left')
        right.pack(side='left',ipady=self.scale(5))
        box=self.listbox(f,4)
        state=[None]
        def refill():
            state[0]=None
            box.delete(0,'end')
            for k,v in sorted(self.maps.items()):box.insert('end',k+'   →   '+v)
            for e in (left,right):e.delete(0,'end')
        def edit(e):
            if box.curselection():
                k=sorted(self.maps)[box.curselection()[0]]
                state[0]=k
                for entry,text in [(left,k),(right,self.maps[k])]:
                    entry.delete(0,'end')
                    entry.insert(0,text)
        def add():
            k,v=left.get().strip().lower(),right.get().strip().lower()
            if not (re.fullmatch("[a-z']{1,64}",k) and re.fullmatch("[a-zöğşçŋ']{1,64}",v)):
                return self.info.config(text='Namuna   shahar → şahar')
            if state[0] and state[0]!=k:self.maps.pop(state[0],None)
            self.maps[k]=v
            self.info.config(text='Özgarişni saqlaşni unutmang.'.replace('ng.','ŋ.'))
            refill()
        def delete():
            if state[0]:self.maps.pop(state[0],None)
            refill()
        box.bind('<<ListboxSelect>>',edit)
        self.btn(row,'Qöşiş',add,True).pack(side='left',padx=self.scale(5))
        self.btn(row,'Öçiriş',delete).pack(side='left')
        right.bind('<Return>',lambda e:add())
        refill()
        def backup(restore):
            try:
                pick=filedialog.askopenfilename if restore else filedialog.asksaveasfilename
                path=pick(parent=self.root,defaultextension='.json',filetypes=[('JSON','*.json')])
                if not path:return
                p=Path(path)
                if restore:
                    if p.stat().st_size>1000000:raise ValueError
                    data=json.loads(p.read_text(encoding='utf-8-sig'))
                    if not isinstance(data,dict) or not all(re.fullmatch("[a-z']{1,64}",k) and re.fullmatch("[a-zöğşçŋ']{1,64}",v) for k,v in data.items()):raise ValueError
                    self.maps.update(data)
                    refill()
                    self.info.config(text='Tiklandi. Saqlaşni bosiŋ.')
                else:p.write_text(json.dumps(self.maps,ensure_ascii=False,indent=2),encoding='utf8')
            except (OSError,ValueError,TypeError):self.info.config(text='Faylni tekşiriŋ.')
        bar=self.row(f)
        for title,flag in [('Zaxiralaş',False),('JSON dan tiklaş',True)]:
            self.btn(bar,title,lambda f=flag:backup(f)).pack(side='left')
    def guide(self):
        r,k,s=self.kb.shortcuts
        topics=[
          ('Boşlaş','Örnatiŋ. Yoqiŋ. Odatdagidek yoziŋ. ON yoqilganida sözdan keyin boş joy yoki tiniş belgisi qöyiŋ. X oynani yaşiradi. Dastur ON holatida fonda işlaydi. Uyqudan qaytganda ulaniş yaŋilanadi. Töxtatiş uçun OFF ni bosiŋ.'),
          ('Harf almaştiriş',"shahar → şahar, choy → çoy, yangi → yaŋi, o'rik → örik, g'alaba → ğalaba. Apostrof tuşib qolsa, luğat yordam beradi. Masalan, qogoz → qoğoz. Ma’no noaniq bölsa, apostrofni öziŋiz qöyiŋ."),
          ('Hujjatlar bilan işlaş',f'Word’da avval nusxada sinaŋ. Matnni belgilaŋ. Dastur uni 500 tadan tahlil qiladi. Söŋ Ctrl + Alt + {r} ni bosiŋ. Natijani tekşirgunça oynani almaştirmaŋ. Bekor qiliş uçun Ctrl + Z ni bosiŋ. Ayrim muharrirlarda bekor qiliş çeklangan. Excel’da avval nusxa oçiŋ.'),
          ('Aqlli yoziş','Sozlamalarda imlo, ikki probel va katta harfni alohida yoqiŋ. Masalan, bilaan → bilan. Sözdan söŋ ketma-ket ikki marta probel bosiŋ. Vaqt çegarasi yöq. Nuqta va bitta boş joy qoladi. Keyingi harf darhol katta yoziladi. KenLM ni Umumiy sozlamalardan yoqib yoki öçirib soliştiriŋ. Probel bosmasdan Enter bossangiz ham oxirgi söz tekşiriladi. Siçqonça bilan jönatiş uçun kursorni Yuboriş tugmasi ustida bir zum tutib bosiŋ. Tugma tanilmasa, avval probel bosiŋ.'),
          ('Bekor qiliş','Notepad yoki oddiy Edit maydonida Backspace bilan qaytarişni yoqiŋ. Söz almashgaç ikki soniya içida Backspace bosiŋ. Matn tasdiqlansa, asl söz tiklanadi va bir daqiqa qayta almashmaydi.'),
          ('Brauzer','Sayt içidagi oddiy matn maydonida yoziŋ. Brauzer manzil satri, tanilgan kod va maxfiy maydonlarda avtomatik tahrir öçiq.'),
          ('PowerPoint',f'Slaydda matn maydoniga ikki marta bosiŋ. Kursor köringanda yoziŋ. Tayyor matnni ögiriş uçun matnni yoki bitta matn blokini belgilaŋ va Ctrl + Alt + {r} ni bosiŋ. Namoyiş rejimidan çiqiŋ.'),
          ('Tezkor tugmalar',f'Ctrl + Alt + {k}   ·   Yoqiş yoki öçiriş\nCtrl + Alt + {s}   ·   Sozlamalarni oçiş\nCtrl + Alt + {r}   ·   Belgilangan matnni ögiriş'),
          ('Luğat','Inglizça sözlarni ham ögiriş (IT istisnolari saqlanadi) yoqilsa, shop → şop. Öçirilsa shop saqlanadi. Chat, shell, Shift va GitHub ikkala holatda ham saqlanadi. Faqat harf qoidalari tanlansa, imlo va apostrof taxmini ham öçadi. Şaxsiy luğatda söz va natijani kiritiŋ. Söz saqlanişi uçun ikkala joyga ham uni bir xil yoziŋ. Qöşiş, söŋ Saqlaş tugmasini bosiŋ.'),
          ('Sozlamalar','Harflar bölimida har bir qoidani alohida yoqiŋ. Dasturlar bölimida ilova yoki saytni istisnoga qöşiŋ. Özgarişlarni Saqlaş bilan tasdiqlaŋ.'),
          ('Köp beriladigan savollar','Nega işlamadi? ON holatini va Dasturlar bölimini tekşiriŋ. Hamma muharrirlar belgilangan matnni ögirişni qöllamaydi. Kod muharrirlari çetlab ötiladi. Maxfiy maydonlar har doim ham aniqlanmaydi. Parol yoki karta raqamini yozmoqçi bölsaŋiz, oldin OFF ni bosiŋ.')]
        for i,(title,body) in enumerate(topics):
            f=self.card(str(i+1)+'   '+title)
            self.note(f,body)
            if i==0:
                lm=getattr(self.engine,'live3',None)
                if self.engine.letters_only:self.note(f,'Faqat harf birikmalari faol. İmlo va til modeli öçirilgan.')
                elif not self.engine.ken_enabled:self.note(f,'KenLM öçirilgan. Luğat va imlo qoidalari saqlanadi.')
                else:self.note(f,(('KenLM 3 + 5' if lm.long_ptr else 'KenLM 3')+' faol  ·  '+str(lm.calls)+' ta baholaş') if lm else 'KenLM 3 yuklanmadi. V8 qoidalari işlayapti.')
                t=getattr(self.kb,'tsf',None)
                if t:self.note(f,f'TSF  ·  Profilni Win + Space orqali tanlaŋ.   {t.applied} ta tahrir   ·   {t.unavailable} ta zaxira   ·   {t.stopped} ta tasdiqlanmagan')
                labels={'hook_refresh':'Klaviatura ulanişi yaŋilanmadi','protected':'Himoyalangan yoki faol bölmagan maydon','unsupported_field':'Tahrir maydoni tanilmadi','uia_missing':'Windows maydonni topmadi','probe_error':'Maydonni tekşirib bölmadi','selection_not_ready':'Tanlov tasdiqlanmadi','slide_shape':'PowerPoint’da matn bloki tanlangan','slide_unavailable':'PowerPoint javob bermadi','stale':'Maydon tasdiği keçikdi','tsf_uncertain':'TSF natijasi tasdiqlanmadi','partial_batch':'Qisman yozildi','rejected_batch':'Kiritilmagan','focus_change':'Fokus özgardi','inspection_lost':'Maydon yöqoldi','not_ready':'Maydon tayyor emas','pending_boundary':'Oldingi amal tugamadi','changed_during_scoring':'Yoziş holati özgardi','click_failed':'Tugma aniqlanmadi'}
                ppt=getattr(self.kb,'ppt_status','')
                labels.update(bind_timeout='Qayta ulaniş javobi keçikdi',late_target_change='Tahrirdan avval maydon özgardi',shortcut_unavailable='Tezkor tugma ulanmagan')
                labels.update(slow_callback='Klaviatura javobi keçikdi',callback_error='Klaviatura amali töxtadi',partial_undo='Qaytariş tugamadi',button_probe='Yuboriş tugmasi topilmadi')
                labels['ppt_disabled']='Sozlamalarda öçirilgan'
                if ppt:self.note(f,'PowerPoint  ·  '+{'slide_text':'Matn tasdiqlandi','ready':'Maydon tayyor'}.get(ppt,labels.get(ppt,ppt))+'  '+getattr(self.kb,'ppt_detail',''))
                last=getattr(self.kb,'last_problem','')
                if last:self.note(f,'Oxirgi tösiq  ·  '+labels.get(last,last))
                skipped=getattr(self.kb,'skips',{})
                self.note(f,f'Tiklaş  ·  Uyqudan qaytiş {self.kb.resumes}  ·  Maydon xizmati {self.kb.repairs}')
                reg_state=startup.registration_state(self.app,winreg)
                self.note(f,'Windows bilan işga tuşiş  ·  '+{'registered':'Run yozuvi mavjud; Windows sozlamasida ham yoqilganini tekşiriŋ.','not_registered':'Run yozuvi yöq','path_mismatch':'Manzil eskirgan; Umumiy sozlamada qayta saqlaŋ.','launcher_missing':'Launcher topilmadi','registry_unavailable':'Registry öqilmadi'}.get(reg_state,reg_state))
                if self.kb.sentence_review:self.note(f,'Gap tahlili  ·  '+str(self.kb.sentence_count)+' ta gap, '+str(self.kb.sentence_words)+' ta söz, '+str(self.kb.sentence_differences)+' ta farq. Matn saqlanmaydi.')
                self.note(f,'Win + L  ·  '+('Xabarlar faol' if getattr(self.kb,'wts_registered',False) else 'Xabarlar ulanmagan')+'  ·  Mustaqil tiklaş '+str(self.kb.session_recoveries))
                self.note(f,'R7.7  ·  Joriy seans. Sonlar muammo qaydlarini bildiradi. Bitta sözda bir neçta qayd bölişi mumkin.')
                self.note(f,'  ·  '.join(labels.get(key,key)+' '+str(n) for key,n in sorted(skipped.copy().items()) if n) or 'Muammo qayd etilmadi.')
                self.btn(f,'Diagnostikani saqlaş (JSON)',self.export_report).pack(anchor='w')
                self.btn(f,'Körsatkiçlarni yaŋilaş',lambda:self.page(5)).pack(anchor='w')
            if i==1:
                entry=self.entry(f,22)
                entry.insert(0,'Chiroq ochdi')
                entry.pack(side='left',ipady=self.scale(6))
                from language import converted
                out=tk.Label(f,bg=self.c['card'],fg=self.c['accent'],font=self.font(15,'semi'))
                self.btn(f,'Sinaş',lambda:out.config(text=converted(entry.get()[:64],self.engine)[0][:21]),True).pack(side='left',padx=8)
                out.pack(side='left')
            if i==5:
                self.note(f,'Notepad va Edit  ·  '+self.p['undo_key']+'  ·  Oxirgi almaştirişdan keyin darhol bosiŋ. Faqat qisqa matn oxirida va kursor joyida turganda işlaydi.')
            if i==2:
                self.note(f,getattr(self,'word_status','Word holati tekşirilmagan.'))
                self.note(f,'Matnni belgilaŋ → Ctrl + Alt + '+r+'. Bekor qiliş uçun Ctrl + Z.')
        if self.docs:
            self.docs=False
            def jump():
                if self.win and self.index==5:
                    rows=self.content.winfo_children()
                    self.v.yview_moveto(rows[2].winfo_y()/max(1,self.content.winfo_height()))
            self.win.after_idle(jump)
    def save(self):
        keys=''.join(v.get().strip().upper() for v in self.keys)
        if not re.fullmatch('[A-Z]{3}',keys) or len(set(keys))!=3:
            self.page(4)
            self.info.config(text='Üçta turli harfni tanlaŋ.'.replace('Ü','U'))
            return
        p=dict(self.p)
        p.update({k:self.draft[k].get() for k,v in self.p.items() if type(v)==bool})
        p.update(undo_key=self.undo_choice.get(),shortcuts=keys,mode=self.mode.get(),custom=self.maps,groups=[g for g,v in self.gvars.items() if v.get()],
                 disabled=[a for a,_ in GUIDE[:-1] if not self.draft[a].get()],
                 sites=sorted(x for x in self.exclusions if not x.endswith('.exe')),
                 blocked=sorted({x for x in self.exclusions if x.endswith('.exe') and x not in self.appvars}|{a for a,v in self.appvars.items() if not v.get()}))
        try:
            startup.set_autostart(self.app,self.draft['auto'].get(),winreg)
            report=startup.current()
            if report:report.update(registration=startup.registration_state(self.app,winreg))
            put('Version32',1)
            put('Options3',json.dumps(p,ensure_ascii=False))
        except OSError as e:
            messagebox.showerror(NAME,str(e),parent=self.root)
            return
        self.p=p
        self.apply()
        self.draw()
        self.info.config(text='✓  Saqlandi',fg='#118455')
        w=self.win
        w.after(300 if p['animations'] else 1,lambda:self.cancel() if self.win is w else None)
    def event(self,kind,val):
        if kind=='result':
            self.busy=False
            messagebox.showinfo(NAME,val,parent=self.root)
        elif kind=='progress':
            # Never create/activate a top-level while Word owns a selection.
            self.root.title(TITLE+'  ·  '+val)
            if self.tray and self.tray.ok:
                self.tray.icon.tip=val
                self.tray.shell(1,C.byref(self.tray.icon))
        elif kind in ('selection_error','selection_done'):
            self.root.title(TITLE)
            if self.tray:self.tray.color(self.kb.active,self.kb.operational)
            if self.toast and self.toast.winfo_exists():self.toast.destroy()
            toast=self.toast=tk.Toplevel(self.root)
            toast.withdraw()
            toast.overrideredirect(True)
            toast.attributes('-topmost',True)
            tk.Label(toast,text=val,bg=self.c['blue'] if kind!='selection_error' else '#37465c',fg='white',font=self.font(14,'mid'),wraplength=self.scale(330),justify='left',padx=18,pady=14).pack()
            toast.update_idletasks()
            tw,th=toast.winfo_reqwidth(),toast.winfo_reqheight()
            tx,ty=toast.winfo_screenwidth()-tw-30,toast.winfo_screenheight()-th-90
            toast.geometry('%dx%d+%d+%d'%(tw,th,tx,ty))
            toast.update_idletasks()
            # SW_SHOWNOACTIVATE keeps the editor in the foreground.
            win=C.windll.user32
            win.GetParent.restype=C.c_void_p
            hwnd=win.GetParent(C.c_void_p(toast.winfo_id())) or toast.winfo_id()
            win.SetWindowPos(C.c_void_p(hwnd),C.c_void_p(-1),tx,ty,tw,th,0x0050)
            win.ShowWindow(C.c_void_p(hwnd),4)
            toast.after(5500 if kind=='selection_error' else 2200,toast.destroy)
        elif kind=='shortcut':
            if val==1:self.switch()
            if val==2:self.settings()
        elif kind=='error':
            self.err='Ögiriş töxtadi. '+str(val)
            self.kb.active=False
            self.position=0
            if self.tray:self.tray.color(False)
            self.draw()
            self.show()
            messagebox.showerror(NAME,self.err,parent=self.root)
        elif kind=='note' and self.root.winfo_viewable():
            self.root.title(TITLE+'   ·   '+str(val))
            self.root.after(3500,lambda:self.root.title(TITLE))

def start(app,Keyboard,Engine,Tray,GROUPS,kernel,wake,ack,mutex,CloseHandle):
    auto='--startup' in sys.argv
    report=startup.begin(auto)
    report.update(registration=startup.registration_state(app,winreg))
    resources=[]
    root=kb=tray=None
    gdi=None
    try:
        source_run=not (app/'smart_uz_kb.db').is_file() and app.name=='src'
        assets=app.parent if source_run else app
        runtime=app.parent/'build/app/runtime' if source_run else app
        report.update(stage='loading_dictionary')
        from diagnostics8 import resources as read_memory
        before_model=read_memory()
        engine=Engine(runtime/'smart_uz_kb.db')
        report.update(before_dictionary=before_model,after_dictionary=read_memory(),
                      icons_present=all((runtime/name).is_file() for name in ('Uz.ico','Pause.ico')))
        from language import converted
        engine.ng=True
        engine.english=False
        if converted('Eshikni ochdi. Chiroq ochdi. yangi qogoz chat',engine)[0]!='Eşikni oçdi. Çiroq öçdi. yaŋi qoğoz chat':
            raise RuntimeError('Luğat sinovi ötmadi. Dasturni qayta örnatiŋ.')
        prefs=load_preferences(GROUPS)
        desired=startup.read_enabled(winreg)
        report.update(stage='starting_input',desired_on=desired,kenlm3=engine.live3 is not None)
        # User preferences are effective before any input or UIA thread starts.
        kb=Keyboard(engine,start_threads=False)
        configure_engine(kb,prefs,GROUPS)
        kb.set_enabled(desired)
        kb.start_threads()
        # Tk is only the visible control panel/tray. No click is required to bind.
        gdi=C.WinDLL('gdi32')
        gdi.AddFontResourceExW.argtypes=[C.c_wchar_p,C.c_uint32,C.c_void_p]
        gdi.AddFontResourceExW.restype=C.c_int
        gdi.RemoveFontResourceExW.argtypes=gdi.AddFontResourceExW.argtypes
        gdi.RemoveFontResourceExW.restype=C.c_int
        for f in [*assets.glob('Inter-*.ttf'),*assets.glob('Manrope-*.ttf')]:
            if gdi.AddFontResourceExW(C.c_wchar_p(str(f)),16,None):resources.append(f)
        root=tk.Tk()
        root.withdraw()
        root.report_callback_exception=sys.excepthook
        root.title(TITLE)
        try:tray=Tray(root)
        except Exception:tray=None
        def close():
            # Exit is not the OFF preference. Preserve the user's saved choice.
            if kb.stop.is_set():return
            kb.close()
            if tray:tray.close()
            root.destroy()
        panel=Panel(root,app,kb,GROUPS,tray,close,preferences=prefs)
        try:
            import office_native
            office_native.init()
            if not winreg.QueryValue(winreg.HKEY_CLASSES_ROOT,r'Word.Application\CLSID'):raise OSError
            panel.word_status='Word komponenti topildi. Avval nusxada sinaŋ.'
        except Exception:
            panel.word_status='Word ulanişi topilmadi. Windows uçun Word dasturi kerak.'
        if engine.live3 is None and not auto:
            root.after(600,lambda:messagebox.showwarning('KenLM 3','Model yuklanmadi. V8 qoidalari bilan iş davom etadi.',parent=root))
        panel.position=float(kb.active)
        if tray:tray.color(kb.active,kb.operational)
        panel.draw()
        report.health(kb)
        def tick():
            try:
                if tray and not tray.ok and time.monotonic()>=getattr(tray,'retry_at',0):
                    tray.retry_at=time.monotonic()+3
                    tray.color(kb.active,kb.operational)
                if (getattr(panel,'operational',None)!=kb.operational or
                        getattr(panel,'hook_error',False)!=kb.hook_error or
                        getattr(panel,'inspection_stalled',False)!=kb.inspection_stalled):
                    panel.operational=kb.operational
                    if tray:tray.color(kb.active,kb.operational)
                    panel.inspection_stalled=kb.inspection_stalled
                    panel.hook_error=kb.hook_error
                    panel.draw()
                if kernel.WaitForSingleObject(wake,0)==0:
                    panel.show()
                    if not read('WelcomeSeen',0):root.after(350,panel.first_run)
                    if ack:kernel.SetEvent(ack)
                for _ in range(64):
                    try:kind,val=kb.status.get_nowait()
                    except queue.Empty:break
                    panel.event(kind,val)
                # Durable diagnostic of launch and recovery, never typed text.
                report.health(kb)
            finally:
                if not kb.stop.is_set():root.after(60,tick)
        # Don't bring the GUI to the foreground at logon, even on a first run.
        # If no tray is available, show the controls rather than run invisibly.
        if not auto or not tray or not tray.ok:
            panel.show()
            root.after(350,panel.first_run)
        root.after(40,tick)
        root.mainloop()
        report.update(stage='exited')
    finally:
        if kb is not None and not kb.stop.is_set():
            kb.close()
            if tray:
                try:tray.close()
                except Exception:pass
            if root:
                try:root.destroy()
                except tk.TclError:pass
        if gdi:
            for f in resources:gdi.RemoveFontResourceExW(C.c_wchar_p(str(f)),16,None)
