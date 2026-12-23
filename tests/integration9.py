import sys,queue,threading,time
sys.path.insert(0,'src')
import smart_keyboard as k
from types import SimpleNamespace as NS
e=k.Engine('build/app/runtime/smart_uz_kb.db')
assert e.live3 and e.live3.calls
e.ng=True
k.GetWindowThreadProcessId=lambda *x:1
k.GetKeyboardLayout=lambda x:0x409
k.focus_id=lambda:(1,2)
k.GetKeyState=lambda n:0
k.down=lambda vk:False
for ok in (True,False):
 sent=[];called=[]
 b=k.Keyboard.__new__(k.Keyboard)
 b.target=(1,2);b.active=True;b.engine=e;b.serial=0;b.pending=False
 b.jobs=queue.Queue();b.status=queue.Queue()
 b.reset()
 k.count_sent=lambda seq:sent.append(seq) or len(seq)
 b.tsf=NS(attempt=lambda *a:called.append(a) or ok)
 for ch in 'shahar ':
  b.ready=((1,2),'powerpnt.exe',time.monotonic())
  consumed=b.key(ord(ch.upper()),False)
  b.key(ord(ch.upper()),True)
 assert called==[(2,'shahar','şahar')] and consumed!=ok and len(sent)==int(not ok)
print('Live model loaded, no duplicate fallback on TSF success, unsupported host route OK')
