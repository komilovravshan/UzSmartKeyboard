"""Verify recovery requests, diagnostics privacy and late focus changes with fake windows."""
from unittest.mock import patch
from types import SimpleNamespace as Obj
from pathlib import Path
import sys,tempfile,threading,json,queue
sys.path.insert(0,'src')
import smart_keyboard as k,diagnostics8 as d,selection as s
b=k.Keyboard.__new__(k.Keyboard)
b.active=True;b.stop=threading.Event();b.refresh=threading.Event();b.wakeup=threading.Event()
b.serial=0;b.tid=77;b.status=queue.Queue();b.last_input=1;b.last_pulse=1;b.last_bind=1;b.heartbeat=1
b.word='private_word';b.previous='private_context'
with patch.object(k,'PostThreadMessageW',create=True,return_value=1) as post,patch.object(k,'input_desktop_active',return_value=True),patch.object(k.time,'monotonic') as clock:
    clock.return_value=1;b.request_bind()
    for n in range(2,101):
        clock.return_value=n;b.heartbeat=n;b.service()
    assert post.call_count==1 and b.skips['bind_timeout']==1
    b.bind_confirmed()
    b.session(True);b.session(False);b.bind_confirmed()
    assert post.call_count==2 and b.bind_acks==2
    b.toggle();b.bind_confirmed()
    b.session(True);b.session(False)
    assert not b.active and post.call_count==3
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'diag.json'
    b.word='private_word';b.previous='private_context'
    for v in range(600):d.observe(b,'language',v*1000000)
    d.export(b,path)
    assert 'private' not in path.read_text()
    stats=json.loads(path.read_text())['recent_stage_times']
    assert stats['language']['samples']==512 and stats['unlock_to_bind']['samples']==1
print('No unbounded rebind, recovery ack, OFF, aggregate-only report passed')
# PowerPoint: mismatched active object must not receive writes. Try the focused
# pane instead, reject it if it too is unavailable.
class Error(Exception):pass
pc=Obj(GetActiveObject=lambda _:Obj(QueryInterface=lambda _:Obj(ActiveWindow=object())),IID_IDispatch=1,com_error=Error)
class Native:
    called=False
    def __call__(self,*args):self.called=True;return -1
native=Native()
with patch.object(s,'office_matches',return_value=False),patch.object(s,'office_pane',return_value=9),patch.object(s,'get',side_effect=getattr),patch.object(s.C,'WinDLL',create=True,return_value=Obj(AccessibleObjectFromWindow=native)):
    try:s.active_office(pc,'PowerPoint',(11,9),lambda:None)
    except Error:pass
    else:raise AssertionError
    assert native.called
print('PowerPoint second route and fail-closed guard passed')
