import sys,collections
sys.path.insert(0,'src')
from smart_keyboard import Engine
from language import context
e=Engine('build/app/runtime/smart_uz_kb.db')
e.ng=True
def translit(w):
 for a,b in [("o'",'ö'),("g'",'ğ'),('sh','ş'),('ch','ç'),('ng','ŋ')]:w=w.replace(a,b)
 return w
counts=collections.Counter()
errors=collections.Counter()
for path in sys.argv[1:]:
 for line in open(path,encoding='utf8'):
  h=[];c=[]
  for t in line.split():
   w=t.replace("o'",'o').replace("g'",'g')
   gold=translit(t)
   pred=context(e,w,' '.join(h[-3:]),chosen=' '.join(c[-2:]))
   h.append(w);c.append(pred)
   for letter in ['all','targets' if w!=gold else 'plain']+[x for x in 'şçŋöğ' if x in gold]:
    counts[letter]+=1
    errors[letter]+=int(pred!=gold)
for k,n in counts.items():print(k,n,n-errors[k],errors[k],round(100*(1-errors[k]/n),3))
print('KenLM calls',e.live3.calls);assert e.live3.calls>0
