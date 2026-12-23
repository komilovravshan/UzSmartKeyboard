"""Build UzSmartKeyboard for current Windows and legacy PCs, using NSIS."""
import os,sys,shutil,hashlib,subprocess,zipfile,sqlite3,struct
from pathlib import Path
from urllib.request import urlopen
from dictionary import build_db, DB, bake_indexes

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
BUILD,DIST=ROOT/'build',ROOT/'dist'
APP=BUILD/'app'
RUNTIME=APP/'runtime'
DEPS=Path(os.getenv('USK_DEPS',str(ROOT.parent))).resolve()
VERSION='R7.7'
INSTALLER=f'UzSmartKeyboard-Setup-{VERSION}.exe'
SOURCES=f'UzSmartKeyboard-Source-{VERSION}.zip'
TARGETS=[
 ('modern','3.12.10','amd64','4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'),
 ('legacy64','3.8.10','amd64','abbe314e9b41603dde0a823b76f5bbbe17b3de3e5ac4ef06b759da5466711271'),
 ('legacy32','3.8.10','win32','760dc79bcb434ee80b1001a30bb6f798287881851bac6d8137867894d40ef1fc')]

def run(*cmd):
    subprocess.run([str(a) for a in cmd],check=True)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def unified_icon_preview():
    """Derive the window logo from the same ICO embedded into every EXE and shortcut."""
    raw=(ROOT/'Uz.ico').read_bytes()
    count=int.from_bytes(raw[4:6],'little')
    candidates=[]
    for i in range(count):
        entry=raw[6+i*16:22+i*16]
        width=entry[0] or 256
        size=int.from_bytes(entry[8:12],'little')
        offset=int.from_bytes(entry[12:16],'little')
        image=raw[offset:offset+size]
        if image.startswith(b'\x89PNG\r\n\x1a\n'):
            candidates.append((width,image))
    if not candidates:
        raise RuntimeError('Uz.ico tarkibida PNG ko‘rinishidagi belgi topilmadi.')
    width,image=max(candidates,key=lambda item:item[0])
    (ROOT/'assets'/'mark.png').write_bytes(image)
    print('Unified window logo from Uz.ico',width,flush=True)

def test():
    if '--reuse' not in sys.argv or not DB.is_file():
        build_db()
    bake_indexes()
    with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as db:
        assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
        stats=dict(db.execute('select * from stats'))
        assert stats['unique_vocabulary']>=500000
        print(stats,flush=True)
    for script in ('r82.py','golden82.py','autostart22.py','startup_panel22.py','session_window_retry.py','office_retry.py','spelling_defaults.py','test_keyboard.py','validate.py','selection_test.py','rapid.py','office_v4.py','morph6.py','v8.py','live_check.py','integration9.py','fixes91.py','send_r7.py','repair.py','idle71.py','r72.py','r73.py','session_recovery.py','ppt74.py','windows_routes.py','stress74.py','r8_core.py','r8_health.py','r8_space.py','r81.py','space811.py','unlock812.py','documents.py'):
        run(sys.executable,'-B','-X','utf8',ROOT/'tests'/script)

def machine(p):
    with p.open('rb') as file:
        assert file.read(2)==b'MZ',p
        file.seek(60)
        file.seek(struct.unpack('<I',file.read(4))[0])
        assert file.read(4)==b'PE\0\0'
        return struct.unpack('<H',file.read(2))[0]

def runtime(label,version,arch,sha):
    folder=BUILD/label
    if folder.exists():shutil.rmtree(folder)
    folder.mkdir(parents=True)
    abi='312' if label=='modern' else '38'
    platform='win_amd64' if arch=='amd64' else 'win32'
    wheel=DEPS/'wheels'/f'pywin32-308-cp{abi}-cp{abi}-{platform}.whl'
    if not wheel.exists():
        run(sys.executable,'-m','pip','download','--only-binary=:all:','--no-deps','--platform',platform,'--python-version',abi,'--dest',wheel.parent,'pywin32==308')
    if digest(wheel)!={'modern':'00b3e11ef09ede56c6a43c71f2d31857cf7c54b0ab6e78ac659497abd2834f47','legacy32':'5794e764ebcabf4ff08c555b31bd348c9025929371763b2183172ff4708152f0','legacy64':'3b92622e29d651c6b783e368ba7d6722b1634b8e70bd376fd7610fe1992e19de'}[label]:
        raise ValueError('pywin32 checksum')
    with zipfile.ZipFile(wheel) as z:
        for member in z.namelist():
            if member in ('win32com/__init__.py','win32com/util.py') or (member.startswith('win32com/client/') and member.endswith('.py')):
                z.extract(member,folder)
        for entry in ['win32/win32api.pyd','win32/win32event.pyd','win32/lib/winerror.py','win32/lib/win32timezone.py','pythoncom.py','win32/lib/pywintypes.py','win32/_win32sysloader.pyd','pywin32_system32/pythoncom'+abi+'.dll','pywin32_system32/pywintypes'+abi+'.dll','win32/license.txt','win32com/License.txt']:
            (folder/(entry.replace('/','-') if entry.endswith('txt') else Path(entry).name)).write_bytes(z.read(entry))
    archive=DEPS/(arch+version)/'embed.zip'
    if not archive.exists():
        name=f'python-{version}-embed-{arch}.zip'
        archive=BUILD/name
        if not archive.is_file():
            with urlopen(f'https://www.python.org/ftp/python/{version}/'+name,timeout=120) as res:
                archive.write_bytes(res.read())
    if digest(archive)!=sha:raise RuntimeError('Python archive hash mismatch '+str(archive))
    with zipfile.ZipFile(archive) as z:
        for member in z.namelist():
            if member.lower() not in ('python.exe','python.cat'):
                z.extract(member,folder)
    t=Path(os.getenv('USK_TK_'+label.upper(),str(DEPS/(version+'_'+arch))))
    for f in ['_tkinter.pyd','tcl86t.dll','tk86t.dll']+(['zlib1.dll'] if label=='modern' else []):
        shutil.copy2(t/'DLLs'/f,folder)
    for d in ('tcl8.6','tk8.6','tcl8'):
        shutil.copytree(t/'tcl'/d,folder/'tcl'/d,ignore=shutil.ignore_patterns('demos','tests','*.lib'))
    shutil.copytree(t/'Lib'/'tkinter',folder/'tkinter',ignore=shutil.ignore_patterns('__pycache__','*.pyc','test'))
    for dll in ('usk_ken.dll','usk_tsf.dll'):
        shutil.copy2(BUILD/('x86_64' if arch=='amd64' else 'i686')/dll,folder)
    for p in folder.iterdir():
        if p.suffix.lower() in ('.exe','.dll','.pyd'):
            assert machine(p)==(0x8664 if arch=='amd64' else 0x14c),p
    for f in ('pythonw.exe','tkinter/__init__.py','tcl/tcl8.6/init.tcl','tcl/tk8.6/tk.tcl','_sqlite3.pyd','_ctypes.pyd'):
        assert (folder/f).is_file(),f
    if sys.platform=='win32':
        run(folder/'pythonw.exe','-B',ROOT/'tests/smoke.py')
    print('Runtime checks OK',label,version,arch,flush=True)

