import sys,collections,os,re
sys.path.insert(0,'src')
from smart_keyboard import Engine
from language import context
e=Engine('build/app/runtime/smart_uz_kb.db')
e.ng=True
def translit(w):
 for a,b in [("o'",'ö'),("g'",'ğ'),('sh','ş'),('ch','ç'),('ng','ŋ')]:w=w.replace(a,b)
 return w
def flat(w):return w.replace("o'",'o').replace("g'",'g')
def run(path):
 bad=collections.Counter();wrong=collections.Counter();total=targets=miss=fp=apost=apmiss=0
 for l in open(path,encoding='utf8'):
  hist=[]
  for t in l.split():
   w=flat(t); gold=translit(t)
   pred=context(e,w,' '.join(hist[-3:]) )
   total+=1
   if t!=w:apost+=1;apmiss+=int(gold!=pred)
   if w!=gold:
    targets+=1
    if gold!=pred:bad[(t,pred)]+=1;miss+=1
   elif pred!=gold:wrong[(t,pred)]+=1;fp+=1
   hist.append(w)
 print(path,total,targets,miss,round((1-miss/targets)*100,3),fp,'apos',apost,apmiss,flush=True)
 
for p in sys.argv[1:]:run(p)
