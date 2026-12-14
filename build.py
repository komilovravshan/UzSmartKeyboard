"""Recreate the Windows package in a disposable build directory."""
import os,sys,shutil,hashlib,subprocess,zipfile
from pathlib import Path
from urllib.request import urlopen
from dictionary import build_db

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
BUILD=ROOT/'build'
DIST=ROOT/'dist'
APP=BUILD/'app'
RUNTIME=APP/'runtime'
VERSION='2.1.3'
INSTALLER=f'UzSmartKeyboard-Setup-{VERSION}-x64.exe'
EMBED='python-3.12.10-embed-amd64.zip'
DIGEST='4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'

def run(*cmd):
    subprocess.run(cmd,check=True)

def test():
    build_db()
    for script in ('test_keyboard.py','validate.py'):
        run(sys.executable,'-B',str(ROOT/'tests'/script))

def runtime():
    path=os.getenv('UZ_CPYTHON_ZIP')
    if path:
        archive=Path(path).resolve()
    else:
        archive=BUILD/EMBED
        with urlopen('https://www.python.org/ftp/python/3.12.10/'+EMBED,timeout=120) as r:
            archive.write_bytes(r.read())
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=DIGEST:
        raise RuntimeError('Python archive hash mismatch')
    with zipfile.ZipFile(archive) as z:
        for member in z.namelist():
            if member.lower() not in ('python.exe','python.cat'):
                z.extract(member,RUNTIME)
    t=Path(os.getenv('UZ_TK_HOME',sys.base_prefix))
    for f in ['_tkinter.pyd','tcl86t.dll','tk86t.dll','zlib1.dll']:
        shutil.copy2(t/'DLLs'/f,RUNTIME)
    for folder in ('tcl8.6','tk8.6','tcl8'):
        shutil.copytree(t/'tcl'/folder,RUNTIME/'tcl'/folder)
    shutil.copytree(t/'Lib/tkinter',RUNTIME/'tkinter',ignore=shutil.ignore_patterns('__pycache__','*.pyc','test'))
    for f in ['src/launch.pyw','src/smart_keyboard.py','Uz.ico']:
        shutil.copy2(ROOT/f,RUNTIME)
    if sys.platform=='win32':
        run(RUNTIME/'pythonw.exe','-B',ROOT/'tests/smoke.py')

def package():
    makensis=os.getenv('MAKENSIS') or shutil.which('makensis') or r'C:\Program Files (x86)\NSIS\makensis.exe'
    for src,dest in [('installer/Setup.nsi',BUILD),('installer/Launcher.nsi',APP),('Uz.ico',BUILD)]:
        shutil.copy2(src,dest)
    lines=[]
    for p in sorted(RUNTIME.rglob('*'),reverse=True):
        name=str(p.relative_to(APP)).replace('/','\\')
        lines.append(('Delete ' if p.is_file() else 'RMDir ')+'"$INSTDIR\\'+name+'"')
    lines.append('RMDir "$INSTDIR\\runtime"')
    (BUILD/'remove-runtime.nsh').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
    with zipfile.ZipFile(BUILD/'UzSmartKeyboard-Source.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(ROOT.rglob('*')):
            rel=p.relative_to(ROOT)
            if p.is_file() and (rel.parts[0] in ('src','installer','tests','data','.github') or str(rel) in
                ('README.md','PRIVACY.md','SIGNING.md','LICENSE','build.py','dictionary.py','Uz.ico','.gitattributes','.gitignore')) and '__pycache__' not in rel.parts:
                z.write(p,rel)
    for file in [APP/'Launcher.nsi',BUILD/'Setup.nsi']:
        run(makensis,'-INPUTCHARSET','UTF8','-V2',file)
    DIST.mkdir(exist_ok=True)
    exe=DIST/INSTALLER
    shutil.copy2(BUILD/INSTALLER,exe)
    digest=hashlib.sha256(exe.read_bytes()).hexdigest()
    (DIST/'SHA256SUMS.txt').write_text(digest+'  '+exe.name+'\n')
    print(digest,exe.name)

if __name__=='__main__':
    if BUILD.exists(): shutil.rmtree(BUILD)
    test()
    if '--test-only' not in sys.argv:
        runtime()
        package()
