"""UzSmartKeyboard. Local conversion only. No input history or network."""
import ctypes as C
from ctypes import wintypes as W
from language import context
from morphology import Morphology,plain_verb,separate_n_ga
import selection
import itertools, os, queue, re, sqlite3, sys, threading, time
from pathlib import Path

EXCEPTIONS = {"ishoq":"ishoq","ashob":"ashob","mashhur":"maşhur",
              "oshxona":"oşxona","ishxona":"işxona"}
PAIRS = {"sh":"ş","ch":"ç","o'":"ö","g'":"ğ"}
SUFFIX = re.compile(r"(?:li|lik|siz|chi|cha|la|lash|dan|ga|ni|ning|da|im|ing|si|i|imiz|ingiz|lari|lar|miz|dir|man|san|di|gan|moq|ka|qa|niŋ)$")
APOS = str.maketrans({c:"'" for c in "ʻ‘’ʼ´`ʹ"})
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

class WordIndex:
    """All comparisons are exact, including words shorter than the bucket key."""
    def __init__(self,path):
        # Existing releases still work with .idx alone. A matching compact
        # trie is optional, and is never required to import the app.
        self.trie=None
        self.file=None
        trie=path.with_suffix('.marisa')
        if trie.is_file() and trie.stat().st_mtime_ns>=path.stat().st_mtime_ns:
            try:
                import marisa_trie
                self.trie=marisa_trie.Trie().mmap(str(trie))
                return
            except (ImportError,OSError,RuntimeError,ValueError):pass
        import mmap
        with path.open('rb') as f:self.file=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
        self.offsets={}
        pos=0
        while pos<len(self.file):
            end=self.file.find(b'\0',pos)
            sep=self.file.find(b'\n',pos,end)
            if sep<0 or end<0:raise ValueError('Invalid word index')
            self.offsets[self.file[pos:sep].decode()]=(sep,end)
            pos=end+1

    def __contains__(self,word):
        if not word or '\n' in word or '\0' in word:return False
        if self.trie is not None:return word in self.trie
        start,end=self.offsets.get(word[:4],(0,0))
        return end>start and self.file.find(b'\n'+word.encode()+b'\n',start,end)>=0

    @property
    def buckets(self):
        # Compatibility view for offline index audits only.
        if self.trie is None:
            return {k:self.file[a:b].decode() for k,(a,b) in self.offsets.items()}
        from collections import defaultdict
        groups=defaultdict(list)
        for w in self.trie.iterkeys():groups[w[:4]].append(w)
        return {k:'\n'+'\n'.join(v)+'\n' for k,v in groups.items()}

# Common Uzbek spellings can also occur as abbreviations in medical indices.
UZ_PRIORITY=frozenset('sh ch ng ish choy yangi uzbekcha ozbekcha shahar yaxshi shu shuni shunda shunday shunaqa senga tong tongi eng bosh shox shoh shakl shart chiroq uch chora choynak tush kunning mening sening uning sizning bizning kelish osh oshga oshni shanba chiziq kecha'.split())
# Only reviewed forms, not every word beginning with "bol" or "soz".
COMMON_O = {w:w.replace('o',"o'",1) for w in (
    'oyin oyinni oyinlar oyinlarda oyinda oyinim oynash oynayman oynaydi oynaymiz oynayapman oynayotgan oynaysan oynamoq oynadim oynadik oylayman oylaysan oylab oylash oylayapman oyladim orta ortasida ortacha ornatish ornatilgan ornating oqimoq oqidim oqituvchi oquvchilar '
    'toliq toliqligicha toliqroq toliqsiz toliqligi toliqligini toliqligiga '
    'sozni sozim sozimni sozing sozingiz sozimiz sozlarni sozlar sozlarda sozlarning sozlariga '
    'sozning sozlarim sozlardan sozlarimiz sozlari sozlarini soziga sozida sozimi '
    'orniga ornidan orinda orindagi korinishi korinadi korinmaydi korinayapti korinmayapti '
    'koraman korasan kordim kordik korgan kormadim koramiz korsat korsating korsatadi '
    'ozgaradi ozgarmaydi ozgartir ozgartirish ozgartirsak ozgartirdi ozgartiradi ozgargan '
).split()}
COMMON_O.update({'bol'+end:"bo'l"+end for end in (
    'adi adimi ayapti yapti ayotgan ayotganda ayapman aman asan asiz amiz ishi ishini ishiga ish ishdi '
    'di dim ding dik dingiz dilar ib ibdi gan ganmi ganda gandi ganim ganini ganida ganligi '
    'sa sam sang sangiz sak sin masa masam masin masdan magan may maydi maydimi mayapti mayotgan '
    'mayotganda mayman maysiz maymiz madi madimi madim madik moq moqchi moqda ar ardi arkan ing ingiz'
).split()})

COMMON_O.update({w:w.replace('o',"o'",1) for w in (
    'osha oshani oshanda oshanga oshandan oshancha oshanday oshanaqa oshaning oshalarga oshalar oshadagi '
    'sozda sozdan sozga sozdagi sozsiz sozni sozlarimda sozimizda sozlashuv '
    'kop kopligi koproq koplab kopchilik oz ozbekcha ozbekchani ozbekchada ozbekchaga '
    'otgan otganida otgandi otganman otganim otish otishga otadi otmoq otkazish '
    'oqishim oqishni oqishga qoshmoq qoshish qoshsak qoshilgan qoyish qoydim qoydi '
    'ongida ornating ornatib soz yol yolda yolga yolni yoldan yolim yolimiz yollari yollar yollarda yoldosh '
    'dost dostlar dostim dostlarim qoshib qoshilsin qoshilgan qoshildi qoshaman qoygan qoyilgan '
    'organmoq organamiz organdim organaman organadi organgan organib organayotgan oshaqa '
    'qorqaman qorqmayman qorqma qorqdim qorqadi qorqmas qorqmasdan qorqib qorqayotgan'
).split()})
KNOWN={**COMMON_O,'ogil':"o'g'il",'qongiroq':"qo'ng'iroq",'togri':"to'g'ri",
       'togrilash':"to'g'rilash",'boglashaman':"bog'lashaman",'ogriq':"og'riq",
       'ogrigan':"og'rigan",'yogingarchilik':"yog'ingarchilik"}
KNOWN.update({w:"o'g'"+w[2:] for w in 'ogli oglim ogling oglimga oglimni ogliga oglini oglining oglingiz ogillar ogillarim ogilcha'.split()})
KNOWN.update({w:w.replace('g',"g'",1) for w in 'ogir ogirlik ogirroq ogirligi ogriqli ogriqlar ogriqni ogriydi ogriyapti ogriydi ogriqsiz'.split()})
UZ_PRIORITY=UZ_PRIORITY.union(KNOWN,{'yosh','shar','shari','sharim','sharning','sharni','sharlar','sharimiz','sharli','boshliq','ishoq','ashob','mashhur','oshxona','ishxona'})
# Recognize productive possessives and cases without rewriting sozlama or qoyil.
_CASES=r"(?:ning|ni|ga|da|dan|dagi(?:lar)?|gacha|dir)?"
_SOZ=re.compile(r"soz(?:lar)?(?:imiz|ingiz|ing|im|i)?"+_CASES+r"(?:mi|chi)?")
_QOY=re.compile(r"qoy(?:(?:a(?:man|san|siz|miz|di(?:lar)?|yap(?:man|san|ti|miz|siz|tilar))|yap(?:man|san|ti|miz|siz|tilar)|di(?:m|ng|k|ngiz|lar)?|aylik|ay|ing(?:lar)?|sin|may(?:man|san|di|miz|siz)|sa(?:m|ng|k|ngiz|lar)?)|(?:il)?(?:ma)?(?:adigan|ayotgan|gan|yotgan|moqchi|maslik|moq|ish|ib)(?:lar)?(?:im|ing|i|imiz|ingiz|man|san|miz|siz)?"+_CASES+r")(?:mi|chi)?")
TECH_KEEP=frozenset("cache ssh github powershell openssh bash shell chat shift checksum chromium chrome github gitlab nginx apache chipset chatbot chromeos wireshark websocket hash hashing blockchain javascript typescript chatgpt chatgptapi photoshop mysql postgresql".split())
EN_KEEP=TECH_KEEP|frozenset('shifting sharing singing charging showing changing teaching matching training learning lightning fishing looking checking testing washing closing boy dollar dollars cheese church chapter child chase check chess chef chalk children news watch chair chain oil fish shopping search spring green strange show thing string design king change choose English english chat chatgpt shop shopping ship chip cheap shape shirt short share shell shine shoes showing show push change sharp check child children charge choice choose she should shine shift switch shot shoot search fish brush finish wish fresh cash wash school church each such song strong long king thing language working learning running morning something everything technology college science research teaching on or of for do go top no so to you your home down open one two three four house hold room work out when how online group first second other born world washington chicago york united states george john michael james london google youtube microsoft windows office word telegram'.split())
class Engine:
    strict_off=False
    letters_only=False
    custom = {}
    ng = False
    english = False
    disabled=frozenset()
    ken_enabled=True
    autocorrect=True
    auto_restore=True
    def __init__(self, path, packed=True):
        self.custom={}
        self.path=Path(path).resolve()
        names=self.path.with_name('names.tsv')
        if not names.exists():names=Path(__file__).resolve().parent.parent/'data/names.tsv'
        self.names=tuple(tuple(row.split('\t')) for row in names.read_text(encoding='utf8').splitlines()) if names.is_file() else ()
        from live3 import Live3
        try:
            self.live3=Live3(self.path.parent)
            # A valid model may disagree with an ambiguous lexical example.
            # Check the ABI, order, cardinality and finite scores here instead.
            import math
            scores=self.live3.score(['chiroq'],["ochdi","o'chdi"])
            if len(scores)!=2 or not all(math.isfinite(r[0]) for r in scores):raise ValueError()
        except (OSError,ValueError,IndexError,AttributeError):
            self.live3=None
        import gzip,json
        with gzip.open(self.path.with_name('weights7.gz'),'rt',encoding='utf8') as f:
            self.prior,self.history_rules,common=json.load(f)
        self.frequent=frozenset(common)-EN_KEEP
        self.protected=EN_KEEP
        self.technical=TECH_KEEP
        with gzip.open(self.path.with_name('ken3.gz'),'rt',encoding='utf8') as f:
            self.ken_bi,self.ken_tri,self.variants,self.ken_model=json.load(f)
        db=sqlite3.connect(self.path.as_uri()+'?mode=ro&immutable=1',uri=True)
        try:
            self.packed=False  # Optional packed lexicon was not distributed.
            self.morph=Morphology(db)
            self.stats=dict(db.execute("select name,value from stats"))
            self.restore=dict(db.execute("select word,canonical from no_apos_dict"))
            self.families={i:frozenset(a.split()) for i,a in db.execute('select id,endings from families')}
            self.stems=dict(db.execute('select stem,family from stems'))
            self.apos_stems={k.replace("'",''):k for k in self.stems if "'" in k and not re.search("[^og]'",k) and k.replace("'",'') in self.restore}
            self.restore['ogil']="o'g'il"
            ambiguous={}
            for word,canonical in db.execute('select word,canonical from no_apos_ambiguous'):
                ambiguous.setdefault(word,[]).append(canonical)
            self.ambiguous={word:tuple(values) for word,values in ambiguous.items()}
            # The remaining dictionary entries are searchable on disk. Keep only
            # spellings that can affect conversion in the low-latency index.
            def compiled(name):
                prefix=self.path.with_name(name+'.idx')
                if prefix.is_file():
                    try:return WordIndex(prefix)
                    except (OSError,ValueError,UnicodeError):pass
                return None
            self.uz=compiled('uz_words') or {w for w, in db.execute("select word from uz_words where instr(word,char(39))=0 and (instr(word,'g') or instr(word,'o'))")}
            self.en=compiled('en_words') or {w for w, in db.execute("select word from en_words where instr(word,'sh') or instr(word,'ch') or instr(word,'ng') or instr(word,'o') or instr(word,'g')")}
        finally:
            db.close()

    def name_search(self,term):
        from language import old_spelling
        match=old_spelling(term)
        return [(n,tag) for n,tag in self.names if old_spelling(n).startswith(match)][:25]

    def inflected(self,s,exact=False):
        # Search only the possible suffix lengths, longest matching stem first.
        best=None
        for k in range(len(s)-1,max(2,len(s)-11),-1):
            stem,end=s[:k],s[k:]
            group=self.stems.get(stem)
            if group is not None and end in self.families[group]:return s
            if not exact and best is None:
                alt=self.apos_stems.get(stem)
                if alt and end in self.families[self.stems[alt]]:best=alt+end
        return best

    def convert(self,raw,allow_ambiguous=False,hint=None):
        if not raw or len(raw)>64:
            return raw
        if not raw.isascii():
            from unicodedata import normalize
            raw=normalize('NFC',raw)
        raw=raw.translate(APOS)
        s=raw.lower()
        if not self.letters_only and s in TECH_KEEP and s not in self.custom:return raw
        if self.letters_only:return self.render(raw,s,s)
        if not self.english and self.strict_off:
            if s not in UZ_PRIORITY and (s in EN_KEEP or
                (s in self.en and s not in self.uz and s not in self.frequent)):return raw
            return self.render(raw,s,s)
        if s in self.custom:
            t=self.custom[s]
            return t.upper() if raw.isupper() else (t.capitalize() if raw[0].isupper() else t)
        if s=='girt' and self.auto_restore and "g'" not in self.disabled:
            return ('Ğ' if raw[0].isupper() else 'ğ')+raw[1:]
        if not any(c in s for c in ('o','g','sh','ch')):
            return raw
        if self.auto_restore and "'" in s and s.count("'")<3 and not re.match(r"^to'l(?:ma)?gan",s):
            # Fill missing apostrophes only where all explicitly typed ones agree.
            flat=s.replace("'","")
            known=KNOWN.get(flat) or self.restore.get(flat) or self.morph.suggest(flat)
            if known and known.count("'")>s.count("'") and known.replace("'","")==flat:
                j=0
                rebuilt=[]
                for i,c in enumerate(known):
                    if c=="'" and s[j:j+1]!="'":
                        if known[i-1:i+1] not in self.disabled:rebuilt.append("'")
                    elif s[j:j+1]==c:
                        rebuilt.append(raw[j])
                        j+=1
                    else:break
                if j==len(s) and len(rebuilt)>len(s):
                    return self.convert(''.join(rebuilt),True)
        preferred=(s.startswith('soz') and _SOZ.fullmatch(s)) or (s.startswith('qoy') and _QOY.fullmatch(s))
        family=self.morph.noun(s) if self.auto_restore and "'" not in s and len(s)>=3 and ('o' in s or 'g' in s) else None
        learned=self.prior.get(s)
        if not self.english and s in EN_KEEP and s not in UZ_PRIORITY:return raw
        if not self.english and not preferred and not family and not hint and s not in UZ_PRIORITY and s not in self.frequent and (not learned or learned==s) and s in self.en and not plain_verb(s) and s not in self.morph.by_key and not self.restore.get(s) and not (len(s)>3 and ('sh' in s or 'ch' in s) and not s.endswith('ing') and s in self.uz):
            return raw
        canonical=s
        if self.auto_restore and not allow_ambiguous and "'" not in s and ('o' in s or 'g' in s):
            candidate=s.replace('o',"o'",1) if preferred else KNOWN.get(s)
            if not candidate and family:candidate=family
            if not candidate and re.fullmatch('qol(?:im|ing|i|imiz|ingiz|lar(?:i|imiz|ingiz)?)(?:da|dan|ga|ni|ning|dagi)',s):
                candidate="qo'l"+s[3:]
            if s in ('chol','cholning','cholni','cholga'):candidate=s
            if s.startswith(('otmoq','otolmay','otganlig','otishni','osgan','osayot','otayot','toldi','tolibdi','yollanma','yoqlab')):candidate=s.replace('o',"o'",1)
            if s.startswith(('dollar','olimlar')):candidate=s
            if hint: candidate=hint
            if not candidate and s not in UZ_PRIORITY and learned and s not in ('qol','ol','ot','qosh','oq','yoq','bosh','os','ochdi','oy','oz','ozgina'):
                candidate=learned
            if not candidate and plain_verb(s):candidate=s
            if not candidate and s.endswith(('ibdi','ibdilar','bdi','bdilar','ibdim','ibding')) and s.startswith(('otib','osib')):
                candidate="o'"+s[1:]
            if not candidate and s.startswith(('oglim','ogling','ogliga','oglini')):
                candidate="o'g'"+s[2:]
            if not candidate and s.startswith('ozing') and s!='ozing':candidate="o'"+s[1:]
            if not candidate and s not in UZ_PRIORITY and s not in self.ambiguous:
                candidate=self.restore.get(s)
                if not candidate and s not in self.uz:
                    candidate=self.morph.voiced(s) or self.morph.suggest(s) or self.inflected(s)
                    if not candidate:
                        for stem in roots(s):
                            if stem in self.restore:
                                candidate=self.restore[stem]+s[len(stem):]
                                break
                            if stem in self.uz:break
            if candidate and candidate.replace("'",'')==s:
                # Only insert enabled apostrophes, never discard other pairs.
                canonical=''.join(c for k,c in enumerate(candidate)
                                  if c!="'" or candidate[k-1:k+1] not in self.disabled)
        return self.render(raw,s,canonical)

    def render(self,raw,s,canonical):
        out=[]
        i=j=0
        separate=separate_n_ga(canonical) if self.ng else -1
        while i<len(canonical):
            pair=canonical[i:i+2]
            letter='ŋ' if pair=='ng' and self.ng and i!=separate and canonical[i+2:i+3]!="'" else PAIRS.get(pair)
            if letter and pair not in self.disabled and not (pair=='sh' and i==1 and canonical.startswith(('ishoq','ashob'))):
                out.append(letter.upper() if raw[j].isupper() else letter)
                j+=1 if pair.endswith("'") and canonical!=s else 2
                i+=2
            else:
                out.append(raw[j])
                i+=1
                j+=1
        return ''.join(out)

