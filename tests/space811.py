"""Simulate real key-down/up events on the same approved edit surface."""
import time,threading,runpy
from unittest.mock import patch
a=runpy.run_path('tests/rapid.py')
k,b,out=[a[n] for n in ('k','b','out')]
b.double_space=b.capitalize=b.engine.english=True
b.tid=0;b.stop=threading.Event(); b.retired=None
b.refresh=threading.Event(); b.wakeup=threading.Event()
clock=[100.]
def press(s):
    for ch in s:
        b.ready=((1,2),'winword.exe',clock[0])
        vk={"'":222,'.':190}.get(ch,ord(ch.upper()))
        if not b.key(vk,False):
            if vk==8:out.pop()
            else:out.append(ch)
        b.key(vk,True)
def pause(delay):
    while delay>0:
        step=min(delay,1);clock[0]+=step;delay-=step
        b.heartbeat=clock[0]
        b.service()
def eq(expected):
    assert ''.join(out)==expected,(''.join(out),expected)
with patch.object(k.time,'monotonic',side_effect=lambda:clock[0]),patch.object(k,'input_desktop_active',return_value=True):
    b.last_pulse=b.last_input=b.heartbeat=b.last_bind=clock[0]
    for delay in (0,.85,1,20,60,120,3600):
        b.reset();out.clear()
        press('salom ');pause(delay);press(' ');eq('salom. ')
        pause(delay);press('s');eq('salom. S')
        press("hahar  o'rdak  choy  yangi ");eq('salom. Şahar. Ördak. Çoy. Yaŋi ')
    b.reset();out.clear();press('salom. ');pause(120);press('c');eq('salom. C')
    b.reset();out.clear();press('salom ');pause(120);b.session(True);b.session(False);press(' ');eq('salom  ')
    b.reset();out.clear();press('salom ');b.reset();press(' ');eq('salom  ')
    for prefix in ('salom. ','salom  '):
        b.reset();out.clear();press(prefix);press('\b ');pause(90);press('s');eq('salom. S')
    b.reset();out.clear();b.capitalize=False;press('salom  choy ');eq('salom. çoy ')
    b.reset();out.clear();b.capitalize=True;b.double_space=False;press('salom  choy ');eq('salom  çoy ')
print('Space pairs at 0/0.85/1/20/60/120/3600s, immediate capitals, digraphs, lock and settings OK')
