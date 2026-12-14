"""UzSmartKeyboard. Local conversion only. No input history or network."""
import ctypes as C
from ctypes import wintypes as W
import os, queue, re, sqlite3, sys, threading, time
from pathlib import Path

EXCEPTIONS = {"ishoq":"ishoq","ashob":"ashob","mashhur":"maşhur",
              "oshxona":"oşxona","ishxona":"işxona"}
PAIRS = {"sh":"ş","ch":"ç","o'":"ö","g'":"ğ"}
SUFFIX = re.compile(r"(?:li|lik|siz|chi|cha|la|lash|dan|ga|ni|ning|da|im|ing|si|i|imiz|ingiz|lari|lar|miz|dir|man|san|di|gan|moq|ka|qa|niŋ)$")
APOS = str.maketrans({c:"'" for c in "ʻ‘’ʼ´"})
def roots(s):
    todo, seen = [s], {s}
    for _ in range(5):
        nxt = []
        for form in todo:
            for n in range(1,min(6,len(form)-1)):
                if SUFFIX.fullmatch(form[-n:]) and form[:-n] not in seen:
                    seen.add(form[:-n])
                    nxt.append(form[:-n])
        yield from sorted(nxt,key=len,reverse=True)
        todo = nxt
        if not todo:
            break

class Engine:
    custom = {}
    ng = False
    def __init__(self, path):
        db = sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro&immutable=1', uri=True)
        try:
            self.uz = {r[0] for r in db.execute('SELECT word FROM uz_words')}
            self.restore = dict(db.execute('SELECT word,canonical FROM no_apos_dict'))
            self.en = {r[0] for r in db.execute('SELECT word FROM en_words')}
        finally:
            db.close()

    def convert(self, raw):
        s = raw.translate(APOS).lower()
        if s in self.custom:
            t = self.custom[s]
            return t.upper() if raw.isupper() else (t.capitalize() if raw[0].isupper() else t)
        if not s or s in self.en or len(s)>64:
            return raw
        pairs = dict(PAIRS,ng='ŋ') if self.ng else PAIRS
        if s in EXCEPTIONS:
            target = EXCEPTIONS[s]
            return target.upper() if raw.isupper() else (target.capitalize() if raw[0].isupper() else target)
        canonical = s
        if "'" not in s and s not in self.uz:
            for stem in [s]+list(roots(s)):
                if stem in self.uz:
                    break
                if stem in self.restore:
                    canonical = self.restore[stem]+s[len(stem):]
                    break
        # Retain the original index even when an omitted apostrophe is inserted.
        out, i, j = [], 0, 0
        while i < len(canonical):
            pair = canonical[i:i+2]
            if pair in pairs and not (pair=='sh' and canonical[i-1:].startswith(('ishoq','ashob')) and i==1):
                letter = pairs[pair]
                out.append(letter.upper() if raw[j].isupper() else letter)
                j += 1 if pair.endswith("'") and canonical!=s else 2
                i += 2
            else:
                out.append(raw[j])
                i += 1
                j += 1
        return ''.join(out)

P, U, I, L = C.c_void_p, C.c_uint32, C.c_int32, C.c_ssize_t
class Key(C.Structure):
    _fields_ = [('vk',W.WORD),('scan',W.WORD),('flags',U),('time',U),('extra',C.c_size_t)]
class Mouse(C.Structure):
    _fields_ = [('x',I),('y',I),('data',U),('flags',U),('time',U),('extra',C.c_size_t)]
class Event(C.Union):
    _fields_ = [('k',Key),('m',Mouse)]
class Input(C.Structure):
    _fields_ = [('kind',U),('event',Event)]
class HookData(C.Structure):
    _fields_ = [('vk',U),('scan',U),('flags',U),('time',U),('extra',C.c_size_t)]
class Focus(C.Structure):
    _fields_ = [('size',U),('flags',U),('active',P),('focus',P),('capture',P),
                ('menu',P),('move',P),('caret',P),('rect',I*4)]

