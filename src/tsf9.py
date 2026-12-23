"""Opt-in local TSF profile. Send only pending replacements to the focused editor."""
import ctypes as c,os
from pathlib import Path
from ctypes import wintypes as w
P=c.c_void_p
STAGES=['Tayyor','COM','Profil menejeri','Kategoriya menejeri','Modul manzili',
        'COM modulini saqlaş','ThreadingModel','RegisterProfile','RegisterCategory',
        'UnregisterProfile','UnregisterCategory','COM yozuvini öçiriş','Profil xizmati','EnableLanguageProfile','IsEnabledLanguageProfile']
def configure(enable):
    # Native ConfigureProfileEx initializes an STA. Keep it off the GUI's
    # existing COM apartment, including when the caller initialized an MTA.
    import threading
    errors=[]
    def run():
        try:_configure(enable)
        except Exception as exc:errors.append(exc)
    worker=threading.Thread(target=run,name='TSF profile setup')
    worker.start()
    worker.join()
    if errors:raise errors[0]

def _configure(enable):
    dll=c.WinDLL(str(Path(__file__).with_name('usk_tsf.dll')))
    fn=getattr(dll,'ConfigureProfileEx',None)
    if not fn:raise OSError('Eski TSF moduli yuklangan. Ilovani qayta oçiŋ.')
    fn.argtypes=[c.c_int,c.POINTER(c.c_uint32)];fn.restype=c.c_int32
    stage=c.c_uint32()
    hr=fn(bool(enable),c.byref(stage))
    # Retry only before any registry or profile changes were attempted.
    if enable and stage.value in (1,2,3) and (hr & 0xffffffff) in (0x80010001,0x8001010a,0x80004005):
        import time
        time.sleep(.08)
        hr=fn(True,c.byref(stage))
    if hr<0:
        code=hr&0xffffffff
        part=STAGES[stage.value] if stage.value<len(STAGES) else 'Noma’lum'
        reason={0x80070015:'Profil yoqilmadi',0x80070005:'Ruxsat berilmadi',0x80004005:'Windows sababni aniqlashtirmadi',
                0x80040154:'COM komponenti topilmadi',0x80070057:'Parametr qabul qilinmadi'}.get(code,'Windows xatosi')
        raise OSError('TSF %02d · %s · 0x%08X · %s'%(stage.value,part,code,reason))
class Edit(c.Structure):
    _fields_=[('target',w.DWORD),('tick',w.DWORD),('before',c.c_wchar*65),('after',c.c_wchar*101)]
class Data(c.Structure):
    _fields_=[('tag',c.c_size_t),('length',w.DWORD),('data',P)]
class Channel:
    def __init__(self,sender):
        self.sender=sender
        u=c.WinDLL('user32')
        self.find=u.FindWindowExW
        self.find.argtypes=[P,P,w.LPCWSTR,w.LPCWSTR];self.find.restype=P
        self.thread=u.GetWindowThreadProcessId
        self.thread.argtypes=[P,P];self.thread.restype=w.DWORD
        self.send=u.SendMessageTimeoutW
        self.send.argtypes=[P,w.UINT,P,P,w.UINT,w.UINT,P];self.send.restype=c.c_ssize_t
        self.tick=c.WinDLL('kernel32').GetTickCount
        self.tick.restype=w.DWORD
        self.applied=0;self.unavailable=0;self.stopped=0
    def attempt(self,focus,before,after):
        # False permits a fallback only if no write was attempted.
        tid=self.thread(focus,None)
        if not tid or len(before)>64 or len(after)>100:return False
        hwnd=self.find(-3,None,'UzSmartKeyboard.TSF.9.e3c97542','USK-'+str(tid))
        if not hwnd or self.thread(hwnd,None)!=tid:
            self.unavailable+=1
            return False
        req=Edit(focus & 0xffffffff,self.tick(),before,after)
        data=Data(0x55534b39,c.sizeof(req),c.addressof(req))
        resp=c.c_size_t()
        ok=self.send(hwnd,74,self.sender,c.byref(data),0x23,35,c.byref(resp))
        if ok and resp.value==4:
            self.unavailable+=1
            return False
        if ok and resp.value==2:self.applied+=1
        else:self.stopped+=1
        return True

if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--remove']:configure(False)
