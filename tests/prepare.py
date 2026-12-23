import re,hashlib
from pathlib import Path
def split():
 seen=set()
 with open('train','w',encoding='utf8') as tr,open('hold','w',encoding='utf8') as test:
  for line in Path('sentences').read_text(encoding='utf8').splitlines():
   text=re.sub("[ʻʼ‘’`]", "'",line.lower())
   w=' '.join(re.findall(r"[a-z]+(?:'[a-z]+)*'?",text))
   if len(w.split())<5 or w in seen:continue
   seen.add(w)
   print(w,file=test if int(hashlib.sha256(w.encode()).hexdigest(),16)%5==0 else tr)
if __name__=='__main__':split()