# Identifier only. Foreign injected events are still ignored.
INPUT_TAG = 0x55534B38
P, U, I, L = C.c_void_p, C.c_uint32, C.c_int32, C.c_ssize_t
class Key(C.Structure):
    _fields_ = [('vk',W.WORD),('scan',W.WORD),('flags',U),('time',U),('extra',C.c_size_t)]
class Mouse(C.Structure):
    _fields_ = [('x',I),('y',I),('data',U),('flags',U),('time',U),('extra',C.c_size_t)]
class Event(C.Union):
    _fields_ = [('k',Key),('m',Mouse)]
class Input(C.Structure):
    _fields_ = [('kind',U),('event',Event)]
class Point(C.Structure):
    _fields_=[('x',I),('y',I)]
class ClickData(C.Structure):
    _fields_=[('pos',Point),('data',U),('flags',U),('time',U),('extra',C.c_size_t)]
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
    bind(user,'GetPhysicalCursorPos',I,P)
    bind(user,'WindowFromPhysicalPoint',P,Point)
    bind(user,'GetAncestor',P,P,U)
    bind(user,'GetWindowTextW',I,P,W.LPWSTR,I)
    bind(user,'GetWindowThreadProcessId',U,P,P)
    bind(user,'GetKeyboardLayout',P,U)
    for name,result,args in [
        ('GetModuleHandleW',P,[W.LPCWSTR]),('GetCurrentThreadId',U,[]),
        ('GlobalAlloc',P,[U,C.c_size_t]),('GlobalFree',P,[P]),('GlobalLock',P,[P]),
        ('GlobalUnlock',I,[P]),('GlobalSize',C.c_size_t,[P]),
        ('CreateMutexW',P,[P,I,W.LPCWSTR]),('CloseHandle',I,[P])]:
        bind(kernel,name,result,*args)
    for name,result,args in [
        ('SetWindowsHookExW',P,[I,callback,P,U]),('CallNextHookEx',L,[P,I,C.c_size_t,L]),
        ('UnhookWindowsHookEx',I,[P]),('GetMessageW',I,[P,P,U,U]),
        ('PeekMessageW',I,[P,P,U,U,U]),('PostThreadMessageW',I,[U,U,C.c_size_t,L]),('DispatchMessageW',L,[P]),
        ('SetTimer',C.c_size_t,[P,C.c_size_t,U,P]),('KillTimer',I,[P,C.c_size_t]),
        ('RegisterHotKey',I,[P,I,U,U]),('UnregisterHotKey',I,[P,I]),
        ('RegisterWindowMessageW',U,[W.LPCWSTR]),('GetAsyncKeyState',C.c_short,[I]),('GetKeyState',C.c_short,[I]),
        ('GetGUIThreadInfo',I,[U,P]),('GetClassNameW',I,[P,W.LPWSTR,I]),
        ('GetWindowLongW',I,[P,I]),('SendInput',U,[U,P,I]),
        ('CreateWindowExW',P,[U,W.LPCWSTR,W.LPCWSTR,U,I,I,I,I,P,P,P,P]),
        ('DestroyWindow',I,[P]),('OpenClipboard',I,[P]),('CloseClipboard',I,[]),
        ('EmptyClipboard',I,[]),('GetClipboardData',P,[U]),('SetClipboardData',P,[U,P]),
        ('CountClipboardFormats',I,[]),('EnumClipboardFormats',U,[U]),('GetClipboardSequenceNumber',U,[]),
        ('IsClipboardFormatAvailable',I,[U])]:
        bind(user,name,result,*args)

class Message(W.MSG):
    _fields_=[('private',U)]

class SessionHost:
    """Hidden broadcast receiver on the service thread. Independent of Tk."""
    def __init__(self, owner):
        self.owner=owner
        self.wts=None
        self.next_try=0.
        self.hwnd=CreateWindowExW(0,'STATIC','UzSmartKeyboardSession',0,0,0,0,0,None,None,None,None)
        if not self.hwnd:raise C.WinError(C.get_last_error())
        try:
            self.setproc=user.SetWindowLongPtrW if C.sizeof(P)==8 else user.SetWindowLongW
            self.setproc.argtypes=[P,I,L]
            self.setproc.restype=L
            user.CallWindowProcW.argtypes=[L,P,U,C.c_size_t,L]
            user.CallWindowProcW.restype=L
            self.handler=C.WINFUNCTYPE(L,P,U,C.c_size_t,L)(self.window)
            self.previous=self.setproc(self.hwnd,-4,C.cast(self.handler,P).value)
            if not self.previous:raise C.WinError(C.get_last_error())
        except Exception:
            DestroyWindow(self.hwnd)
            raise
        self.owner.session_hwnd=self.hwnd
        self.register()

    def register(self):
        if self.wts or time.monotonic()<self.next_try:return
        self.next_try=time.monotonic()+10
        try:
            lib=C.WinDLL('wtsapi32')
            for name,args in [('WTSRegisterSessionNotification',[P,U]),('WTSUnRegisterSessionNotification',[P])]:
                fn=getattr(lib,name)
                fn.argtypes=args
                fn.restype=I
            if lib.WTSRegisterSessionNotification(self.hwnd,0):
                self.wts=lib
                self.owner.wts_registered=True
                return
        except (AttributeError,OSError):pass
        self.owner.note_skip('wts_registration')

    def window(self,hwnd,msg,w,l):
        event=None
        if msg==0x2b1:
            event={2:'lock',4:'lock',7:'lock',8:'unlock',1:'connect',3:'connect'}.get(w)
        elif msg==0x218:
            event={4:'suspend',6:'power',7:'power',18:'power'}.get(w)
        if event:
            self.owner.session_events.put(event)
            return int(msg==0x218)
        if msg==16:return 0  # Only the owner destroys this window on shutdown.
        return user.CallWindowProcW(self.previous,hwnd,msg,w,l)

    def pump(self):
        msg=Message()
        for _ in range(64):
            if not PeekMessageW(C.byref(msg),None,0,0,1):break
            DispatchMessageW(C.byref(msg))
        self.register()

    def close(self):
        self.owner.session_hwnd=None
        self.owner.wts_registered=False
        if self.wts:self.wts.WTSUnRegisterSessionNotification(self.hwnd)
        self.setproc(self.hwnd,-4,self.previous)
        DestroyWindow(self.hwnd)
        self.handler=None

def input_desktop_active():
    # UOI_IO queries the calling thread's own desktop, never a password desktop.
    if os.name!='nt':return None
    try:
        desktop=user.GetThreadDesktop
        desktop.argtypes=[U];desktop.restype=P
        query=user.GetUserObjectInformationW
        query.argtypes=[P,I,P,U,P];query.restype=I
        handle=desktop(GetCurrentThreadId())
        value=I();needed=U()
        def desktop_name(h):
            buf=C.create_unicode_buffer(256)
            if h and query(h,2,buf,C.sizeof(buf),C.byref(needed)):
                return buf.value.casefold()
            return ''
        own_name=desktop_name(handle)
        if not own_name:return None
        if own_name in ('winlogon','disconnect','screen-saver'):return False
        if query(handle,6,C.byref(value),C.sizeof(value),C.byref(needed)):
            return bool(value.value)
        # Older providers can lack UOI_IO. Compare names without switching.
        acquire=user.OpenInputDesktop
        acquire.argtypes=[U,I,U];acquire.restype=P
        close=user.CloseDesktop
        close.argtypes=[P];close.restype=I
        current=acquire(0,0,1)  # DESKTOP_READOBJECTS
        if not current:return None
        try:
            return desktop_name(current)==own_name
        finally:close(current)
    except (AttributeError,OSError):pass
    return None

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

from functools import lru_cache

@lru_cache(maxsize=320)
def input_frame(vk,flags):
    ev=Input()
    ev.kind=1
    ev.event.k=Key(0,vk,flags,0,INPUT_TAG) if flags&4 else Key(vk,0,flags,0,INPUT_TAG)
    return bytes(ev)

