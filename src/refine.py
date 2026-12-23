import gzip,json,re
from pathlib import Path
from pro8 import canonical
_file=Path(__file__).resolve().with_name('roots.gz')
if not _file.is_file():_file=_file.parent.parent/'build/app/runtime/roots.gz'
with gzip.open(_file,'rt',encoding='utf8') as f: MAIN,PAIRS=json.load(f)
EXCLUDE=set('ochdi ochgan ochib ochish ochadi osh ot yoq qolgan bosh kor soz girt shag'.split())
def refine(e,w,prev,z):
 if not e.auto_restore or not e.ken_enabled or e.disabled or not e.english or not w.isascii() or not w.isalpha():return z
 x=w.lower()
 if x in e.custom or x in e.protected or x in EXCLUDE or not ('o' in x or 'g' in x):return z
 old=canonical(z)
 if old.replace("o'",'o').replace("g'",'g')!=x:return z
 last=canonical(prev.split()[-1]).replace("'","") if prev.split() else ''
 target=PAIRS.get(last+' '+x)
 if not target and re.fullmatch('oz(?:im|ing|imiz|ingiz|lari)(?:ni|ning|dan|ga|da|dagi|cha)?',x):target="o'"+x[1:]
 if not target and old==x:target=MAIN.get(x)
 if not target or target==old:return z
 if w.isupper():target=target.upper()
 elif w.istitle():target=target.capitalize()
 elif not w.islower():return z
 return e.convert(target,True)
