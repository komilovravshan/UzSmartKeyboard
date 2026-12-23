"""Download https://raw.githubusercontent.com/UniversalDependencies/UD_Uzbek-UT/master/uz_ut-ud-test.conllu separately. Mechanical pair reference, no manual labels."""
from pathlib import Path
import re,collections,sys,hashlib
sys.path.insert(0,'src')
from smart_keyboard import Engine
from language import context
e=Engine('build/app/runtime/smart_uz_kb.db');e.ng=True;e.english=True
path=Path(sys.argv[1])
print(hashlib.sha256(path.read_bytes()).hexdigest())
lines=path.read_text(encoding='utf8').strip().split('\n\n')
for explicit in (True,False):
 n=collections.Counter();errors=collections.Counter()
 for idx,para in enumerate(lines):
  if sys.argv[2]!='all' and (idx%3==0)!=(sys.argv[2]=='hold'):continue
  a=[];b=[]
  for l in para.splitlines():
   if not l or not l.split('\t')[0].isdigit():continue
   w=re.sub('[ʻ’‘ʼ`]',"'",l.split('\t')[1]).lower()
   if not re.fullmatch("[a-z]+(?:'[a-z]*)*",w):
    a=[];b=[];continue
   expected=w.replace("o'",'ö').replace("g'",'ğ').replace('sh','ş').replace('ch','ç').replace('ng','ŋ')
   raw=w if explicit else re.sub("(?<=[og])'","",w)
   out=context(e,raw,' '.join(a[-3:]),chosen=' '.join(b[-2:]))
   a.append(raw);b.append(out)
   if expected!=out:errors[raw,expected,out]+=1
   for cat in ('all',('target' if expected!=raw else 'plain')):
    n[cat]+=1;n[cat+'ok']+=expected==out
 print('explicit',explicit,[(i,n[i+'ok'],n[i],round(100*n[i+'ok']/n[i],3)) for i in ('all','target','plain')])
 if sys.argv[2]=='dev':print(errors.most_common(22))
