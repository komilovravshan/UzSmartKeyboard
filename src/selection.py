"""Selection adapters. No clipboard fallback for rich text."""
import ctypes as C
import re
WORD_BATCH=500
from language import changes,converted

class Cancelled(Exception):pass

def get(obj,name,*args):
    return obj.Invoke(obj.GetIDsOfNames(0,name),0,2,True,*args)
def call(obj,name,*args):
    return obj.Invoke(obj.GetIDsOfNames(0,name),0,1,True,*args)
def put(obj,name,value):
    obj.Invoke(obj.GetIDsOfNames(0,name),0,4,False,value)
def items(collection,limit=50000):
    count=get(collection,'Count')
    if count>limit:raise Cancelled
    for n in range(1,count+1):
        yield call(collection,'Item',n)

def positions(text,start,end):
    if len(text)==end-start:return lambda x:start+x
    if len(text.encode('utf-16-le'))!=2*(end-start):raise Cancelled('Murakkab maydon topildi. Oddiy matn qismini alohida belgilaŋ.')
    from bisect import bisect_left
    wide=[i for i,c in enumerate(text) if ord(c)>65535]
    return lambda x:start+x+bisect_left(wide,x)

def word(app,engine,check,editor=None):
    if editor is None:
        window=get(app,'ActiveWindow')
        doc=get(window,'Document')
    else:
        doc=editor
        app=get(doc,'Application')
        window=get(doc,'ActiveWindow')
    if get(doc,'ReadOnly') or get(doc,'ProtectionType')!=-1:raise Cancelled('Word hujjati himoyalangan yoki faqat öqiş uçun.')
    if get(doc,'TrackRevisions'):raise Cancelled('Word’da özgarişlarni kuzatiş yoqilgan. Nusxada sinaŋ.')
    selected=get(get(get(window,'Selection'),'Range'),'Duplicate')
    lo,hi=get(selected,'Start'),get(selected,'End')
    if hi<=lo:raise Cancelled('Word’da matn belgilanmagan. Avval Ctrl + A ni bosiŋ.')
    if hi-lo>5000000:raise Cancelled('Matn juda katta. Kiçikroq qismni belgilaŋ.')
    text=get(selected,'Text') or ''
    locked=[]
    for kind in ('Fields','Hyperlinks','OMaths','ContentControls'):
        for entry in items(get(selected,kind)):
            check()
            if kind=='Fields':
                a=get(get(entry,'Code'),'Start')-1
                b=get(get(entry,'Result'),'End')+1
            else:
                r=get(entry,'Range')
                a,b=get(r,'Start'),get(r,'End')
            locked.append((a,b))
    try:
        pos=positions(text,lo,hi)
    except Cancelled:
        # Word may omit hidden text and field codes from Range.Text. Split
        # around protected spans and calculate offsets within each safe range.
        pos=None
    locked.sort(reverse=True)
    edits=[]
    cursor=get(selected,'Duplicate')
    def collect(chunk,map_pos,blocks):
        for n,(i,j,v) in enumerate(changes(chunk,engine,checkpoint=check,batch_size=WORD_BATCH)):
            if n%256==0:check()
            a,b=map_pos(i),map_pos(j)
            while blocks and blocks[-1][1]<=a:blocks.pop()
            if blocks and blocks[-1][0]<max(a+1,b):continue
            edits.append((a,b,chunk[i:j],v))
    if pos is not None:
        collect(text,pos,locked)
    else:
        boundary=lo
        for a,b in sorted(locked)+[(hi,hi)]:
            check()
            end=min(a,hi)
            if end>boundary:
                call(cursor,'SetRange',boundary,end)
                chunk=get(cursor,'Text')
                try:
                    chunkpos=positions(chunk,boundary,end)
                except Cancelled:
                    # Isolate Word's inline objects and paragraph marks. Stop
                    # before any write if even a single run is misaligned.
                    spans=list(items(get(cursor,'Paragraphs')))
                    if len(spans)<2:raise
                    scan=get(cursor,'Duplicate')
                    last=boundary
                    for para in spans:
                        check()
                        pr=get(para,'Range')
                        left=max(boundary,get(pr,'Start'))
                        right=min(end,get(pr,'End'))
                        if right<=left:continue
                        if last!=left:raise Cancelled
                        call(scan,'SetRange',left,right)
                        part=get(scan,'Text')
                        collect(part,positions(part,left,right),[])
                        last=right
                    if last!=end:raise Cancelled
                else:collect(chunk,chunkpos,[])
            boundary=max(boundary,b)
            if boundary>=hi:break
    if not edits:return 0
    check()
    current=get(get(window,'Selection'),'Range')
    if (get(current,'Start'),get(current,'End'))!=(lo,hi) or get(selected,'Text')!=text:raise Cancelled
    undo=get(app,'UndoRecord')
    if get(undo,'CustomRecordLevel'):raise Cancelled
    screen=get(app,'ScreenUpdating')
    call(undo,'StartCustomRecord','UzSmartKeyboard')
    try:
        put(app,'ScreenUpdating',False)
        move,prop=cursor.GetIDsOfNames(0,'SetRange'),cursor.GetIDsOfNames(0,'Text')
        for n,(a,b,expected,value) in enumerate(reversed(edits)):
            check()
            cursor.Invoke(move,0,1,False,a,b)
            if cursor.Invoke(prop,0,2,True)!=expected:raise Cancelled
            check()
            cursor.Invoke(prop,0,4,False,value)
    finally:
        try:call(undo,'EndCustomRecord')
        finally:put(app,'ScreenUpdating',screen)
    return len(edits)

