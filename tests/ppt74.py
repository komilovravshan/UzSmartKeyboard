"""Replays R7.3 diagnostics with synthetic handles, no user content."""
import runpy,ctypes as C,sys
from unittest.mock import patch,Mock
from types import SimpleNamespace as Obj
a=runpy.run_path('tests/fixes91.py')
k,sel,inspect=a['k'],a['selection'],a['inspect']
def title(obj,key):
    if key.lower()=='hwnd':raise OSError(0x80020003)
    return getattr(obj,key)
def parent(hwnd,mode):
    return {2:3,3:1}.get(hwnd)
classes={1:'pptframeclass',3:'mdiclient',2:'mdiclass'}
with patch.object(C,'windll',new=Mock(),create=True),patch.object(sel,'handle',side_effect=classes.get),patch.object(sel,'ancestor',side_effect=parent):
    assert sel.mdi_pane((1,2))==2
    assert sel.mdi_pane((4,2)) is None
    for state in ('text','shape','unavailable'):
        r,b=inspect('powerpnt.exe',50033,'mdiclass',focused=0,slide=state)
        assert r and b.selection_only==(state!='text')
        assert not inspect('powerpnt.exe',50033,'mdiclass',focused=0,protected=1,slide=state)[0]
    win=Obj(Active=-1,Caption='Sample',Presentation=Obj(Name='Sample.pptx'))
    with patch.object(sel,'get',side_effect=title),patch.object(sel,'call',side_effect=OSError),patch.object(sel,'unique_frame_title',return_value='Sample - PowerPoint') as frame:
        assert sel.office_matches(None,win,'PowerPoint',(1,2))
        for label in ('Sample2 - PowerPoint','','another.pptx - PowerPoint'):
            frame.return_value=label
            assert not sel.office_matches(None,win,'PowerPoint',(1,2))
        frame.return_value='Sample - PowerPoint'
        win.Active=0
        assert not sel.office_matches(None,win,'PowerPoint',(1,2))
print('MDI and UIA 50033 no-focus replay, password, shape, ambiguous window and inactive guards passed')
from language import context
e=a['e'];e.auto_restore=True;e.disabled=frozenset()
assert context(e,"yo'l")=='yöl'
assert context(e,"yo'llar")=='yöllar'
assert context(e,'yoq','imkoni')=='yöq'
assert context(e,'yoq','chiroqni')=='yoq'
assert context(e,'yoq')=='yöq'
assert context(e,'qol','unga','uzatdi')=='qöl'
print('Restoration examples OK')
