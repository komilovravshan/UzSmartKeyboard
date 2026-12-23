"""P0 logon regressions. No real registry modifications, hooks or user text.
Uses the real Engine and lifecycle with a fake Win32 queue and UIA providers.
"""
from pathlib import Path
import json
import queue
import sys
import tempfile
import threading
import time
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import Mock, patch
sys.path.insert(0,'src')
import startup
import smart_keyboard as k

class Registry:
    HKEY_CURRENT_USER=1
    REG_SZ=1
    REG_DWORD=4
    def __init__(self):self.data={};self.writes=0;self.deny=False
    def OpenKey(self,root,path):
        if self.deny:raise PermissionError
        if path not in self.data:raise FileNotFoundError
        return self.Key(self,path)
    def CreateKey(self,root,path):
        if self.deny:raise PermissionError
        self.data.setdefault(path,{})
        return self.Key(self,path)
    class Key:
        def __init__(self,reg,path):self.reg,self.path=reg,path
        def __enter__(self):return self
        def __exit__(self,*args):pass
    def QueryValueEx(self,key,name):
        try:return self.data[key.path][name]
        except KeyError:raise FileNotFoundError
    def SetValueEx(self,key,name,reserved,kind,value):
        self.writes+=1
        self.data[key.path][name]=(value,kind)
    def DeleteValue(self,key,name):
        if name not in self.data[key.path]:raise FileNotFoundError
        self.writes+=1
        del self.data[key.path][name]

