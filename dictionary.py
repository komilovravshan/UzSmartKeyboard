"""Build the offline Uzbek-English and 2026 medical terminology database."""
import json, gzip, hashlib, re, sqlite3, xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
DB=ROOT/'build/app/runtime/smart_uz_kb.db'
EXPECTED={
 'uz.dic':'6ff0ae0c80286b93e826e4c7586378bca53316e84daba9caffa39507d6d1bc0b',
 'uz.aff':'511e80a3876772f8ed1764810b14ffed51bba552e8d541064279801520a04872',
 'uz.txt':'8b1ba204bb69a0ade2bfcf65ef294a920f6bb361b317dba43c7ef29d96332b9b',
 'en.txt':'3ed0c94610d8bcf7c11bbb49c56aa49c7234d32b66824df91f554169e572da48',
 'license.txt':'b5065838cbac452dfc855ba6e6e031481ad2c68406f70d21ead9321374653e6c',
 'desc2026.gz':'ccd4d0d33bebfd4c836a59e7dd0c635b1d4e20c4f5a6abc55e2eb0ba4c8716dd',
 'supp2026.gz':'5d487dbb55807724465065f5c0945c630290a0a6decee14618f5380c574d87ab',
 'qual2026.xml':'5b4ca9ca9bd8019113e77132ebf7a16f915213c3e9d32a784defd96900a955dd',
}
URLS={
 'uz.dic':'https://raw.githubusercontent.com/u2b3k/uz-hunspell/master/uz_UZ.dic',
 'uz.aff':'https://raw.githubusercontent.com/u2b3k/uz-hunspell/master/uz_UZ.aff',
 'uz.txt':'https://raw.githubusercontent.com/u2b3k/uz-hunspell/master/LICENSE',
 'en.txt':'https://raw.githubusercontent.com/dwyl/english-words/master/words_alpha.txt',
 'license.txt':'https://raw.githubusercontent.com/dwyl/english-words/master/LICENSE.md',
 'desc2026.gz':'https://nlmpubs.nlm.nih.gov/projects/mesh/MESH_FILES/xmlmesh/desc2026.gz',
 'supp2026.gz':'https://nlmpubs.nlm.nih.gov/projects/mesh/MESH_FILES/xmlmesh/supp2026.gz',
 'qual2026.xml':'https://nlmpubs.nlm.nih.gov/projects/mesh/MESH_FILES/xmlmesh/qual2026.xml',
}
NORM=str.maketrans({c:"'" for c in "ʻ‘’ʼ´"})

def checked(name):
 p=DATA/name
 raw=p.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=EXPECTED[name]:
  raise ValueError('SHA256 check failed: '+name)
 return raw

def terms_2026():
 with gzip.open(DATA/'mesh2026.txt.gz','rt',encoding='utf8') as file:
  return set(file.read().splitlines())

def expand(db,raw,uz):
 # Compact representation. Only suffixes licensed by each root's Hunspell flags.
 from collections import defaultdict
 patterns=defaultdict(set)
 for line in checked('uz.aff').decode('utf-8-sig').splitlines():
  f=line.translate(NORM).split()
  if len(f)<5 or f[0]!='SFX' or f[2]!='0':continue
  a=f[3].split('/')[0]
  if re.fullmatch('[a-z]{1,10}',a) and not a.endswith(('ki','mikan','dir','gina','u')):
   patterns[f[1]].add((a,f[4]))
 roots=defaultdict(set)
 for line in raw.splitlines():
  stem,_,flags=line.partition('/')
  stem=stem.lower().translate(NORM)
  if len(stem)>=3 and stem in uz:roots[stem].update(flags.strip())
 families={}
 groups={}
 entries=[]
 for stem,flags in sorted(roots.items()):
  key=''.join(sorted(flags))
  if key not in families:
   families[key]=[(a,re.compile(cond+'$')) for a,cond in sorted(set().union(*(patterns[x] for x in key)),key=lambda p:(len(p[0]),p))]
  ends=set()
  for a,cond in families[key]:
   if cond.search(stem):ends.add(a)
   if len(ends)>=125:break
  if ends:
   family=tuple(sorted(ends))
   entries.append((stem,groups.setdefault(family,len(groups))))
 db.execute('CREATE TABLE families(id INTEGER PRIMARY KEY, endings TEXT)')
 db.execute('CREATE TABLE stems(stem TEXT PRIMARY KEY, family INTEGER) WITHOUT ROWID')
 db.executemany('INSERT INTO families VALUES (?,?)',((i,' '.join(g)) for g,i in groups.items()))
 db.executemany('INSERT INTO stems VALUES (?,?)',entries)
 # Count the union exactly, keeping only one prefix group at a time.
 groups={i:g for g,i in groups.items()}
 seen=set();prev=None;total=len(uz)
 for stem,i in entries:
  if prev!=stem[:3]:
   total+=len(seen);seen.clear();prev=stem[:3]
  for ending in groups[i]:
   w=stem+ending
   if w not in uz:seen.add(w)
 return total+len(seen)

