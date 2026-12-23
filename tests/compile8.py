"""Compile confident KenLM 3-gram choices for a fixed candidate set.
Run from project root with the KenLM scoring utility and trained 3-gram ARPA.
Use one line per query: history | candidate1 candidate2 ...
"""
import collections,gzip,json,sys,subprocess,hashlib
from pathlib import Path
def flat(t):return t.replace("o'",'o').replace("g'",'g')
def main(scorer,arpa):
 groups=collections.defaultdict(set)
 pairs=set(); triples=set()
 order=0
 with open(arpa,encoding='utf8') as f:
  for line in f:
   if line.startswith('\\'):
    if '-grams' in line:order=int(line[1])
    continue
   if not line.strip() or not order:continue
   words=line.split('\t')[1].strip().split()
   key=flat(words[-1])
   if order==1:groups[key].add(words[0]);continue
   if len(groups.get(key,()))<2:continue
   if order==2:pairs.add((words[0],key))
   if order==3:triples.add((words[0],words[1],key))
 p=subprocess.Popen([scorer,arpa],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 assert p.stdout.readline().strip()==b'ready'
 out=[]
 for batch in [pairs,triples]:
  choices={}
  for ctx in sorted(batch):
   key=ctx[-1];opts=sorted(groups[key])
   # A short history begins with <s> in KenLM. Pad one-word contexts
   # with <unk> to isolate pure bigram decisions.
   h=list(ctx[:-1])
   if len(h)==1 and h!=['<s>']:h.insert(0,'<unk>')
   p.stdin.write((' '.join(h)+' | '+' '.join(opts)+'\n').encode());p.stdin.flush()
   vals=p.stdout.readline().split()
   scores=sorted([(float(a),int(b),w) for a,b,w in zip(vals[::2],vals[1::2],opts)],reverse=True)
   lead=scores[0]
   best=lead[-1] if lead[1]>=2 and lead[0]-scores[1][0]>=1.5 else ''
   if len(ctx)==3:
    if best==out[0].get(' '.join(ctx[1:]),''):continue
   elif not best:continue
   choices[' '.join(ctx)]=best
  out.append(choices)
 p.stdin.close();assert p.wait()==0
 out.append({k:sorted(v) for k,v in groups.items() if len(v)>1})
 out.append(hashlib.sha256(Path(arpa).read_bytes()).hexdigest())
 with gzip.GzipFile('data/ken3.gz','wb',mtime=0) as f:f.write(json.dumps(out,sort_keys=True).encode())
 print('KenLM conditional decisions and alternatives',list(map(len,out[:3])),out[-1])
if __name__=='__main__':main(*sys.argv[1:])