def native():
    global callback, user, kernel
    assert C.sizeof(Input)==(40 if C.sizeof(P)==8 else 28)
    user, kernel = [C.WinDLL(n,use_last_error=True) for n in ('user32','kernel32')]
    callback = C.WINFUNCTYPE(L,I,C.c_size_t,L)
    def bind(lib,name,result,*args):
        fn = getattr(lib,name)
        fn.restype, fn.argtypes = result, args
        globals()[name] = fn
    adv = C.WinDLL('advapi32')
    bind(adv,'OpenProcessToken',I,P,U,P)
    bind(adv,'GetTokenInformation',I,P,I,P,U,P)
    bind(kernel,'OpenProcess',P,U,I,U)
    bind(kernel,'QueryFullProcessImageNameW',I,P,U,W.LPWSTR,P)
    bind(user,'GetWindowTextW',I,P,W.LPWSTR,I)
    bind(user,'GetWindowThreadProcessId',U,P,P)
    for name,result,args in [
        ('GetModuleHandleW',P,[W.LPCWSTR]),('GetCurrentThreadId',U,[]),
        ('GlobalAlloc',P,[U,C.c_size_t]),('GlobalFree',P,[P]),('GlobalLock',P,[P]),
        ('GlobalUnlock',I,[P]),('GlobalSize',C.c_size_t,[P]),
        ('CreateMutexW',P,[P,I,W.LPCWSTR]),('CloseHandle',I,[P])]:
        bind(kernel,name,result,*args)
    for name,result,args in [
        ('SetWindowsHookExW',P,[I,callback,P,U]),('CallNextHookEx',L,[P,I,C.c_size_t,L]),
        ('UnhookWindowsHookEx',I,[P]),('GetMessageW',I,[P,P,U,U]),
        ('PostThreadMessageW',I,[U,U,C.c_size_t,L]),('DispatchMessageW',L,[P]),
        ('GetAsyncKeyState',C.c_short,[I]),('GetKeyState',C.c_short,[I]),
        ('GetGUIThreadInfo',I,[U,P]),('GetClassNameW',I,[P,W.LPWSTR,I]),
        ('GetWindowLongW',I,[P,I]),('SendInput',U,[U,P,I]),
        ('CreateWindowExW',P,[U,W.LPCWSTR,W.LPCWSTR,U,I,I,I,I,P,P,P,P]),
        ('DestroyWindow',I,[P]),('OpenClipboard',I,[P]),('CloseClipboard',I,[]),
        ('EmptyClipboard',I,[]),('GetClipboardData',P,[U]),('SetClipboardData',P,[U,P]),
        ('EnumClipboardFormats',U,[U]),('GetClipboardSequenceNumber',U,[]),
        ('IsClipboardFormatAvailable',I,[U])]:
        bind(user,name,result,*args)

def focus_id():
    info = Focus()
    info.size = C.sizeof(info)
    if not GetGUIThreadInfo(0,C.byref(info)) or not info.focus or info.flags & 0x1e:
        return None
    name = C.create_unicode_buffer(128)
    if not GetClassNameW(info.focus,name,len(name)):
        return None
    if 'edit' in name.value.lower() and GetWindowLongW(info.focus,-16)&32:
        return None
    return info.active, info.focus

def send(seq):
    events = (Input*len(seq))()
    for ev,(vk,flags) in zip(events,seq):
        ev.kind = 1
        ev.event.k = Key(0,vk,flags,0,0) if flags&4 else Key(vk,0,flags,0,0)
    return SendInput(len(events),events,C.sizeof(Input))==len(events)

def tap(vk):
    return [(vk,0),(vk,2)]

def allocate(text):
    raw = text.encode('utf-16-le','surrogatepass')+b'\0\0'
    handle = GlobalAlloc(2,len(raw))
    ptr = GlobalLock(handle) if handle else None
    if not ptr:
        if handle:
            GlobalFree(handle)
        raise MemoryError
    C.memmove(ptr,raw,len(raw))
    GlobalUnlock(handle)
    return handle

def snapshot():
    # Decline rich text, images and files instead of deleting their formats.
    fmt = EnumClipboardFormats(0)
    if not fmt:
        return None
    while fmt:
        if fmt not in (1,7,13,16):
            raise ValueError
        fmt = EnumClipboardFormats(fmt)
    if not IsClipboardFormatAvailable(13):
        raise ValueError
    h = GetClipboardData(13)
    if not h or not 2<=GlobalSize(h)<=4*1024*1024:
        raise ValueError
    ptr = GlobalLock(h)
    if not ptr:
        raise ValueError
    try:
        return C.string_at(ptr,GlobalSize(h)).decode('utf-16-le','surrogatepass').partition('\0')[0]
    finally:
        GlobalUnlock(h)

def replace_clip(handle):
    if not EmptyClipboard():
        return False
    return not handle or bool(SetClipboardData(13,handle))

def down(vk):
    return bool(GetAsyncKeyState(vk)&0x8000)

def method(obj,index,*types):
    table=C.cast(obj,C.POINTER(C.POINTER(P))).contents
    return C.WINFUNCTYPE(I,P,*types)(table[index])

# Only approved foreground programs may participate. Unknown names fail closed.
GROUPS = {
    'Telegram':frozenset(('telegram.exe','telegramdesktop.exe')),
    'Microsoft Office':frozenset(('winword.exe','excel.exe','powerpnt.exe','outlook.exe',
        'olk.exe','onenote.exe','onenoteim.exe','mspub.exe','msaccess.exe','visio.exe','winproj.exe')),
    'Brauzerlar va YouTube':frozenset(('chrome.exe','msedge.exe','firefox.exe','brave.exe',
        'opera.exe','opera_gx.exe','vivaldi.exe','browser.exe','chromium.exe','librewolf.exe',
        'waterfox.exe','arc.exe','zen.exe','floorp.exe','youtube.exe'))
}
WEB=GROUPS['Brauzerlar va YouTube']
APP_GROUP={name:group for group,names in GROUPS.items() for name in names}
CODE_TAB = re.compile(r'(?i)(?:\b(?:github(?:\.dev)?|gitlab|bitbucket|codespaces?|vscode|visual studio code|'
    r'jupyter(?:lab|hub|lite)?|colab(?:oratory)?|replit|codepen|codesandbox|stackblitz|jsfiddle|'
    r'leetcode|hackerrank|codeforces|kaggle|devtools|developer tools|webstorm|pycharm|'
    r'pythonanywhere|onlinegdb|godbolt|codeshare|programiz|codechef|codewars|trinket|'
    r'code editor|online compiler|python shell|python editor|python compiler|code-server|'
    r'google apps script|visual basic|power query editor|редактор кода|инструменты разработчика)\b'
    r'|\.(?:ipynb|pyw?|cpp|cxx|cs|java|tsx?|jsx?|php|rs|go|rb|sql|html|css|sh|ps1|json|yaml)\b)')
