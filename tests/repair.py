"""R7.1 regression checks. Simulated Windows interfaces, actual local model."""
import time,runpy,threading
from unittest.mock import Mock,patch
a=runpy.run_path('tests/fixes91.py')
k,b,e,f,context,sel=[a[x] for x in ('k','b','e','f','context','selection')]
for enabled in (True,False):
    e.ken_enabled=enabled
    for word,expected in [('Girt','Ğirt'),('girt','ğirt'),('GIRT','ĞIRT')]:
        assert context(e,word)==expected
        assert e.convert(word)==expected
    e.disabled=frozenset(("g'",))
    assert context(e,'Girt','bu')=='Girt'
    e.disabled=frozenset()
    e.auto_restore=False
    assert context(e,'girt')=='girt'
    e.auto_restore=True
e.ken_enabled=True
b.mode='Auto'
b.double_space=True
b.capitalize=True
b.refresh=threading.Event()
b.waited=None
class Response:
    def clear(self):pass
    def wait(self,timeout):
        assert timeout<=.012 and b.refresh.is_set()
        b.ready=((1,2),app,time.monotonic())
b.checked=Response()
out=a['a']['out']
def replay(raw,delay_at):
    b.reset();out.clear()
    for i,c in enumerate(raw):
        b.ready=((1,2),app,time.monotonic()-(.46 if i==delay_at else 0))
        vk=ord(c.upper())
        if not b.key(vk,False):out.append(c)
        b.key(vk,True)
    return ''.join(out)
for app in ('winword.exe','powerpnt.exe','chrome.exe'):
    for i in range(20):
        assert replay('shahar choy mashina ',i)=='şahar çoy maşina '
    assert replay('shahar  choy ',7)=='şahar. Çoy '
    assert replay('shahar ravshan senku bodring chirchiq ch sh ng ',4)=='şahar ravşan senku bodriŋ çirçiq ç ş ŋ '
app='powerpnt.exe'
b.ready=((1,2),app,time.monotonic()-.46)
with patch.object(k,'down',side_effect=lambda v:v in (17,18)):
    assert b.key(82,False) and b.jobs.get_nowait()[2]==app
b.key(82,True)
b.selecting=False
b.checked=threading.Event()
assert replay('shahar choy mashina ',8)=='şahar choy maşina '
assert b.skips['stale']>0
b.selection_only=True
b.field_status='slide_unavailable'
assert replay('shahar ',1)=='shahar '
assert b.skips['slide_unavailable']>0
b.selection_only=False
print('Case, apostrophe switch, stale focus refresh, timeout, diagnostics, double space, PowerPoint shortcut OK')
for title in ('YouTube - Google Chrome','HEMIS | Student'):
    assert k.permitted('chrome.exe',title)
    with patch.object(k,'editable_pattern',return_value=None),patch.object(k,'aria_editor',return_value=True):
        assert a['inspect']('chrome.exe',50025,'editor')[0]
        assert not a['inspect']('chrome.exe',50025,'editor',protected=1)[0]
        assert not a['inspect']('chrome.exe',50025,'monaco-editor')[0]
    with patch.object(k,'editable_pattern',return_value=False),patch.object(k,'aria_editor',return_value=True):
        assert not a['inspect']('chrome.exe',50025,'editor')[0]
with patch.object(sel,'office_pane',return_value=2):
    assert a['inspect']('powerpnt.exe',50007,'paneClassDC')[0]
    assert not a['inspect']('powerpnt.exe',50007,'paneClassDC',protected=1)[0]
print('UIA role fallback, explicit readonly rejection, hidden editor and protected pane checks OK')
o=runpy.run_path('tests/office_v4.py')
D=o['D']
slide=o['Slide'](Value2='Shahar Ravshan senku bodring chirchiq ch sh ng')
shape=D(HasTextFrame=-1,TextFrame=D(HasText=-1,TextRange=slide))
shapes=D(Count=1,Item=lambda i:shape)
ppt=D(ActiveWindow=D(Selection=D(Type=2,ShapeRange=shapes)),StartNewUndoEntry=lambda:None)
assert sel.slides(ppt,e,lambda:None)>0
assert slide.Text=='Şahar Ravşan senku bodriŋ çirçiq ç ş ŋ',slide.Text
shapes.Count=2
try:sel.slides(ppt,e,lambda:None)
except sel.Cancelled:pass
else:raise AssertionError('multiple shapes')
print('PowerPoint single text shape and multiple-selection guard passed')
