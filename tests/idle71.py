"""Virtual-clock regression for idle, resume, delayed UIA, failed focus and OFF."""
import threading,runpy,time
from unittest.mock import patch, Mock
a=runpy.run_path('tests/rapid.py')
b,k,out=[a[x] for x in ('b','k','out')]
b.refresh=threading.Event()
b.checked=threading.Event()
b.stop=threading.Event()
b.last_input=b.heartbeat=b.last_pulse=b.last_bind=10
b.tid=42
b.double_space=True
b.retired=None
b.waited=None
clock=[10]
def simulate(raw):
    out.clear()
    for ch in raw:
        key=ord(ch.upper())
        if not b.key(key,False):out.append(ch)
        b.key(key,True)
    return ''.join(out)
with patch.object(k.time,'monotonic',side_effect=lambda:clock[0]),patch.object(k,'PostThreadMessageW',return_value=1,create=True) as post:
    for app in ('winword.exe','powerpnt.exe','chrome.exe','msedge.exe','whatsapp.exe','telegram.exe','ayugram.exe'):
        b.word='sh'
        b.previous='chiroq'
        b.space_down=True
        for _ in range(3600):
            clock[0]+=1
            b.heartbeat=clock[0]
            b.ready=((1,2),app,clock[0])
            b.service()
            # Model successful handling by the input message loop.
            if b.awaiting_bind is not None:b.bind_confirmed()
        assert not b.word and not b.previous and not b.space_down
        assert simulate('shahar choy yangi girt  ')=='şahar çoy yaŋi ğirt. '
    assert post.call_count==0
    print('7 simulated hour-long pauses, zero idle renewals, first words and double-space OK')
    clock[0]+=3601
    b.word='unfinished'
    b.service()
    assert b.active and b.ready is None and not b.word and b.resumes==1
    b.ready=((1,2),'powerpnt.exe',clock[0])
    assert simulate('mashina\r')=='maşina\r'
    b.toggle()
    calls=post.call_count
    b.resume()
    assert not b.active and post.call_count==calls and simulate('shahar ')=='shahar '
    b.toggle()
    b.ready=None
    assert simulate('shahar ')=='shahar '
    print('Resume and OFF preservation, no writes to unverified fields OK')
    clock[0]+=7
    b.threads=[None,None,Mock()]
    with patch.object(k.threading,'Thread') as factory:
        b.service()
        assert b.epoch==1 and b.repairs==1 and factory.return_value.start.called
        clock[0]+=8
        b.service()
        assert b.repairs==1
    print('Blocked provider retirement and thread cap OK')

# Dispatch a power-related renewal through a fake message queue and ensure
# the old hooks are removed only after both new handles are ready.
from contextlib import ExitStack
with ExitStack() as stack:
    def fake(name,fn):stack.enter_context(patch.object(k,name,fn,create=True))
    fake('callback',lambda fn:fn)
    fake('GetCurrentThreadId',lambda:100)
    fake('GetModuleHandleW',lambda n:42)
    install=Mock(side_effect=[10,11,20,21])
    remove=Mock()
    fake('SetWindowsHookExW',install)
    fake('UnhookWindowsHookEx',remove)
    calls=iter((1,0))
    def receive(ptr,*args):
        ptr._obj.message=0x8117
        return next(calls)
    fake('GetMessageW',receive)
    b.hooks()
    assert install.call_count==4 and [c.args[0] for c in remove.call_args_list]==[10,11,20,21]
print('Hook pair renewal and cleanup passed')
# ON -> OFF -> ON, check that both native hook handles are actually released.
with ExitStack() as stack:
    def fake(name,fn):stack.enter_context(patch.object(k,name,fn,create=True))
    fake('callback',lambda fn:fn)
    fake('GetCurrentThreadId',lambda:100)
    fake('GetModuleHandleW',lambda n:42)
    install=Mock(side_effect=[31,32,33,34])
    remove=Mock()
    fake('SetWindowsHookExW',install)
    fake('UnhookWindowsHookEx',remove)
    b.active=True
    steps=iter([False,True,None])
    def receive(ptr,*args):
        v=next(steps)
        if v is None:return 0
        if v:assert remove.call_count==2 and install.call_count==2
        b.active=v
        ptr._obj.message=0x8117
        return 1
    fake('GetMessageW',receive)
    b.hooks()
    assert [x.args[0] for x in remove.call_args_list]==[31,32,33,34]
print('OFF hook release and ON rebind OK')
