"""No Tk event loop. Real Python threads, mocked Windows desktop, UIA and hooks."""
import queue, threading, sys, time, runpy
from unittest.mock import patch
a=runpy.run_path('tests/rapid.py')
b,k,out=a['b'],a['k'],a['out']
b.stop=threading.Event();b.refresh=threading.Event();b.checked=threading.Event()
b.session_events=queue.Queue();b.tid=1;b.retired=None;b.active=True;b.ready=None
b.last_pulse=b.last_input=b.heartbeat=b.last_bind=time.monotonic()
desktop=[True]
class Inspector:
    last_app='winword.exe';reason='ready'
    def __init__(self):self.owner=threading.get_ident()
    def inspect(self):return ((1,2),self.last_app)
    def close(self):assert self.owner==threading.get_ident()
def wait(condition):
    end=time.monotonic()+3
    while not condition():
        assert time.monotonic()<end,(b.locked,b.ready,b.probe_reopens,b.skips)
        time.sleep(.01)
with patch.object(k,'Inspector',Inspector),patch.object(k,'input_desktop_active',side_effect=lambda:desktop[0]),patch.object(k,'PostThreadMessageW',create=True,return_value=1) as post:
    ts=[threading.Thread(target=f,daemon=True) for f in (b.monitor,b.session_loop)]
    for t in ts:t.start()
    try:
        wait(lambda:b.ready)
        for signal in (True,False)*6:
            b.word='old';desktop[0]=False
            if signal:b.session_events.put('lock')
            wait(lambda:b.locked and not b.ready and not b.word)
            count=b.probe_reopens
            b.last_input-=240
            desktop[0]=True
            if signal:b.session_events.put('unlock')
            wait(lambda:not b.locked and b.ready and b.probe_reopens>count and b.awaiting_bind is not None)
            b.bind_confirmed()
            out.clear()
            for c in 'shahar ':
                if not b.key(ord(c.upper()),False):out.append(c)
                b.key(ord(c.upper()),True)
            assert ''.join(out)=='şahar ',out
        b.active=False;before=post.call_count
        desktop[0]=False;b.session_events.put('lock');wait(lambda:b.locked)
        desktop[0]=True;b.session_events.put('unlock');wait(lambda:not b.locked)
        assert not b.active and post.call_count==before
    finally:
        b.stop.set();b.refresh.set();b.session_events.put('stop')
        for t in ts:t.join(2);assert not t.is_alive()
print('No GUI loop: notification, polling, UIA renewal, first word and OFF OK')
