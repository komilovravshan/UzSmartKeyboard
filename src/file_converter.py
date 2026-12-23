import re
"""Convert editable text in common document packages without replacing layout."""


from language import converted, changes
import os, tempfile
from xml.parsers import expat
from xml.sax.saxutils import escape
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

WORD_EXT = {'.docx', '.docm', '.dotx', '.dotm'}
SHEET_EXT = {'.xlsx', '.xlsm', '.xltx', '.xltm'}
SLIDE_EXT = {'.pptx', '.pptm', '.potx', '.potm'}
TEXT_EXT = {'.txt', '.md', '.csv'}
NS = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'x': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
}


class ConversionCancelled(Exception):
    pass


def _part_kind(path, ext):
    if ext in WORD_EXT and path.startswith('word/') and path.endswith('.xml'):
        leaf = path.rsplit('/', 1)[-1]
        if leaf in ('document.xml', 'footnotes.xml', 'endnotes.xml', 'comments.xml', 'glossary.xml') or leaf.startswith(('header', 'footer')):
            return 'word'
    if ext in SHEET_EXT and path.endswith('.xml'):
        if path == 'xl/sharedStrings.xml' or (path.startswith('xl/worksheets/') and '/sheet' in path):
            return 'sheet'
    if ext in SLIDE_EXT and path.startswith('ppt/') and path.endswith('.xml'):
        if any(path.startswith(prefix) for prefix in ('ppt/slides/', 'ppt/slideMasters/', 'ppt/slideLayouts/', 'ppt/notesSlides/', 'ppt/comments/', 'ppt/charts/')):
            return 'slide'
    return None


def xml_copy(data,kind,engine,valid):
    """Index original byte ranges with Expat. Never serialize the XML tree."""
    if b'\0' in data[:80] or b'<!DOCTYPE' in data or b'<![CDATA[' in data:raise ConversionCancelled
    if data.startswith(b'<?xml') and b'encoding' in data[:data.find(b'?>')].lower() and b'utf-8' not in data[:data.find(b'?>')].lower():raise ConversionCancelled
    ns=NS[{'word':'w','sheet':'x','slide':'a'}[kind]]+'|'
    parser=expat.ParserCreate(namespace_separator='|')
    block={ns+k for k in ('p','si','is')}
    banned={ns+k for k in ('fld','del','hyperlink','instrText','delText','sdt','moveFrom','rPh','fldSimple','extLst','commentReference')}
    boundary={ns+k for k in ('br','tab','cr','drawing','sym','footnoteReference','endnoteReference','bookmarkStart','bookmarkEnd')}
    segments=[]; patches=[];skip=field=0; start_at=None;count=0
    def flush():
        nonlocal count
        if not segments:return
        if not valid():raise ConversionCancelled
        from bisect import bisect_right
        offsets=[];total=0
        for a,b,v in segments:
            offsets.append(total);total+=len(v)
        full=''.join(v for _,_,v in segments)
        vals=[v for _,_,v in segments]
        for i,j,v in reversed(list(changes(full,engine))):
            left=bisect_right(offsets,i)-1
            right=max(left,bisect_right(offsets,j-1)-1)
            for n in range(left,right+1):
                x=offsets[n]
                vals[n]=vals[n][:max(0,i-x)]+(v if n==left else '')+vals[n][j-x:]
            count+=1
        for (a,b,v),value in zip(segments,vals):
            if v!=value:patches.append((a,b,escape(value).encode()))
        segments.clear()
    def start(tag,attrs):
        nonlocal skip,start_at,field
        if tag in block or tag in boundary or tag in banned:flush()
        if tag in banned:skip+=1
        if tag==ns+'fldChar':
            flush()
            mode=attrs.get(ns+'fldCharType')
            if mode=='begin':field+=1
            if mode=='end':field=max(0,field-1)
        if tag==ns+'t' and not skip and not field:
            idx=data.index(b'>',parser.CurrentByteIndex)
            if data[idx-1:idx]!=b'/':start_at=idx+1
    def end(tag):
        nonlocal skip,start_at
        if tag==ns+'t' and start_at is not None:
            a,b=start_at,parser.CurrentByteIndex
            raw=data[a:b]
            if b'<' in raw:flush()
            elif b'&' in raw:
                val=ET.fromstring(b'<x>'+raw+b'</x>').text
                if val:segments.append((a,b,val))
            elif raw:segments.append((a,b,raw.decode()))
            start_at=None
        if tag in block:flush()
        if tag in banned:skip-=1
    parser.StartElementHandler=start
    parser.EndElementHandler=end
    parser.Parse(data,True)
    flush()
    result=bytearray();last=0
    for a,b,value in patches:
        result.extend(data[last:a]);result.extend(value);last=b
    result.extend(data[last:])
    return bytes(result),count

def convert_file(source,destination,engine,valid=lambda:True):
    source,destination=Path(source),Path(destination)
    if source.resolve()==destination.resolve() or source.suffix.lower()!=destination.suffix.lower():raise ConversionCancelled
    if source.stat().st_size>300*1024**2:raise ConversionCancelled
    ext=source.suffix.lower()
    fd,path=tempfile.mkstemp(dir=destination.parent)
    os.close(fd)
    tmp=Path(path);total=0
    try:
        if ext in TEXT_EXT:
            data=source.read_bytes()
            encoding='utf-16-le' if data.startswith(b'\xff\xfe') else 'utf-16-be' if data.startswith(b'\xfe\xff') else 'utf8'
            try:text=data.decode(encoding)
            except UnicodeDecodeError:
                if b'\0' in data:raise ConversionCancelled
                text=data.decode('cp1251')
                encoding='utf-8-sig'
            if ext=='.csv':
                # Keep punctuation, separators, quotes and line endings byte-for-byte.
                def field(m):
                    nonlocal total
                    v=m.group()
                    if v.lstrip('" ').startswith(('=','@','+','-')) or re.search(r'\d',v):return v
                    out,n=converted(v,engine)
                    total+=n
                    return out
                out=re.sub(r'"(?:[^"]|"")*"|[^",;\t\r\n]+',field,text)
            else:out,total=converted(text,engine)
            tmp.write_bytes(out.encode(encoding))
        elif ext in WORD_EXT|SHEET_EXT|SLIDE_EXT:
            with zipfile.ZipFile(source) as zin,zipfile.ZipFile(tmp,'w') as zout:
                if sum(i.file_size for i in zin.infolist())>600*1024**2:raise ConversionCancelled
                zout.comment=zin.comment
                for info in zin.infolist():
                    if not valid() or info.filename.lower().startswith('_xmlsignatures/'):raise ConversionCancelled
                    data=zin.read(info)
                    kind=_part_kind(info.filename,ext)
                    if kind:
                        data,n=xml_copy(data,kind,engine,valid)
                        total+=n
                    zout.writestr(info,data)
        else:raise ConversionCancelled
        if not valid():raise ConversionCancelled
        tmp.replace(destination)
        return total
    finally:
        if tmp.exists():tmp.unlink()
