"""Deterministic Windows state tests. Never install hooks."""
import sys,threading,queue
sys.path.insert(0,'src')
import smart_keyboard as k,selection,office_native as pc
from unittest.mock import patch,Mock
from types import SimpleNamespace
b=k.Keyboard.__new__(k.Keyboard)
b.active=True;b.tid=1;b.serial=0;b.stop=threading.Event();b.refresh=threading.Event()
b.wakeup=threading.Event();b.status=queue.Queue();b.target=None;b.selecting=False
b.last_pulse=b.last_input=b.last_bind=b.heartbeat=0;b.retired=None
clock=[0]
with patch.object(k.time,'monotonic',side_effect=lambda:clock[0]),patch.object(k,'PostThreadMessageW',create=True,return_value=1) as post,patch.object(k,'input_desktop_active') as desktop:
    for minutes in (3,4,13,15,30,60,80,120,1440):
        for notified in (True,False):
            before=post.call_count
            b.word='test'
            if notified:b.session(True)
            desktop.return_value=False
            clock[0]+=1;b.service()
            assert b.locked and not b.word and not b.ready
            clock[0]+=60*minutes;b.service()
            assert b.locked and not b.key(65,False)
            desktop.return_value=None
            clock[0]+=1;b.service()
            assert b.locked and post.call_count==before
            desktop.return_value=True
            clock[0]+=1;b.service()
            assert not b.locked and b.active and post.call_count==before+1
    assert b.session_recoveries==18
    b.active=False;b.session(True);clock[0]+=120;b.service()
    assert not b.active and not b.locked and post.call_count==18
print('3/4/13/15/30/60/80/120/1440 min, missing lock or unlock notification, unknown desktop and OFF passed')
with patch.object(pc,'init'),patch.object(selection,'active_office',return_value=object()),patch.object(selection,'get') as get:
    for n in (0,1,2,3):
        get.side_effect=[object(),object(),n]
        assert selection.slide_state((1,2))==('text' if n==3 else 'shape')
        assert str(n) in selection.slide_report()
    get.side_effect=[object(),pc.com_error(-2147467259)]
    assert selection.slide_state((1,2))=='unavailable'
    assert selection.slide_report()=='Selection · 0x80004005'
print('PPT COM diagnostics and types passed')
class Frozen:
    def __init__(self,**kwargs):pass
    def start(self):pass
    def join(self,n):clock[0]+=n
    def is_alive(self):return True
b.active=True;b.selecting=True
with patch.object(k,'focus_id',return_value=(1,2)),patch.object(k,'down',return_value=False),patch.object(k.time,'monotonic',side_effect=lambda:clock[0]),patch.object(threading,'Thread',Frozen):
    t=clock[0]
    b.convert_selection(SimpleNamespace(inspect=lambda:((1,2),'powerpnt.exe')),b.serial,(1,2),'powerpnt.exe')
    assert not b.selecting and 2<=clock[0]-t<2.2
    assert 'keçikdi' in list(b.status.queue)[-1][1]
print('Blocked PowerPoint selection timeout releases live typing')
# Failure on the slide-specific COM route, independent of keyboard layout.
b.active=True;b.selecting=False;b.automatic=True;b.ready=((1,2),'powerpnt.exe',k.time.monotonic())
b.target=(1,2);b.field_status='slide_unavailable';b.selection_only=True
b.checked=Mock()
with patch.object(k,'focus_id',return_value=b.target),patch.object(k,'down',return_value=False),patch.object(k,'count_sent') as send:
    for vk in b'SHAHAR ':assert not b.key(vk,False)
    assert not send.called and b.skips['slide_unavailable']>0
print('PowerPoint unavailable state prevents every live edit as expected')
