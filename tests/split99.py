import hashlib
def key(x):return hashlib.blake2b(x.strip().replace(b"'",b''),digest_size=16).digest()
seen={key(x) for f in ['hold','testbig.v2','fresh.v2','bigtrain.v2'] for x in open(f,'rb')}
with open('blind','wb') as out,open('extra','wb') as train:
 for name in ('news','wiki'):
  n=0
  for x in open(name+'.correct','rb'):
   k=key(x)
   if k in seen:continue
   seen.add(k)
   if k[0] in (5,91,176,235) and n<5000:
    out.write(x);n+=1
   else:train.write(x)
  print(n)