import threading
_ppt=threading.local()
def slide_report():
    return getattr(_ppt,'report','')

def slide_state(target):
    # Called by the monitor on its COM apartment, never in the keyboard callback.
    # Inspect selection type only; don't read the slide's text.
    import office_native as pc
    _ppt.report=''
    stage='COM'
    try:
        if not hasattr(pc,'active'):pc.init()
        stage='ActiveWindow'
        app=active_office(pc,'PowerPoint',target,lambda:None)
        stage='Selection'
        sel=get(get(app,'ActiveWindow'),'Selection')
        stage='Selection.Type'
        kind=get(sel,'Type')
        _ppt.report='Selection.Type = '+str(kind)
        return 'text' if kind==3 else 'shape'
    except Exception as err:
        code=getattr(err,'hresult',None)
        _ppt.report=stage+' · '+('0x%08X'%(code&0xffffffff) if isinstance(code,int) else type(err).__name__)
        return 'unavailable'

def slide_editing(target):
    return slide_state(target)=='text'

def member(obj,name,fallback,*args):
    # Only retry read-only dispatch calls rejected as unknown members.
    try:return get(obj,name,*args)
    except Exception as err:
        if (getattr(err,'hresult',0)&0xffffffff) not in (0x80020003,0x80020006):raise
        return fallback()

def slides(app,engine,check):
    sel=get(get(app,'ActiveWindow'),'Selection')
    kind=get(sel,'Type')
    if kind==3:
        rng=member(sel,'TextRange',lambda:get(sel,'TextRange2'))
    elif kind==2:
        shapes=get(sel,'ShapeRange')
        if get(shapes,'Count')!=1:raise Cancelled('Faqat bitta matn blokini belgilaŋ.')
        try:shape=call(shapes,'Item',1)
        except Exception as err:
            if (getattr(err,'hresult',0)&0xffffffff) not in (0x80020003,0x80020006):raise
            shape=get(shapes,'Item',1)
        if get(shape,'HasTextFrame')!=-1:raise Cancelled('Şaklda matn maydoni yöq.')
        frame=member(shape,'TextFrame',lambda:get(shape,'TextFrame2'))
        if get(frame,'HasText')!=-1:raise Cancelled('Şaklda matn yöq.')
        rng=get(frame,'TextRange')
    else:raise Cancelled('PowerPoint’da matn yoki bitta matn blokini belgilaŋ.')
    text=get(rng,'Text') or ''
    if not text:raise Cancelled('PowerPoint’da avval matnni belgilaŋ.')
    pos=positions(text,1,get(rng,'Length')+1)
    edits=list(changes(text,engine,checkpoint=check,batch_size=WORD_BATCH))
    if edits:
        check()
        if get(rng,'Text')!=text:raise Cancelled
        try:call(app,'StartNewUndoEntry')
        except Exception as err:
            if (getattr(err,'hresult',0)&0xffffffff) not in (0x80020003,0x80020006):raise
    for i,j,value in reversed(edits):
        check()
        if i==j:
            # Attach inserted text to one adjacent original glyph for PowerPoint.
            if i and text[i-1].isalpha():i-=1;value=text[i]+value
            elif j<len(text) and text[j].isalpha():value+=text[j];j+=1
            else:raise Cancelled
        try:part=call(rng,'Characters',pos(i),pos(j)-pos(i))
        except Exception as err:
            if (getattr(err,'hresult',0)&0xffffffff) not in (0x80020003,0x80020006):raise
            part=get(rng,'Characters',pos(i),pos(j)-pos(i))
        if get(part,'Text')!=text[i:j]:raise Cancelled
        check()
        put(part,'Text',value)
    return len(edits)

