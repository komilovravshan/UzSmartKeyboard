import sys
sys.path.insert(0,'src')
import smart_keyboard as k
import sqlite3, queue
from unittest.mock import patch
engine=k.Engine('build/app/runtime/smart_uz_kb.db')
expected=dict(zip("ishoq ashob mashhur oshxona ishxona ordak ozbek galaba tog qogoz ordaklarimizga shahar chiroyli o'zbekiston g'alaba shavkat ozbekiston chat short push share shop shell shopping chatgpt ot oq ol".split(),
"ishoq ashob maşhur oşxona işxona ördak özbek ğalaba toğ qoğoz ördaklarimizga şahar çiroyli özbekiston ğalaba şavkat özbekiston chat short push share shop shell shopping chatgpt ot oq ol".split()))
checks=0
for old,new in expected.items():
    for style in (str.lower,str.capitalize,str.upper):
        result=engine.convert(style(old))
        assert result==style(new),(old,result,style(new))
        checks+=1
print('Case checks:',checks)
for word in engine.restore:
    engine.convert(word)
print('Restoration scan:',len(engine.restore))
board=k.Keyboard.__new__(k.Keyboard)
board.engine=engine
board.compact=False # exercise original full-tail compatibility mode
board.wakeup=k.threading.Event()
k.GetWindowThreadProcessId=lambda *args:1
k.GetKeyboardLayout=lambda tid:0x409
board.jobs=queue.Queue()
board.status=queue.Queue()
board.f9=False
board.serial=0
board.active=True
board.target=None
board.ready=((1,2),"chrome.exe",k.time.monotonic())
board.word=''
batches=[]
def fake_batch(seq):
    batches.append(seq)
    return len(seq)
k.count_sent=fake_batch
k.GetKeyState=lambda vk:0
k.focus_id=lambda:(1,2)
for vk,mark,shift in [(32,' ',0),(190,'.',0),(188,',',0),(186,';',0),(186,':',1),(191,'?',1),(49,'!',1),(13,chr(10),0),(9,chr(9),0),(191,'/',0),(221,']',0),(48,')',1),(189,'-',0),(222,chr(34),1)]:
    board.pending=False
    board.reset()
    k.down=lambda n:False
    for c in 'SHAHAR':
        board.key(ord(c),False)
    k.down=lambda n:shift and n==16
    if mark in ('/','-'):
        assert not board.key(vk,False) and not batches
        continue
    if mark=='.':
        assert not board.key(vk,False) and not batches
        assert board.key(32,False)
        assert batches.pop()==k.tap(8)*7+k.unicode_keys('şahar.')+k.tap(32)
        continue
    assert board.key(vk,False)
    assert board.jobs.empty()
    end=k.tap(vk) if vk in (9,13,32) else k.unicode_keys(mark)
    assert batches.pop()==k.tap(8)*6+k.unicode_keys('şahar')+end
print('Delimiter checks: 14')
assert board.key(120,False) is False and board.active
board.toggle()
assert not board.active
board.toggle()
board.ready=((1,2),"chrome.exe",k.time.monotonic())
assert board.active
print('Toggle and F9 pass-through OK')
import time,threading
from types import SimpleNamespace
board.stop=threading.Event()
app='chrome.exe'
probe=SimpleNamespace(inspect=lambda:((1,2),app))
k.down=lambda n:False
events=[]
k.send=lambda seq:events.append(seq) or True
board.pending=False
board.replace(1,probe,board.serial,(1,2),'shahar','şahar',' ')
assert events.pop()==k.tap(8)*7+k.unicode_keys('şahar ')
assert board.shortcuts=="RKS"
k.down=lambda n:n in (17,18)
board.ready=((1,2),"winword.exe",k.time.monotonic())
assert not board.key(85,False)
assert board.key(82,False)
board.key(82,True)
assert board.jobs.get_nowait()==(board.serial,(1,2),'winword.exe')
board.selecting=False
board.ready=((1,2),"chrome.exe",k.time.monotonic())
k.down=lambda n:False
board.replace(1,probe,board.serial,(1,2),'tog','toğ','\n')
assert events.pop()==k.tap(8)*1+k.unicode_keys('ğ')+k.tap(13)
board.replace(1,probe,board.serial,(1,3),'tog','toğ',' ')
assert not events
board.blocked={'chrome.exe'}
board.replace(1,probe,board.serial,(1,2),'tog','toğ',' ')
assert not events
board.blocked=set()
board.ready=None
board.key(65,False)
assert board.word in ('','#')
for app in ('telegram.exe','winword.exe'):
    board.ready=((1,2),app,time.monotonic())
    clips=[]
    k.OpenClipboard=lambda owner:True
    k.CloseClipboard=lambda:True
    k.GetClipboardSequenceNumber=lambda:123
    k.snapshot=lambda:'original'
    k.allocate=lambda text:text
    k.replace_clip=lambda text:clips.append(text) or True
    board.replace(1,probe,board.serial,(1,2),'tog','toğ',' ')
    assert events.pop()==k.tap(8)*2+[(17,0)]+k.tap(86)+[(17,2)]
    assert clips==['ğ ','original']
