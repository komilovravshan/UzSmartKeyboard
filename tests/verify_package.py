"""Local release verification. Requires pefile, 7z and generated build files."""
from pathlib import Path
import hashlib,zipfile,sys,subprocess,tempfile,ast,sqlite3
import pefile
root=Path.cwd()
dist=root/'dist'
exe=dist/'UzSmartKeyboard-Setup-R7.7.exe'
source=dist/'UzSmartKeyboard-Source-R7.7.zip'
seven=sys.argv[1] if len(sys.argv)>1 else '7z'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f in (exe,source):
    assert sha(f)+'  '+f.name in (dist/'SHA256SUMS.txt').read_text()
    print(f.name,f.stat().st_size,sha(f))
with zipfile.ZipFile(source) as z:
    assert not z.testzip()
    for name in z.namelist():
        assert z.read(name)==Path(name).read_bytes()
        if name.endswith(('.py','.pyw')):ast.parse(z.read(name).decode('utf8'),feature_version=(3,8))
    print(len(z.namelist()),'source files checked')
with tempfile.TemporaryDirectory() as folder:
    subprocess.run([seven,'t',str(exe)],check=True,stdout=subprocess.DEVNULL)
    subprocess.run([seven,'x','-y','-aou',str(exe),'-o'+folder],check=True,stdout=subprocess.DEVNULL)
    unpack=Path(folder)
    launcher=unpack/'UzSmartKeyboard.exe'
    assert sha(launcher)==sha(root/'build/app/UzSmartKeyboard.exe')
    for icon in ('Uz.ico','Pause.ico'):
        assert sha(unpack/'runtime'/icon)==sha(root/icon)
    assert sha(unpack/'runtime'/'uz3.klm')==sha(root/'build/app/runtime/uz3.klm')
    assert sha(unpack/'Uz.ico')==sha(root/'Uz.ico')
    assert sha(unpack/'UzSmartKeyboard-Source.zip')==sha(source)
    icons=[]
    for p in (exe,launcher):
        f=pefile.PE(str(p))
        assert f.FILE_HEADER.Machine==332 and f.OPTIONAL_HEADER.Subsystem==2
        assert f.FileInfo[0][0].StringTable[0].entries[b'ProductVersion']==b'R7.7'
        rs=next(r for r in f.DIRECTORY_ENTRY_RESOURCE.entries if r.id==3)
        icons.append(set())
        for i in rs.directory.entries:
            r=i.directory.entries[0].data.struct
            icons[-1].add(f.get_data(r.OffsetToData,r.Size))
        f.close()
    assert icons[0]==icons[1]
    assert all(blob in Path('Uz.ico').read_bytes() for blob in icons[0])
    print(len(icons[0]),'shared original icons')
    hashes={sha(p) for p in (unpack/'runtime').rglob('*') if p.is_file()}
    for name in ('app/runtime','modern','legacy64','legacy32'):
        files=[p for p in (root/'build'/name).rglob('*') if p.is_file()]
        missing=[p.name for p in files if sha(p) not in hashes]
        assert not missing,missing[:10]
        print(name,len(files),'payloads match')
    with sqlite3.connect(unpack/'runtime/smart_uz_kb.db') as db:
        assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
        print('Database integrity OK')
