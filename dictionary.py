"""Build offline SQLite dictionary or run a native Windows one-file build."""
import argparse, hashlib, os, re, sqlite3, struct, subprocess, sys
from pathlib import Path
from urllib.request import urlopen

DATA = Path(__file__).resolve().parent / "data"
DB = DATA.parent / 'build/app/runtime/smart_uz_kb.db'
URLS = {"uz.dic":"u2b3k/uz-hunspell/master/uz_UZ.dic",
        "uz.txt":"u2b3k/uz-hunspell/master/LICENSE",
        "en.txt":"dwyl/english-words/master/words_alpha.txt",
        "license.txt":"dwyl/english-words/master/LICENSE.md"}
HASHES = {'uz.dic': '6ff0ae0c80286b93e826e4c7586378bca53316e84daba9caffa39507d6d1bc0b', 'en.txt': '3ed0c94610d8bcf7c11bbb49c56aa49c7234d32b66824df91f554169e572da48', 'uz.txt': '8b1ba204bb69a0ade2bfcf65ef294a920f6bb361b317dba43c7ef29d96332b9b', 'license.txt': 'b5065838cbac452dfc855ba6e6e031481ad2c68406f70d21ead9321374653e6c'}

def source(name):
    path = DATA / name
    if path.exists():
        raw = path.read_bytes()
    else:
        with urlopen('https://raw.githubusercontent.com/'+URLS[name], timeout=90) as res:
            raw = res.read()
    if hashlib.sha256(raw).hexdigest() != HASHES[name]:
        raise ValueError('SHA256 mismatch: '+name)
    if not path.exists():
        path.write_bytes(raw)
    return raw.decode('utf-8-sig')

def build_db():
    DB.parent.mkdir(parents=True,exist_ok=True)
    norm = str.maketrans({c:"'" for c in "ʻ‘’ʼ´"})
    uz = {s.partition('/')[0].strip().lower().translate(norm)
          for s in source('uz.dic').splitlines()}
    uz = {w for w in uz if re.fullmatch("[a-z]+(?:'[a-z]+)*'?", w)}
    en = {w for w in source('en.txt').lower().split() if re.fullmatch('[a-z]+', w)}
    en.discard('tog')  # Explicit priority for the requested Uzbek spelling.
    en.update('chat short push share shop shell shopping chatbot chatgpt'.split())
    if min(len(uz),len(en)) < 50000:
        raise RuntimeError("Dictionary too small")
    candidates = {}
    for w in uz:
        key = w.replace("'", "")
        candidates[key] = None if key in candidates else w
    mapping = {k:v for k,v in candidates.items() if v and k!=v and len(k)>=3
               and re.search("[og]'",v) and not re.search("[^og]'",v)}
    tmp = DB.with_suffix('.tmp')
    tmp.unlink(missing_ok=True)
    db = sqlite3.connect(tmp)
    try:
        with db:
            for table, words in [('uz_words',uz),('en_words',en)]:
                db.execute('CREATE TABLE '+table+' (word TEXT PRIMARY KEY) WITHOUT ROWID')
                db.executemany('INSERT INTO '+table+' VALUES (?)', ((w,) for w in sorted(words)))
            db.execute('CREATE TABLE no_apos_dict (word TEXT PRIMARY KEY, canonical TEXT) WITHOUT ROWID')
            db.executemany('INSERT INTO no_apos_dict VALUES (?,?)',sorted(mapping.items()))
            db.execute('CREATE TABLE notices (source TEXT, license TEXT)')
            for name in ('uz.txt','license.txt'):
                db.execute('INSERT INTO notices VALUES (?,?)',(URLS[name],source(name)))
        if db.execute('pragma integrity_check').fetchone()[0]!='ok':
            raise ValueError("SQLite integrity error")
    finally:
        db.close()
    tmp.replace(DB)
    print('UZ',len(uz),'EN',len(en),'restorations',len(mapping))

if __name__ == '__main__':
    build_db()
