import os,sys,types,time,subprocess
from pathlib import Path
sys.path.insert(0,'src')
sys.modules['winreg']=types.SimpleNamespace()
import panel,smart_keyboard as k, tkinter as tk
panel.read=lambda key,d,*a:('mock' if key==panel.NAME else d)
panel.put=lambda *a:None
root=tk.Tk()
root.tk.call('tk','scaling',float(os.getenv('DPI','96'))/72)
kb=k.Keyboard.__new__(k.Keyboard)
runtime=Path('build/app/runtime')
kb.engine=k.Engine(runtime/'smart_uz_kb.db')
kb.active=True; kb.serial=0;kb.status=k.queue.Queue()
tr=types.SimpleNamespace(ok=True,color=lambda v:None)
app=panel.Panel(root,runtime,kb,k.GROUPS,tr,root.destroy)
def snap(w,name):
    for _ in range(20):root.update();time.sleep(.018)
    if os.getenv('DPI'):return
    subprocess.run(['import','-window',str(w.winfo_id()),'../'+name+'.png'],check=True)
snap(root,'main32')
assert (app.art.width(),app.art.height())==(app.scale(660),app.scale(570))
for x,y,key in [(330,73,'toggle'),(100,250,'letters'),(330,394,'docs'),(135,480,'settings'),(330,480,''),(486,480,'guide'),(450,543,'')]:
    assert app.hit(types.SimpleNamespace(x=app.scale(x),y=app.scale(y)))==key

app.switch()
snap(root,'off32')
assert not kb.active
app.settings()
for i in range(6):
    app.tabs[i].invoke()
    assert app.index==i
    snap(app.win,'settings'+str(i))
def click(x,y):
    app.stage.event_generate('<ButtonRelease-1>',x=app.scale(x),y=app.scale(y))
    root.update()
click(593,59)
assert app.win is None
app.settings()
root.update()
app.draft['english'].set(True)
click(68,487)
assert not app.draft['english'].get()
app.draft['english'].set(True)
click(600,482)
assert kb.engine.english
app.cancel()
print('Modal tabs, reset, close, save passed',app.sc)
app.first_run()
snap(app.welcome,'welcome32')
root.destroy()
