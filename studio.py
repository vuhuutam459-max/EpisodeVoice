"""EpisodeVoice desktop. Local UI, no web server."""
import datetime, json, os, re, subprocess, sys, time, wave
from pathlib import Path
import tkinter as tk
from tkinter import filedialog as files, messagebox
from episode import validate
from direction import STYLES, infer, plan

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    Base = TkinterDnD.Tk
except ImportError:
    Base = tk.Tk

APP=Path(__file__).resolve().parent
BG='#11131a'; BOX='#1b1e29'; SLOT='#10131c'; LIGHT='#f4f3ff'
GRAY='#aab0c8'; VIOLET='#a991ff'; MINT='#76e0c4'; INK='#131323'
ENGINES={'Windows SAPI':'sapi','Qwen3-TTS Base':'qwen','Fish Audio Drama3':'fish','WAV':'takes'}
def parse(text):
    rows=[];scene=1
    for i,line in enumerate(text.splitlines(),1):
        if not line.strip():continue
        if re.fullmatch(r'#\s*\d+',line.strip()):
            scene=int(line.strip()[1:]);continue
        who,sep,words=line.partition(':')
        who,style=split_style(who.strip())
        if not sep or not words.strip() or not who:raise ValueError(f'{i} → Role: text')
        if style not in ('auto',*STYLES):raise ValueError(f'{i} → {style}?')
        rows.append(dict(id=len(rows)+1,scene=scene,role=who,text=words.strip(),emotion=style))
    validate(rows)
    return rows
def split_style(who):
    m=re.search(r'\s*\[([^\]]+)\]$',who)
    return (who[:m.start()].strip(),m[1]) if m else (who,'auto')
def detect():
    roots=[Path.home(),*([Path(f'{x}:/') for x in 'DEFC' if Path(f'{x}:/').is_dir()] if os.name=='nt' else [])]
    hubs=[Path(os.getenv('HF_HOME',Path.home()/'.cache/huggingface'))/'hub',*[p/'hf-cache/hub' for p in roots]]
    paths={}
    for key,items in {
        'qwen':[p for hub in hubs for p in hub.glob('models--Qwen--Qwen3-TTS-12Hz-1.7B-Base/snapshots/*') if (p/'config.json').is_file()],
        'fish':[p/'ComfyUI' for p in roots if (p/'ComfyUI/custom_nodes/ComfyUI-Drama3/__init__.py').is_file()],
        'qwen_py':[p/'TTS/qwen3/Scripts/python.exe' for p in roots],
        'fish_py':[p/'ComfyUI/venv/Scripts/python.exe' for p in roots]}.items():
        paths[key]=next((str(p) for p in items if p.exists()),'')
    return paths

