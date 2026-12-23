from collections import Counter,defaultdict
import pickle,os
from itertools import chain
def lines():
 return chain(open('bigtrain.v2'),open('extra'))
def flat(w):return w.replace("o'",'o').replace("g'",'g')
if not os.path.isfile('counts99'):
 c=Counter()
 for s in lines():c.update(s.split())
 pickle.dump(c,open('counts99','wb'))
else:c=pickle.load(open('counts99','rb'))
v=defaultdict(dict)
for w,n in c.items():
 if "'" in w:
  x=flat(w)
  if "'" not in x:v[x][w]=n
amb=set()
for x,d in v.items():
 if c[x]:d[x]=c[x]
 if len(d)>1 and sum(d.values())>=15 and sorted(d.values())[-2]>=2:amb.add(x)
print(len(c),len(v),len(amb),flush=True)
pairs=Counter()
for s in lines():
 a=s.split()
 for i,w in enumerate(a):
  if 'o' not in w and 'g' not in w:continue
  x=flat(w) if "'" in w else w
  if x not in amb:continue
  p=a[i-1].replace("'","") if i else '#'
  pairs[(p,w)]+=1
  if len(p)>4:pairs[('~'+p[-3:],w)]+=1
  if i>1:pairs[('^'+a[i-2].replace("'",""),w)]+=1
  if i+1<len(a):pairs[('>'+a[i+1].replace("'",""),w)]+=1
pickle.dump((dict(v),pairs),open('raw99','wb'))