def count_sent(seq):
    raw=b''.join(input_frame(vk,flags) for vk,flags in seq)
    if not raw:return 0
    # The DLL reads this buffer synchronously. Keep raw alive for the call.
    return SendInput(len(seq),C.c_char_p(raw),C.sizeof(Input))

def presentation_target(target,sites):
    # Explicit selection command only. The subsequent Office operation also
    # verifies the active window and requires a text selection or one text shape.
    if not target or not hasattr(C,'windll'):return False
    return bool(selection.office_pane('PowerPoint',target) and
                foreground_program(target,sites,False)=='powerpnt.exe' and focus_id()==target)

def send(seq):
    return count_sent(seq)==len(seq)

def tap(vk):
    if vk in (37,39):return [(vk,1),(vk,3)]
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
    # Zero can signal either end-of-list or a failed enumeration.
    def next_format(previous):
        C.set_last_error(0)
        value=EnumClipboardFormats(previous)
        if not value and C.get_last_error():raise ValueError
        return value
    fmt=next_format(0)
    if not fmt:
        if CountClipboardFormats():raise ValueError
        return None
    while fmt:
        if fmt not in (1,7,13,16):
            raise ValueError
        fmt=next_format(fmt)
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
    'Boshqa ilovalar':frozenset(),
    'Yozuv va hujjatlar':frozenset(('notepad.exe','wordpad.exe','textinputhost.exe','write.exe','evernote.exe','onenoteim.exe','thunderbird.exe','foxitpdfreader.exe','soffice.bin','soffice.exe','wps.exe','et.exe','wpp.exe','acrord32.exe','acrobat.exe','notion.exe','obsidian.exe')),
    'Muloqot':frozenset(('whatsapp.exe','whatsapp.root.exe','discord.exe','signal.exe','wechat.exe','imo.exe','messenger.exe','zoom.exe','teams.exe','ms-teams.exe','slack.exe','viber.exe','chatgpt.exe','canva.exe','spotify.exe')),
    'Windows':frozenset(('explorer.exe','searchapp.exe','searchhost.exe','searchui.exe')),
    'Telegram':frozenset(('telegram.exe','telegramdesktop.exe','ayugram.exe','ayugramdesktop.exe','ayugram-desktop.exe')),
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
SENSITIVE=re.compile(r'(?i)card[-_ ]?(?:no\b|num|exp|security)|karta[-_ ]?raqam|номер.?карт|код.?подтверждения|iban\b|пароль|password|passcode|passwort|парол|parol|login|sign.?in|credit.?card|card.?number|cardholder|payment|cc-?(?:num|exp|csc)|cvv|cvc|otp|one.?time|pin.?code|secure.?input|banking|authenticat|verification.?code')
UNSAFE_APP=re.compile(r'(?i)(?:python|idle|cmd[.]exe|shell|terminal|bash|wsl|pycharm|notepad[+]|cursor|zed[.]|windsurf|vscode|code[.-]|studio|devenv|vim|nvim|emacs|sublime|clion|rider|idea64|jupyter|git-|eclipse|node[.]|keepass|bitwarden|1password|vault|credential|auth|logon|bank|game|steam|unity|unreal|minecraft|roblox|valorant|dota|csgo|hl[.]exe|cs2[.]|fortnite|riot|battlenet|epicgames)')
class NativeEditApp(str):
    """Verified foreground Win32 edit control."""

def eligible_extra(name):
    return bool(re.fullmatch(r"[a-z0-9 _+.()-]{1,90}[.]exe",name) and name not in APP_GROUP and not UNSAFE_APP.search(name))

def permitted(app,title,field='',path='',extra=False):
    name=app.casefold()
    if (name not in APP_GROUP and not (extra and eligible_extra(name))) or CODE_FIELD.search(field) or SENSITIVE.search(field) or SENSITIVE.search(title):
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

def whatsapp_package(h):
    if not h:return False
    try:
        package=C.create_unicode_buffer(256)
        chars=U(256)
        query=kernel.GetPackageFamilyName
        query.argtypes=[P,P,W.LPWSTR];query.restype=I
        return (query(h,C.byref(chars),package)==0 and
                package.value.casefold()=='5319275a.whatsappdesktop_cv1g1gvanyjgm')
    except (AttributeError,OSError):return False

def foreground_program(target,sites=(),native_edit=False):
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
        if app in ('applicationframehost.exe','msedgewebview2.exe'):
            # Match only a WhatsApp package, never a generic WebView process.
            owner=U()
            GetWindowThreadProcessId(target[1],C.byref(owner))
            proc=OpenProcess(0x1000,False,owner.value) if owner.value else None
            if proc:
                try:
                    if whatsapp_package(proc):app='whatsapp.exe'
                finally:CloseHandle(proc)
            if app!='whatsapp.exe' and whatsapp_package(h):app='whatsapp.exe'
        extra=app not in APP_GROUP
        if extra and (not native_edit or not eligible_extra(app) or re.search(r'(?i)games|steamapps|python|jetbrains|visual studio|windowsapps.*game',path)):
            return None
        title=''
        if app:
            text=C.create_unicode_buffer(2048)
            length=GetWindowTextW(target[0],text,len(text))
            if (length<=0 and app in WEB) or length>=len(text)-1:
                return None
            title=text.value
        if app in WEB and any(key in title.casefold() for key in sites):
            return None
        if not permitted(app,title,path=path,extra=extra) or (extra and CODE_TAB.search(title)):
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
        return NativeEditApp(app) if extra else app
    finally:
        CloseHandle(h)


ADDRESS=re.compile(r'(?i)address[-_ ]?bar|omnibox|urlbar|search-or-enter-address|location-bar')
def field_mode(app,kind,labels):
    label=' '.join(labels)
    if SENSITIVE.search(label) or CODE_FIELD.search(ADDRESS.sub('',label)):return None
    if ADDRESS.search(label):
        if app in WEB and kind in (50003,50004):return 'address'
        return None
    return 'normal'

def alternate_editor(app,kind,probe):
    if app not in (WEB|GROUPS['Telegram']|GROUPS['Muloqot']):return False
    if app in ('whatsapp.exe','whatsapp.root.exe') and kind in (50028,50029,50036):
        return probe()
    return kind in (50003,50020,50025,50026,50033) and probe()

def editable_pattern(elem):
    # Use only capability flags. Do not read the current Value or accessible Name.
    for ident in (10018,10002):
        pat=P()
        if method(elem,16,I,P)(elem,ident,C.byref(pat))!=0 or not pat:continue
        try:
            if ident==10002:
                ro=I(1)
                return method(pat,5,P)(pat,C.byref(ro))==0 and ro.value==0
            role,state=U(),U()
            if method(pat,11,P)(pat,C.byref(state))!=0 or state.value&0x20008041:return False
            if method(pat,10,P)(pat,C.byref(role))==0 and role.value==42:return True
        finally:method(pat,2)(pat)
    # TextEdit exposes edit composition capability without returning any text.
    pat=P()
    if method(elem,16,I,P)(elem,10032,C.byref(pat))==0 and pat:
        method(pat,2)(pat)
        return True
    return None

CHAT_APPS=WEB | GROUPS['Telegram'] | GROUPS['Muloqot']
SEND_NAMES={'send','send message','send prompt','отправить','отправить сообщение',
            'yuborish','yuboriş','yubor','jönatiş',"jo'natish",'jo‘natish','jo’natish',
            'xabarni yuborish','xabarni yuboriş','юбориш','жўнатиш'}
def send_button(obj,target):
    # Only inspect a button's label. Never query an editor's text or value.
    pt=Point()
    if not GetPhysicalCursorPos(C.byref(pt)):return None
    hit=WindowFromPhysicalPoint(pt)
    if not hit or GetAncestor(hit,2)!=target[0]:return None
    el=P()
    if method(obj,7,Point,P)(obj,pt,C.byref(el))!=0 or not el:return None
    try:
        for slot,want in ((21,50000),(28,1),(35,0)):
            val=I()
            if method(el,slot,P)(el,C.byref(val))!=0 or val.value!=want:return None
        label=P()
        free=C.WinDLL('oleaut32').SysFreeString
        free.argtypes=[P];free.restype=None
        try:
            if method(el,23,P)(el,C.byref(label))!=0 or not label:return None
            name=C.wstring_at(label).strip().casefold()
            if name in SEND_NAMES:return (target,pt.x,pt.y,time.monotonic())
        finally:
            if label:free(label)
    finally:method(el,2)(el)

def aria_editor(elem):
    # Check only the ARIA role and flags. Never read the value or name.
    free=C.WinDLL('oleaut32').SysFreeString
    free.argtypes=[P];free.restype=None
    props=[]
    for slot in (45,46):
        buf=P()
        try:
            if method(elem,slot,P)(elem,C.byref(buf))!=0:return False
            props.append(C.wstring_at(buf).casefold() if buf else '')
        finally:
            if buf:free(buf)
    return props[0] in ('textbox','searchbox') and not re.search(r'(?:readonly|disabled|protected)\s*=\s*(?:true|1)|password|credit.?card',props[1])

def slide_mode(target):
    state=selection.slide_state(target)
    if state!='unavailable' or not hasattr(C,'WinDLL'):return state
    # A native text caret in the active slide pane can survive a busy Office server.
    try:
        g=Focus()
        g.size=C.sizeof(g)
        if (GetGUIThreadInfo(0,C.byref(g)) and (g.active,g.focus)==target
            and g.caret==g.focus and g.rect[3]>g.rect[1] and not (g.flags&0x1e)
            and selection.office_pane('PowerPoint',target)):
            return 'text'
    except Exception:pass
    return state

class Inspector:
    """COM object used on the inspection thread only. No reading of field contents."""
    def __init__(self):
        ole=C.WinDLL('ole32')
        self.ole=ole
        ole.CoInitializeEx.argtypes=[P,U]
        ole.CoInitializeEx.restype=I
        ole.CoUninitialize.argtypes=[]
        ole.CoUninitialize.restype=None
        ole.CLSIDFromString.argtypes=[W.LPCWSTR,P]
        ole.CLSIDFromString.restype=I
        ole.CoCreateInstance.argtypes=[P,P,U,P,P]
        ole.CoCreateInstance.restype=I
        if ole.CoInitializeEx(None,0)<0:
            raise OSError('COM')
        def guid(s):
            g=(C.c_ubyte*16)()
            if ole.CLSIDFromString(C.c_wchar_p('{'+s+'}'),C.byref(g))<0:
                raise OSError('GUID')
            return g
        self.obj=P()
        try:
            if ole.CoCreateInstance(guid('ff48dba4-60ef-4201-aa87-54103eef594e'),None,1,
                  guid('30cbe57d-d9d0-452a-ab13-7ac5ac4825ee'),C.byref(self.obj))<0:
                raise OSError('Windows UI Automation')
        except Exception:
            ole.CoUninitialize()
            raise

    sites=()
    reason='idle'
    def inspect(self):
        result=self.inspect_field()
        # Only a verified Office editing pane may substitute for missing UIA.
        if not result and self.reason in ('uia_missing','unsupported_field') and self.last_app=='winword.exe':
            target=focus_id()
            if target and target==self.checked_target and selection.office_pane('Word',target):
                g=Focus()
                g.size=C.sizeof(g)
                if (GetGUIThreadInfo(0,C.byref(g)) and (g.active,g.focus)==target
                        and g.caret==g.focus and g.rect[3]>g.rect[1] and not (g.flags&0x1e)):
                    self.reason='word_caret'
                    return target,self.last_app
        if not result and self.reason in ('uia_missing','unsupported_field') and self.last_app=='powerpnt.exe':
            target=focus_id()
            if target and target==self.checked_target and (selection.office_pane('PowerPoint',target) or selection.handle(target[1]) in ('mdiclass','paneclass','pptframeclass','mdiClient'.lower(),'paneclassdc')):
                state=slide_mode(target)
                self.reason='slide_'+state
                self.selection_only=state!='text'
                if focus_id()==target:return target,self.last_app
        return result
    def inspect_field(self):
        self.selection_only=False
        self.address=False
        self.last_app=''
        self.reason='no_focus'
        target=focus_id()
        if not target:
            return None
        cls=C.create_unicode_buffer(128)
        if not GetClassNameW(target[1],cls,len(cls)):
            return None
        native_edit=bool(re.fullmatch(r'(?i)edit|richedit(?:20|50)?[aw]?|windowsforms10[.]edit[.].*',cls.value))
        self.reason='excluded_app'
        app=foreground_program(target,self.sites,native_edit)
        if not app:
            return None
        self.checked_target=target
        self.last_app=app
        self.reason="uia_missing"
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
            kind=prop(21)
            self.reason='protected'
            if prop(35)!=0:return None
            enabled=prop(28)
            if enabled!=1:
                if enabled is None and app=='powerpnt.exe' and selection.office_pane('PowerPoint',target):self.reason='unsupported_field'
                return None
            if app=='powerpnt.exe' and hasattr(C,'windll') and kind not in (50004,50003) and selection.office_pane('PowerPoint',target):
                # The confirmed MDI host advertises a Pane without keyboard focus.
                # Require the exact hierarchy and Office selection. No generic UIA override.
                if selection.mdi_pane(target) and kind!=50033 and prop(26)!=1:return None
                # Confirm the active slide via Office itself, including custom UIA panes.
                state=slide_mode(target)
                self.selection_only=state!='text'
                self.reason='slide_'+state
                return (target,app) if focus_id()==target else None
            if prop(26)!=1:
                if app in ('powerpnt.exe','winword.exe') and selection.office_pane(selection.OFFICE[app][0],target):
                    self.reason='unsupported_field'
                return None
            self.reason='unsupported_field'
            canvas=app=='powerpnt.exe' and kind in (50020,50025,50026,50028,50029,50030,50032,50033,50036,50037)
            self.selection_only=app=='excel.exe' and kind in (50028,50029,50036)
            if kind not in (50004,50030) and not self.selection_only and not canvas:
                writable=alternate_editor(app,kind,lambda:editable_pattern(elem))
                if writable is not True:
                    if writable is False or app not in (WEB|GROUPS['Muloqot']) or not aria_editor(elem):return None
            if app not in APP_GROUP and kind!=50004:
                return None
            if app:
                # Inspect UI Automation class and identifier only, never the field's text.
                free=C.WinDLL('oleaut32').SysFreeString
                free.argtypes=[P]
                free.restype=None
                labels=[]
                for slot in (30,29):
                    bstr=P()
                    try:
                        if method(elem,slot,P)(elem,C.byref(bstr))<0:
                            return None
                        if bstr:labels.append(C.wstring_at(bstr))
                    finally:
                        if bstr:
                            free(bstr)
                self.reason='protected'
                field=field_mode(app,kind,labels)
                if not field:return None
                self.address=field=='address'
            if canvas:
                state=slide_mode(target)
                self.selection_only=state!='text'
                self.reason='slide_'+state
            else:self.reason='address' if self.address else 'ready'
            if target==focus_id():
                return target,app
        finally:
            method(elem,2)(elem)

    def close(self):
        obj,self.obj=self.obj,None
        if obj:
            try:method(obj,2)(obj)
            finally:self.ole.CoUninitialize()

