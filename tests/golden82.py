"""Handwritten regression sentences, independent target text. Not a corpus accuracy estimate."""
import sys,collections,json
from pathlib import Path
sys.path.insert(0,'src')
import selection,diagnostics8
from smart_keyboard import Engine
e=Engine('build/app/runtime/smart_uz_kb.db')
e.ng=True
assert e.live3
counts=collections.Counter(dict.fromkeys(diagnostics8.ERROR_GROUPS,0))
rows=Path('tests/golden82.tsv').read_text(encoding='utf8').splitlines()
assert len(rows)>=300 and len(set(rows))==len(rows)
for i,line in enumerate(rows,1):
    kind,raw,want=line.split('\t')
    e.english=kind!='protected'
    got=selection.converted(raw,e)[0]
    group=diagnostics8.classify_case(raw,want,got,kind)
    if group:
        print(i,raw,'=>',got,'expected',want)
        counts[group]+=1
print(json.dumps(dict(sentences=len(rows),errors=counts)))
sys.exit(int(bool(sum(counts.values()))))
