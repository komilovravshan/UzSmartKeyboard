import gzip,json,pickle,sqlite3,os
v,pairs=pickle.load(open('raw99','rb'))
c=pickle.load(open('counts99','rb'))
db=sqlite3.connect('staging99')
db.executescript('DROP TABLE IF EXISTS rules;CREATE TABLE rules(k TEXT PRIMARY KEY, v TEXT) WITHOUT ROWID;')
def flat(w):return w.replace("o'",'o').replace("g'",'g')
def generate():
 for x,d in v.items():
  if len(x)<2:continue
  n=sum(d.values())
  top=max(d,key=d.get)
  yield x,top+' '+str(d[top])+' '+str(n)
 for w,n in c.items():
  if n>=2 and ('o' in w or 'g' in w) and "'" not in w and w not in v:yield w,'= '+str(n)+' '+str(n)
 for (p,w),n in pairs.items():
  if n<(5 if p.startswith('~') else 3 if p.startswith('^') else 1 if p.startswith('>') else 2):continue
  x=flat(w)
  total=sum(pairs.get((p,y),0) for y in v[x])
  if n>=.85*total:yield p+' '+x,w+' '+str(n)+' '+str(total)
db.executemany('insert into rules values(?,?)',generate())
db.commit()
print(db.execute('select count(*) from rules').fetchone())
db.execute('vacuum')
db.close()
os.replace('staging99','restore99.db')
