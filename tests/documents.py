"""Run optional layout fixtures with python-docx on the build host."""
import sys,time,tempfile,zipfile,hashlib
from pathlib import Path
sys.path.insert(0,'src')
from smart_keyboard import Engine
from file_converter import convert_file
from language import converted
from docx import Document
from docx.shared import Inches
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.opc.constants import RELATIONSHIP_TYPE as RT
e=Engine('build/app/runtime/smart_uz_kb.db');e.ng=True
with tempfile.TemporaryDirectory() as folder:
    p=Path(folder)/'in.docx';q=p.with_name('out.docx')
    for pages in [0,10,100,500,1000]:
        d=Document()
        if pages==0:d.add_paragraph(' '.join(['shahar']*434))
        else:
            for i in range(pages):
                para=d.add_paragraph()
                if i:para.paragraph_format.page_break_before=True
                para.add_run('Eshikni o').bold=True
                span=para.add_run('chdi. Chiroq ochdi. ');span.italic=True;span.font.name='Arial'
                para.add_run('shahar qogoz yaxshi chiroq ozbek ordak Chiroq ochdi. '*30).font.name='Times New Roman'
            d.add_picture('assets/mark.png',width=Inches(.25))
            d.add_table(1,1).cell(0,0).text='shahar'
            rid=para.part.relate_to('https://example.org/shahar',RT.HYPERLINK,is_external=True)
            para._p.append(parse_xml(f'<w:hyperlink {nsdecls("w","r")} r:id="{rid}"><w:r><w:t>shahar</w:t></w:r></w:hyperlink>'))
            para._p.append(parse_xml(f'<m:oMath {nsdecls("m")}><m:r><m:t>sh</m:t></m:r></m:oMath>'))
            if hasattr(d,'add_comment'):d.add_comment(span,text='Izoh',author='Test')
        d.save(p)
        old=hashlib.sha256(p.read_bytes()).digest()
        t=time.perf_counter()
        n=convert_file(p,q,e)
        elapsed=time.perf_counter()-t
        assert old==hashlib.sha256(p.read_bytes()).digest()
        new=Document(q)
        with zipfile.ZipFile(p) as a,zipfile.ZipFile(q) as b:
            assert a.namelist()==b.namelist() and b.testzip()==None
            for name in a.namelist():
                if name!='word/document.xml':assert a.read(name)==b.read(name),name
            raw=b.read('word/document.xml')
            import re
            assert re.findall(b'<[^>]+>',a.read('word/document.xml'))==re.findall(b'<[^>]+>',raw)
        if pages:
            assert new.tables[0].cell(0,0).text=='şahar'
            assert b'<m:t>sh</m:t>' in raw and b'<w:t>shahar</w:t>' in raw
            assert all(x.text.startswith('Eşikni oçdi. Çiroq öçdi. şahar qoğoz yaxşi çiroq özbek ördak Çiroq öçdi.') for x in new.paragraphs[:pages])
        else:assert new.paragraphs[0].text.split()==['şahar']*434
        print('DOCX',pages or '434 words',n,round(elapsed,3),'seconds',flush=True)