CODE_FIELD = re.compile(r'(?i)(?:monaco|codemirror|cm-content|ace_text-input|ace_editor|'
    r'xterm|code[-_ ]?editor|script[-_ ]?editor|terminal|scintilla|vbaeditor|'
    r'formula[-_ ]?bar|address[-_ ]?bar|omnibox|urlbar|search-or-enter-address|location-bar)')
def permitted(app,title,field='',path=''):
    name=app.casefold()
    if name not in APP_GROUP or CODE_FIELD.search(field):
        return False
    if name=='browser.exe' and 'yandex' not in path.casefold():
        return False
    if name in WEB:
        if not title.strip():
            return False
        if re.search(r'(?i)\b(?:devtools|developer tools|инструменты разработчика)\b',title):
            return False
        if re.search(r'(?i)(?:^|[-–—|]\s*)youtube(?: studio)?(?:$|\s*[-–—|])',title):
            return True
        return not CODE_TAB.search(title)
    if name in GROUPS['Microsoft Office'] and re.search(
            r'(?i)\b(?:visual basic|vba editor|power query editor|редактор power query|office scripts)\b',title):
        return False
    return True

def foreground_program(target):
    pid=U()
    GetWindowThreadProcessId(target[0],C.byref(pid))
    if not pid.value or pid.value==os.getpid():
        return None
    h=OpenProcess(0x1000,False,pid.value)
    if not h:
        return None
    try:
        buf=C.create_unicode_buffer(32768)
        n=U(len(buf))
        if not QueryFullProcessImageNameW(h,0,buf,C.byref(n)):
            return None
        path=buf.value
        app=os.path.basename(path).casefold()
        if app not in APP_GROUP:
            return None
        title=''
        if app in WEB or app in GROUPS['Microsoft Office']:
            text=C.create_unicode_buffer(2048)
            length=GetWindowTextW(target[0],text,len(text))
            if length<=0 or length>=len(text)-1:
                return None
            title=text.value
        if not permitted(app,title,path=path):
            return None
        token=P()
        if not OpenProcessToken(h,8,C.byref(token)):
            return None
        try:
            flag=U()
            size=U()
            if not GetTokenInformation(token,20,C.byref(flag),4,C.byref(size)) or flag.value:
                return None
        finally:
            CloseHandle(token)
        return app
    finally:
        CloseHandle(h)


class Inspector:
    """COM object used on the inspection thread only. No reading of field contents."""
    def __init__(self):
        ole=C.WinDLL('ole32')
        self.ole=ole
        if ole.CoInitializeEx(None,0)<0:
            raise OSError('COM')
        def guid(s):
            g=(C.c_ubyte*16)()
            if ole.CLSIDFromString(C.c_wchar_p('{'+s+'}'),C.byref(g))<0:
                raise OSError('GUID')
            return g
        self.obj=P()
        if ole.CoCreateInstance(guid('ff48dba4-60ef-4201-aa87-54103eef594e'),None,1,
              guid('30cbe57d-d9d0-452a-ab13-7ac5ac4825ee'),C.byref(self.obj))<0:
            raise OSError('Windows UI Automation')

    def inspect(self):
        target=focus_id()
        if not target:
            return None
        app=foreground_program(target)
        if not app:
            return None
        elem=P()
        if method(self.obj,8,P)(self.obj,C.byref(elem))!=0 or not elem:
            return None
        try:
            def prop(i):
                result=I()
                if method(elem,i,P)(elem,C.byref(result))!=0:
                    return None
                return result.value
            # IUIAutomationElement CurrentControlType, IsPassword, HasKeyboardFocus.
            if prop(21) not in (50004,50030) or prop(35)!=0 or prop(26)!=1:
                return None
            if app in WEB or app in GROUPS['Microsoft Office']:
                # Inspect UI Automation class and identifier only, never the field's text.
                free=C.WinDLL('oleaut32').SysFreeString
                free.argtypes=[P]
                free.restype=None
                for slot in (30,29):
                    bstr=P()
                    try:
                        if method(elem,slot,P)(elem,C.byref(bstr))<0:
                            return None
                        if bstr and CODE_FIELD.search(C.wstring_at(bstr)):
                            return None
                    finally:
                        if bstr:
                            free(bstr)
            if target==focus_id():
                return target,app
        finally:
            method(elem,2)(elem)

    def close(self):
        method(self.obj,2)(self.obj)
        self.ole.CoUninitialize()

