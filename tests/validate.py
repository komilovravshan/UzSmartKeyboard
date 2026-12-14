import sys,time,queue,threading
sys.path.insert(0,'src')
import smart_keyboard as k
from types import SimpleNamespace
b=k.Keyboard.__new__(k.Keyboard)
b.engine=k.Engine('build/app/runtime/smart_uz_kb.db')
b.stop=threading.Event()
b.active=True
b.serial=0
b.target=None
b.jobs=queue.Queue()
b.status=queue.Queue()
b.word=''
b.pending=False
k.focus_id=lambda:(1,2)
k.GetKeyState=lambda _:0
k.down=lambda _:False
k.send=lambda _: (_ for _ in ()).throw(AssertionError('Unexpected send'))
for name in 'python.exe pythonw.exe idle.exe code.exe code-insiders.exe pycharm64.exe pycharm.exe cmd.exe powershell.exe windowsterminal.exe devenv.exe sublime_text.exe cursor.exe notepad++.exe unknown.exe'.split():
 assert not k.permitted(name,'Editor') and not b.supports(name)
 b.ready=((1,2),name,time.monotonic())
 for c in 'SHAHAR ':
  assert not b.key(ord(c),False)
 assert b.jobs.empty() and b.word in ('','#')
for name in 'chrome.exe msedge.exe firefox.exe brave.exe opera.exe'.split():
 for title in ['Python darsi - YouTube - Google Chrome','YouTube','Telegram Web','Google Docs','YouTube Studio']:
  assert k.permitted(name,title),title
 for title in ['main.py - Visual Studio Code','Colab','test.ipynb','GitHub','DevTools - YouTube','JupyterLab','Replit','CodePen','JSFiddle','Python editor','']:
  assert not k.permitted(name,title),title
 for cls in ['monaco-editor','CodeMirror','cm-content','ace_text-input','omnibox','xterm']:
  assert not k.permitted(name,'web',cls)
for name in 'winword.exe excel.exe powerpnt.exe outlook.exe onenote.exe telegram.exe'.split():
 assert k.permitted(name,'Document')
assert not k.permitted('excel.exe','Microsoft Visual Basic for Applications')
b.groups={'Telegram'}
assert not b.supports('chrome.exe') and b.supports('telegram.exe')
b.groups=frozenset(k.GROUPS)
b.ready=((1,2),'chrome.exe',time.monotonic())
b.replace(None,SimpleNamespace(inspect=lambda:((1,2),'python.exe')),b.serial,(1,2),'shahar','şahar',' ')
print('Scope and focus tests passed')
