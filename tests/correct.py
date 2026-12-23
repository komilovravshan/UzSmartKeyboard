import duckdb,re,sys,hashlib
from pathlib import Path
src,col=sys.argv[1:]
db=duckdb.connect(config={'threads':2})
q=db.execute(f"select {col} from '{src}.parquet'")
cut=re.compile(r'[.!?\n]+')
tok=re.compile("[a-z]+(?:'[a-z]+)*(?:(?<=[og])')?")
sub=re.compile("[‘’ʻʼ`´ʹ]")
bad=re.compile('[а-яғқўҳ]|https?://')
with open(src+'.correct','w') as out:
 while batch:=q.fetchmany(500):
  for text, in batch:
   for s in cut.split((text or '').lower()):
    if len(s)<20 or len(s)>800 or bad.search(s):continue
    w=tok.findall(sub.sub("'",s))
    if 5<=len(w)<=60 and len(set(w))>=4 and max(map(len,w))<=40:
     print(' '.join(w),file=out)