def unicode_keys(text):
    # Converted text is restricted to BMP letters and punctuation.
    return [(ord(c),flag) for c in text for flag in (4,6)]


class Keyboard:
    ready = None
    undo = None
    mode = 'Auto'
    history = False
    blocked = frozenset()
    groups = frozenset(GROUPS)
    def supports(self,app):
        return app in APP_GROUP and APP_GROUP[app] in self.groups and app not in self.blocked
    def allowed(self,target):
        ok=self.ready
        return bool(ok and ok[0]==target and time.monotonic()-ok[2]<.45 and self.supports(ok[1]))

    def monitor(self):
        try:
            probe=Inspector()
        except Exception:
            self.status.put(('error','Windows UI Automation işlamadi'))
            return
        try:
            while not self.stop.is_set():
                try:
                    r=probe.inspect() if self.active else None
                except Exception:
                    r=None
                if not r or not self.supports(r[1]):
                    self.ready=None
                else:
                    self.ready=(*r,time.monotonic())
                self.stop.wait(.085 if self.active else .12)
        finally:
            probe.close()

    def __init__(self,engine):
        self.engine = engine
        self.jobs, self.status = queue.Queue(), queue.Queue()
        self.active = False
        self.stop = threading.Event()
        self.word, self.target, self.serial = '', None, 0
        self.f9 = self.pending = False
        self.tid = 0
        self.threads = [threading.Thread(target=f,daemon=True) for f in (self.worker,self.hooks,self.monitor)]
        for thread in self.threads:
            thread.start()

    def reset(self):
        self.undo = None
        self.word = ''
        self.serial += 1

    def toggle(self):
        self.reset()
        self.active = not self.active
        self.status.put(('state',self.active))

    def key(self,vk,up):
        if vk==120:
            return False
        if vk==119 and not up and self.active and self.undo and not self.pending:
            t,target,old,new,mark = self.undo
            self.undo=None
            if time.monotonic()-t<4 and focus_id()==target and self.allowed(target) and not any(down(k) for k in (16,17,18,91,92)):
                self.reset()
                self.pending=True
                self.jobs.put((self.serial,target,new,old,mark,True))
                return True
        if up or vk in (16,160,161) or not self.active:
            return False
        self.undo=None
        self.serial += 1
        if any(down(k) for k in (17,18,91,92)) or self.pending:
            self.reset()
            return False
        target = focus_id()
        if not target or target!=self.target:
            self.reset()
            self.target = target
        if not target or not self.allowed(target):
            self.reset()
            if target and (65<=vk<=90 or vk==222):
                self.word='#'
            return False
        shift = down(16)
        if self.word.startswith('#'):
            if vk in (32,13,188,190,186,191,49):
                self.word=''
            return False
        if 65<=vk<=90:
            upper = shift ^ bool(GetKeyState(20)&1)
            self.word += chr(vk if upper else vk+32)
        elif vk==222 and not shift and self.word:
            self.word += "'"
        elif vk==8:
            self.word = self.word[:-1]
        else:
            old, self.word = self.word,''
            mark = ({49:'!',191:'?',186:':',32:' '} if shift else
                    {188:',',190:'.',186:';',32:' ',13:'\n'}).get(vk)
            if not mark or not old or len(old)>64:
                return False
            new = self.engine.convert(old)
            if new!=old:
                # Enter must wait until after paste, or a chat may send the old text.
                self.pending = True
                self.jobs.put((self.serial,target,old,new,mark))
                return mark=='\n'
        if len(self.word)>64:
            self.word = '#'
        return False

    def hooks(self):
        @callback
        def keyboard(code,msg,ptr):
            if code==0:
                try:
                    event = C.cast(ptr,C.POINTER(HookData)).contents
                    if not event.flags&16 and self.key(event.vk,bool(event.flags&128)):
                        return 1
                except Exception:
                    self.reset()
            return CallNextHookEx(None,code,msg,ptr)
        @callback
        def mouse(code,msg,ptr):
            if code==0 and msg in (513,516,519,523):
                self.reset()
            return CallNextHookEx(None,code,msg,ptr)
        self.tid = GetCurrentThreadId()
        handles = []
        try:
            for kind,fn in ((13,keyboard),(14,mouse)):
                h = SetWindowsHookExW(kind,fn,GetModuleHandleW(None),0)
                if not h:
                    raise C.WinError(C.get_last_error())
                handles.append(h)
            msg = C.create_string_buffer(64)
            self.status.put(('state',self.active))
            while not self.stop.is_set() and GetMessageW(C.byref(msg),None,0,0)>0:
                DispatchMessageW(C.byref(msg))
        except Exception as exc:
            self.status.put(('error',str(exc)))
        finally:
            for h in handles:
                UnhookWindowsHookEx(h)

    def worker(self):
        owner = CreateWindowExW(0,'STATIC','',0,0,0,0,0,None,None,None,None)
        if not owner:
            self.status.put(('error','Clipboard window failed'))
            self.active = False
            return
        try:
            probe=Inspector()
        except Exception:
            self.active=False
            self.status.put(('error','Windows UI Automation işlamadi'))
            DestroyWindow(owner)
            return
        try:
            while True:
                job = self.jobs.get()
                if job is None:
                    break
                try:
                    self.replace(owner,probe,*job)
                except Exception:
                    self.status.put(('note','Almaştiriş amalga oşmadi'))
                finally:
                    if self.jobs.empty():
                        self.pending = False
        finally:
            probe.close()
            DestroyWindow(owner)

    def replace(self,owner,probe,serial,target,old,new,mark,undo=False):
        enter = mark=='\n'
        saved = fresh = seq = None
        sent = False
        def valid():
            return (self.active and not self.stop.is_set() and serial==self.serial
                    and target==focus_id() and not any(down(k) for k in (17,18,91,92)))
        def emit(middle):
            nonlocal sent
            if not valid() or down(16) or not self.allowed(target):
                return
            keys=tap(8)*(len(old)+(0 if enter else 1))+middle
            if enter:
                keys+=tap(13)
            sent=True
            if send(keys):
                if not undo and not enter and self.serial==serial:
                    self.undo=(time.monotonic(),target,old,new,mark)
                self.status.put(('undo' if undo else 'word',(old,new) if self.history else None))
            else:
                self.status.put(('note','SendInput xatosi'))
            self.pending=False
        try:
            time.sleep(.012)
            for _ in range(25):
                if not down(16):
                    break
                time.sleep(.005)
            if down(16) or not valid():
                return
            checked=probe.inspect()
            if (not checked or checked[0]!=target or not self.supports(checked[1]) or
                    not valid() or not self.allowed(target) or not self.ready or self.ready[1]!=checked[1]):
                return
            app=checked[1]
            direct=unicode_keys(new+('' if enter else mark))
            if self.mode=='Unicode' or (self.mode=='Auto' and app not in ('winword.exe','telegram.exe','powerpnt.exe','outlook.exe')):
                emit(direct)
                return
            if not OpenClipboard(owner):
                if self.mode=='Auto':
                    emit(direct)
                return
            try:
                try:
                    original = snapshot()
                except ValueError:
                    if self.mode=='Auto':
                        emit(direct)
                    else:
                        self.status.put(('note','Bufer band yoki formatlangan'))
                    return
                if original is not None:
                    saved = allocate(original)
                fresh = allocate(new+('' if enter else mark))
                if not valid():
                    return
                if not replace_clip(fresh):
                    if saved and replace_clip(saved):
                        saved = None
                    return
                fresh = None
                seq = GetClipboardSequenceNumber()
            finally:
                CloseClipboard()
            if valid() and seq==GetClipboardSequenceNumber():
                emit([(17,0)]+tap(86)+[(17,2)])
                for _ in range(18):
                    if not self.jobs.empty():
                        break
                    time.sleep(.01)
        finally:
            if seq is not None:
                for _ in range(40):
                    if seq!=GetClipboardSequenceNumber():
                        break
                    if OpenClipboard(owner):
                        try:
                            if seq==GetClipboardSequenceNumber():
                                if replace_clip(saved):
                                    saved = None
                                else:
                                    self.status.put(('note','Bufer tiklanmadi'))
                        finally:
                            CloseClipboard()
                        break
                    time.sleep(.01)
                else:
                    self.status.put(('note','Bufer band'))
            for handle in (saved,fresh):
                if handle:
                    GlobalFree(handle)
            if not sent and enter and valid() and not down(16):
                send(tap(13))

    def close(self):
        self.stop.set()
        self.active = False
        self.jobs.put(None)
        if self.tid:
            PostThreadMessageW(self.tid,18,0,0)
        for thread in self.threads:
            thread.join(1.2)

