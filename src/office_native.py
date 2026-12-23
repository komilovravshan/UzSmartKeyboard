"""Small IDispatch adapter for Word on the caller's STA. Never starts Word."""
import ctypes as c
import time
from uuid import UUID

P,I,U,W=c.c_void_p,c.c_int32,c.c_uint32,c.c_uint16
ptr=c.POINTER
GUID=c.c_ubyte*16
IID_IDispatch=GUID.from_buffer_copy(UUID('00020400-0000-0000-c000-000000000046').bytes_le)
NULL=GUID()
class Data(c.Union):
    _fields_=[('p',P),('i',I),('s',c.c_int16),('real',c.c_double),('float32',c.c_float),('wide',c.c_int64),('pair',P*2)]
class Variant(c.Structure):
    _fields_=[('kind',W),('reserved',W*3),('value',Data)]
class Params(c.Structure):
    _fields_=[('args',ptr(Variant)),('named',ptr(I)),('count',U),('names',U)]
assert c.sizeof(Variant)==(24 if c.sizeof(P)==8 else 16)

class com_error(Exception):
    def __init__(self,hr):
        self.hresult=hr
        super().__init__('0x%08X'%(hr&0xffffffff))
def ok(hr):
    if hr<0: raise com_error(hr)
def bind(dll,name,ret,*args):
    f=getattr(dll,name)
    f.argtypes=args
    f.restype=ret
    return f
def init():
    global clear,alloc,length,clsid,active
    lib=c.WinDLL('oleaut32')
    clear=bind(lib,'VariantClear',I,ptr(Variant))
    alloc=bind(lib,'SysAllocStringLen',P,c.c_wchar_p,U)
    length=bind(lib,'SysStringLen',U,P)
    clsid=bind(c.WinDLL('ole32'),'CLSIDFromProgID',I,c.c_wchar_p,ptr(GUID))
    active=bind(lib,'GetActiveObject',I,ptr(GUID),P,ptr(P))
def invoke(p,n,types,*args):
    table=c.cast(p,ptr(ptr(P))).contents
    return c.WINFUNCTYPE(I,P,*types)(table[n])(p,*args)
class Dispatch:
    def __init__(self,p):
        if not p:raise com_error(-2147467261)
        self.p=p
    def __del__(self):
        if getattr(self,'p',None):invoke(self.p,2,())
    def QueryInterface(self,iid):
        dst=P()
        ok(invoke(self.p,0,(ptr(GUID),ptr(P)),iid,c.byref(dst)))
        return Dispatch(dst.value)
    def ole_window(self):
        # IOleWindow::GetWindow, independent of the automation HWND property.
        iid=GUID.from_buffer_copy(UUID('00000114-0000-0000-c000-000000000046').bytes_le)
        iface=self.QueryInterface(iid)
        hwnd=P()
        ok(invoke(iface.p,3,(ptr(P),),c.byref(hwnd)))
        return hwnd.value
    def GetIDsOfNames(self,locale,key):
        name=c.c_wchar_p(key)
        out=I()
        ok(invoke(self.p,5,(ptr(GUID),ptr(c.c_wchar_p),U,U,ptr(I)),NULL,c.byref(name),1,locale,c.byref(out)))
        return out.value
    def Invoke(self,key,locale,mode,want,*args):
        values=(Variant*len(args))()
        out=Variant()
        named=I(-3)
        params=Params(values,c.pointer(named) if mode==4 else None,len(args),int(mode==4))
        try:
            for v,x in zip(values,reversed(args)):
                if isinstance(x,bool):v.kind,v.value.s=11,-int(x)
                elif isinstance(x,int):v.kind,v.value.i=3,x
                elif isinstance(x,Dispatch):
                    invoke(x.p,1,())  # VariantClear balances this AddRef.
                    v.kind,v.value.p=9,x.p
                elif isinstance(x,str):
                    v.kind=8
                    v.value.p=alloc(x,len(x.encode('utf-16-le'))//2)
                    if not v.value.p:raise MemoryError
                else:raise TypeError(type(x).__name__)
            ok(invoke(self.p,6,(I,ptr(GUID),U,W,ptr(Params),ptr(Variant),P,P),
                      key,NULL,locale,mode,c.byref(params),c.byref(out) if want else None,None,None))
            t,d=out.kind,out.value
            if t in (0,1):return None
            if t==9:
                if not d.p:return None
                obj=Dispatch(d.p)
                out.kind=0
                return obj
            if t==8:return c.string_at(d.p,2*length(d.p)).decode('utf-16-le') if d.p else ''
            if t==11:return bool(d.s)
            if t==2:return d.s
            if t in (3,22):return d.i
            if t in (19,23):return d.i & 0xffffffff
            if t==4:return d.float32
            if t in (5,7):return d.real
            if t==10:return None  # Excel error cell
            if t==20:return d.wide
            raise TypeError('VARIANT '+str(t))
        finally:
            clear(c.byref(out))
            for v in values:clear(c.byref(v))
def GetActiveObject(name):
    ident=GUID()
    obj=P()
    ok(clsid(name,ident))
    # Office can briefly return RPC_E_SERVERCALL_RETRYLATER while its UI
    # thread is busy.  Reading the active object is side-effect free, so a
    # bounded backoff is safe.  Writes are still never retried here.
    last=0
    for attempt in range(4):
        last=active(ident,None,c.byref(obj))
        if last >= 0:
            break
        code=last & 0xffffffff
        if code not in (0x800401e3, 0x8001010a, 0x80010001) or attempt == 3:
            break
        time.sleep(.025 * (2 ** attempt))
    ok(last)
    return Dispatch(obj.value)
def ObjectFromAddress(p,iid):
    invoke(p,1,())
    return Dispatch(p)
