"""Mocked key dispatch and Windows capability checks. Run from the project root."""
import runpy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
a=runpy.run_path('tests/rapid.py')
b,e,k,f=[a[x] for x in ('b','engine','k','type_fast')]
import selection, tsf9
from language import context
expected=['şoşilinç uçraşuv boşlanişidan oldin','özbekistonniŋ qişloqlaridagi özgarişlar',
'qönğiroq qilişayotgan öquvçilarniŋ şoşilişi','tuşunmovçiliklarni özgartirişga uriniş',
'çiroq öçdi eşikni oçdi','öşa qöyadigan sözimiz bölmaydimi']
lines=Path('tests/phrases91.txt').read_text(encoding='utf8').splitlines()
assert len(lines)==len(expected)
b.double_space=True
b.capitalize=False
for app in ('chrome.exe','whatsapp.exe','powerpnt.exe','telegram.exe','ayugram.exe','winword.exe'):
    for mode in ('Auto','Ctrl+V'):
        b.mode=mode
        for line,ans in zip(lines,expected):f(line+' ',ans+' ',app)
        f('yaxshi\r','yaxşi\r',app)
        f('shahar  choy ','şahar. çoy ',app)
print('6 sentences, 6 simulated clients, 2 modes, Enter and double space OK')
b.address=True
b.mode='Auto'
f('shahar choy\r','shahar choy\r','chrome.exe')
f('shahar\r','shahar\r','chrome.exe')
f('shahar.uz\r','shahar.uz\r','chrome.exe')
b.address=False
assert k.field_mode('chrome.exe',50004,['OmniboxViewViews'])=='address'
for name in ['password','monaco-editor','cardnumber']:
    assert not k.field_mode('chrome.exe',50004,[name]),name
assert k.alternate_editor('whatsapp.exe',50025,lambda:True)
assert not k.alternate_editor('whatsapp.exe',50025,lambda:False)
assert not k.alternate_editor('python.exe',50025,lambda:True)
n=e.live3.calls
e.ken_enabled=False
context(e,'tola','ehtiyojlarini')
assert e.live3.calls==n
e.ken_enabled=True
context(e,'tola','ehtiyojlarini')
assert e.live3.calls>n
with patch.object(selection,'handle',return_value='paneclassdc'):
    assert selection.office_pane('PowerPoint',(1,2))==2
def fail(enable,stage):
    stage._obj.value=7
    return -2147467259
with patch.object(tsf9.c,'WinDLL',return_value=SimpleNamespace(ConfigureProfileEx=fail),create=True):
    try:tsf9.configure(True)
    except OSError as exc:assert '07 · RegisterProfile · 0x80004005' in str(exc)
    else:raise AssertionError('Missing TSF error')
print('Address, field restrictions, model on/off, Office pane and TSF error stage OK')

# Exercise the inspector itself using property-only UI Automation doubles.
from unittest.mock import Mock
import ctypes as c
def inspect(app,kind,label,protected=0,editable=True,slide='text',focused=1):
    obj=k.Inspector.__new__(k.Inspector)
    obj.obj=1
    buf=c.create_unicode_buffer(label)
    props={8:2,21:kind,35:protected,26:focused,28:1,30:c.addressof(buf),29:0}
    def method(element,slot,*types):
        def invoke(ptr,*args):
            if slot==2:return 0
            if slot==16:
                if args[0]!=10002:return -1
                value=3
            elif slot==5:value=int(not editable)
            else:value=props[slot]
            args[-1]._obj.value=value
            return 0
        return invoke
    api=Mock()
    api.GetAncestor.return_value=None
    with patch.object(c,'windll',create=True,new=Mock()),patch.object(k,'method',method),patch.object(k,'GetClassNameW',return_value=1,create=True),patch.object(k,'foreground_program',return_value=app),patch.object(c,'WinDLL',return_value=api,create=True),patch.object(selection,'slide_state',return_value=slide):
        result=obj.inspect()
    return result,obj
for app,kind,label in [('chrome.exe',50003,'search'),('chrome.exe',50025,'contenteditable'),('whatsapp.exe',50033,'message')]:
    assert inspect(app,kind,label)[0]
    assert not inspect(app,kind,label,protected=1)[0]
    assert not inspect(app,kind,label,editable=False)[0]
assert inspect('chrome.exe',50004,'OmniboxViewViews')[1].address
assert not inspect('chrome.exe',50004,'monaco-editor')[0]
for state in ('text','shape','unavailable'):
    ok,probe=inspect('powerpnt.exe',50030,'paneClassDC',slide=state)
    assert ok and probe.selection_only==(state!='text')
print('Simulated UIA inspector, writable fields, passwords, code and slide state passed')