class Tray:
    def __init__(self,root):
        self.root = root
        # Use a dedicated Windows message window; leave Tk's window procedure alone.
        self.hwnd = CreateWindowExW(0,'STATIC','UzSmartKeyboardTray',0,0,0,0,0,None,None,None,None)
        if not self.hwnd:
            raise OSError('Tray unavailable')
        self.shell = C.WinDLL('shell32').Shell_NotifyIconW
        self.shell.argtypes = [U,P]
        self.shell.restype = I
        class Icon(C.Structure):
            _fields_ = [('size',U),('hwnd',P),('id',U),('flags',U),
                        ('msg',U),('icon',P),('tip',C.c_wchar*64)]
        user.LoadIconW.argtypes = [P,P]
        user.LoadIconW.restype = P
        user.LoadImageW.argtypes=[P,W.LPCWSTR,U,I,I,U]
        user.LoadImageW.restype=P
        self.image=user.LoadImageW(None,str(Path(__file__).resolve().parent/'Uz.ico'),1,16,16,16)
        self.icon=Icon(Icon.tip.offset+128,self.hwnd,1,7,0x8050,self.image or user.LoadIconW(None,32512),'UzSmartKeyboard  ·  Oçiş')
        self.setproc = user.SetWindowLongPtrW if C.sizeof(P)==8 else user.SetWindowLongW
        self.setproc.argtypes = [P,I,L]
        self.setproc.restype = L
        user.CallWindowProcW.argtypes = [L,P,U,C.c_size_t,L]
        user.CallWindowProcW.restype = L
        handler = C.WINFUNCTYPE(L,P,U,C.c_size_t,L)
        @handler
        def window(hwnd,msg,w,l):
            if msg==0x8050:
                if l in (514,517):
                    root.after_idle(self.show)
                return 0
            return user.CallWindowProcW(self.previous,hwnd,msg,w,l)
        self.fn = window
        self.previous = self.setproc(self.hwnd,-4,C.cast(window,P).value)
        self.ok = bool(self.previous and self.shell(0,C.byref(self.icon)))

    def show(self):
        self.root.state('normal')
        self.root.deiconify()
        self.root.lift()

    def close(self):
        if self.ok:
            self.shell(2,C.byref(self.icon))
        if self.previous:
            self.setproc(self.hwnd,-4,self.previous)
        DestroyWindow(self.hwnd)