def unicode_keys(text):
    # Converted text is restricted to BMP letters and punctuation.
    return [(ord(c),flag) for c in text for flag in (4,6)]


def unchanged_prefix(old,new,target):
    # Only retain characters if the physical keys match the US layout.
    if old[0]!=new[0]:
        return 0
    tid=GetWindowThreadProcessId(target[1],None)
    if not tid or (GetKeyboardLayout(tid) or 0)&0xffff!=0x409:
        return 0
    n=0
    for a,b in zip(old,new):
        if a!=b or not a.isascii() or not a.isalpha():
            break
        n+=1
    return n

from diagnostics8 import observe

def at_empty_start(target):
    # Never request text. Query only the length and selection of a verified EDIT.
    if os.name!='nt':return False
    try:
        if not selection.is_plain(target[1]):return False
        send=selection.win_messages().SendMessageTimeoutW
        value=C.c_size_t()
        for message in (14,176):
            if not send(C.c_void_p(target[1]),message,0,0,2,4,C.byref(value)) or value.value:return False
        return focus_id()==target
    except (OSError,AttributeError):return False

class Keyboard:
    hook_bound=False
    inspector_ready=False
    slow_callbacks=0
    probe_failures=0
    input_sequence=0
    bind_acks=0
    @property
    def operational(self):
        return bool(self.active and self.hook_bound and not self.locked and
                    not self.hook_error and self.inspector_ready and not self.inspection_stalled
                    and self.awaiting_bind is None)

    def callback_finished(self,start):
        elapsed=time.perf_counter_ns()-start
        observe(self,'callback',elapsed)
        if elapsed>=150_000_000:
            # Suspect a silent timeout. The message thread owns all rebinding.
            self.slow_callbacks+=1
            self.hook_error=True
            self.note_skip("slow_callback")

    submitted_batches=0
    resume_start_ns=None
    awaiting_bind=None
    bind_timed_out=False

    def scoring(self,old,prev,chosen):
        start=time.perf_counter_ns()
        if self.backspace_undo and getattr(self,'reverted',{}).get(old.lower(),0)>time.monotonic():
            return old
        try:return context(self.engine,old,prev,chosen=chosen)
        finally:observe(self,'language',time.perf_counter_ns()-start)

    reviews=0
    review_differences=0
    sentence_review=False
    review_words=()
    review_job=None
    sentence_count=0
    sentence_words=0
    sentence_differences=0
    def review_word(self,target,word,ending):
        # Explicit opt-in. Only words already processed in approved native
        # editors qualify. No clipboard, field read or retrospective write.
        if (not self.sentence_review or not self.native_tail(target) or
                self.selection_only or self.selecting or not self.automatic or
                not word.isascii() or not word.replace("'","").isalpha()):
            self.review_words=()
            return
        if self.review_words is None:
            if ending:self.review_words=()
            return
        if len(self.review_words)>=128:
            self.review_words=() if ending else None
            self.note_skip('review_limit')
            return
        words=self.review_words+(word,)
        self.review_words=() if ending else words
        if ending:
            self.review_job=(self.revision,target,words)
            self.refresh.set()

    def review_pending(self,epoch):
        # Runs on the existing inspector thread, with at most one pending
        # sentence. The result is diagnostic only. Never edit a stale range.
        job=self.review_job
        if job is None:return
        self.review_job=None
        revision,target,words=job
        def valid():
            return (self.sentence_review and self.revision==revision and self.epoch==epoch
                    and not self.stop.is_set() and self.native_tail(target)
                    and not self.selection_only and not self.selecting and self.target==target)
        if not valid() or focus_id()!=target:return
        previous=[];chosen=[];differences=0
        for index,word in enumerate(words):
            if not valid():return
            after=words[index+1] if index+1<len(words) else ''
            history=' '.join(previous[-5:])
            result=context(self.engine,word,history,after,chosen=' '.join(chosen[-4:]))
            if after:
                once=context(self.engine,word,history,chosen=' '.join(chosen[-4:]))
                differences+=int(once!=result)
            chosen.append(result)
            previous.append(word)
        if valid() and focus_id()==target:
            self.sentence_count+=1
            self.sentence_words+=len(words)
            self.sentence_differences+=differences

    def review_tail(self,previous,chosen,last):
        # Only audit prior decisions that have a rule using lookahead. Never
        # move a caret across unverified text, and never retain a sentence.
        if not previous or not chosen or not self.engine.auto_restore:return
        self.reviews+=1
        raw=previous.split()
        rendered=chosen.split()
        for offset,saved in enumerate(reversed(rendered),1):
            if offset>len(raw):break
            token=raw[-offset]
            if token.lower() not in ('ot','soz','qol','bosh','oqish'):continue
            following=last if offset==1 else raw[1-offset]
            result=context(self.engine,token,' '.join(raw[:-offset]),following,
                           chosen=' '.join(rendered[:-offset]))
            if result.casefold()!=saved.casefold():self.review_differences+=1

    lookahead_changes=0
    def reconsider(self,target,previous,chosen,old,new):
        # Only strong, one-word cues are eligible for a retrospective edit.
        # Neither a cursor move nor a clipboard operation is needed. Do not
        # rewrite anything when an editor cannot verify the precise suffix.
        if (not previous or not chosen or not self.native_tail(target) or self.pending
                or self.selecting or self.selection_only or self.mode=='Ctrl+V'
                or self.tsf or not self.engine.auto_restore or self.engine.letters_only
                or not old.isascii() or not old.isalpha() or len(old)>32):return None
        raw=previous.split()
        shown=chosen.split()
        if not raw or not shown:return None
        token=raw[-1]
        from language import recheck
        revised=recheck(self.engine,token,raw[:-1],shown,old)
        if not revised:return None
        expected=shown[-1]+' '+old
        if not selection.matches_edit_suffix(target,expected):return None
        if focus_id()!=target or not self.native_tail(target):return None
        shown[-1]=revised
        return expected,revised+' '+new,' '.join(shown)

    def dispatch_keys(self,seq):
        start=time.perf_counter_ns()
        try:
            sent=count_sent(seq)
            if sent==len(seq):self.submitted_batches+=1
            return sent
        finally:observe(self,'send_input',time.perf_counter_ns()-start)

    def bind_confirmed(self):
        self.awaiting_bind=None
        self.bind_timed_out=False
        self.hook_error=False
        if not self.active or self.locked:return
        self.bind_acks+=1
        if self.resume_start_ns is not None:
            elapsed=time.perf_counter_ns()-self.resume_start_ns
            self.unlock_peak=max(self.unlock_peak,elapsed)
            if elapsed>1_000_000_000:self.unlock_slow+=1
            observe(self,'unlock_to_bind',elapsed)
            self.resume_start_ns=None

    ready = None
    previous = ''
    tsf=None
    address=False
    field_status="idle"
    double_space=False
    capitalize=False
    space_down=False
    last_space=False
    period_tail=0
    space_removed=False
    sentence=0
    cap_word=False
    chosen=''
    automatic=True
    selecting=False
    selection_only=False
    formula=False
    compact=True
    mode = 'Auto'
    sites=()
    shortcuts='RKS'
    latched=0
    blocked = frozenset()
    groups = frozenset(GROUPS)
    def supports(self,app):
        if app in self.blocked:
            return False
        if app in APP_GROUP:
            return APP_GROUP[app] in self.groups
        return isinstance(app,NativeEditApp) and 'Boshqa ilovalar' in self.groups and eligible_extra(app)
    def allowed(self,target):
        ok=self.ready
        return bool(self.active and not self.locked and ok and ok[0]==target and time.monotonic()-ok[2]<.45 and self.supports(ok[1]))

    def fresh(self,target):
        if self.allowed(target):return True
        old=self.ready
        if not target or not hasattr(self,'refresh'):return False
        if not old or old[0]!=target:
            # One bounded initial check on a window transition; don't wait
            # on each keystroke while typing in a blocked window.
            if self.first_request==target and time.monotonic()-self.request_at<.5:return False
            self.request_at=time.monotonic()
            self.first_request=target
            self.checked.clear()
            self.refresh.set()
            self.checked.wait(.012)
            return bool(self.active and self.allowed(target) and focus_id()==target)
        if not self.supports(old[1]):return False
        # Wake the monitor once per stale snapshot. Never extend the safety TTL.
        if self.waited is old:return False
        self.waited=old
        self.checked.clear()
        self.refresh.set()
        self.checked.wait(.012)
        current=self.ready
        return bool(current and current[:2]==old[:2] and self.allowed(target) and focus_id()==target)

    request_at=0.0
    first_request=None
    send_hit=None
    def buttons(self):
        probe=None
        generation=-1
        try:
            while not self.stop.wait(.055 if self.active and not self.locked and self.word else .18):
                ready=self.ready
                self.send_hit=None
                if not (self.active and not self.locked and ready and self.word and self.word!='#'
                        and not self.address and ready[1] in CHAT_APPS):continue
                try:
                    if probe and generation!=self.probe_generation:
                        probe.close()
                        probe=None
                    if probe is None:
                        generation=self.probe_generation
                        misses=0
                        probe=Inspector()
                    hit=send_button(probe.obj,ready[0])
                    if generation==self.probe_generation and self.allowed(ready[0]):
                        self.send_hit=hit
                except Exception:
                    self.note_skip('button_probe')
                    self.stop.wait(.2)
        finally:
            if probe:probe.close()

    def reject(self,reason):
        if getattr(self,'last_rejection',None)!=reason:
            self.note_skip(reason)
            self.last_rejection=reason
            self.last_problem=reason

    def monitor(self,epoch=0):
        missing_target=None
        misses=0
        retry_after=0.
        generation=-1
        probe=None
        failures=0
        try:
            while not self.stop.is_set() and epoch==self.epoch:
                # Consume a wake-up before scanning. A request during a scan
                # must still wake the next pass.
                self.refresh.clear()
                revision=self.revision
                if not self.active or self.locked:
                    misses=0
                    self.inspector_ready=False
                    self.ready=None
                    self.ppt_pane=None
                    self.heartbeat=time.monotonic()
                    self.checked.set()
                    self.refresh.wait(.20)
                    continue
                try:
                    if probe is None or generation!=self.probe_generation:
                        if probe is not None:
                            old,probe=probe,None
                            old.close()
                        generation=self.probe_generation
                        probe=Inspector()
                        self.probe_reopens+=1
                    probe.sites=self.sites
                    started=time.perf_counter_ns()
                    r=probe.inspect()
                    observe(self,'field_check',time.perf_counter_ns()-started)
                    failures=0
                except Exception:
                    if self.stop.is_set() or epoch!=self.epoch:return
                    # A live message loop does not imply a healthy UIA provider.
                    self.inspector_ready=False
                    self.inspection_stalled=True
                    self.probe_failures+=1
                    self.ready=None
                    self.forget_input()
                    self.reject('probe_error')
                    self.checked.set()
                    self.heartbeat=time.monotonic()
                    if probe is not None:
                        old,probe=probe,None
                        try:old.close()
                        except Exception:pass
                    failures+=1
                    self.stop.wait(min(.8, .15*2**min(failures-1,4)))
                    continue
                if self.stop.is_set() or epoch!=self.epoch:return
                if revision!=self.revision:continue
                previous_ready=self.ready
                if previous_ready and r and previous_ready[:2]!=r[:2] and not self.selecting:
                    # A -> B -> A even without a keystroke in B.
                    self.forget_input()
                self.heartbeat=time.monotonic()
                self.inspection_stalled=False
                self.inspector_ready=bool(self.active and not self.locked)
                if not self.active or self.locked:
                    self.ready=None
                    self.ppt_pane=None
                    self.checked.set()
                    self.refresh.wait(.3)
                    continue
                self.field_status=getattr(probe,'reason','idle')
                checked_target=getattr(probe,'checked_target',None)
                if not r and checked_target and self.field_status=='uia_missing':
                    misses=misses+1 if missing_target==checked_target else 1
                    missing_target=checked_target
                    if misses>=3 and time.monotonic()>=retry_after:
                        # Renew only the failed provider on its own COM thread.
                        # Never infer field permission from the previous scan.
                        self.uia_retries+=1
                        generation=-1
                        retry_after=time.monotonic()+5
                        self.refresh.set()
                else:
                    misses=0
                    missing_target=None
                self.ppt_pane=None
                if getattr(probe,'last_app','')=='powerpnt.exe':
                    self.ppt_status=self.field_status
                    self.ppt_detail=selection.slide_report() if self.field_status.startswith('slide_') else ''
                    if not self.supports('powerpnt.exe'):self.ppt_status='ppt_disabled'
                    target=getattr(probe,'checked_target',None)
                    if target and self.field_status not in ('protected','probe_error','excluded_app') and hasattr(C,'windll') and selection.office_pane('PowerPoint',target):
                        if epoch!=self.epoch or self.stop.is_set():return
                        if revision!=self.revision:continue
                        self.ppt_pane=target
                if epoch!=self.epoch or self.stop.is_set():return
                if revision!=self.revision or not self.active or self.locked:continue
                app=getattr(probe,'last_app','')
                if self.active and app and self.supports(app) and not self.selecting:
                    if not r or getattr(probe,'selection_only',False) and app=='powerpnt.exe':
                        self.reject(self.field_status)
                    else:self.last_rejection=None
                if self.active and self.ready and self.word and self.word!='#' and not r:
                    self.last_problem={'uia_missing':'Faol maydon aniqlanmadi','unsupported_field':'Tahrir maydoni tasdiqlanmadi','protected':'Himoyalangan yoki fokus yöq'}.get(self.field_status,'Oyna özgardi')
                if r and r[1]=='powerpnt.exe' and self.field_status!='slide_text' and self.field_status!='ready':
                    self.last_problem={'slide_unavailable':'PowerPoint bilan aloqa yöq','slide_shape':'Şakl tanlangan. Matn içiga bosiŋ.'}.get(self.field_status,'')
                if not r or not self.supports(r[1]):
                    self.reverted={}
                    if self.ready and not self.selecting:
                        partial=bool(self.word)
                        if partial and self.word!='#':self.note_skip('inspection_lost')
                        self.reset()
                        if partial:self.word='#'
                    self.ready=None
                else:
                    mode=getattr(probe,'selection_only',False)
                    address=getattr(probe,'address',False)
                    if (self.selection_only!=mode or self.address!=address) and not self.selecting:self.reset()
                    self.address=address
                    self.selection_only=mode
                    self.first_request=None
                    self.ready=(*r,time.monotonic())
                self.checked.set()
                if self.review_job:
                    try:self.review_pending(epoch)
                    except Exception:self.note_skip('review_failed')
                # Keep the field fresh even with the control window hidden.
                self.refresh.wait(.055 if self.last_input is not None and time.monotonic()-self.last_input<3 else .12)
        finally:
            if probe is not None:probe.close()

    def __init__(self,engine,start_threads=True):
        self.engine = engine
        self._bind_guard=threading.RLock()
        self.locked=input_desktop_active() is not True if os.name=='nt' else False
        self.jobs, self.status = queue.Queue(), queue.Queue()
        self.wakeup = threading.Event()
        self.active = False
        self.refresh=threading.Event()
        self.checked=threading.Event()
        self.waited=None
        self.stop = threading.Event()
        self.word, self.target, self.serial = '', None, 0
        self.pending = False
        self.tid = 0
        self.heartbeat=self.last_input=self.last_pulse=self.last_bind=time.monotonic()
        self.retired=None
        self.session_events=queue.Queue()
        self._runtime_thread=True
        self.threads = [threading.Thread(target=f,daemon=True) for f in (self.worker,self.hooks,self.monitor,self.buttons,self.session_loop)]
        self._threads_started=False
        if start_threads:self.start_threads()

    def start_threads(self):
        # Configuration and desired ON/OFF are loaded before these start.
        if self._threads_started or self.stop.is_set():return
        self._threads_started=True
        for thread in self.threads:thread.start()

    epoch=0
    revision=0
    resumes=0
    uia_retries=0
    repairs=0
    numeric=False
    backspace_undo=False
    undo_record=None
    undo_vk=119
    dot=False
    layout=None
    last_input=None
    def expire_context(self):
        self.review_words=()
        self.review_job=None
        self.undo_record=None
        # Do not retain words over a long pause. A verified word boundary
        # survives an ordinary pause, never a focus/session transition.
        if (self.word and not self.dot) or self.latched or self.pending or self.space_down:
            self.forget_input()
            return
        # A delimiter may arrive long after the dot. Preserve only the pending
        # word while the same approved field remains active.
        self.previous=self.chosen=''

    def forget_input(self):
        self.reverted={}
        self.reset()
        self.ppt_pane=None
        self.last_slide_check=-1.
        self.latched=0
        self.space_down=False
        self.formula=False
        self.send_hit=None
        self.first_request=None
        self.waited=None

    locked=False
    desktop_state=None
    session_recoveries=0
    office_thread=None
    session_checks=0
    session_signals=0
    probe_generation=0
    probe_reopens=0
    session_hwnd=None
    wts_registered=False
    owner_beat=None
    owner_stalled=False
    bind_generation=0
    timer_repairs=0
    unlock_slow=0
    unlock_peak=0
    _bind_guard=threading.RLock()
    def session_loop(self):
        host=None
        next_window_attempt=0.
        try:
            while not self.stop.is_set():
                try:
                    if os.name=='nt' and host is None and time.monotonic()>=next_window_attempt:
                        try:host=SessionHost(self)
                        except OSError:
                            self.note_skip('session_window')
                            next_window_attempt=time.monotonic()+10
                    if host:host.pump()
                    try:event=self.session_events.get(timeout=.10 if host else .20)
                    except queue.Empty:event=None
                    if self.stop.is_set():return
                    if event is not None:
                        self.session_signals+=1
                        if event in ('lock','suspend'):
                            self.session(True)
                            # Avoid undoing a lock notification before desktop switch.
                            self.last_pulse=time.monotonic()
                        elif event in ('unlock','power','connect'):
                            state=input_desktop_active()
                            if state is not True:self.session(True)
                            elif self.locked:self.session(False)
                            elif self.active and time.monotonic()-getattr(self,'last_resume',-10.)>.6:
                                self.resume()
                    self.service()
                except Exception:
                    self.reject('session_check_failed')
                    self.stop.wait(.2)
        finally:
            if host:host.close()

    def reconcile_session(self):
        self.session_checks+=1
        now_active=input_desktop_active()
        self.desktop_state=now_active
        if now_active is None:
            if os.name=='nt' and not self.locked:self.session(True)
            return
        if now_active and self.locked:
            self.session_recoveries+=1
            self.session(False)
        elif not now_active and not self.locked:self.session(True)

    def session(self,locked):
        changed=self.locked!=locked
        self.locked=locked
        if locked:
            self.inspector_ready=False
            self.resume_start_ns=None
            if changed and self.owner_beat is not None:self.request_bind(force=True)
            self.revision+=1
            self.ready=None
            self.target=None
            self.forget_input()
        else:self.resume()

    def resume(self):
        if self.stop.is_set():return
        self.inspector_ready=False
        self.selection_only=False
        self.address=False
        self.revision+=1
        self.ready=None
        self.target=None
        self.forget_input()
        self.probe_generation+=1
        self.last_resume=self.last_input=self.last_pulse=time.monotonic()
        # Only the inspector may update its health clock. Do not mask a
        # stalled COM call on unlock.
        if not hasattr(self,'heartbeat'):self.heartbeat=self.last_input
        self.refresh.set()
        self.wakeup.set()
        if self.active and not self.locked:
            self.resume_start_ns=time.perf_counter_ns()
            self.resumes+=1
            self.request_bind(force=True)
        elif self.owner_beat is not None and not self.locked:
            # Restore only OFF shortcuts after the session becomes available.
            self.request_bind(force=True)

    inspection_stalled=False
    hook_error=False
    def request_bind(self,force=False):
        # The message carries an epoch. A late acknowledgement cannot confirm a
        # newer state. SetTimer on the owner repairs a lost queue notification.
        with self._bind_guard:
            tid=self.tid
            if not tid or self.stop.is_set():return
            if self.awaiting_bind is not None and not force:return
            self.bind_generation=self.bind_generation%0x7ffffffe+1
            self.bind_timed_out=False
            self.awaiting_bind=self.last_bind=time.monotonic()
            if not PostThreadMessageW(tid,0x8117,self.bind_generation,0):
                self.hook_error=True
                self.reject('hook_refresh')
                if self.owner_beat is None:self.awaiting_bind=None

    retry_thread_at=0.
    def ensure_input_thread(self,now):
        # Restart only a terminated thread, never create duplicate hook pairs.
        threads=getattr(self,'threads',None)
        if not threads or not threads[1] or now<self.retry_thread_at or threads[1].is_alive():return
        self.retry_thread_at=now+2
        self.tid=0
        self.hook_bound=False
        self.ready=None
        self.forget_input()
        self.hook_error=True
        threads[1]=threading.Thread(target=self.hooks,daemon=True)
        threads[1].start()
        self.refresh.set()

    def service(self):
        # Called by the independent session loop. Never override OFF.
        now=time.monotonic()
        gap=now-self.last_pulse
        if gap<.20:return
        self.last_pulse=now
        if self.stop.is_set():return
        was_locked=self.locked
        self.reconcile_session()
        if self.locked:return
        if self.active or getattr(self,'_runtime_thread',False):self.ensure_input_thread(now)
        if not self.active:return
        if self.owner_beat is not None and now-self.owner_beat>1.5:
            if not self.owner_stalled:self.note_skip('message_loop_stalled')
            self.owner_stalled=True
            self.hook_error=True
        if was_locked:return
        if gap>15:
            self.resume()
            return
        if self.awaiting_bind is not None and now-self.awaiting_bind>=2:
            if not self.bind_timed_out:
                self.bind_timed_out=True
                self.note_skip('bind_timeout')
                self.last_problem='bind_timeout'
            self.hook_error=True
        if self.hook_error and self.awaiting_bind is None and now-self.last_bind>=.35:
            self.last_bind=now
            self.request_bind()
        idle=now-self.last_input
        record=self.undo_record
        if getattr(self,"reverted",None) and max(self.reverted.values())<=now:self.reverted={}
        if record and now-record[2]>8 and self.undo_record is record:self.undo_record=None
        if idle>=60 and (self.word or self.previous or self.space_down or self.latched or self.review_words or self.review_job) and not self.selecting:
            self.expire_context()
        # Idle time expires context only. It is not evidence of hook loss.
        # Don't let a frozen UIA provider stop all subsequent applications.
        # Allow at most one retired COM apartment. Its late results are ignored.
        dead=(getattr(self,'_threads_started',False) and
              self.threads[2].ident is not None and not self.threads[2].is_alive())
        if (dead or now-self.heartbeat>2) and not self.selecting:
            self.inspection_stalled=True
            self.inspector_ready=False
        if (not self.selecting and (dead or (now-self.heartbeat>2 and
                (self.retired is None or not self.retired.is_alive())))
                and now-getattr(self,'last_monitor_restart',-10.)>=.5):
            self.last_monitor_restart=now
            self.epoch+=1
            self.ready=None
            self.forget_input()
            self.heartbeat=now
            if not dead:self.retired=self.threads[2]
            else:self.note_skip('inspector_exit')
            t=threading.Thread(target=self.monitor,args=(self.epoch,),daemon=True)
            self.threads[2]=t
            self.repairs+=1
            t.start()

    def note_skip(self,reason):
        # Session-only counts, never field contents, keystrokes or window names.
        if not hasattr(self,'skips'):self.skips={}
        self.skips[reason]=self.skips.get(reason,0)+1

    def reset(self):
        self.review_words=()
        self.review_job=None
        self.numeric=False
        self.undo_record=None
        self.period_tail=0
        self.space_removed=False
        self.dot=False
        self.layout=None
        self.last_space=False
        self.sentence=0
        self.cap_word=False
        self.chosen=''
        self.previous = ''
        self.word = ''
        self.serial += 1

    def toggle(self):
        self.set_enabled(not self.active)

    def set_enabled(self,enable):
        enable=bool(enable)
        if self.active==enable:return
        self.inspector_ready=False
        self.active=False
        self.revision+=1
        self.ready=None
        self.forget_input()
        self.resume_start_ns=None
        self.active=enable
        if hasattr(self,'refresh'):
            self.refresh.set()
            if getattr(self,'tid',0):self.request_bind(force=True)
        self.status.put(('state',self.active))

    last_slide_check=-1.
    def native_tail(self,target):
        ready=self.ready
        return bool(ready and not self.address and self.allowed(target) and
                    (ready[1]=='notepad.exe' or isinstance(ready[1],NativeEditApp)))

    def remember_undo(self,target,old,new,ending):
        # Exactly one immediate, verified reversal. Never inject a blind Ctrl+Z.
        ready=self.ready
        if (self.undo_vk or self.backspace_undo) and self.native_tail(target):
            self.undo_record=(target,self.serial,time.monotonic(),old+ending,new+ending)

    def reverse_last(self,target,record,back=False):
        owner,seq,stamp,before,after=record
        ready=self.ready
        if (owner!=target or self.serial!=seq or time.monotonic()-stamp>8
            or self.pending or self.selecting or self.selection_only or self.address
            or not self.native_tail(target)):return False
        if not selection.matches_edit_suffix(target,after):return False
        if self.serial!=seq or not self.allowed(target) or focus_id()!=target:return False
        if back:
            if time.monotonic()-stamp>2 or not before.endswith(' ') or not before[:-1].isalpha():return False
            before=before[:-1]
        keys=tap(8)*len(after)+unicode_keys(before)
        n=self.dispatch_keys(keys)
        self.reset()
        if n and n!=len(keys):
            self.word='#'
            self.note_skip('partial_undo')
            self.status.put(('note','Matnni tekşiriŋ'))
        if n:self.latched=8 if back else self.undo_vk
        if back and n==len(keys):
            # Single-field exception, RAM only, bounded in size and duration.
            self.word=before
            now=time.monotonic()
            exceptions={w:t for w,t in getattr(self,'reverted',{}).items() if t>now}
            if len(exceptions)>=16:exceptions.pop(next(iter(exceptions)))
            exceptions[before.lower()]=now+60
            self.reverted=exceptions
        return bool(n)

    def key(self,vk,up):
        if self.locked or not self.active:return False
        self.input_sequence+=1
        if vk in (20,144,145):return False
        if not up and self.active:
            now=time.monotonic()
            if self.last_input is not None and now-self.last_input>=60 and not self.selecting:self.expire_context()
            self.last_input=now
        if vk==32:
            repeated=self.space_down and not up
            self.space_down=not up
            if repeated:self.last_space=False
        if self.latched and self.latched==vk:
            if up:
                self.latched=0
            return True
        record=self.undo_record
        if not up and record:
            self.undo_record=None
            if vk==8 and self.backspace_undo and not any(down(v) for v in (16,17,18,91,92)):
                if self.reverse_last(focus_id(),record,True):return True
            if vk==self.undo_vk and not any(down(k) for k in (16,17,18,91,92)):
                return self.reverse_last(focus_id(),record)
        if vk in (17,18,162,163,164,165):
            if not up:
                self.reset()
            return False
        if not up and 65<=vk<=90 and chr(vk) in self.shortcuts and down(17) and down(18) and not any(down(k) for k in (16,91,92,165)):
            action=self.shortcuts.index(chr(vk))
            if action:
                self.latched=vk
                self.reset()
                self.status.put(('shortcut',action))
                return True
            if self.active and not self.pending and not self.selecting:
                target=focus_id()
                # Queue without doing COM or process I/O in the keyboard callback.
                if target and self.supports('powerpnt.exe') and getattr(self,'ppt_pane',None)==target:
                    self.latched=vk
                    self.reset()
                    self.selecting=True
                    self.jobs.put((self.serial,target,'powerpnt.exe'))
                    return True
                if target and self.fresh(target) and (self.ready[1] in selection.OFFICE or (self.ready[1]=='notepad.exe' and selection.is_plain(target[1])) or selection.handle(target[1])=='edit'):
                    self.latched=vk
                    self.reset()
                    self.selecting=True
                    self.jobs.put((self.serial,target,self.ready[1]))
                    return True
            if self.active and not self.pending and not self.selecting:
                if self.field_status in ('protected','excluded_app','idle','no_focus') or not self.ready or self.ready[1] not in selection.OFFICE:return False
                self.reject('selection_not_ready')
                self.status.put(('note','Matn maydoni tasdiqlanmadi. Yöriqnomada sababini tekşiriŋ.'))
        if up or vk in (16,160,161) or not self.active:
            return False
        if (self.selection_only and self.ready and self.ready[1]=='powerpnt.exe'
                and hasattr(self,'refresh') and 65<=vk<=90 and not self.word
                and time.monotonic()-self.last_slide_check>=.08):
            self.last_slide_check=time.monotonic()
            self.checked.clear()
            self.refresh.set()
            self.checked.wait(.012)
        if self.selection_only and self.ready and self.ready[1]=='powerpnt.exe':
            self.reject(self.field_status if self.field_status.startswith('slide_') else 'slide_shape')
        if self.ready and self.ready[1]=='excel.exe':
            if vk in (9,13,27):
                if self.formula:
                    self.formula=False
                    self.reset()
                    return False
            elif vk in (187,189,107,109,113) or (vk==50 and down(16)):
                self.formula=True
            if self.formula or self.selection_only:
                self.reset()
                return False
        else:self.formula=False
        if not self.automatic or self.selecting or (self.selection_only and self.ready and self.ready[0]==focus_id()):
            self.reset()
            return False
        self.serial += 1
        # The serial number cancels a stale edit. Keep the new word intact.
        if any(down(k) for k in (17,18,91,92)):
            self.reset()
            return False
        target = focus_id()
        if not target or target!=self.target:
            if self.word and self.word!='#':self.note_skip('focus_change')
            self.reset()
            self.target = target
            self.reverted={}
        if not target or not self.fresh(target):
            self.reverted={}
            snapshot=self.ready
            if snapshot and target==snapshot[0]:self.reject('stale')
            elif self.field_status in ('uia_missing','unsupported_field','probe_error','slide_unavailable'):self.reject(self.field_status)
            if self.word and self.word!='#':self.note_skip('not_ready')
            self.reset()
            if target and (65<=vk<=90 or vk in (192,222)):
                self.word='#'
            return False
        if self.address:
            self.reset()
            return False
        if self.selection_only or not self.active or self.locked:return False
        tid=GetWindowThreadProcessId(target[1],None)
        layout=(GetKeyboardLayout(tid) or 0)&0xffff
        if layout!=0x443 and (layout&1023)!=9:
            self.reset()
            return False
        if self.layout and self.layout!=layout:
            self.reset()
            self.word='#'
        self.layout=layout
        shift = down(16)
        # Only the immediately preceding ". " in the same approved field may re-arm.
        tail,self.period_tail=self.period_tail,0
        if (tail and vk==8 and not shift and not self.pending and not self.address
                and not self.word and self.double_space):
            self.reset()
            self.period_tail=tail-1
            self.space_removed=tail==1
            if tail==2 and self.capitalize:self.sentence=1
            return False
        if tail==1 and vk==32 and not shift and not self.word and not self.address:
            self.period_tail=2
            self.sentence=2 if self.capitalize else 0
            return False
        if self.dot:
            self.dot=False
            if vk==8:
                self.sentence=0
                self.last_space=False
                return False
            # Resolve a deferred period before a closing quote or ellipsis.
            trailing=({222:'"',48:')',49:'!',191:'?'} if shift else {190:'.'}).get(vk)
            if vk not in (32,13,9) and not trailing:
                self.reset()
                self.word='#'
                return False
            old=self.word
            serial=self.serial
            new=self.scoring(old,self.previous,self.chosen)
            if self.cap_word and new.islower():new=new[0].upper()+new[1:]
            self.review_tail(self.previous,self.chosen,old)
            if self.serial!=serial or not self.active or self.target!=target:return False
            words=self.review_words
            self.reset()
            if self.sentence_review and self.serial==serial+1 and self.native_tail(target):
                self.review_words=words
                self.review_word(target,old,True)
            if self.capitalize:
                if vk in (32,13):self.sentence=2
                elif trailing:self.sentence=1
            if old==new and vk==32 and self.double_space and not self.pending:self.period_tail=2
            if old==new or self.pending or not self.active or self.serial!=serial+1 or not self.allowed(target) or focus_id()!=target:return False
            prefix=unchanged_prefix(old,new,target)
            batch=tap(8)*(len(old)-prefix+1)+unicode_keys(new[prefix:]+'.')+(unicode_keys(trailing) if trailing else tap(vk))
            if self.serial!=serial+1 or self.selection_only or not self.allowed(target) or focus_id()!=target:return False
            sent=self.dispatch_keys(batch)
            if sent==len(batch) and vk==32 and self.double_space:self.period_tail=2
            if sent!=len(batch):
                self.note_skip("partial_batch" if sent else "rejected_batch")
                self.reset()
                if sent:
                    self.word='#'
                    self.status.put(('note','Matnni tekşiriŋ'))
            elif vk==32:self.remember_undo(target,old,new,'. ')
            return sent>0
        if vk==190 and not shift and self.word and self.word!='#' and not self.address and self.word.lower()!='www':
            self.dot=True
            return False
        if vk in (189,191,109,111) and not shift or shift and vk==51:
            self.reset()
            self.word='#'
            return False
        shift_enter=shift and vk==13
        paired,self.last_space=self.last_space,False
        # Removing a word separator then pressing Space twice is a fresh pair.
        # The first separator is a state, not a timestamp.
        rearm,self.space_removed=self.space_removed,False
        if self.double_space and not self.address and not shift and not self.pending and not self.word:
            if vk==8 and paired:
                self.review_words=()
                self.space_removed=True
                self.previous=self.chosen=''
                return False
            if rearm and vk==32:
                self.last_space=True
                return False
        if not self.address and self.double_space and paired and vk==32 and not shift and not self.word and not self.pending:
            if self.allowed(target) and focus_id()==target and self.active:
                keys=tap(8)+unicode_keys('. ' )
                accepted=self.dispatch_keys(keys)
                if accepted:
                    if accepted!=len(keys):self.note_skip('partial_batch')
                    last=self.review_words
                    self.reset()
                    if accepted==len(keys) and last and self.sentence_review and self.native_tail(target):
                        self.review_job=(self.revision,target,last)
                        self.refresh.set()
                    if accepted==len(keys):self.period_tail=2
                    else:
                        self.word='#'
                        self.status.put(('note','Matnni tekşiriŋ'))
                    self.sentence=2 if accepted==len(keys) and self.capitalize else 0
                    return True
        if self.sentence:
            if not self.word and not self.address and (
                    (shift and vk in (222,57,48,219,221,49,191)) or
                    (not shift and vk in (219,221,222,190))):
                return False
            if vk==32:
                self.sentence=2
            elif 65<=vk<=90 and self.sentence==2 and self.capitalize:
                self.cap_word=True
                self.sentence=0
            else:self.sentence=0
        if self.word.startswith('#'):
            self.review_words=()
            # A pure number may end a sentence. Never arm on URLs, decimal
            # fractions, paths or the trailing part of an unverified token.
            digit=not shift and (48<=vk<=57 or 96<=vk<=105)
            if self.numeric and not digit:
                if not self.address and self.capitalize and (
                        (vk==190 and not shift) or (shift and vk in (49,191))):
                    self.sentence=1
                self.numeric=False
            if vk in (32,13,9):
                self.word=''
                if vk==13 and self.capitalize and not self.address:self.sentence=2
            return False
        if 65<=vk<=90:
            if (self.capitalize and not self.word and not self.cap_word and not self.previous
                    and not self.address and at_empty_start(target)):
                self.cap_word=True
            upper = shift ^ bool(GetKeyState(20)&1)
            if (self.cap_word and not upper and not self.word and not self.pending
                    and not self.address and self.allowed(target) and focus_id()==target):
                # Send the uppercase character immediately, keeping the physical
                # spelling in sync for subsequent Sh, Ch, O' and G' conversion.
                keys=unicode_keys(chr(vk))
                sent=self.dispatch_keys(keys)
                if sent==len(keys):
                    self.word=chr(vk)
                    return True
                if sent:
                    self.note_skip('partial_batch')
                    self.reset()
                    return True
                self.note_skip('rejected_batch')
            self.word += chr(vk if upper else vk+32)
        elif not shift and self.word and (vk==222 or (vk==192 and self.word[-1].lower() in 'og')):
            self.word += "'"
        elif vk==8:
            if not self.word:self.review_words=()
            self.word = self.word[:-1]
            if not self.word:self.previous=self.chosen=''
        else:
            old, self.word = self.word,''
            capitalize,self.cap_word=self.cap_word,False
            mark = ({49:'!',191:'?',186:':',32:' ',48:')',221:'}',222:'"'} if shift else
                    {188:',',190:'.',186:';',32:' ',13:'\n',9:'\t',191:'/',221:']',189:'-',109:'-',111:'/'}).get(vk)
            if shift_enter:mark='\n'
            prev,self.previous=self.previous,''
            chosen,self.chosen=self.chosen,''
            if self.capitalize and mark in ('.','?','!') and not self.address:self.sentence=1
            if self.capitalize and vk==13 and not self.address:self.sentence=2
            if vk in (46,35,36,37,38,39,40):
                self.word='#'
                return False
            if vk==220 or (shift and vk in (50,189)) or (vk==186 and shift and old.lower() in ('https','http','ftp','c','d','e')) or (old.lower()=='www' and vk==190):
                self.word='#'
                return False
            if (48<=vk<=57 and not shift) or (96<=vk<=105) or vk==187:
                self.numeric=not old and vk!=187 and not shift
                self.word='#'
                return False
            if not mark or not old or len(old)>64:
                if mark not in (' ',):self.review_words=()
                return False
            if mark==' ':self.previous=' '.join((prev.split()+[old])[-5:])
            if mark in ('/','.'):self.word='#'
            before=self.serial
            new=self.scoring(old,prev,chosen)
            if mark in ('!','?','\n'):self.review_tail(prev,chosen,old)
            if self.serial!=before or not self.active or self.target!=target or not self.allowed(target):
                self.note_skip('changed_during_scoring')
                self.reset()
                return False
            if capitalize and new and new[0].islower() and not any(c.isupper() for c in new):
                new=new[0].upper()+new[1:]
            if self.sentence_review:
                if mark in (' ','.','!','?',',',';',':','\n'):self.review_word(target,old,mark in ('.','!','?','\n'))
                else:self.review_words=()
            if mark==' ' and not shift and layout==0x409:
                change=self.reconsider(target,prev,chosen,old,new)
                if change:
                    if self.serial!=before or not self.allowed(target):return False
                    expected,replacement,history=change
                    prefix=unchanged_prefix(expected,replacement,target)
                    batch=tap(8)*(len(expected)-prefix)+unicode_keys(replacement[prefix:])+tap(32)
                    if (self.serial!=before or focus_id()!=target or not self.native_tail(target)
                            or self.pending or self.selection_only):return False
                    sent=self.dispatch_keys(batch)
                    if sent!=len(batch):
                        self.reset()
                        self.note_skip('partial_batch' if sent else 'rejected_batch')
                        if sent:
                            self.word='#'
                            self.status.put(('note','Matnni tekşiriŋ'))
                        return bool(sent)
                    self.lookahead_changes+=1
                    self.chosen=' '.join((history.split()+[new])[-4:])
                    self.last_space=self.double_space
                    self.remember_undo(target,expected,replacement,' ')
                    return True
            if mark==' ':
                self.chosen=' '.join((chosen.split()+[new])[-4:])
                if self.double_space and not self.address and (old[-1].isalpha() or
                        old.lower().endswith(("o'","g'"))) and not shift:
                    self.last_space=True
            if new!=old:
                # Deliver the replacement and delimiter together. In the normal
                # path there is no clipboard wait and no pending stale word.
                current=self.ready
                if not current or not self.allowed(target) or focus_id()!=target or self.locked or self.selection_only:
                    self.note_skip('late_target_change')
                    self.reset()
                    return False
                boundary=mark in ('\n','\t')
                if boundary and self.pending:
                    self.note_skip('pending_boundary')
                    return False
                bridge=self.tsf
                if self.mode=='Auto' and bridge is not None:
                    stopped=getattr(bridge,'stopped',0)
                    # Only explicit refusal before writing allows fallback.
                    try:handled=bridge.attempt(target[1],old,new)
                    except Exception:
                        self.reset()
                        self.note_skip('tsf_uncertain')
                        return False
                    if handled is not False:
                        if handled is not True or getattr(bridge,'stopped',0)>stopped:
                            self.last_space=False
                            self.note_skip('tsf_uncertain')
                        return False  # Host receives the original delimiter exactly once.
                    if self.serial!=before or not self.active or not self.allowed(target) or focus_id()!=target:
                        self.reset()
                        return False
                # Do not queue Enter/Tab behind clipboard writes. With the double
                # space option enabled the first space must also commit synchronously.
                if boundary or self.mode!='Ctrl+V' or (mark==' ' and self.double_space):
                    prefix=unchanged_prefix(old,new,target)
                    end=tap(vk) if boundary or mark==' ' else unicode_keys(mark)
                    batch=None
                    if (current[1] in ('winword.exe','powerpnt.exe') or (current[1] in ('whatsapp.exe','whatsapp.root.exe','telegram.exe','ayugram.exe') and self.compact and self.mode=='Auto') or (current[1] in WEB and not self.address and self.mode=='Auto' and self.compact)) and not shift and layout==0x409 and old.replace("'","").isalpha() and old.isascii() and new.isalpha():
                        # Preserve identical trailing letters in an ordinary Office text run.
                        suffix=0
                        for x,y in zip(reversed(old[prefix:]),reversed(new[prefix:])):
                            if x!=y:break
                            suffix+=1
                        if suffix>=1 and suffix<len(old)-prefix:
                            batch=tap(37)*suffix+tap(8)*(len(old)-prefix-suffix)+unicode_keys(new[prefix:-suffix])+tap(39)*suffix+end
                    if batch is None:batch=tap(8)*(len(old)-prefix)+unicode_keys(new[prefix:])+end
                    latest=self.ready
                    if (self.serial!=before or self.locked or self.selection_only or not self.allowed(target)
                            or self.target!=target or focus_id()!=target or not latest or latest[:2]!=current[:2]):
                        self.note_skip('late_target_change')
                        self.reset()
                        return False
                    accepted=self.dispatch_keys(batch)
                    if accepted!=len(batch):
                        self.note_skip('partial_batch' if accepted else 'rejected_batch')
                        self.reset()
                    if accepted==len(batch) and mark==' ' and not shift:
                        self.remember_undo(target,old,new,' ')
                    if accepted and accepted!=len(batch):
                        self.word='#'
                        self.status.put(('note','Kiritilgan matnni tekşiriŋ'))
                    return accepted>0
                self.pending = True
                self.jobs.put((self.serial,target,old,new,mark))
                self.wakeup.set()
                return False
        if len(self.word)>64:
            self.word = '#'
            self.cap_word=False
        return False

    def click_batch(self,x,y):
        hit=self.send_hit
        if not hit or hit[1:3]!=(x,y) or time.monotonic()-hit[3]>.20:return None
        target=hit[0]
        if (not self.active or not self.automatic or self.address or self.pending or self.selecting
            or self.selection_only or self.target!=target or not self.allowed(target)
            or self.ready[1] not in CHAT_APPS or focus_id()!=target
            or any(down(v) for v in (16,17,18,91,92))):return None
        old=self.word
        if not old or old.startswith('#') or len(old)>64:return None
        serial=self.serial
        new=self.scoring(old,self.previous,self.chosen)
        if self.cap_word and self.capitalize and new.islower():new=new[0].upper()+new[1:]
        if new==old or not new or self.serial!=serial or not self.active or focus_id()!=target:return None
        prefix=unchanged_prefix(old,new,target)
        if self.serial!=serial or self.selection_only or not self.allowed(target) or focus_id()!=target:return None
        if self.dot:return tap(8)*(len(old)-prefix+1)+unicode_keys(new[prefix:]+'.')
        return tap(8)*(len(old)-prefix)+unicode_keys(new[prefix:])

    def hooks(self):
        @callback
        def keyboard(code,msg,ptr):
            if code==0 and self.active and self.hook_bound and not self.locked:
                try:
                    event = C.cast(ptr,C.POINTER(HookData)).contents
                    if event.extra!=INPUT_TAG and not event.flags&16:
                        start=time.perf_counter_ns()
                        try:
                            if self.key(event.vk,bool(event.flags&128)):return 1
                        finally:
                            if self.locked or not self.active:self.forget_input()
                            self.callback_finished(start)
                except Exception:
                    self.note_skip('callback_error')
                    self.reset()
            return CallNextHookEx(None,code,msg,ptr)
        @callback
        def mouse(code,msg,ptr):
            if code==0 and self.active and self.hook_bound and not self.locked and msg in (513,516,519,523):
                try:
                    pointer_serial=self.serial
                    if msg==513 and self.send_hit:
                        event=C.cast(ptr,C.POINTER(ClickData)).contents
                        if not event.flags&1:
                            seq=self.click_batch(event.pos.x,event.pos.y)
                            if seq:
                                # Preserve the user's own press, with no Enter, extra click or pointer move.
                                inputs=(Input*(len(seq)+1))()
                                for item,(vk,flags) in zip(inputs,seq):
                                    item.kind=1
                                    item.event.k=Key(0,vk,flags,0,INPUT_TAG) if flags&4 else Key(vk,0,flags,0,INPUT_TAG)
                                inputs[-1].event.m.flags=2
                                inputs[-1].event.m.extra=INPUT_TAG
                                if (self.serial==pointer_serial and self.target and self.allowed(self.target)
                                        and not self.selection_only and self.active and not self.locked
                                        and focus_id()==self.target):
                                    sent=SendInput(len(inputs),inputs,C.sizeof(Input))
                                    if sent:
                                        if sent!=len(inputs):
                                            self.note_skip('partial_click')
                                            self.status.put(('note','Matnni tekşiriŋ. Yuboriş bekor qilindi.'))
                                        return 1
                except Exception:self.note_skip('click_failed')
                finally:
                    self.send_hit=None
                    self.reverted={}
                    self.reset()
                    self.first_request=None
                    self.refresh.set()
            return CallNextHookEx(None,code,msg,ptr)
        # Queue must exist before another thread can post a rebind.
        msg=Message()
        if os.name=="nt":PeekMessageW(C.byref(msg),None,0,0,0)
        timer=SetTimer(None,0,250,None) if os.name=='nt' else 0
        if os.name=='nt' and not timer:
            self.hook_error=True
            self.note_skip('owner_timer')
            return
        if timer:self.owner_beat=time.monotonic()
        self.owner_stalled=False
        self.tid = GetCurrentThreadId()
        handles = []
        hotkeys=set()
        def clear_shortcuts():
            for code in hotkeys:UnregisterHotKey(None,code)
            hotkeys.clear()
        pending_release=[]
        def release(handle):
            if UnhookWindowsHookEx(handle) or os.name!='nt':return
            # An expired hook may already have been removed by the OS.
            if C.get_last_error() not in (6,1404):
                self.note_skip('unhook_failed')
                pending_release.append(handle)
        def drain_release():
            left=pending_release[:]
            pending_release.clear()
            for h in left:release(h)

        def attach():
            clear_shortcuts()
            drain_release()
            if not self.active or self.locked:
                self.hook_bound=False
                for h,fn in handles:release(h)
                handles.clear()
                if os.name=='nt' and not self.locked:
                    for code in (1,2):
                        if RegisterHotKey(None,code,0x4003,ord(self.shortcuts[code])):hotkeys.add(code)
                        else:
                            self.note_skip('shortcut_unavailable')
                            self.status.put(('note','Ctrl + Alt + '+self.shortcuts[code]+' ulanmagan. Tezkor tugmani almaştiriŋ.'))
                return
            if pending_release:raise OSError('hook cleanup')
            new=[]
            try:
                for kind,fn in ((13,keyboard),(14,mouse)):
                    h=SetWindowsHookExW(kind,fn,GetModuleHandleW(None),0)
                    if not h:raise OSError('hook '+str(kind))
                    new.append((h,fn))
            except Exception:
                for h,fn in new:release(h)
                raise
            previous=handles[:]
            handles[:]=new
            for h,fn in previous:release(h)
            self.hook_bound=not pending_release
            if pending_release:raise OSError('hook cleanup')

        def renew(token=0):
            with self._bind_guard:
                if token and (token!=self.bind_generation or self.awaiting_bind is None):return
                generation=self.bind_generation
            try:
                attach()
            except OSError:
                self.hook_bound=False
                with self._bind_guard:
                    if generation==self.bind_generation:self.awaiting_bind=None
                    self.hook_error=True
                    self.reject('hook_refresh')
                return
            with self._bind_guard:
                if generation==self.bind_generation:self.bind_confirmed()

        try:
            renew()
            self.status.put(('state',self.active))
            while not self.stop.is_set():
                result=GetMessageW(C.byref(msg),None,0,0)
                if result<0:raise OSError('GetMessageW')
                if not result:break
                if timer and not msg.hWnd and msg.message==0x113 and msg.wParam==timer:
                    self.owner_beat=time.monotonic()
                    self.owner_stalled=False
                    waiting=self.awaiting_bind
                    if waiting is not None and self.owner_beat-waiting>=.25:
                        self.timer_repairs+=1
                        renew(self.bind_generation)
                    elif pending_release:drain_release()
                    continue
                if not msg.hWnd and msg.message==0x312 and msg.wParam in hotkeys:
                    if not self.locked and not self.active:self.status.put(('shortcut',msg.wParam))
                    continue
                if not msg.hWnd and msg.message==0x8117:
                    renew(msg.wParam)
                    continue
                DispatchMessageW(C.byref(msg))
        except Exception:
            self.hook_error=True
            self.note_skip('owner_exit')
            self.status.put(('note','Klaviatura aloqasi uzildi. Tiklanmoqda.'))
        finally:
            with self._bind_guard:
                self.tid=0
                self.awaiting_bind=None
                self.hook_bound=False
                self.owner_beat=None
            if timer:KillTimer(None,timer)
            clear_shortcuts()
            for h,fn in handles:release(h)
            drain_release()

    def worker(self):
        # This blocking worker cannot pump broadcast messages. Only the
        # service and tray windows receive broadcasts independently.
        owner=CreateWindowExW(0,'STATIC','',0,0,0,0,0,-3,None,None,None)
        if not owner:self.note_skip('clipboard_unavailable')
        probe=None
        try:
            generation=self.probe_generation
            while True:
                job = self.jobs.get()
                if job is None or self.stop.is_set():
                    break
                try:
                    if job[0]!=self.serial or not self.active or self.locked:
                        if len(job)==3:self.selecting=False
                        continue
                    if generation!=self.probe_generation:
                        generation=self.probe_generation
                        if probe:probe.close()
                        probe=None
                    if probe is None:probe=Inspector()
                    if len(job)==3:
                        self.convert_selection(probe,*job)
                    elif owner:
                        self.replace(owner,probe,*job)
                    else:self.status.put(('note','Buferga ulanib bölmadi.'))
                except Exception:
                    if len(job)==3:self.selecting=False
                    self.status.put(('note','Almaştiriş amalga oşmadi'))
                finally:
                    if self.jobs.empty():
                        self.pending = False
        finally:
            if probe:probe.close()
            if owner:DestroyWindow(owner)

    def convert_selection(self,probe,serial,target,app):
        cancelled=threading.Event()
        progress=[time.monotonic()]
        def checkpoint():
            guard()
            progress[0]=time.monotonic()
        def guard():
            if cancelled.is_set():raise selection.Cancelled
            if self.locked or self.stop.is_set() or not self.active or self.serial!=serial or focus_id()!=target:
                raise selection.Cancelled
        try:
            deadline=time.monotonic()+2
            while down(17) or down(18):
                guard()
                if time.monotonic()>deadline:raise selection.Cancelled
                time.sleep(.01)
            probe.sites=self.sites
            if not self.supports(app):raise selection.Cancelled
            direct=(app=='powerpnt.exe' and getattr(self,'ppt_pane',None)==target and presentation_target(target,self.sites))
            if app not in selection.OFFICE and probe.inspect()!=(target,app):raise selection.Cancelled
            guard()
            self.status.put(('progress','Matn tekşirilmoqda. Oynani almaştirmaŋ.'))
            if app in selection.OFFICE:
                # UI Automation lives on MTA. Isolate Office automation on STA.
                if self.office_thread and self.office_thread.is_alive():
                    raise selection.Cancelled('Oldingi Office amali hali javob bermadi.')
                response=queue.Queue(maxsize=1)
                def edit():
                    import ctypes
                    ole=ctypes.WinDLL('ole32')
                    ole.CoInitializeEx.argtypes=[P,U];ole.CoInitializeEx.restype=I
                    ole.CoUninitialize.argtypes=[];ole.CoUninitialize.restype=None
                    result=ole.CoInitializeEx(None,2)
                    try:
                        if result<0:raise OSError('Office COM')
                        if not direct:
                            check_result=[]
                            def verify_field():
                                checker=None
                                try:
                                    checker=Inspector()
                                    checker.sites=self.sites
                                    check_result.append(checker.inspect()==(target,app))
                                except Exception:pass
                                finally:
                                    if checker:checker.close()
                            verifier=threading.Thread(target=verify_field,daemon=True)
                            verifier.start()
                            verifier.join(1.9)
                            if not check_result or not check_result[0]:raise selection.Cancelled
                        checkpoint()
                        response.put((True,selection.process(app,target,self.engine,checkpoint)))
                    except Exception as exc:
                        # Never carry an STA traceback or a live IDispatch to
                        # the worker. Release its references before CoUninitialize.
                        if isinstance(exc,selection.Cancelled):failure=selection.Cancelled(str(exc))
                        elif isinstance(getattr(exc,'hresult',None),int):
                            import office_native
                            failure=office_native.com_error(exc.hresult)
                        elif isinstance(exc,ImportError):failure=ImportError(name=exc.name)
                        else:failure=OSError('Office')
                        exc.__traceback__=exc.__context__=exc.__cause__=None
                        response.put((False,failure))
                    finally:
                        if result>=0:ole.CoUninitialize()
                thread=threading.Thread(target=edit,daemon=True)
                self.office_thread=thread
                thread.start()
                progress[0]=time.monotonic()
                while thread.is_alive():
                    thread.join(.1)
                    if not thread.is_alive():break
                    guard()
                    if time.monotonic()-progress[0]>=2:
                        raise selection.Cancelled('Office javobi keçikdi. Qolgan tahrirlar bekor qilindi.')
                ok,n=response.get_nowait()
                if not ok:raise n
            else:n=selection.process(app,target,self.engine,checkpoint)
            self.status.put(('selection_done',f'{n} ta almaştiriş bajarildi.' if n else 'Özgariş topilmadi.'))
        except Exception:
            err=sys.exc_info()[1]
            if isinstance(err,selection.Cancelled):
                reason=str(err) or 'Oyna yoki tanlov özgardi. Matnni qayta belgilaŋ.'
            elif isinstance(err,ImportError):
                reason='Office moduli yuklanmadi — '+(err.name or type(err).__name__)
            else:
                code=getattr(err,'hresult',None)
                reason='Office bilan ulanişda xato '+('0x%08X'%(code&0xffffffff) if isinstance(code,int) else type(err).__name__)
            self.status.put(('selection_error',reason if reason.endswith('Matn özgarmadi.') else reason+' Natijani tekşiriŋ.'))
        finally:
            cancelled.set()
            self.selecting=False

    def replace(self,owner,probe,serial,target,old,new,mark):
        enter = mark in ('\n','\t')
        finish=9 if mark=='\t' else 13
        saved = fresh = seq = None
        sent = False
        def valid():
            return (self.active and not self.locked and not self.stop.is_set() and serial==self.serial
                    and target==focus_id() and not any(down(k) for k in (17,18,91,92)))
        def emit(middle):
            nonlocal sent
            if not valid() or down(16) or self.selection_only or not self.allowed(target):
                return
            keys=tap(8)*(len(old)-prefix+(0 if enter else 1))+middle
            if enter:
                keys+=tap(finish)
            sent=True
            if not send(keys):
                self.status.put(('note','SendInput xatosi'))
            self.pending=False
        try:
            # Let the foreground thread receive the original delimiter.
            if not enter:
                time.sleep(0)
            for _ in range(25):
                if not down(16):
                    break
                time.sleep(.005)
            if down(16) or not valid():
                return
            probe.sites=self.sites
            checked=probe.inspect()
            if (not checked or checked[0]!=target or not self.supports(checked[1]) or
                    getattr(probe,'selection_only',False) or getattr(probe,'address',False)!=self.address or
                    not valid() or not self.allowed(target) or not self.ready or self.ready[1]!=checked[1]):
                return
            app=checked[1]
            prefix=unchanged_prefix(old,new,target)
            tail=new[prefix:]
            direct=unicode_keys(tail+('' if enter else mark))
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
                fresh = allocate(tail+('' if enter else mark))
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
                # Keep paste compatibility without polling the queue every 10 ms.
                self.wakeup.clear()
                if self.jobs.empty() and not self.stop.is_set():
                    self.wakeup.wait(.08)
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
            if not sent and enter and valid() and not self.selection_only and self.allowed(target) and not down(16):
                send(tap(finish))

    def close(self):
        self.stop.set()
        self.session_events.put('stop')
        self.refresh.set()
        self.active = False
        self.jobs.put(None)
        self.wakeup.set()
        if self.tid:
            PostThreadMessageW(self.tid,18,0,0)
        self.forget_input()
        deadline=time.monotonic()+2.5
        for thread in [*self.threads,self.retired,self.office_thread]:
            if thread and thread.ident is not None and thread is not threading.current_thread():
                thread.join(max(0,deadline-time.monotonic()))
                if thread.is_alive():self.note_skip('shutdown_timeout')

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
        base=Path(__file__).resolve().parent
        if base.name=='src':base=base.parent
        self.image=user.LoadImageW(None,str(base/'Uz.ico'),1,16,16,16)
        self.grey=user.LoadImageW(None,str(base/'Pause.ico'),1,16,16,16)
        self.icon=Icon(Icon.tip.offset+128,self.hwnd,1,7,0x8050,self.image or user.LoadIconW(None,32512),'UzSmartKeyboard  ·  Oçiş')
        self.setproc = user.SetWindowLongPtrW if C.sizeof(P)==8 else user.SetWindowLongW
        self.setproc.argtypes = [P,I,L]
        self.setproc.restype = L
        user.CallWindowProcW.argtypes = [L,P,U,C.c_size_t,L]
        user.CallWindowProcW.restype = L
        handler = C.WINFUNCTYPE(L,P,U,C.c_size_t,L)
        restart=user.RegisterWindowMessageW(C.c_wchar_p('TaskbarCreated'))
        @handler
        def window(hwnd,msg,w,l):
            if restart and msg==restart:
                self.ok=bool(self.shell(0,C.byref(self.icon)))
            if msg==0x8050:
                if l==514:
                    root.after_idle(self.show)
                elif l==517:
                    root.after_idle(self.popup)
                return 0
            return user.CallWindowProcW(self.previous,hwnd,msg,w,l)
        self.fn = window
        self.previous = self.setproc(self.hwnd,-4,C.cast(window,P).value)
        self.ok = bool(self.previous and self.shell(0,C.byref(self.icon)))

    def popup(self):
        if not hasattr(self,'menu'):
            return self.show()
        x,y=self.root.winfo_pointerxy()
        user.SetForegroundWindow.argtypes=[P]
        user.SetForegroundWindow(self.hwnd)
        try:
            self.menu.tk_popup(x,y)
        finally:
            self.menu.grab_release()

    def color(self,active,available=True):
        self.icon.icon=(self.image if active and available else self.grey) or self.icon.icon
        self.icon.tip='UzSmartKeyboard  ·  '+(('ON' if available else 'Tiklanmoqda') if active else 'OFF')
        if not self.ok or not self.shell(1,C.byref(self.icon)):
            self.ok=bool(self.previous and self.shell(0,C.byref(self.icon)))

    def show(self):
        if hasattr(self,'reveal'):
            return self.reveal()
        self.root.state('normal')
        self.root.deiconify()
        self.root.lift()

    def close(self):
        if self.ok:
            self.shell(2,C.byref(self.icon))
        if self.previous:
            self.setproc(self.hwnd,-4,self.previous)
        DestroyWindow(self.hwnd)
        user.DestroyIcon.argtypes=[P]
        user.DestroyIcon.restype=I
        for icon in {self.image,self.grey}:
            if icon:user.DestroyIcon(icon)