def sheets(app,engine,check):
    selected=get(app,'Selection')
    if get(get(app,'ActiveWorkbook'),'ReadOnly') or get(get(app,'ActiveSheet'),'ProtectContents'):
        raise Cancelled('Excel hujjati himoyalangan.')
    if get(get(selected,'Areas'),'Count')!=1:
        raise Cancelled('Bitta tutaş oraliqni belgilaŋ.')
    cells=get(selected,'Cells')
    count=0
    if get(cells,'CountLarge')>10000:
        # Restrict entire-column and whole-sheet selections to the used cells.
        subset=call(app,'Intersect',selected,get(get(app,'ActiveSheet'),'UsedRange'))
        if subset is None:return 0
        cells=get(subset,'Cells')
    if get(cells,'CountLarge')>10000:raise Cancelled('10 000 tagaça katak belgilaŋ.')
    for n in range(1,int(get(cells,'CountLarge'))+1):
        check()
        cell=get(cells,'Item',n)
        if get(cell,'HasFormula') or get(cell,'MergeCells') or get(get(cell,'Hyperlinks'),'Count'):continue
        text=get(cell,'Value2')
        if not isinstance(text,str) or text.lstrip().startswith(('=','+','-','@')) or any(ord(c)>65535 for c in text):continue
        for i,j,value in reversed(list(changes(text,engine))):
            check()
            if i==j:continue
            if get(cell,'Value2')!=text:raise Cancelled
            span=get(cell,'Characters',i+1,j-i)
            if get(span,'Text')!=text[i:j] or get(cell,'HasFormula'):raise Cancelled
            check()
            put(span,'Text',value)
            text=text[:i]+value+text[j:]
            count+=1
    return count

def outlook(app,engine,check):
    inspector=call(app,'ActiveInspector')
    if not inspector or get(get(inspector,'CurrentItem'),'Sent'):
        raise Cancelled('Outlook’da alohida xat yoziş oynasini oçiŋ.')
    editor=get(inspector,'WordEditor')
    check()
    return word(app,engine,check,editor)

OFFICE={'outlook.exe':('Outlook',outlook),'winword.exe':('Word',word),'powerpnt.exe':('PowerPoint',slides),'excel.exe':('Excel',sheets)}
def handle(hwnd):
    buf=C.create_unicode_buffer(96)
    C.windll.user32.GetClassNameW(C.c_void_p(hwnd),buf,96)
    return buf.value.lower()
def is_plain(hwnd):
    return handle(hwnd) in ('edit','richeditd2dpt','richedit50w')
def win_messages():
    """Pointer-sized prototypes shared by verified Win32 Edit operations."""
    user=C.WinDLL('user32',use_last_error=True)
    user.SendMessageTimeoutW.argtypes=[C.c_void_p,C.c_uint32,C.c_size_t,C.c_ssize_t,
                                      C.c_uint32,C.c_uint32,C.POINTER(C.c_size_t)]
    user.SendMessageTimeoutW.restype=C.c_ssize_t
    user.GetWindowLongW.argtypes=[C.c_void_p,C.c_int32]
    user.GetWindowLongW.restype=C.c_int32
    user.IsWindowUnicode.argtypes=[C.c_void_p]
    user.IsWindowUnicode.restype=C.c_int32
    return user

