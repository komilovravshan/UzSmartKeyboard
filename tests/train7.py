"""Build compact unigram and conditional apostrophe decisions using training data only.
Input: normalized Latin Uzbek text, one sentence per line.
"""
import sys,re,collections,json,gzip
C=collections.Counter
freq=C();pairs=C();context=collections.defaultdict(C)
def flat(s):return s.replace("o'",'o').replace("g'",'g')
for line in open(sys.argv[1], encoding='utf8'):
 words=line.split()
 for t in words:
  if re.search("[og]'|sh|ch|ng",t):freq[t]+=1
  if 'o' in t or 'g' in t:pairs[flat(t),t]+=1
variants=collections.defaultdict(C)
for (w,t),n in pairs.items():variants[w][t]=n
choices={}
for w,counts in variants.items():
 best,n=counts.most_common(1)[0]
 if best!=w and n>=2 and n>=3*counts[w]:choices[w]=best
 if best==w and n>=8:choices[w]=w
for line in open(sys.argv[1],encoding='utf8'):
 hist=[]
 for v in line.split():
  w=flat(v)
  if len(variants.get(w,()))>1:
   for width in (1,2,3):
    if len(hist)>=width:context[' '.join(hist[-width:]+[w])][v]+=1
  hist.append(w)
ctx={}
for key,c in context.items():
 top,n=c.most_common(1)[0]
 if n>=2 and n/sum(c.values())>=.9:ctx[key]=top
common=[w for w,n in freq.items() if n>=5 and "'" not in w]
with gzip.GzipFile('data/weights7.gz','wb',mtime=0) as f:f.write(json.dumps([choices,ctx,common],sort_keys=True).encode())
print(len(choices),len(ctx),len(common))
