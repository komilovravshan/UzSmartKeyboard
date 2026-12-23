"""Offline regression cases. No global input or Office access."""
import runpy, time, threading, hashlib
from pathlib import Path
from unittest.mock import patch, Mock
a=runpy.run_path('tests/rapid.py')
k,b,out=[a[n] for n in ('k','b','out')]
e=b.engine
b.double_space=b.capitalize=e.english=True
def replay(text,want,app='winword.exe'):
    out.clear();b.reset()
    for ch in text:
        b.ready=((1,2),app,time.monotonic())
        vk={'.':190,'"':222,'(':57,')':48,'!':49,'?':191,"'":222}.get(ch,ord(ch.upper()))
        k.down=lambda v:v==16 and ch in '"()!?'
        if not b.key(vk,False):out.append(ch)
        b.key(vk,True)
    assert ''.join(out)==want,(text,''.join(out),want)
for raw,want in [('salom. "shahar ','salom. "Şahar '),('salom. (choy ','salom. (Çoy '),
                 ('shahar... choy ','şahar... Çoy '),('shahar." choy ','şahar." Çoy '),
                 ('shahar  choy ','şahar. Çoy '),('sayt.uz shahar ','sayt.uz şahar '),
                 ('shahar. choy ','şahar. Çoy '),('salom! "choy ','salom! "Çoy ')]:
    replay(raw,want)
print('Sentence boundaries passed')
from language import context,converted
from types import SimpleNamespace as NS
for app in ('chrome.exe','powerpnt.exe','winword.exe','notepad.exe'):
    for response in (None,TimeoutError()):
        b.tsf=Mock()
        b.tsf.stopped=0
        if response is None:b.tsf.attempt.return_value=None
        else:b.tsf.attempt.side_effect=response
        replay('shahar ','shahar ',app)
        assert b.tsf.attempt.call_count==1
b.tsf=None
b.address=True
replay('shahar  choy ','shahar  choy ','chrome.exe')
b.address=False
for mark in "'’ʻ‘ʼ´`ʹ":
    for w,x in (("O'QISH","ÖQIŞ"),("G'ildirak","Ğildirak"),("is'hoq","is'hoq"),("qat'iy","qat'iy"),("mas'ul","mas'ul")):
        assert converted(w.replace("'",mark),e)[0]==x
for w,x in [('ShCh','ŞÇ'),('SHCH','ŞÇ'),('ozbekistonga','özbekistonga'),('yangi','yaŋi'),('shoshilinch','şoşilinç')]:
    assert converted(w,e)[0]==x,(w,converted(w,e))
for en in (False,True):
    e.english=en
    for w in 'SSH shell chat Shift cache GitHub nginx'.split():assert context(e,w)==w
with patch.object(e.live3,'score',side_effect=AssertionError('unambiguous LM')):
    for w in ['shahar','SSH',"o'qish",'ishchi','mas’ul','qattiq']:context(e,w,'oldingi')
# Verify native suffix, only then honor a single immediate backspace.
b.backspace_undo=True
replay('shahar ','şahar ','notepad.exe')
with patch.object(k.selection,'matches_edit_suffix',return_value=True):
    assert b.key(8,False);b.key(8,True)
assert ''.join(out)=='shahar'
assert b.scoring('shahar','','')=='shahar'
b.forget_input()
assert b.scoring('shahar','','')=='şahar'
b.backspace_undo=False
print('TSF, address, spelling, casing, model gate and verified undo passed')
# A failing UIA provider that keeps returning None must not look healthy.
class Provider:
    last_app='winword.exe';checked_target=(1,2);count=0
    def __init__(self):
        Provider.count+=1
        self.reason='uia_missing' if Provider.count==1 else 'ready'
    def inspect(self):
        if self.reason=='ready':return self.checked_target,self.last_app
    def close(self):pass
def test_keyboard():
    # No native() or desktop access in this offline replay. Secure desktops
    # are exercised separately by session_window_retry.py.
    with patch.object(k, 'input_desktop_active', return_value=True):
        return k.Keyboard(e, start_threads=False)

kb=test_keyboard();kb.active=True
with patch.object(k,'Inspector',Provider):
    t=threading.Thread(target=kb.monitor,daemon=True);t.start()
    try:
        end=time.monotonic()+2
        while not kb.ready and time.monotonic()<end:time.sleep(.01)
        assert kb.ready and kb.uia_retries==1 and Provider.count==2
    finally:
        kb.stop.set();kb.refresh.set();t.join(1)
assert not t.is_alive()
# An expired monitor may not publish a late Office result after lock.
kb=test_keyboard();kb.active=True
class Stale(Provider):
    last_app='powerpnt.exe'
    def inspect(self):
        kb.session(True);kb.stop.set()
        return self.checked_target,self.last_app
with patch.object(k,'Inspector',Stale):kb.monitor()
assert kb.locked and not kb.ready
print('Missing provider recovery and stale-session rejection passed')
for name in ('Uz.ico','Pause.ico'):assert Path(name).read_bytes()[:4]==bytes([0,0,1,0])
with open('build/app/runtime/uz3.klm','rb') as model:
    h=hashlib.sha256()
    for chunk in iter(lambda:model.read(1048576),b''):h.update(chunk)
assert h.hexdigest()=='509f384874b3daa0faa7eb71fd688e9eb76007004e6389d6660b97e6e8c16536'
print('Original model digest and icon headers passed')
cases=Path('tests/words82.tsv').read_text(encoding='utf8').splitlines()
failures=[]
for row in cases:
    word,want=row.split('\t')
    got=context(e,word)
    if got!=want:failures.append((word,want,got))
assert not failures,failures
print(len(cases),'reference word pairs passed')

# One retired UIA provider must not suppress repair of a terminated successor.
kb=test_keyboard();kb.active=True;kb._threads_started=True
kb.threads[1]=Mock(is_alive=lambda:True)
kb.threads[2]=Mock(ident=123,is_alive=lambda:False)
retired=kb.retired=Mock(is_alive=lambda:True)
kb.last_pulse-=1
with patch.object(k,'input_desktop_active',return_value=True),patch.object(k.threading,'Thread') as spawn:
    kb.service()
    assert spawn.call_count==1 and kb.retired is retired and kb.repairs==1
    kb.active=False;kb.last_pulse-=1
    kb.service()
    assert spawn.call_count==1
print('Dead successor repair, retired-provider bound and OFF passed')