def matches_edit_suffix(target,expected):
    """Verify an immediately preceding suffix in a small, approved Win32 Edit.
    Never log the text, never fetch a password field, fail closed for rich editors.
    """
    if not target or not expected:return False
    try:
        from smart_keyboard import focus_id
        if focus_id()!=target or handle(target[1])!='edit':return False
        hwnd=C.c_void_p(target[1]);user=win_messages()
        if not user.IsWindowUnicode(hwnd) or user.GetWindowLongW(hwnd,-16)&32:return False
        def msg(code,w=0,l=0):
            result=C.c_size_t()
            if not user.SendMessageTimeoutW(hwnd,code,w,l,2,4,C.byref(result)):raise Cancelled
            return result.value
        a,b=C.c_uint(),C.c_uint()
        msg(176,C.addressof(a),C.addressof(b))  # EM_GETSEL
        if a.value!=b.value or not b.value or b.value>16384:return False
        size=msg(14)  # WM_GETTEXTLENGTH
        if not b.value<=size<=16384:return False
        buf=C.create_unicode_buffer(size+1)
        if msg(13,len(buf),C.addressof(buf))!=size:return False
        raw=C.string_at(C.addressof(buf),2*size)
        suffix=expected.encode('utf-16-le')
        if not raw[:2*b.value].endswith(suffix):return False
        c,d=C.c_uint(),C.c_uint()
        msg(176,C.addressof(c),C.addressof(d))
        return c.value==d.value==b.value and focus_id()==target and not user.GetWindowLongW(hwnd,-16)&32
    except (OSError,AttributeError,ValueError,Cancelled):return False

def plain(target,engine,check):
    hwnd=C.c_void_p(target[1])
    if not is_plain(target[1]):raise Cancelled
    def msg(code,w=0,l=0):
        result=C.c_size_t()
        if not C.windll.user32.SendMessageTimeoutW(hwnd,code,w,l,2,800,C.byref(result)):raise Cancelled
        return result.value
    def read():
        a,b=C.c_uint(),C.c_uint()
        msg(176,C.byref(a),C.byref(b))
        if a.value>=b.value or b.value>2000000:raise Cancelled
        buf=C.create_unicode_buffer(b.value+1)
        if msg(13,len(buf),buf)<b.value:raise Cancelled
        if handle(target[1])!='edit' and ('\r' in buf.value or '\n' in buf.value):
            raise Cancelled
        return a.value,b.value,C.wstring_at(C.addressof(buf)+2*a.value,b.value-a.value)
    check()
    before=read()
    result,n=converted(before[2],engine)
    check()
    if n:
        if handle(target[1])!='edit' and any(c in before[2] for c in '\n\r'):raise Cancelled
        if before!=read() or '\0' in result:raise Cancelled
        check()
        msg(194,1,C.c_wchar_p(result))
    return n

def ancestor(hwnd,which):
    if not hwnd or not hasattr(C,'WinDLL'):return None
    fn=C.WinDLL('user32').GetAncestor
    fn.argtypes=[C.c_void_p,C.c_uint];fn.restype=C.c_void_p
    return fn(hwnd,which)

def mdi_pane(target):
    top,focus=target
    if not focus or handle(focus)!='mdiclass':return None
    mid=ancestor(focus,1)
    if mid and handle(mid)=='mdiclient' and ancestor(mid,1)==top and handle(top)=='pptframeclass':
        return focus
    return None

def office_pane(prog,target):
    if prog not in ('Word','PowerPoint'):return None
    w=target[1]
    if prog=='PowerPoint' and mdi_pane(target):return w
    expected='_wwg' if prog=='Word' else 'paneclassdc'
    for _ in range(10):
        if not w:break
        if handle(w)==expected:return w
        if w==target[0]:break
        w=ancestor(w,1)
    return None

def unique_frame_title(target):
    # Compare locally. Never save or log the document name.
    if not office_pane('PowerPoint',target):return ''
    u=C.WinDLL('user32')
    fg=u.GetForegroundWindow;fg.restype=C.c_void_p
    if fg()!=target[0]:return ''
    find=u.FindWindowExW
    find.argtypes=[C.c_void_p,C.c_void_p,C.c_wchar_p,C.c_wchar_p];find.restype=C.c_void_p
    first=find(None,None,'PPTFrameClass',None)
    if first!=target[0] or find(None,first,'PPTFrameClass',None):return ''
    buf=C.create_unicode_buffer(2048)
    n=u.GetWindowTextW(C.c_void_p(first),buf,len(buf))
    return buf.value if 0<n<len(buf)-1 else ''