def gui():
    import tkinter as tk
    from tkinter import messagebox
    import winreg
    native()
    try:
        user.SetProcessDPIAware()
        C.windll.shell32.SetCurrentProcessExplicitAppUserModelID(C.c_wchar_p('UzSmartKeyboard.Desktop.3'))
    except Exception:
        pass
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
        try:
            if '--startup' in sys.argv:
                return
            if ack and wake:
                kernel.ResetEvent(ack)
                kernel.SetEvent(wake)
                if kernel.WaitForSingleObject(ack,12000)==0:
                    return
            C.windll.user32.MessageBoxW(None,
                'Avvalgi nusxa javob bermadi. Traydan UzSmartKeyboard ni yopiŋ yoki Task Manager orqali UzSmartKeyboard jarayonini tugatiŋ.',
                title,0x10030)
            return
        finally:
            for handle in (ack,wake,mutex):
                if handle:CloseHandle(handle)
    try:
        if not mutex or not wake or not ack:raise OSError('Windows sessiya obyektlarini yaratib bo‘lmadi.')
        from panel import start
        start(app,Keyboard,Engine,Tray,GROUPS,kernel,wake,ack,mutex,CloseHandle)
    finally:
        for handle in (ack,wake,mutex):
            if handle:CloseHandle(handle)

if __name__=='__main__':
    gui()
