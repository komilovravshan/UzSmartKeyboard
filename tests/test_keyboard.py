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
board.jobs=queue.Queue()
board.status=queue.Queue()
board.f9=False
board.serial=0
board.active=True
board.target=None
board.ready=((1,2),"chrome.exe",k.time.monotonic())
board.word=''
k.GetKeyState=lambda vk:0
k.focus_id=lambda:(1,2)
for vk,mark,shift in [(32,' ',0),(190,'.',0),(188,',',0),(186,';',0),(186,':',1),(191,'?',1),(49,'!',1),(13,chr(10),0)]:
    board.pending=False
    k.down=lambda n:False
    for c in 'SHAHAR':
        board.key(ord(c),False)
    k.down=lambda n:shift and n==16
    assert board.key(vk,False)==(vk==13)
    assert board.jobs.get_nowait()[2:]==('shahar','şahar',mark)
print('Delimiter checks: 8')
assert board.key(120,False) is False and board.active
board.toggle()
assert not board.active
board.toggle()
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
assert board.key(119,False)
board.replace(1,probe,*board.jobs.get_nowait())
assert events.pop()==k.tap(8)*6+k.unicode_keys('shahar ')
board.replace(1,probe,board.serial,(1,2),'tog','toğ','\n')
assert events.pop()==k.tap(8)*3+k.unicode_keys('toğ')+k.tap(13)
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
    assert events.pop()==k.tap(8)*4+[(17,0)]+k.tap(86)+[(17,2)]
    assert clips==['toğ ','original']
engine.ng=True
assert engine.convert('yangi')=='yaŋi'
engine.custom={'bosh':'boş'}
assert engine.convert('BOSH')=='BOŞ'
print('Unicode, F8 undo, Enter, focus, block, unknown field, Telegram/Word clipboard simulation, ng and custom words passed')
