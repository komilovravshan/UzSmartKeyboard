from collections import Counter,defaultdict
import gzip,json
freq=Counter()
for s in open('bigtrain.v2'):
 freq.update(s.split())
def flat(x):return x.replace("o'",'o').replace("g'",'g')
forms=defaultdict(dict)
for x,n in freq.items():
 if "'" in x and n>=3 and "'" not in flat(x):forms[flat(x)][x]=n
main={};amb=set()
for x,d in forms.items():
 d[x]=freq[x]
 top=max(d,key=d.get)
 if top!=x and d[top]>=.99*sum(d.values()) and len(x)>=4:main[x]=top
 if sum(d.values())>=40 and sorted(d.values())[-2]>=4:amb.add(x)
pairs=defaultdict(Counter)
for line in open('bigtrain.v2'):
 last=''
 for w in line.split():
  if len(w)<18 and ('o' in w or 'g' in w):
   x=flat(w)
   if x in amb and last:pairs[flat(last)+' '+x][w]+=1
  last=w
context={}
for k,d in pairs.items():
 w,c=d.most_common(1)[0]
 if c>=4 and c>=.97*sum(d.values()):context[k]=w
print(len(main),len(context))
with gzip.open('roots.gz','wt') as f:json.dump([main,context],f)
