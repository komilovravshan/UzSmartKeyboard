"""Aggregate, in-memory measurements. Never serialize user input or field labels."""
import json
import os
import tempfile
from collections import deque
from pathlib import Path

ERROR_GROUPS=('false_positive','false_negative','order_race','context')
def classify_case(raw,expected,observed,kind):
    # Called only by labelled offline tests, never guesses the user's intent.
    if observed==expected:return None
    if kind=='transport':return 'order_race'
    if kind=='context':return 'context'
    if raw==expected:return 'false_positive'
    if observed==raw:return 'false_negative'
    return 'false_positive' if kind=='protected' else 'false_negative'

def observe(owner, stage, ns):
    if not hasattr(owner,'_samples8'):owner._samples8={}
    q=owner._samples8.get(stage)
    if q is None:q=owner._samples8[stage]=deque(maxlen=512)
    q.append(max(0,ns))

def snapshot(owner):
    result={}
    for stage in ('language','send_input','unlock_to_bind','field_check','callback'):
        data=sorted(getattr(owner,'_samples8',{}).get(stage,()))
        if data:
            result[stage]={'samples':len(data),'p95_ms':round(data[(len(data)*95-1)//100]/1e6,4),
                           'max_ms':round(data[-1]/1e6,4)}
    counters={k:int(getattr(owner,k,0)) for k in ('sentence_count','sentence_words','sentence_differences','lookahead_changes','timer_repairs','unlock_slow','input_sequence','slow_callbacks','probe_failures','session_checks','session_signals','probe_reopens','uia_retries','resumes','session_recoveries','repairs','bind_acks','submitted_batches','reviews','review_differences')}
    lm=getattr(getattr(owner,'engine',None),'live3',None)
    counters.update(kenlm_calls=getattr(lm,'calls',0),kenlm5_calls=getattr(lm,'long_calls',0),
                    kenlm5_selected=getattr(lm,'long_choices',0))
    return {'process':resources(),'session_window':bool(getattr(owner,'session_hwnd',None)),
            'wts_registered':bool(getattr(owner,'wts_registered',False)),
            'message_loop_stalled':bool(getattr(owner,'owner_stalled',False)),
            'max_resume_to_bind_ms':round(getattr(owner,'unlock_peak',0)/1e6,4),
            'operational':bool(getattr(owner,'operational',False)),
            'binding_pending':getattr(owner,'awaiting_bind',None) is not None,
            'kenlm5_loaded':bool(getattr(getattr(getattr(owner,'engine',None),'live3',None),'long_ptr',None)),'schema':1,'release':'R7.7','native_kenlm_loaded':getattr(getattr(owner,'engine',None),'live3',None) is not None,
            'counters':counters,'events':getattr(owner,'skips',{}).copy(),'recent_stage_times':result}

def export(owner,destination):
    path=Path(destination)
    path.parent.mkdir(parents=True,exist_ok=True)
    payload=json.dumps(snapshot(owner),indent=2,sort_keys=True)
    fd,tmp=tempfile.mkstemp(dir=str(path.parent))
    try:
        with os.fdopen(fd,'w',encoding='utf8') as f:f.write(payload)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def resources():
    """Current process only. No reads from any other application."""
    if os.name!='nt':return {}
    import ctypes as c
    P,U,S=c.c_void_p,c.c_uint32,c.c_size_t
    class Memory(c.Structure):
        _fields_=[('size',U),('faults',U)]+[(key,S) for key in
                ('peak','working','peak_page','page','peak_pool','pool','commit','peak_commit','private')]
    try:
        kernel=c.WinDLL('kernel32')
        current=kernel.GetCurrentProcess
        current.restype=P
        current.argtypes=[]
        handle=current()
        count=kernel.GetProcessHandleCount
        count.argtypes=[P,c.POINTER(U)]
        count.restype=c.c_int
        query=c.WinDLL('psapi').GetProcessMemoryInfo
        query.argtypes=[P,c.POINTER(Memory),U]
        query.restype=c.c_int
        result={}
        m=Memory()
        m.size=c.sizeof(m)
        if query(handle,c.byref(m),m.size):
            result.update(working_bytes=int(m.working),peak_bytes=int(m.peak))
            if m.private:result['private_bytes']=int(m.private)
        n=U()
        if count(handle,c.byref(n)) and n.value:result['handles']=int(n.value)
        return result
    except (OSError,AttributeError):return {}