def build_db():
 for name in EXPECTED:
  if name not in ('desc2026.gz','supp2026.gz','qual2026.xml'):
   checked(name)
 norm=NORM
 rawuz=checked('uz.dic').decode('utf-8-sig')
 base={line.partition('/')[0].strip().lower().translate(norm) for line in rawuz.splitlines()}
 base={w for w in base if re.fullmatch("[a-z]+(?:'[a-z]+)*'?",w)}
 en={w for w in checked('en.txt').decode('utf-8-sig').lower().split() if re.fullmatch('[a-z]+',w)}
 en.discard('tog')
 en.update('chat short push share shop shell shopping chatbot chatgpt'.split())
 # Apply selected, productive Uzbek suffix rules to recognize inflected words.
 endings=set('lar lardan larga larda larni larning dan da ni ning ga ka qa dagi gacha larimiz larim lari im iz imiz ing ingiz i si'.split())
 rules={}
 for line in checked('uz.aff').decode('utf-8-sig').splitlines():
  fields=line.translate(norm).split()
  if len(fields)<5 or fields[0]!='SFX': continue
  _,flag,strip,add,condition=fields[:5]
  strip='' if strip=='0' else strip
  add=add.split('/')[0]
  if add.startswith(strip) and add[len(strip):] in endings:
   rules.setdefault(flag,[]).append((re.compile(condition+'$'),strip,add[len(strip):]))
 forms=set()
 for line in rawuz.splitlines():
  stem,_,flags=line.strip().partition('/')
  stem=stem.lower().translate(norm)
  if stem not in base or len(stem)<3: continue
  for flag in flags:
   for condition,strip,ending in rules.get(flag,()):
    if stem.endswith(strip) and condition.search(stem):
     forms.add(stem+ending)
 uz=base|forms
 terms=terms_2026()
 science=json.loads((DATA/'topics.json').read_text('utf8'))
 local={}
 for line in (DATA/'atamalar.txt').read_text('utf8').splitlines():
  cat,items=line.split('|')
  local.update({w:cat for w in items.split(';') if w})
 base.update(w for w in local if ' ' not in w)
 uz.update(base)
 term_tokens={w for group in (science,terms) for phrase in group for w in re.findall('[a-z]+',phrase) if 4<=len(w)<=64}
 term_tokens.difference_update({'tog','ogil','ozbek','ozbekiston','kongil','yangi','qogoz','shahar','oshxona','mashhur','ordak','galaba','ishxona','chiroyli'})
 en|=term_tokens
 en.discard("tog")
 unique=base|en|terms|set(science)|set(local)
 unique_heads=len(base|set(terms)|set(science)|set(local)|set(checked("en.txt").decode().lower().split()))
 if unique_heads<500000 or len(terms)<500000: raise RuntimeError('Unique base vocabulary below 500,000')
 candidates={}
 ambiguous={}
 for w in uz:
  key=w.replace("'",'')
  candidates[key]=None if key in candidates else w
  if "'" in w and re.search("[og]'",w) and key in uz:
   ambiguous.setdefault(key,set()).add(w)
 restore={k:v for k,v in candidates.items() if v and k!=v and len(k)>=3 and re.search("[og]'",v) and not re.search("[^og]'",v)}
 DB.parent.mkdir(parents=True,exist_ok=True)
 tmp=DB.with_suffix('.tmp')
 tmp.unlink(missing_ok=True)
 db=sqlite3.connect(tmp)
 with db:
  for table,words in [('uz_words',uz),('en_words',en)]:
   db.execute('CREATE TABLE '+table+' (word TEXT PRIMARY KEY) WITHOUT ROWID')
   db.executemany('INSERT INTO '+table+' VALUES (?)',((w,) for w in sorted(words)))
  db.execute('CREATE TABLE no_apos_dict (word TEXT PRIMARY KEY, canonical TEXT) WITHOUT ROWID')
  db.executemany('INSERT INTO no_apos_dict VALUES (?,?)',sorted(restore.items()))
  db.execute('CREATE TABLE no_apos_ambiguous (word TEXT, canonical TEXT, PRIMARY KEY(word,canonical)) WITHOUT ROWID')
  db.executemany('INSERT INTO no_apos_ambiguous VALUES (?,?)',((key,word) for key,words in sorted(ambiguous.items()) for word in sorted(words)))
  db.execute('CREATE TABLE terminology (term TEXT PRIMARY KEY, category TEXT) WITHOUT ROWID')
  db.executemany('INSERT INTO terminology VALUES (?,?)',((w,'MeSH 2026 biomedical') for w in sorted(terms)))
  db.executemany('INSERT OR IGNORE INTO terminology VALUES (?,?)',science.items())
  db.executemany('INSERT OR REPLACE INTO terminology VALUES (?,?)',local.items())
  db.execute('CREATE TABLE notices (source TEXT, license TEXT)')
  db.executemany('INSERT INTO notices VALUES (?,?)',[
   ('https://github.com/ourresearch/openalex-topic-classification','OpenAlex Topics v2, fields and keywords. CC0 data.'),
   ('https://github.com/u2b3k/uz-hunspell','Uzbek Hunspell dictionary; source license included.'),
   ('https://github.com/dwyl/english-words','English word list; source license included.'),
   ('https://www.nlm.nih.gov/databases/download/mesh.html','2026 Medical Subject Headings. National Library of Medicine freely provides MeSH data; cite NLM as source.'),
   ('https://www.nlm.nih.gov/databases/download/terms_and_conditions_mesh.html','NLM MeSH Terms and Conditions.')])
  db.execute('CREATE TABLE stats (name TEXT PRIMARY KEY, value INTEGER) WITHOUT ROWID')
  expanded=expand(db,rawuz,uz)
  print('Total distinct Uzbek forms',expanded,flush=True)
  stats=[('expanded_forms',expanded),('unique_vocabulary',unique_heads),('openalex',len(science)),('uz_terms',len(local)),('terms',db.execute('select count(*) from terminology').fetchone()[0]),('uz_base_words',len(base)),('uz_word_forms',len(uz)),('english_and_medical_tokens',len(en)),('mesh_2026_terms',len(terms)),('omitted_apostrophe_forms',len(restore))]
  db.executemany('INSERT INTO stats VALUES (?,?)',stats)
 if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
  db.close(); raise RuntimeError('Database integrity check failed')
 db.close(); tmp.replace(DB)
 print('Unique vocabulary:',unique_heads,'Uzbek roots:',len(base),'Uzbek forms:',len(uz),'English/medical words:',len(en),'MeSH 2026 terms:',len(terms),'apostrophe spellings:',len(restore))