def common():
    unified_icon_preview()
    assert (RUNTIME/'uz3.klm').stat().st_size==113067140
    for item in RUNTIME.iterdir():
        if item!=DB and item.name not in ('roots.gz','restore99.db','uz_words.idx','en_words.idx','uz3.klm','uz5.klm','variants3.gz'):
            if item.is_dir():shutil.rmtree(item)
            else:item.unlink()
    for f in ['data/ken3.gz','data/weights7.gz','src/launch.pyw','src/smart_keyboard.py','src/panel.py','src/file_converter.py','Uz.ico','Pause.ico','assets/mark.png','Manrope-OFL.txt','PRIVACY.md','SOURCES.md','README.md','LICENSE']:
        shutil.copy2(ROOT/f,RUNTIME)
    for p in [*ROOT.glob("src/*.py"),*ROOT.glob("assets/titanium*.png")]:shutil.copy2(p,RUNTIME)
    for p in ROOT.glob('assets/v4*.png'):shutil.copy2(p,RUNTIME)
    for p in ROOT.glob('Manrope-*.ttf'):shutil.copy2(p,RUNTIME)

def package():
    makensis=os.getenv('MAKENSIS') or shutil.which('makensis')
    if not makensis:
        if sys.platform=='win32':
            makensis=r'C:\Program Files (x86)\NSIS\makensis.exe'
        else:
            makensis=DEPS/'ns/usr/bin/makensis'
            os.environ['NSISDIR']=str(DEPS/'ns/usr/share/nsis')
    for src,dest in [('installer/Setup.nsi',BUILD),('installer/Launcher.nsi',APP),('Uz.ico',BUILD)]:
        shutil.copy2(src,dest)
    files=set()
    dirs=set()
    for folder in [RUNTIME]+[BUILD/t[0] for t in TARGETS]:
        for p in folder.rglob('*'):
            name=str(p.relative_to(folder)).replace('/','\\')
            (files if p.is_file() else dirs).add(name)
    lines=['Delete "$INSTDIR\\runtime\\'+name+'"' for name in sorted(files)]
    lines+=['RMDir "$INSTDIR\\runtime\\'+d+'"' for d in sorted(dirs,reverse=True)]
    lines.append('RMDir "$INSTDIR\\runtime"')
    (BUILD/'remove-runtime.nsh').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
    with zipfile.ZipFile(BUILD/'UzSmartKeyboard-Source.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(ROOT.rglob('*')):
            rel=p.relative_to(ROOT)
            if p.is_file() and (rel.parts[0] in ('src','installer','tests','data','assets','.github','native') or str(rel) in
                ('R77.md','R81-STATUS.md','R812-AUTOSTART-STATUS.md','README.md','SOURCES.md','PRIVACY.md','SIGNING.md','LICENSE','build.py','build_exe.py','prepare_r77.py','roots.gz','requirements.txt','requirements-dev.txt','dictionary.py','mesh.py','Uz.ico','Pause.ico','Manrope-OFL.txt') or rel.match('Manrope-*.ttf')) and '__pycache__' not in rel.parts:
                z.write(p,rel)
    for file in [APP/'Launcher.nsi',BUILD/'Setup.nsi']:
        prefix='/' if sys.platform=='win32' else '-'
        run(makensis,prefix+'INPUTCHARSET','UTF8',prefix+'V2',file)
    DIST.mkdir(exist_ok=True)
    exe=DIST/INSTALLER
    shutil.copy2(BUILD/INSTALLER,exe)
    shutil.copy2(BUILD/'UzSmartKeyboard-Source.zip',DIST/SOURCES)
    sums=''.join(digest(f)+'  '+f.name+'\n' for f in [exe,DIST/SOURCES])
    (DIST/'SHA256SUMS.txt').write_text(sums,encoding='ascii')
    print(sums)

if __name__=='__main__':
    from prepare_r77 import prepare
    prepare()
    if '--skip-tests' in sys.argv:
        if not DB.is_file():build_db()
        bake_indexes()
    else:
        test()
    if '--test-only' not in sys.argv:
        common()
        for entry in TARGETS:runtime(*entry)
        package()