reg=Registry()
with tempfile.TemporaryDirectory(prefix='usk logon ') as folder:
    # Windows TEMP may be a short path (RUNNER~1). Match the resolved launcher.
    path=Path(folder).resolve();app=path/'runtime';app.mkdir();launcher=path/'UzSmartKeyboard.exe';launcher.touch()
    assert startup.read_enabled(reg) is True
    with reg.CreateKey(1,startup.PREFS) as key:reg.SetValueEx(key,'Enabled',0,reg.REG_DWORD,0)
    assert startup.read_enabled(reg) is False
    startup.set_autostart(app,True,reg)
    value=startup.read_command(reg)
    assert value=='"'+str(launcher)+'" --startup'
    assert startup.registration_state(app,reg)=='registered'
    writes=reg.writes
    startup.set_autostart(app,True,reg)
    assert reg.writes==writes
    with reg.CreateKey(1,startup.RUN) as key:reg.SetValueEx(key,startup.NAME,0,reg.REG_SZ,'stale.exe --startup')
    assert startup.registration_state(app,reg)=='path_mismatch'
    startup.set_autostart(app,True,reg)
    assert startup.registration_state(app,reg)=='registered'
    reg.deny=True
    assert not startup.read_enabled(reg)
    assert startup.registration_state(app,reg)=='registry_unavailable'
    try:startup.set_autostart(app,False,reg)
    except PermissionError:pass
    else:raise AssertionError('Failed registry write must be visible')
    reg.deny=False
    startup.set_autostart(app,False,reg)
    assert startup.registration_state(app,reg)=='not_registered'
    launcher.unlink()
    try:startup.set_autostart(app,True,reg)
    except FileNotFoundError:pass
    else:raise AssertionError('Missing launcher must not be registered')
    assert startup.registration_state(app,reg)=='not_registered'
    src=path/'src';src.mkdir();(src/'launch.pyw').touch();py=path/'pythonw.exe';py.touch()
    assert str(py) in startup.startup_command(src,py)
    print('Registry: ON/OFF, stale path, missing launcher, access denial, idempotence passed')

    report=startup.LaunchReport(True,path/'log'/'startup-status.json')
    assert json.loads(report.path.read_text())['autostart_launch'] is True
    report.update(stage='loading_dictionary')
    assert json.loads(report.path.read_text())['stage']=='loading_dictionary'

    engine=k.Engine('build/app/runtime/smart_uz_kb.db')
    engine.ng=True
    desktop=[None]
    messages=queue.Queue()
    installs=[];removed=[];probes=[];post_fails=[True]
    out=[]
    class Inspector:
        last_app='winword.exe';reason='ready'
        def __init__(self):
            probes.append('create')
            if len(probes)<=2:raise OSError('fake UIA not ready')
            self.thread=threading.get_ident()
        def inspect(self):return ((1,2),self.last_app)
        def close(self):assert self.thread==threading.get_ident()
    def receive(ptr,*args):
        try:msg,w,l=messages.get(timeout=.05)
        except queue.Empty:msg,w,l=0x113,99,0
        ptr._obj.hWnd=None;ptr._obj.message=msg;ptr._obj.wParam=w;ptr._obj.lParam=l
        return 0 if msg==18 else 1
    def post(tid,msg,w,l):
        if msg==0x8117 and post_fails[0]:post_fails[0]=False;return 0
        messages.put((msg,w,l));return 1
    def install(kind,fn,module,thread):
        installs.append(kind)
        return 0 if len(installs)==1 else 10+len(installs)
    def simulate(events):
        cursor=len(out)
        for key,flag in events:
            if flag==1 and key==37:cursor-=1
            elif flag==1 and key==39:cursor+=1
            elif flag==0 and key==8:cursor-=1;out.pop(cursor)
            elif flag in (0,4):out.insert(cursor,chr(key));cursor+=1
            assert 0<=cursor<=len(out)
        assert cursor==len(out)
        return len(events)
    def wait(condition,seconds=5):
        limit=time.monotonic()+seconds
        while not condition():
            assert time.monotonic()<limit,(kb.locked,kb.hook_bound,kb.hook_error,kb.inspector_ready,kb.skips if hasattr(kb,'skips') else {})
            time.sleep(.01)
    with ExitStack() as stack:
        def fake(name,value):stack.enter_context(patch.object(k,name,value,create=True))
        for name,value in {'os':SimpleNamespace(name='nt'),'Inspector':Inspector,'SessionHost':Mock(),
                           'input_desktop_active':lambda:desktop[0], 'callback':lambda fn:fn,
                           'GetCurrentThreadId':lambda:100, 'GetModuleHandleW':lambda *a:42,
                           'PeekMessageW':lambda *a:0,'SetTimer':lambda *a:99,'KillTimer':lambda *a:1,
                           'SetWindowsHookExW':install,'UnhookWindowsHookEx':lambda h:removed.append(h) or 1,
                           'GetMessageW':receive,'PostThreadMessageW':post,'DispatchMessageW':lambda *a:0,
                           'RegisterHotKey':lambda *a:1,'UnregisterHotKey':lambda *a:1,
                           'focus_id':lambda:(1,2),'GetKeyState':lambda *a:0,'GetWindowThreadProcessId':lambda *a:1,
                           'GetKeyboardLayout':lambda *a:0x409,'down':lambda *a:False,'count_sent':simulate,
                           'at_empty_start':lambda *a:False}.items():fake(name,value)
        for method in ('worker','buttons'):
            stack.enter_context(patch.object(k.Keyboard,method,lambda self:self.stop.wait()))
        kb=k.Keyboard(engine,start_threads=False)
        kb.set_enabled(True)
        assert not kb.operational and not any(t.is_alive() for t in kb.threads)
        kb.start_threads()
        try:
            assert kb.locked
            time.sleep(.25)
            assert installs==[] and not kb.operational
            desktop[0]=True
            wait(lambda:kb.operational and kb.ready is not None)
            assert len(installs)>=3 and len(probes)>=3 and kb.timer_repairs>=1
            # First complete word after recovery, without any GUI/event-loop click.
            for c in 'shahar ':
                if not kb.key(ord(c.upper()),False):out.append(c)
                kb.key(ord(c.upper()),True)
            assert ''.join(out)=='şahar ',out
            report.health(kb)
            snapshot=json.loads(report.path.read_text())
            assert snapshot['stage']=='ready' and snapshot['hook_bound'] and snapshot['inspector_ready']
            assert 'shahar' not in report.path.read_text() and 'şahar' not in report.path.read_text()
            print('Cold logon: locked -> unlocked, first bind rejected, first post lost, two UIA failures, first word converted')
            count=len(installs)
            desktop[0]=False;kb.session_events.put('lock')
            wait(lambda:kb.locked and not kb.hook_bound)
            desktop[0]=True;kb.session_events.put('unlock')
            wait(lambda:kb.operational and kb.ready is not None)
            assert len(installs)>count
            kb.set_enabled(False)
            wait(lambda:not kb.hook_bound)
            count=len(installs)
            desktop[0]=False;kb.session_events.put('lock');wait(lambda:kb.locked)
            desktop[0]=True;kb.session_events.put('unlock');wait(lambda:not kb.locked)
            time.sleep(.3)
            assert not kb.active and not kb.hook_bound and len(installs)==count
            report.health(kb)
            assert json.loads(report.path.read_text())['stage']=='off'
            print('Win+L recovery and OFF persistence without GUI passed')
        finally:kb.close()
        assert not any(t.is_alive() for t in kb.threads)
    print('Atomic privacy-safe diagnostics passed')
