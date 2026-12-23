import runpy,threading,time,ctypes
from unittest.mock import patch,Mock
a=runpy.run_path('tests/fixes91.py')
k,b,f=a['k'],a['b'],a['f']
b.mode='Auto';b.compact=True;b.address=False
orig=k.count_sent
events=[]
def record(seq):
    events.append(seq)
    return orig(seq)
k.count_sent=record
for app in ['chrome.exe','winword.exe','powerpnt.exe']:
    f('shahar shoshilinch ','şahar şoşilinç ',app)
    assert events[-2].count((8,0))==2
    assert events[-2].count((37,1))==4
b.refresh=threading.Event();b.stop=threading.Event();b.tid=42
with patch.object(k,'PostThreadMessageW',create=True,return_value=1) as msg:
    for seconds in (180,240,1500,1800,3600):
        b.session(True)
        assert b.locked and not b.ready and not b.key(83,False) and not b.word
        with patch.object(k.time,'monotonic',return_value=time.monotonic()+seconds):
            b.session(False)
            assert not b.locked and b.active and b.ready is None
            f('shoshilinch ','şoşilinç ','chrome.exe')
    assert msg.call_count==5
    b.active=False;b.session(True);b.session(False)
    assert not b.active and msg.call_count==5
with patch.object(ctypes,'windll',create=True,new=Mock()),patch.object(k.selection,'office_pane',return_value=2):
    for state in ('text','shape','unavailable'):
        ok,probe=a['inspect']('powerpnt.exe',50007,'paneClassDC',slide=state)
        assert ok and probe.selection_only==(state!='text')
    assert not a['inspect']('powerpnt.exe',50007,'paneClassDC',protected=1)[0]
print('R7.3 compact edit, session lock/unlock, OFF and slide checks OK')
b.active=True;b.ppt_pane=(1,2);b.ready=None;b.selecting=False
with patch.object(k,'down',side_effect=lambda vk:vk in (17,18)):
    assert b.key(82,False) and b.jobs.get_nowait()[2]=='powerpnt.exe'
with patch.object(ctypes,'windll',create=True,new=Mock()),patch.object(k.selection,'office_pane',return_value=2),patch.object(k,'foreground_program',return_value='powerpnt.exe'):
    assert k.presentation_target((1,2),())
    assert not k.presentation_target((1,3),())
for vk,flag in k.tap(8)+k.tap(37)+k.unicode_keys('şöçğŋ'):
    entry=k.Input.from_buffer_copy(k.input_frame(vk,flag))
    assert entry.kind==1 and entry.event.k.flags==flag
    assert entry.event.k.scan==(vk if flag&4 else 0)
print('PPT shortcut without live snapshot, target recheck and input frames passed')