engine.ng=True
assert engine.convert('yangi')=='yaŋi'
engine.custom={'bosh':'boş'}
assert engine.convert('BOSH')=='BOŞ'
print('Unicode, Ctrl+Alt+R, Enter, focus, block, unknown field, Telegram/Word clipboard simulation, ng and custom words passed')

# Type a second word while the previous edit is still being checked.
app='chrome.exe'
board.mode='Auto'
board.ready=((1,2),app,time.monotonic())
board.reset()
board.pending=False
for c in 'SHAHAR CHIROYLI ':
    assert board.key(ord(c),False)==(c==' ')
assert batches==[k.tap(8)*6+k.unicode_keys('şahar')+k.tap(32),k.tap(8)*8+k.unicode_keys('çiroyli')+k.tap(32)]
batches.clear()
assert board.jobs.empty()
board.mode='Ctrl+V'
for c in 'SHAHAR CHIROYLI ':board.key(ord(c),False)
first,second=board.jobs.get_nowait(),board.jobs.get_nowait()
board.replace(1,probe,*first)
assert not events
board.mode='Auto'
board.replace(1,probe,*second)
assert events.pop()==k.tap(8)*9+k.unicode_keys('çiroyli ')
assert k.unchanged_prefix('mashhur','maşhur',(1,2))==2
k.GetKeyboardLayout=lambda tid:0x419
assert k.unchanged_prefix('mashhur','maşhur',(1,2))==0
k.GetKeyboardLayout=lambda tid:0x409
print('Fast consecutive words, stale jobs and layout checks passed')

engine.custom={}
for x,y in [('ogil','öğil'),('kongil','köŋil'),('YANGI','YAŊI'),('shopping','shopping')]:
    assert engine.convert(x)==y,(x,engine.convert(x))
engine.english=True
for x,y in [('chat','chat'),('shop','şop'),('share','şare'),('shell','shell')]:
    assert engine.convert(x)==y
assert not k.permitted('chrome.exe','Login')
assert not k.permitted('chrome.exe','Store','cardNumber')
print('3.0 conversion and restricted fields passed')

engine.english=False
engine.ng=True
for word in engine.restore:
    engine.convert(word)
for a,b in [('qongiroq','qönğiroq'),("qo'ng'iroq",'qönğiroq'),('QONGIROQ','QÖNĞIROQ'),('yangi','yaŋi'),("yomg'ir",'yomğir')]:
    assert engine.convert(a)==b,(a,engine.convert(a))
db=sqlite3.connect(engine.path.as_uri()+'?mode=ro',uri=True)
for table,entries,cond in [('uz_words',engine.uz,"instr(word,char(39))=0 AND (instr(word,'g') OR instr(word,'o'))"),
                           ('en_words',engine.en,"instr(word,'sh') OR instr(word,'ch') OR instr(word,'ng') OR instr(word,'o') OR instr(word,'g')")]:
    count=0
    for word, in db.execute('select word from '+table+' where '+cond):
        assert word in entries,word
        count+=1
    if isinstance(entries,k.WordIndex):
        assert sum(x.count(chr(10))-1 for x in entries.buckets.values())==count
    print('Full index comparison',table,count)
db.close()
print('ng and apostrophe overlap OK')
board.pending=False
board.ready=((1,2),'chrome.exe',k.time.monotonic())
board.reset()
for vk in [83,72,65,65,8,72,65,82,32]:board.key(vk,False)
assert batches.pop()==k.tap(8)*6+k.unicode_keys('şahar')+k.tap(32)
for vk in (37,38,39,40,46):
    board.reset()
    for n in (83,72,vk,65,82,32):board.key(n,False)
    assert board.jobs.empty()
board.active=False
for vk in [83,72,65,72,65,82,32]:assert not board.key(vk,False)
k.down=lambda n:n in (17,18)
assert not board.key(ord('R'),False)
assert board.jobs.empty()
print('Cursor, Delete, Backspace and OFF passed')

board.active=True
board.ready=((1,2),'chrome.exe',k.time.monotonic())
k.down=lambda n:False
for pending,mode in [(True,'Auto'),(False,'Ctrl+V')]:
    board.pending=pending
    board.mode=mode
    board.reset()
    for c in 'SHAHAR':board.key(ord(c),False)
    eaten=board.key(13,False)
    assert board.jobs.empty()
    if pending:assert not eaten and not batches
    else:assert eaten and batches.pop()==k.tap(8)*6+k.unicode_keys('şahar')+k.tap(13)
print('Busy Enter passthrough and immediate paste-mode Enter passed')
