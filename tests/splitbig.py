import hashlib
seen=set()
def key(x):return hashlib.blake2b(x.strip().replace(b"'",b''),digest_size=16).digest()
for x in open("hold",'rb'):seen.add(key(x))
with open('bigtrain','wb') as a,open('testbig','wb') as b:
 for name in ('news','wiki'):
  n=h=0
  for x in open(name+'.raw','rb'):
   k=key(x)
   if k in seen:continue
   seen.add(k)
   if int.from_bytes(k[:4],'big')%200==0:
    b.write(x);h+=1
   else:
    a.write(x);n+=1
   if n>=1000000:break
  print(name,n,h)