def root_rules():
 with sqlite3.connect(DB) as db:
  if db.execute("SELECT 1 FROM sqlite_master WHERE name='root_rules'").fetchone():return
  roots={}
  for line in checked('uz.dic').decode('utf-8-sig').splitlines():
   r,_,flags=line.strip().partition('/')
   r=r.translate(NORM).lower()
   if not re.fullmatch("[a-z]+(?:'[a-z]+)*'?",r) or re.search("[^og]'",r):continue
   roots.setdefault(r,set()).update(flags)
  db.execute('CREATE TABLE root_rules(root TEXT PRIMARY KEY,verb INTEGER,noun INTEGER) WITHOUT ROWID')
  db.executemany('INSERT INTO root_rules VALUES(?,?,?)',((r,'X' in flags,bool(flags & set('ABCDEFGHIJKLMQS'))) for r,flags in roots.items()))
  db.execute("INSERT OR REPLACE INTO stats VALUES('root_rules',?)",(len(roots),))

def bake_indexes():
 root_rules()
 """Group exact spellings in short sorted buckets, avoiding per-word objects at startup."""
 for table,condition in (('uz_words',"instr(word,char(39))=0 AND (instr(word,'g') OR instr(word,'o'))"),
                         ('en_words',"instr(word,'sh') OR instr(word,'ch') OR instr(word,'ng') OR instr(word,'o') OR instr(word,'g')")):
  dest=DB.with_name(table+'.idx')
  if dest.exists() and dest.stat().st_mtime_ns>DB.stat().st_mtime_ns:continue
  tmp=dest.with_suffix('.writing')
  with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as db,tmp.open('wb') as f:
   for prefix,words in db.execute("SELECT substr(word,1,4),group_concat(word,char(10)) FROM "+table+" WHERE "+condition+" GROUP BY substr(word,1,4)"):
    f.write((prefix+'\n'+words+'\n\0').encode('utf8'))
  tmp.replace(dest)

if __name__=='__main__':
 build_db()
 bake_indexes()
