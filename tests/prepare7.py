import re,random
norm=str.maketrans({a:"'" for a in "‘’ʻʼʹ`´"})
def clean(s):
 return " ".join(re.findall("[a-z]+(?:'[a-z]+)*'?",s.lower().translate(norm)))
sent=sorted(set(filter(None,(clean(line.split('\t',1)[1]) for line in open('corpus')))))
random.Random(1612).shuffle(sent)
for name,ls in [('fit',sent[20000:]),('val',sent[10000:20000]),('held',sent[:10000])]:
 print(name,len(ls),sum(len(x.split()) for x in ls))
 open(name,'w').write('\n'.join(ls)+'\n')
