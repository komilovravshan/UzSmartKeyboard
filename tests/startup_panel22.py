"""Startup control-flow test: real preferences and Engine, fake Tk and registry.
The source never uses GUI presentation/painting as the signal to enable input.
"""
import sys, tempfile, types, json
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0,'src')
sys.modules['winreg']=types.SimpleNamespace()
import panel
import startup
import smart_keyboard as k
engine=k.Engine('build/app/runtime/smart_uz_kb.db')
with tempfile.TemporaryDirectory(prefix='usk-ui-test-') as tmp:
    folder=Path(tmp)
    for enable in (True,False):
        events=[]
        class Root:
            def __init__(self):events.append('Tk');self.callbacks=[]
            def withdraw(self):events.append('withdraw')
            def title(self,*a):pass
            def after(self,ms,fn):self.callbacks.append(fn)
            def mainloop(self):events.append('mainloop')
            def destroy(self):events.append('destroy')
        class Tray:
            ok=True
            def __init__(self,root):pass
            def color(self,*a):pass
            def close(self):pass
        class Panel:
            def __init__(self,root,app,kb,groups,tray,close,preferences):
                events.append('panel')
                assert kb.active==enable and kb.engine.english and kb.automatic
                assert 'Microsoft Office' in kb.groups
                assert preferences['autocorrect'] is True
            def draw(self):pass
            def show(self):events.append('show')
            def first_run(self):events.append('welcome')
        def start_threads(self):
            assert self.active==enable and self.engine.english and self.automatic
            assert 'Microsoft Office' in self.groups
            events.append('threads')
        report=startup.LaunchReport(True,folder/('on.json' if enable else 'off.json'))
        app=Path('src').resolve()
        with patch.object(panel.sys,'argv',['launch.pyw','--startup']), \
             patch.object(panel.tk,'Tk',Root),patch.object(panel,'Panel',Panel), \
             patch.object(panel,'read',side_effect=lambda key,default,*a:default), \
             patch.object(panel.C,'WinDLL',create=True,return_value=Mock()), \
             patch.object(startup,'begin',return_value=report), \
             patch.object(startup,'registration_state',return_value='registered'), \
             patch.object(startup,'read_enabled',return_value=enable), \
             patch.object(k,'input_desktop_active',return_value=True), \
             patch.object(k.Keyboard,'start_threads',start_threads):
            panel.start(app,k.Keyboard,lambda path:engine,Tray,k.GROUPS,Mock(),1,2,3,Mock())
        assert events.index('threads')<events.index('Tk')<events.index('panel')<events.index('mainloop')
        assert 'show' not in events and 'welcome' not in events
        snap=json.loads(report.path.read_text())
        assert snap['desired_on']==enable and snap['autostart_launch']
        assert snap['hook_bound'] is False
        assert snap['stage']=='exited'
print('Cold --startup: preferences before input, input before GUI, no welcome or activation click, ON and OFF passed')
