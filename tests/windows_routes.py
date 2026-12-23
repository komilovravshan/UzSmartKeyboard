"""Linux replay with no real hooks, no real Office, no registration."""
from unittest.mock import Mock,patch
import runpy,threading,time,ctypes as c
from types import SimpleNamespace as NS
a=runpy.run_path('tests/fixes91.py')
k,b,sel,tsf,f=[a[x] for x in ('k','b','selection','tsf9','f')]
out=a['a']['out']
# PowerPoint's dispatch can omit HWND. Only accept an exact native owner.
with patch.object(sel,'get',side_effect=AttributeError),patch.object(sel,'call',side_effect=AttributeError),patch.object(sel,'ancestor',return_value=99):
 assert sel.office_matches(None,NS(ole_window=lambda:1),'PowerPoint',(1,2))
 assert not sel.office_matches(None,NS(ole_window=lambda:3),'PowerPoint',(1,2))
print('PowerPoint IOleWindow ownership OK')
class Query:
 def __call__(self,h,n,buf):
  buf.value=h
  return 0
with patch.object(k,'kernel',NS(GetPackageFamilyName=Query()),create=True):
 assert k.whatsapp_package('5319275A.WhatsAppDesktop_cv1g1gvanyjgm')
 assert not k.whatsapp_package('5319275A.WhatsAppDesktop_fake')
for kind in (50028,50029,50036):
 assert a['inspect']('whatsapp.exe',kind,'message')[0]
 assert not a['inspect']('whatsapp.exe',kind,'message',protected=1)[0]
 assert not a['inspect']('whatsapp.exe',kind,'message',editable=False)[0]
 assert not a['inspect']('whatsapp.exe',kind,'message',focused=0)[0]
print('WhatsApp host and safe fields OK')
b.mode='Auto';b.address=False;b.active=True;b.double_space=True;b.capitalize=False;b.tsf=None
b.stop=threading.Event();b.refresh=threading.Event();b.wakeup=threading.Event()
b.threads=[None,Mock(is_alive=lambda:False),Mock()]
with patch.object(k.threading,'Thread') as ctor:
 b.active=False;b.last_pulse=0;b.service()
 assert not ctor.called
 b.active=True;b.ensure_input_thread(900)
 assert ctor.call_count==1 and ctor.return_value.start.called
 b.ensure_input_thread(901)
 assert ctor.call_count==1
b.hook_error=False
print('Terminated input loop recovery, OFF and duplicate guards OK')
b.target=(1,2)
for app in ('whatsapp.exe','powerpnt.exe','winword.exe','chrome.exe'):
 f("tog'  o'  ","toğ. ö. ",app)
 f("shahar ","şahar ",app)
 assert not b.key(8,False)
 out.pop();b.key(8,True)
 for i in range(2):
  if not b.key(32,False):out.append(' ')
  b.key(32,True)
 assert ''.join(out)=='şahar. ',out
print('Backspace, apostrophe and double space OK')
class Setup:
 def __init__(self,stage):self.stage=stage;self.calls=0
 def __call__(self,enable,p):
  self.calls+=1
  assert threading.current_thread()!=threading.main_thread()
  p._obj.value=self.stage
  return -2147467259 if self.calls==1 else 0
for stage in (2,7):
 api=Setup(stage)
 with patch.object(c,'WinDLL',return_value=NS(ConfigureProfileEx=api),create=True):
  try:tsf.configure(True)
  except OSError as ex:assert stage==7 and 'RegisterProfile' in str(ex)
  assert api.calls==(2 if stage==2 else 1)
print('TSF STA worker, safe retry, stage code OK')
real=runpy.run_path('src/smart_keyboard.py')
seq=k.tap(8)+k.unicode_keys('ö')+k.tap(32)
def native_send(n,buf,size):
 assert n==len(seq) and c.string_at(buf,n*size)==b''.join(k.input_frame(*v) for v in seq)
 return n
real['count_sent'].__globals__['SendInput']=native_send
assert real['count_sent'](seq)==len(seq)
print('SendInput byte layout OK')