def voices():
    if os.name!='nt':return []
    try:
        import winreg
        names=[]
        for hive in (winreg.HKEY_LOCAL_MACHINE,winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(hive,r'SOFTWARE\Microsoft\Speech\Voices\Tokens') as base:
                    for i in range(winreg.QueryInfoKey(base)[0]):
                        names.append(winreg.QueryValue(base,winreg.EnumKey(base,i)))
            except OSError:pass
        return sorted(set(names))
    except ImportError:return []

def store(p,data):
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def prepare(rows,engine,bank,options,folder):
    """Create an isolated local run. Never put reference audio in the bundle."""
    folder=Path(folder)
    args=[sys.executable,str(APP/'episode.py'),str(folder/'script.json'),str(folder/'mix')]
    rows=[dict(r) for r in rows]
    validate(rows)
    profiles={}
    for row in rows:
        info=bank.get(row['role'],{})
        if engine=='sapi':row['voice']=info.get('voice','')
        elif engine=='takes':row['file']=f"take_{row['id']:04}.wav"
        else:
            if not info.get('reference') or not info.get('transcript','').strip():
                raise ValueError(row['role']+' → WAV + transcript')
            profiles[row['role']]={k:v for k,v in info.items() if k!='voice'}
    if engine=='takes':
        if not options.get('takes') or not Path(options['takes']).is_dir():raise ValueError('WAV directory?')
        args+=['--takes',options['takes']]
    else:args+=['--engine',engine]
    if engine in ('qwen','fish'):
        path=options.get(engine,'')
        exe=options.get(engine+'_py') or sys.executable
        marker='config.json' if engine=='qwen' else 'custom_nodes/ComfyUI-Drama3/__init__.py'
        if not path or not (Path(path)/marker).is_file():raise ValueError(engine+' → '+marker)
        if not Path(exe).is_file():raise ValueError('Python?')
        args[0]=exe
    folder.mkdir(parents=True,exist_ok=False)
    store(folder/'script.json',rows)
    if profiles:
        cast=folder/'cast.json'
        store(cast,{'voices':profiles,engine:{'model_dir' if engine=='qwen' else 'comfy_root':str(Path(path).resolve())}})
        plan(rows,cast,engine)
        args+=['--cast',str(cast)]
    return args

def frame(p,color=BOX,**kw):
    return tk.Frame(p,bg=color,**kw)
def label(p,text='',size=10,fg=LIGHT,bold=False,**kw):
    return tk.Label(p,text=text,bg=p['bg'],fg=fg,font=('Segoe UI',size,'bold' if bold else 'normal'),anchor='w',**kw)
def btn(p,txt,cmd,accent=False):
    return tk.Button(p,text=txt,command=cmd,relief='flat',border=0,cursor='hand2',padx=12,pady=7,
        bg=VIOLET if accent else '#303447',fg=INK if accent else LIGHT,activebackground=MINT,activeforeground=INK,font=('Segoe UI',10,'bold'))
def menu(p,v,choices,cb=None):
    m=tk.OptionMenu(p,v,*choices,command=cb)
    m.configure(bg='#303447',fg=LIGHT,activebackground='#464e6a',activeforeground=LIGHT,highlightthickness=0,relief='flat',font=('Segoe UI',10),anchor='w')
    m['menu'].configure(bg=BOX,fg=LIGHT,activebackground=VIOLET,activeforeground=INK)
    return m

class Studio(Base):
    def __init__(self):
        super().__init__()
        self.ru=os.environ.get('EV_LANG','ru')!='en'
        self.title('EpisodeVoice   /   0.3');self.geometry('1120x780');self.minsize(980,700);self.configure(bg=BG)
        self.options=detect();self.bank={};self.names=voices();self.proc=None;self.latest=None
        self.engine=tk.StringVar(value='Windows SAPI' if os.name=='nt' else 'WAV')
        self.selection=tk.StringVar();self.last=None;self.fields={}
        self.home=tk.StringVar(value=os.environ.get('EV_PROJECTS',str(APP/'renders')))
        self.note=tk.StringVar();self.count=tk.StringVar()
        self.top=frame(self,BG);self.top.pack(fill='x',padx=22,pady=(16,12))
        icon=tk.Canvas(self.top,bg=BG,width=49,height=44,highlightthickness=0);icon.pack(side='left')
        for i,n in enumerate((5,11,18,9,14,6)):icon.create_line(5+i*7,22-n,5+i*7,22+n,width=4,fill=MINT if i<3 else VIOLET,capstyle='round')
        label(self.top,'EpisodeVoice',19,bold=True).pack(side='left',padx=10)
        label(self.top,'0.3   /   LOCAL STUDIO',9,GRAY,True).pack(side='left')
        self.footer=frame(self);self.footer.pack(side='bottom',fill='x',padx=22,pady=(0,18))
        self.body=frame(self,BG);self.body.pack(fill='both',expand=True,padx=22,pady=(0,12))
        self.left=frame(self.body);self.left.pack(side='left',fill='both',expand=True,padx=(0,12))
        self.right=frame(self.body,width=400);self.right.pack(side='right',fill='both');self.right.pack_propagate(False)
        self.script=tk.Text(self.left,wrap='word',width=30,height=8,bg=SLOT,fg=LIGHT,insertbackground=MINT,relief='flat',padx=15,pady=15,spacing3=8,undo=True,font=('Segoe UI',12))
        self.script.insert('1.0','# 1\nДиспетчер: Маяк на связи. Передайте координаты.\nPilot: I can see the lighthouse. Coming home.\n\n# 2\nДиспетчер: Вижу вас. Добро пожаловать домой.')
        self.script.bind('<KeyRelease>',lambda e:self.stats())
        self.script.bind('<ButtonRelease-1>',lambda e:self.stats())
        self.layout()
        self.protocol('WM_DELETE_WINDOW',self.close)
    def tr(self,ru,en):return ru if self.ru else en
    def layout(self):
        self.remember()
        for p in (self.footer,self.left,self.right):
            for c in p.winfo_children():
                if c!=self.script:c.destroy()
        self.script.pack_forget()
        for c in self.top.winfo_children()[3:]:c.destroy()
        tr=self.tr
        btn(self.top,'EN' if self.ru else 'RU',self.switch).pack(side='right')
        btn(self.top,tr('Сохранить','Save'),self.save).pack(side='right',padx=9)
        btn(self.top,tr('Открыть','Open'),self.load).pack(side='right')
        label(self.left,tr('01    Сценарий','01    Script'),14,LIGHT,True).pack(fill='x',padx=18,pady=(14,4))
        label(self.left,tr('Одна реплика на строку. Новая сцена — # 2','One line per turn. Start a scene with # 2'),10,GRAY).pack(fill='x',padx=18)
        tools=frame(self.left);tools.pack(fill='x',padx=18,pady=(12,0))
        label(tools,tr('Эмоция строки · Qwen / Fish','Line mood · Qwen / Fish'),10,GRAY).pack(side='left')
        self.stylevar=tk.StringVar(value='auto')
        menu(tools,self.stylevar,['auto',*STYLES],self.style).pack(side='right')
        self.script.pack(fill='both',expand=True,padx=18,pady=12)
        label(self.left,textvariable=self.count,fg=MINT,bold=True).pack(fill='x',padx=18)
        label(self.left,tr('Пример   Анна [soft]: Тише.','Example   Anna [soft]: Hush.'),10,GRAY).pack(fill='x',padx=18,pady=(5,12))
        label(self.right,tr('02    Озвучка','02    Voices'),14,LIGHT,True).pack(fill='x',padx=18,pady=(14,6))
        menu(self.right,self.engine,list(ENGINES),lambda _:self.update_voice()).pack(fill='x',padx=18,ipady=3)
        self.controls=frame(self.right);self.controls.pack(fill='both',expand=True,padx=18,pady=5)
        self.fields={};self.last=None;self.update_voice()
        self.go=btn(self.footer,tr('▶   Создать эпизод','▶   Render episode'),self.start,True)
        self.go.pack(side='right',padx=14,pady=14)
        if self.proc:self.go.config(state='disabled')
        btn(self.footer,tr('Слушать','Play'),self.play).pack(side='right')
        btn(self.footer,tr('Папка','Folder'),self.open_dir).pack(side='right',padx=8)
        label(self.footer,textvariable=self.note,fg=MINT,wraplength=420).pack(side='left',padx=14)
        if not self.note.get():self.note.set(tr('Готово к озвучке','Ready to render'))
        self.stats()
    def stats(self):
        if hasattr(self,'stylevar'):
            who=self.script.get('insert linestart','insert lineend').partition(':')[0]
            self.stylevar.set(split_style(who.strip())[1])
        try:
            r=parse(self.script.get('1.0','end'))
            self.count.set(self.tr('Сцен · {}     Ролей · {}     Реплик · {}','Scenes · {}     Roles · {}     Lines · {}').format(len({x['scene'] for x in r}),len({x['role'] for x in r}),len(r)))
        except ValueError as e:self.count.set(str(e))
    def remember(self):
        if self.last is not None:
            for k,v in self.fields.items():self.bank[self.last][k]=v.get()
        if hasattr(self,'prefs'):
            for k,v in self.prefs.items():self.options[k]=v.get()
    def field(self,title,var,kind=None):
        p=self.controls;label(p,title,9,GRAY).pack(fill='x',pady=(5,2))
        row=frame(p,SLOT);row.pack(fill='x')
        def pick():
            x=files.askdirectory() if kind=='dir' else files.askopenfilename(filetypes=[(kind,'*.'+kind)])
            if x:var.set(x)
        if kind:btn(row,'…',pick).pack(side='right')
        e=tk.Entry(row,bg=SLOT,fg=LIGHT,insertbackground=MINT,textvariable=var,relief='flat',width=18,font=('Segoe UI',10))
        e.pack(fill='x',expand=True,padx=6,ipady=5)
        if kind=='wav' and Base!=tk.Tk:
            e.drop_target_register(DND_FILES)
            def dropped(event):
                paths=self.tk.splitlist(event.data)
                if len(paths)==1 and paths[0].lower().endswith('.wav'):var.set(paths[0])
            e.dnd_bind('<<Drop>>',dropped)
    def update_voice(self):
        self.remember();self.fields={};self.prefs={};self.last=None
        for c in self.controls.winfo_children():c.destroy()
        tr=self.tr;p=self.controls;eng=ENGINES[self.engine.get()]
        try:roles=list(dict.fromkeys(r['role'] for r in parse(self.script.get('1.0','end'))))
        except ValueError:roles=[]
        def pref(k,title,kind):
            self.prefs[k]=tk.StringVar(value=self.options.get(k,''));self.field(title,self.prefs[k],kind)
        if eng=='takes':
            pref('takes',tr('Папка WAV · take_0001.wav, take_0002.wav …','Takes folder · take_0001.wav, take_0002.wav …'),'dir')
        else:
            bar=frame(p);bar.pack(fill='x',pady=(6,1))
            btn(bar,tr('↻ Роли','↻ Roles'),self.update_voice).pack(side='right',padx=(5,0))
            if self.selection.get() not in roles:self.selection.set(roles[0] if roles else '')
            menu(bar,self.selection,roles or [''],lambda _:self.update_voice()).pack(fill='x',expand=True)
            for role in roles:
                default=next((n for n in self.names if ('Zira' if role=='Pilot' else 'Irina') in n),'')
                self.bank.setdefault(role,{'voice':default})
            if roles:
                self.last=self.selection.get();entry=self.bank[self.last]
                def v(k):
                    self.fields[k]=tk.StringVar(value=entry.get(k,''));return self.fields[k]
                if eng=='sapi':
                    label(p,tr('Системный голос','System voice'),10,GRAY).pack(fill='x',pady=(10,4))
                    menu(p,v('voice'),['',*self.names]).pack(fill='x')
                    label(p,tr('Пустое поле использует голос Windows по умолчанию. Для эмоций и образцов WAV выберите Qwen или Fish.','Blank uses the Windows default. Choose Qwen or Fish for emotion hints and WAV references.'),10,GRAY,wraplength=340,justify='left').pack(fill='x',pady=12)
                else:
                    self.field(tr('Образец WAV · перетащите файл','Reference WAV · drop file'),v('reference'),'wav')
                    self.field(tr('Точные слова из образца','Exact reference transcript'),v('transcript'))
                    pref(eng,'ComfyUI' if eng=='fish' else 'Qwen3-TTS Base','dir')
                    pref(eng+'_py',tr('Python модели · только доверенная среда','Model Python · trusted environment only'),'exe')
        self.field(tr('Папка результатов','Output directory'),self.home,'dir')
    def style(self,value):
        pos=self.script.index('insert').split('.')[0]
        start=pos+'.0'
        text=self.script.get(start,pos+'.end')
        role,sep,words=text.partition(':')
        if not sep:return
        name,_=split_style(role.strip())
        self.script.delete(start,pos+'.end')
        self.script.insert(start,name+(' ['+value+']' if value!='auto' else '')+':'+words)
        self.stats()
    def switch(self):self.ru=not self.ru;self.layout()
    def save(self):
        self.update_voice();self.remember();path=files.asksaveasfilename(defaultextension='.evproject',filetypes=[('EpisodeVoice','*.evproject')])
        if path:store(Path(path),dict(script=self.script.get('1.0','end-1c'),voices=self.bank))
    def load(self):
        path=files.askopenfilename(filetypes=[('EpisodeVoice','*.evproject *.txt')])
        if not path:return
        try:
            t=Path(path).read_text(encoding='utf-8-sig')
            d=json.loads(t) if path.lower().endswith('.evproject') else {'script':t,'voices':{}}
            parse(d['script'])
            if not isinstance(d['voices'],dict) or not all(isinstance(v,dict) for v in d['voices'].values()):raise ValueError('voices')
            bank={k:{f:v[f] for f in ('voice','reference','transcript') if f in v and isinstance(v[f],str)} for k,v in d['voices'].items()}
            self.last=None;self.bank=bank;self.script.delete('1.0','end');self.script.insert('1.0',d['script']);self.layout()
        except Exception as e:messagebox.showerror('EpisodeVoice',str(e))
    def start(self):
        if self.proc:return
        try:
            self.update_voice();self.remember()
            if not self.home.get().strip():raise ValueError('Output directory?')
            self.latest=None
            self.run=Path(self.home.get()).expanduser().resolve()/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            cmd=prepare(parse(self.script.get('1.0','end')),ENGINES[self.engine.get()],self.bank,self.options,self.run)
            env=dict(os.environ,TEMP=str(self.run),TMP=str(self.run),PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
            with (self.run/'run.log').open('w',encoding='utf8') as f:
                self.proc=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,env=env,cwd=self.run,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.go.config(state='disabled');self.started=time.monotonic();self.poll()
        except Exception as e:messagebox.showerror('EpisodeVoice',str(e))
    def poll(self):
        code=self.proc.poll()
        if code is None:
            self.note.set(self.tr('Идёт озвучка','Rendering')+f'   ·   {int(time.monotonic()-self.started)} s');self.after(350,self.poll);return
        self.proc=None;self.go.config(state='normal')
        if code:
            self.note.set(self.tr('Ошибка · см. run.log','Failed · see run.log'))
            messagebox.showerror('EpisodeVoice',str(self.run)+'\n'+(self.run/'run.log').read_text(encoding='utf8',errors='replace')[-480:])
        else:
            self.latest=self.run/'mix'/'episode.wav'
            with wave.open(str(self.latest)) as f:d=f.getnframes()/f.getframerate()
            self.note.set(self.tr('Готово','Ready')+f'  ·  {d:.1f} s   /   WAV + SRT + JSON')
    def open_dir(self):
        p=getattr(self,'run',None)
        if not p or not p.exists():p=Path(self.home.get())
        if p.is_dir() and os.name=='nt':os.startfile(str(p.resolve()))
        else:messagebox.showinfo('EpisodeVoice',str(p))
    def play(self):
        if not self.latest:return self.note.set(self.tr('Сначала создайте эпизод','Render an episode first'))
        if os.name=='nt':
            import winsound
            winsound.PlaySound(str(self.latest),winsound.SND_FILENAME|winsound.SND_ASYNC)
    def close(self):
        if self.proc and not messagebox.askyesno('EpisodeVoice',self.tr('Озвучка продолжится после закрытия. Закрыть окно?','Rendering will continue. Close window?')):return
        self.destroy()
def main():
    Studio().mainloop()
if __name__=='__main__':main()