def gui():
    import tkinter as tk
    from tkinter import messagebox
    import winreg
    import subprocess
    import json
    native()
    title='UzSmartKeyboard'
    app=Path(__file__).resolve().parent
    os.chdir(app)
    kernel.CreateEventW.argtypes=[P,I,I,W.LPCWSTR]
    kernel.CreateEventW.restype=P
    kernel.SetEvent.argtypes=[P]
    kernel.WaitForSingleObject.argtypes=[P,U]
    kernel.WaitForSingleObject.restype=U
    wake=kernel.CreateEventW(None,False,False,'Local\\UzSmartKeyboard.Show.211')
    ack=kernel.CreateEventW(None,False,False,'Local\\UzSmartKeyboard.Ready.211')
    kernel.ResetEvent.argtypes=[P]
    C.set_last_error(0)
    mutex=CreateMutexW(None,False,'Local\\UzSmartKeyboard')
    exists=C.get_last_error()==183
    if exists and mutex:
        if '--startup' in sys.argv:
            return
        if ack and wake:
            kernel.ResetEvent(ack)
            kernel.SetEvent(wake)
            if kernel.WaitForSingleObject(ack,5000)==0:
                return
        C.windll.user32.MessageBoxW(None,
            'Avvalgi nusxa javob bermadi. Traydan UzSmartKeyboard ni yopiŋ yoki Task Manager orqali UzSmartKeyboard jarayonini tugatiŋ.',
            title,0x10030)
        return
    root=tk.Tk()
    root.report_callback_exception=sys.excepthook
    root.title(title)
    root.configure(bg='#0b1324')
    splash=tk.Label(root,text='UzSmartKeyboard   ·   Yuklanmoqda…',font=('Segoe UI',14),
                    bg='#0b1324',fg='#53e5c2',padx=30,pady=30)
    splash.pack()
    root.deiconify()
    root.update()
    if not mutex or not wake:
        messagebox.showerror(title,'Dastur oynasini oçib bölmadi.')
        return
    root.title('UzSmartKeyboard   ·   2.1.3 Beta')
    try:
        root.iconbitmap(default=str(app/'Uz.ico'))
    except tk.TclError:
        pass
    prefs=r'Software\UzSmartKeyboard'
    def read(name,default):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,prefs) as h:
                return winreg.QueryValueEx(h,name)[0]
        except OSError:
            return default
    def save(name,value):
        try:
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,prefs,0,winreg.KEY_SET_VALUE) as h:
                winreg.SetValueEx(h,name,0,winreg.REG_SZ if isinstance(value,str) else winreg.REG_DWORD,value)
        except OSError:
            note.config(text='Tanlovni saqlab bölmadi.')
    try:
        engine=Engine(app/'smart_uz_kb.db')
    except Exception as exc:
        messagebox.showerror(title,str(exc))
        return
    splash.destroy()
    bg,panel,muted,accent='#0b1324','#16243b','#aabed6','#53e5c2'
    ink='#f2f7ff'
    root.configure(bg=bg,padx=22,pady=17)
    root.resizable(False,False)
    def label(parent,text,size=10,color=ink,background=bg,**kw):
        obj=tk.Label(parent,text=text,fg=color,bg=background,
                     font=('Segoe UI',size,'bold' if size>=13 else 'normal'),**kw)
        obj.pack(anchor='w',pady=2)
        return obj
    def row(parent,bgcolor=bg,**kw):
        v=tk.Frame(parent,bg=bgcolor,**kw)
        v.pack(fill='x')
        return v
    top=row(root)
    tk.Label(top,text='Ö',fg=bg,bg=accent,font=('Segoe UI',18,'bold'),width=3).pack(side='left')
    tk.Label(top,text='UzSmartKeyboard',font=('Segoe UI',16,'bold'),bg=bg,fg=ink).pack(side='left',padx=10)
    tk.Label(top,text='2.1.3 BETA',font=('Segoe UI',9,'bold'),bg=bg,fg=muted).pack(side='right')
    kb=Keyboard(engine)
    try:
        cfg=json.loads(read('Options','{}'))
        if isinstance(cfg,dict):
            if cfg.get('mode') in ('Auto','Unicode','Ctrl+V'):
                kb.mode=cfg['mode']
            engine.ng=cfg.get('ng') is True
            kb.history=cfg.get('history') is True
            engine.custom={k:v for k,v in cfg.get('custom',{}).items() if isinstance(v,str) and re.fullmatch("[a-zöğşçŋ']{1,64}",v)}
            kb.blocked=frozenset(cfg.get('blocked',[]))
            kb.groups=frozenset(GROUPS).intersection(cfg.get('groups',list(GROUPS)))
    except (TypeError,AttributeError,ValueError):
        pass
    hero=tk.Frame(root,bg=panel,padx=16,pady=14)
    hero.pack(fill='x',pady=(18,9))
    head=row(hero,panel)
    status=tk.Label(head,font=('Segoe UI',14,'bold'),bg=panel,fg=ink)
    status.pack(side='left')
    tk.Label(head,text='Ö   Ğ   Ş   Ç   Ŋ',font=('Segoe UI',11,'bold'),bg=panel,fg=muted).pack(side='right')
    field=label(hero,'',10,muted,panel)
    switches=row(hero,panel,pady=9)
    def set_state(enabled):
        if kb.active!=enabled:
            kb.toggle()
        save('Enabled',int(enabled))
        paint(enabled)
    def switch(txt,enabled):
        b=tk.Button(switches,text=txt,command=lambda:set_state(enabled),
                    font=('Segoe UI',12,'bold'),relief='flat',bd=0,cursor='hand2',
                    activebackground='#c3fff1',activeforeground=bg,width=13,pady=9)
        b.pack(side='left',fill='x',expand=True,padx=3)
        return b
    on=switch('ON   ·   Yoqiş',True)
    off=switch('OFF   ·   Öçiriş',False)
    def paint(enabled):
        status.config(text='●  Faol' if enabled else '●  Öçirilgan',fg=accent if enabled else '#ffc592')
        on.config(bg=accent if enabled else '#233652',fg=bg if enabled else muted)
        off.config(bg='#ffc592' if not enabled else '#233652',fg=bg if not enabled else muted)
    stats=row(hero,panel)
    count=tk.Label(stats,text='Jami   0',fg=ink,bg=panel,font=('Segoe UI',10,'bold'))
    count.pack(side='left')
    last=tk.Label(stats,text='—',fg=muted,bg=panel,font=('Segoe UI',10),wraplength=215)
    last.pack(side='right')
    key = r'Software\Microsoft\Windows\CurrentVersion\Run'
    launcher=app.parent/'UzSmartKeyboard.exe'
    cmd=subprocess.list2cmdline([str(launcher),'--startup'])
    def read_auto():
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as h:
                return winreg.QueryValueEx(h,title)[0].replace(chr(34),'').casefold()==cmd.replace(chr(34),'').casefold()
        except OSError:
            return False
    auto = tk.BooleanVar(value=read_auto())
    def update_auto():
        try:
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,key,0,winreg.KEY_SET_VALUE) as h:
                if auto.get():
                    winreg.SetValueEx(h,title,0,winreg.REG_SZ,cmd)
                elif read_auto():
                    winreg.DeleteValue(h,title)
        except OSError as exc:
            messagebox.showerror(title,str(exc))
        auto.set(read_auto())
    tk.Checkbutton(root,text='Windows yoqilganda avtomatik işga tuşsin',
        command=update_auto,variable=auto,bg=bg,fg='white',activebackground=bg,
        activeforeground=accent,selectcolor=panel,font=('Segoe UI',10)).pack(anchor='w',pady=9)
    label(root,'Faqat Telegram, Office va brauzerlar',10,accent)
    label(root,'Parol yoki onlayn kod yozişdan oldin OFF ni tanlaŋ.',9,muted)
    label(root,'F8  ·  Oxirgi ögirişni 4 soniya içida qaytariş',9,muted)
    def settings():
        win=tk.Toplevel(root,bg=bg,padx=18,pady=16)
        win.title('Sozlamalar')
        win.transient(root)
        win.grab_set()
        mode=tk.StringVar(value=kb.mode)
        ng=tk.BooleanVar(value=engine.ng)
        history=tk.BooleanVar(value=kb.history)
        label(win,'Matn kiritiş usuli',14)
        modes=tk.Frame(win,bg=bg)
        modes.pack(anchor='w')
        opts=dict(bg=bg,fg='white',selectcolor=panel,activebackground=bg,activeforeground=accent)
        permitted_groups={name:tk.BooleanVar(value=name in kb.groups) for name in GROUPS}
        for choice in ('Auto','Unicode','Ctrl+V'):
            tk.Radiobutton(modes,text=choice,variable=mode,value=choice,**opts).pack(side='left')
        label(win,'Auto rejimi Word va Telegramda Ctrl+V ni tanlaydi.',9,muted)
        label(win,'Ctrl+V bilan matn Windows bufer tarixida qolişi mumkin.',9,muted)
        for var,text in [(ng,'ng → ŋ'),(history,'Oxirgi sözni oynada körsatiş')]:
            tk.Checkbutton(win,text=text,variable=var,**opts).pack(anchor='w')
        label(win,'Qaysi dasturlarda işlasin?',12)
        for name,var in permitted_groups.items():
            tk.Checkbutton(win,text=name,variable=var,**opts).pack(anchor='w')
        label(win,'Boşqa dasturlarda ögiriş doim öçiq.',9,muted)
        label(win,'Şaxsiy luğat',13)
        label(win,'Har qatorga bitta juftlik yoziŋ. Masalan, bosh=boş',9,muted)
        box=tk.Text(win,height=3,width=43,bg=panel,fg='white',insertbackground='white')
        box.pack(fill='x')
        box.insert('1.0','\n'.join(k+'='+v for k,v in engine.custom.items()))
        label(win,'Ögiriş öçiriladigan dasturlar',11)
        label(win,'Vergul bilan ajratiŋ. Masalan, excel.exe, chrome.exe',9,muted)
        disabled=tk.Entry(win,bg=panel,fg='white',insertbackground='white')
        disabled.insert(0,', '.join(sorted(kb.blocked)))
        disabled.pack(fill='x',ipady=5)
        def apply():
            custom={}
            for line in box.get('1.0','end').splitlines():
                if not line.strip():
                    continue
                a,_,b=line.lower().partition('=')
                a,b=a.strip(),b.strip()
                if not re.fullmatch("[a-z']{1,64}",a) or not re.fullmatch("[a-zöğşçŋ']{1,64}",b):
                    messagebox.showerror(title,'Luğat qatorini tekşiriŋ',parent=win)
                    return
                custom[a]=b
            kb.reset()
            kb.mode=mode.get()
            engine.ng=ng.get()
            engine.custom=custom
            kb.history=history.get()
            kb.blocked=frozenset(v.strip().lower() for v in disabled.get().split(',') if v.strip())
            kb.groups=frozenset(name for name,var in permitted_groups.items() if var.get())
            kb.ready=None
            save('Options',json.dumps(dict(groups=sorted(kb.groups),mode=kb.mode,ng=engine.ng,history=kb.history,
                            custom=engine.custom,blocked=sorted(kb.blocked)),ensure_ascii=False))
            last.config(text='—')
            win.destroy()
        tk.Button(win,text='Saqlaş',command=apply,bg=accent,fg=bg,pady=6).pack(fill='x',pady=10)
    tk.Button(root,text='Sozlamalar  ·  Şaxsiy luğat',command=settings,
              bg=panel,fg='white',relief='flat',pady=6).pack(fill='x',pady=5)

    note = label(root,'',9,muted,wraplength=355)
    total = 0
    root.update_idletasks()
    class Taskbar:
        ok=False
        def show(self):
            root.deiconify()
            root.lift()
        def close(self):
            pass
    try:
        tray=Tray(root)
    except Exception:
        tray=Taskbar()
    def reveal():
        root.state('normal')
        root.deiconify()
        root.update_idletasks()
        w,h=root.winfo_reqwidth(),root.winfo_reqheight()
        x=max(0,(root.winfo_screenwidth()-w)//2)
        y=max(0,(root.winfo_screenheight()-h)//2)
        root.geometry('+%d+%d'%(x,y))
        root.lift()
        root.attributes('-topmost',True)
        root.after(250,lambda:root.attributes('-topmost',False))
        root.focus_force()
    failed=False
    if read('Enabled',0)==1:
        kb.toggle()
    paint(kb.active)
    def refresh():
        nonlocal total,failed
        if kernel.WaitForSingleObject(wake,0)==0:
            reveal()
            if ack:
                kernel.SetEvent(ack)
        while not kb.status.empty():
            event,val = kb.status.get()
            if event in ('word','undo'):
                total = max(0,total+(1 if event=='word' else -1))
                count.config(text='Jami  '+str(total))
                last.config(text='  →  '.join(val) if val else ('Bekor qilindi' if event=='undo' else 'Ögirildi'))
                note.config(text='')
            elif event=='state':
                if not failed:
                    paint(kb.active)
                if not val:
                    last.config(text='—')
            elif event=='error':
                failed=True
                kb.active=False
                on.config(state='disabled')
                paint(False)
                note.config(text=val,fg='#ffb1b1')
            else:
                note.config(text=val)
        field.config(text=('Matn maydoni tayyor' if kb.ready and kb.allowed(kb.ready[0]) else 'Mos matn maydonini kutyapti') if kb.active else 'Yoqiş uçun ON ni bosiŋ')
        root.after(100,refresh)
    def close():
        kb.close()
        tray.close()
        root.destroy()
        if ack:
            CloseHandle(ack)
        CloseHandle(wake)
        CloseHandle(mutex)
    row = tk.Frame(root,bg=bg)
    row.pack(fill='x')
    for text,func in [('Trayga yiğiş',root.withdraw if tray.ok else root.iconify),('Çiqiş',close)]:
        tk.Button(row,text=text,command=func,bg=panel,fg='white',relief='flat',
                  padx=18,pady=6).pack(side='left',expand=True,fill='x',padx=2)
    root.protocol('WM_DELETE_WINDOW',root.withdraw if tray.ok else root.iconify)
    reveal()
    refresh()
    root.mainloop()

if __name__=='__main__':
    gui()
