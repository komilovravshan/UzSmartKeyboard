"""Release-specific checks with synthetic input only."""
import runpy,sys,ast
from pathlib import Path
from unittest.mock import patch,Mock
a=runpy.run_path('tests/r8_space.py')
b=a['b'];e=b.engine;replay=a['replay'];k=sys.modules['smart_keyboard']
from language import context,converted
from live3 import Live3
for prev,want in [('dastur','öçib'),('ilova ikki daqiqadan keyin ham','öçib'),('kompyuter bir zumda yana ham','öçib'),('dasturni','oçib'),('dastur eshikni yana','oçib'),('faylni','oçib'),('','oçib')]:
    got=context(e,'ochib',prev)
    assert got==want,(prev,got)
assert context(e,'OCHIB','dastur')=='ÖÇIB'
assert context(e,'oçib','dastur')=='öçib'
assert context(e,'ochib','dastur yana bir zumda ham yana')=='oçib'
assert context(e,'öçib','eshikni')=='öçib'
assert converted('dastur. ochib',e)[0].endswith('oçib')
replay('dastur ikki daqiqadan keyin ham ochib ','dastur ikki daqiqadan keyin ham öçib ')
with patch.object(k,'at_empty_start',return_value=True):
    replay('shahar choy ','Şahar çoy ')
replay('shahar\rchoy ','şahar\rÇoy ')
replay('shahar  \b\b  choy  yangi ','şahar. Çoy. Yaŋi ')
before=b.reviews
replay('shahar choy. ','şahar çoy. ')
assert b.reviews>before
m=Live3.__new__(Live3);m.ptr=3;m.long_ptr=5
m._score=Mock(side_effect=[[(0,4,'a'),(-2,3,'b')],[(0,2,'a'),(-2,1,'b')],[(0,3,'b'),(-1,2,'a')]])
assert m.score(['x']*4,['a','b'])[0][2]=='a'
assert m.score(['x']*4,['a','b'])[0][2]=='b'
assert [c.args[0] for c in m._score.call_args_list]==[5,5,3]
for file in Path('src').glob('*.py*'):
    if file.is_file():ast.parse(file.read_text(),feature_version=(3,8))
print('Five-word context, case, replay, review, simulated hybrid fallback, Python 3.8 syntax OK')
from types import SimpleNamespace as N
import selection as sel
class Missing(Exception):hresult=0x80020003
with patch.object(sel,'get',side_effect=Missing):
    assert sel.member(None,'TextRange',lambda:123)==123
with patch.object(sel,'get',side_effect=PermissionError):
    try:sel.member(None,'TextRange',lambda:123)
    except PermissionError:pass
    else:raise AssertionError
with patch.dict(sys.modules,{'winreg':Mock()}):
    import panel
    for night in (True,False):
        canvas=Mock()
        p=Mock(canvas=canvas,scale=lambda x:x,position=1,over=None,clicked=None,
               icons={'track1_':1,'thumb0_':2},kb=b,engine=e,p={'night':night},c=panel.DARK if night else panel.COLOR)
        panel.Panel.draw(p)
        assert canvas.create_text.call_count>=15
        assert bool(canvas.create_polygon.called)==night
print('PPT fallback, access error guard and both theme draw paths OK (mock canvas)')
