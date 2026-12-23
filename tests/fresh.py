import hashlib
def key(x):return hashlib.blake2b(x.strip().replace(b"'",b''),digest_size=16).digest()
seen={key(x) for f in ['hold','testbig','bigtrain'] for x in open(f,'rb')}
with open('fresh','wb') as out:
 for name in ('news','wiki'):
  n=0
  for x in open(name+'.raw','rb'):
   k=key(x)
   if k[0]!=0 or k in seen:continue
   seen.add(k);out.write(x);n+=1
   if n==4500:break
  print(n)
