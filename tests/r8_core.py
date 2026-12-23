"""R8 offline regression. Run from project root."""
import sys
sys.path.insert(0,'src')
from smart_keyboard import Engine
from language import context,converted
e=Engine('build/app/runtime/smart_uz_kb.db')
e.ng=e.english=e.ken_enabled=True
print('native KenLM 3:',bool(e.live3))
for prev in ['chiroqlar','çiroğim','telefonim','ekranlarimiz','kompyuterim ham','çiroqlar birdan','telefoningiz','chirog\'imiz','chirog\'i','lampasi']:
    got=context(e,'ochdi',prev,chosen=prev)
    assert got=='öçdi',(prev,got)
for prev in ['eshiklarni','derazalarni','oynani','telefonni','chiroq qutini','ekranda','chiroqlarning']:
    got=context(e,'ochdi',prev,chosen=prev)
    assert got=='oçdi',(prev,got)
for raw,want in [('Shoshilinch','Şoşilinç'),("o'qituvchilarning",'öqituvçilarniŋ'),('oshxona','oşxona'),('shag','şag'),('ishoq','ishoq'),('girt','ğirt'),('qogoz','qoğoz'),('shchngxyz','şçŋxyz')]:
    assert context(e,raw)==want,(raw,context(e,raw))
assert converted('çiroqlar. ochdi',e)[0]=='çiroqlar. oçdi'
e.auto_restore=False
assert context(e,'ochdi','chiroqlar')=='oçdi'
e.auto_restore=True
e.english=False
for w in ['shop','chat','shell','share','short','English','shopping','working','push']:
    assert context(e,w)==w,(w,context(e,w))
print('R8 context and language checks passed')
from language import changes
text='salom '*499+'chiroqlar ochdi'
checks=[]
edits=list(changes(text,e,checkpoint=lambda:checks.append(1)))
for i,j,v in reversed(edits):text=text[:i]+v+text[j:]
assert text.endswith('çiroqlar öçdi') and len(checks)==2
print('Context retained at 500/501 boundary')
