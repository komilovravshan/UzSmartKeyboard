"""Refresh the 2026 compact spelling index from pinned NLM downloads."""
from dictionary import EXPECTED,URLS,ROOT,DATA
from urllib.request import urlopen
from pathlib import Path
import hashlib, gzip, html, re
def harvest():
 folder=ROOT/'meshdata'
 folder.mkdir(exist_ok=True)
 terms=set()
 for name in ('desc2026.gz','supp2026.gz','qual2026.xml'):
    path=folder/name
    if not path.exists():
        with urlopen(URLS[name],timeout=120) as r:
            path.write_bytes(r.read())
    if hashlib.sha256(path.read_bytes()).hexdigest()!=EXPECTED[name]:
        raise ValueError('NLM file changed: '+name)
    with (gzip.open if name.endswith('.gz') else open)(path,'rb') as f:
        parent=None
        for line in f:
            line=line.strip()
            if line.startswith((b'<Term ',b'<Term>',b'<DescriptorName>',b'<SupplementalRecordName>',b'<QualifierName>')):
                parent=True
            if parent and line.startswith(b'<String>') and line.endswith(b'</String>'):
                value=' '.join(html.unescape(line[8:-9].decode('utf-8')).casefold().split())
                if value: terms.add(value)
                parent=None
            if line.startswith((b'</Term>',b'</DescriptorName>',b'</SupplementalRecordName>',b'</QualifierName>')):
                parent=None
    print(name,len(terms),flush=True)
 with gzip.GzipFile(filename=str(DATA/'mesh2026.txt.gz'),mode='wb',mtime=0,compresslevel=5) as out:
    for t in sorted(terms):
        out.write((t+'\n').encode())
if __name__=='__main__':harvest()
