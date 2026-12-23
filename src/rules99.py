import re,sqlite3,threading
from functools import lru_cache
from pathlib import Path
class Store(threading.local):
 def __init__(self):
  db_path=Path(__file__).resolve().with_name('restore99.db')
  if not db_path.is_file():db_path=db_path.parent.parent/'build/app/runtime/restore99.db'
  uri=db_path.as_uri()+'?immutable=1&mode=ro'
  self.db=sqlite3.connect(uri,uri=True)
  self.db.execute('pragma cache_size=-2048')
  self.db.execute('pragma mmap_size=67108864')
store=Store()
@lru_cache(maxsize=32768)
def lookup(k):
 r=store.db.execute('select v from rules where k=?',(k,)).fetchone()
 if not r:return '',0,0
 a,b,c=r[0].split()
 return (k if a=='=' else a),int(b),int(c)
TUTUQ=frozenset(("is'hoq","mas'ul","qat'iy","e'lon","san'at","ma'no","she'r","a'lo","ta'lim","in'om","e'tibor","sur'at"))
KEEP=TUTUQ|{'ochdi','ochgan','ochib','ochish','ochadi','girt','shag','soz','sozi','osha','boshliq','qoy','yol','kor','ot','ol','top','oq','on','bosh','shar','qosh','song','oz','ozgina'}
def pick(x,h,b,nextword=''):
 p=h[-1] if h else '#'
 if x.startswith(('togirla','qoyadig','qogoz','shahar')) or x in ('ochdi','girt','shag','sozi','soz','osha','yol','boshliq'):return b
 if nextword:
  if x=='yoq' and nextword.startswith(('qil','bol','edi','ekan')):return "yo'q"
  if x=='bosh' and nextword.startswith(('joy','xona','vaqt','idish','katak','quti','ish','vakant','shisha')):return "bo'sh"
  if x=='ot' and nextword.startswith(('pufagi','ochir','ochish','oldir','yoq','oldi')):return "o't"
  w,n,t=lookup('>'+nextword+' '+x)
  if n>=2 and n>=.9*t:return w
 if x=='yoq' and (p.endswith('ni') or p in ('iltimos','qayta','tez','yana','endi','avval','keyin','ochirib')):return b
 if x=='qol' and p in ('yerda','jim','uyda','omon','tirik','ortda','bilan','bolib','tinch','shu','shujoyda','#'):return b
 if x=='ot' and p in ('olovga','ochoqda','pechda','gulxanda'):return b
 if x=='bosh' and b=="bo'sh":return b
 if x=='bosh' and p in ('xona','joy','vaqt','idish','savat','stol','uy','hozir','ham','ish','bugun'):return b
 if x.startswith('ogirlik'):
  if nextword.startswith(('sodir','qil','jinoyat','uchun','aybi','modda')) or p in ('talonchilik','jinoyati','jinoiy','molmulk','firibgarlik'):
   return "o'g'irlik"+x[7:]
  if p in ('vazn','jism','orta','yengil','ogir'):return "og'irlik"+x[7:]
 if re.fullmatch(r"bogz(?:im|ing|i|imiz|ingiz)(?:ni|ning|ga|da|dan|gacha|dagi)?",x):return "bo'g'z"+x[4:]
 if re.fullmatch(r"gam(?:im|ing|i|imiz|ingiz|lar)(?:ni|ning|ga|da|dan)?",x):return "g'am"+x[3:]
 if re.fullmatch(r"tug(?:lar|i|ini|idan|da|dan|ni|ning)?",x):return "tug'"+x[3:]
 if x=='togga':return "tog'ga"
 if x.startswith(('qoshig','bogin','bogim','bogiz','qorgon','qozgot')):
  for t,correct in [('qoshig',"qo'shig'"),('bogin',"bo'g'in"),('bogim',"bo'g'im"),('bogiz',"bo'g'iz"),('qorgon',"qo'rg'on"),('qozgot',"qo'zg'ot")]:
   if x.startswith(t) and (x==t or x[len(t):].startswith(('i','a','ing','lar','imiz','ga','dan','chi','cha','ni','lik','da','siz'))):
    return correct+x[len(t):]
 if x.startswith('ogirlik') and p in ('uyida','xonadonida','dokonida','bozorda','mashinasidan','uyidan','guruh','qasddan'):return "o'g'irlik"+x[7:]
 if x.endswith('ogli') and len(x)>=8 and not lookup(x)[2]:return x[:-4]+"o'g'li"
 if x.endswith('oglu') or x.endswith('ogluning'):
  start,tail=x.rsplit('oglu',1)
  if len(start)>2:
   preferred,m,count=lookup(x)
   if m and preferred!=x:return preferred
   return start+"og'lu"+tail
 if x.startswith('qoshiq') and len(x)>6 and x[6:].startswith(('chi','lari','ni','da')):return "qo'shiq"+x[6:]
 if x.endswith('mogi') and len(x)>6:return x[:-1]+"'i"
 top,n,total=lookup(x)
 if top==x and n==total and b==x:return x
 if total>n:
  for k,minimum in [(p,2),('^'+h[-2] if len(h)>1 else '',4),('~'+p[-3:] if len(p)>4 else '',10)]:
   if not k:continue
   v,r,t=lookup(k+' '+x)
   if r>=minimum and r>=.9*t:return v
 if x in KEEP:return b
 if x.startswith(('yollanma','sozlama','yollangan')):return b
 if total:
  if n>=.94*total and n>=2:
   if top!=x or n>=5 and len(x)>=5 and n>=.98*total:return top
  if n>=2 or total>1:return b
 if b!=x:return b
 if len(x)>8:
  for stem,mapped in (('qorgon',"qo'rg'on"),('bayrogi',"bayrog'i"),('tugruq',"tug'ruq"),('qirogi',"qirog'i"),('ogri',"o'g'ri")):
   if x.endswith(stem) or (stem in ('qorgon','tugruq') and stem in x):return x.replace(stem,mapped,1)
 # Common case and derivation suffixes can be attached to a marked root.
 for suffix in ('ovich','ovna','yevich','xonalar','doshlik','doshlar','xonasi','lari','larga','lar','lik','ligi','ga','dan','da','dir','oy','bek','zoda'):
  if x.endswith(suffix) and len(x)>=len(suffix)+4:
   head=x[:-len(suffix)]
   a,m,t=lookup(head)
   if a!=head and m>=6 and m>=.97*t:return a+suffix
 for end in ('ozbekiston','togay','tugruq','bogat','qorgon','qozon','qishloq','ogiz','dost','tog','bog','bag'):
  if len(x)>=len(end)+4 and x.endswith(end):
   a,m,t=lookup(end)
   if a!=end and m>=4 and m>=.90*t:return x[:-len(end)]+a
 for i in range(len(x)-1,max(3,len(x)-13),-1):
  a,m,t=lookup(x[:i])
  if not t:continue
  if m>=3 and m>=.98*t and a!=x[:i] and (i>=5 or x[i:].startswith(('lan','lash','dan','ga','ning','im','lik','chi','lar','siz','ish','di','ib','gan'))):
   return a+x[i:]
  if m>=5:break
 return b

from pro8 import canonical
def convert(engine,w,h,z,after=''):
 if not engine.auto_restore or engine.disabled or not engine.english or not engine.ken_enabled or not w.isascii() or not w.isalpha():return z
 x=w.lower()
 if x in engine.custom or x in engine.protected or not ('o' in x or 'g' in x):return z
 if not (w.isupper() or w.islower() or w.istitle()):return z
 a=canonical(z)
 if x=='togga':a=x
 if a.replace("o'",'o').replace("g'",'g')!=x:return z
 q=pick(x,h,a,after)
 if q==a:return z
 y=q.upper() if w.isupper() else q.capitalize() if w.istitle() else q
 return engine.convert(y,True)