def caption_matches(win,target):
    title=unique_frame_title(target).strip().casefold()
    if not title:return False
    try:
        if not get(win,'Active'):return False
        name=get(get(win,'Presentation'),'Name').strip().casefold()
        caption=get(win,'Caption').strip().casefold()
    except Exception:return False
    stem=re.sub(r'[.](pptx?|pptm|ppsx?|potx?)$','',name)
    def matches(value):
        return any(n and (value==n or value.startswith(n+' - ') or value.startswith(n+' — ') or value.startswith(n+' – ')) for n in (name,stem))
    return matches(title) and matches(caption)

def office_matches(app,win,prog,target):
    expected=target[0]&0xffffffff
    if prog!='PowerPoint':return get(win,'Hwnd')&0xffffffff==expected
    for obj in (win,app):
        for fn,key in ((get,'HWND'),(get,'Hwnd'),(call,'HWND')):
            try:hwnd=fn(obj,key)&0xffffffff
            except Exception:continue
            if hwnd:return hwnd==expected or ancestor(hwnd,2)==target[0]
    for obj in (win,app):
        try:hwnd=obj.ole_window()
        except Exception:continue
        if isinstance(hwnd,int) and hwnd:
            return hwnd==target[0] or ancestor(hwnd,2)==target[0]
    return hasattr(C,'windll') and caption_matches(win,target)

def active_office(pc,prog,target,check):
    """Resolve the selected Word window even with multiple Word instances."""
    check()
    try:
        app=pc.GetActiveObject(prog+'.Application').QueryInterface(pc.IID_IDispatch)
        win=app if prog=='Excel' else (call(app,'ActiveInspector') if prog=='Outlook' else get(app,'ActiveWindow'))
        if office_matches(app,win,prog,target):return app
        # The running object table may refer to another presentation.
        # Resolve the focused pane, then verify window identity again.
        if prog=='PowerPoint' and office_pane(prog,target):
            raise LookupError('PowerPoint ROT window mismatch')
        raise Cancelled('Boşqa Office oynasi faol. Hujjatni qayta tanlaŋ.')
    except Cancelled:raise
    except Exception:
        pane=office_pane(prog,target)
        if not pane:raise
    check()
    # Word exposes its Window IDispatch through the focused document pane.
    from uuid import UUID
    iid=(C.c_ubyte*16).from_buffer_copy(UUID('00020400-0000-0000-c000-000000000046').bytes_le)
    dispatch=C.c_void_p()
    native=C.WinDLL('oleacc').AccessibleObjectFromWindow
    native.argtypes=[C.c_void_p,C.c_uint32,C.c_void_p,C.POINTER(C.c_void_p)]
    native.restype=C.c_int32
    hr=native(pane,0xfffffff0,iid,C.byref(dispatch))
    if (hr<0 or not dispatch) and prog=='PowerPoint':
        raise pc.com_error(hr if hr<0 else -2147221021)
    if hr<0 or not dispatch:raise Cancelled(prog+' oynasiga ulanib bölmadi. Muharrirni qayta faollaştiriŋ.')
    try:
        window=pc.ObjectFromAddress(dispatch.value,pc.IID_IDispatch)
        app=get(window,'Application')
    finally:
        vtable=C.cast(dispatch,C.POINTER(C.POINTER(C.c_void_p))).contents
        C.WINFUNCTYPE(C.c_ulong,C.c_void_p)(vtable[2])(dispatch)
    check()
    if not office_matches(app,get(app,'ActiveWindow'),prog,target):
        raise Cancelled(prog+' oynasi özgardi. Matnni qayta belgilaŋ.')
    return app

def process(name,target,engine,check):
    if name not in OFFICE:
        if name!='notepad.exe' and handle(target[1])!='edit':raise Cancelled
        return plain(target,engine,check)
    prog,fn=OFFICE[name]
    if prog in ('Word','PowerPoint'):
        import office_native as pc
        pc.init()
    else:
        import pythoncom as pc
    import time
    for attempt in range(4):
        check()
        try:
            app=active_office(pc,prog,target,check)
            break
        except pc.com_error as exc:
            # Retry transient busy errors only before making any changes.
            if attempt==3 or (exc.hresult&0xffffffff) not in (0x80010001,0x8001010a,0x800401e3):raise
            time.sleep(.04*(attempt+1))
    check()
    return fn(app,engine,check)
