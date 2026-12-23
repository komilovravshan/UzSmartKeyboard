import hashlib
def key(x):return hashlib.blake2b(x.strip().replace(b"'",b''),digest_size=16).digest()
indices={}
for name in ['testbig','fresh','bigtrain']:
 for line in open(name,'rb'):
  indices[key(line)]=name
out={n:open(n+'.v2','wb') for n in ['testbig','fresh','bigtrain']}
for src in ['news','wiki']:
 for line in open(src+'.correct','rb'):
  n=indices.pop(key(line),None)
  if n:out[n].write(line)
print(len(indices))
