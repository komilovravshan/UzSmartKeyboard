"""Evaluate lowercase alphabetic tokens in isolation. No surrounding words."""
import re,sys,hashlib
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,'src')
from smart_keyboard import Engine
from language import context
def extract(path):
 for line in Path(path).read_text(encoding='utf8').splitlines():
  if not line.split('\t')[0].isdigit():continue
  w=re.sub('[ʻ’‘ʼ`]',"'",line.split('\t')[1]).lower()
  if re.fullmatch("[a-z]+(?:'[a-z]*)*",w):yield w
def gold(t):
 return t.replace("o'",'ö').replace("g'",'ğ').replace('sh','ş').replace('ch','ç').replace('ng','ŋ')
def evaluate(e,words,drop,unique):
 pairs=Counter((re.sub("(?<=[og])'","",w) if drop else w,gold(w)) for w in words)
 n=Counter();errors=Counter();amb=defaultdict(set)
 for (x,y),num in pairs.items():
  z=context(e,x,'',chosen='')
  amb[x].add(y)
  count=1 if unique else num
  if y!=z:errors[(x,y,z)]+=count
  for group in ['all','target' if x!=y else 'plain']+(['restore'] if drop and any(c in y for c in 'öğ') else []):
   n[group]+=count;n[group+'ok']+=count*(y==z)
 print('drop',drop,'unique',unique,[(g,n[g+'ok'],n[g],round(100*n[g+'ok']/n[g],3)) for g in ('all','target','plain','restore') if n[g]], 'conflicts',sum(len(v)>1 for v in amb.values()))
 return errors
if __name__=='__main__':
 path=sys.argv[1]
 print(hashlib.sha256(Path(path).read_bytes()).hexdigest())
 e=Engine(sys.argv[2] if len(sys.argv)>2 else 'build/app/runtime/smart_uz_kb.db');e.ng=True;e.english=True
 words=list(extract(path))
 for drop in (False,True):
  errors=evaluate(e,words,drop,False)
  evaluate(e,words,drop,True)
  if '--errors' in sys.argv:print(' '.join(f'{x}/{y}/{z}:{num}' for (x,y,z),num in errors.most_common(60)))
