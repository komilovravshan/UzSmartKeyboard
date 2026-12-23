"""Restore R7.7 build inputs from the pinned public release, without running its installer."""
import gzip
import hashlib
import json
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "build/app/runtime"
ARCHIVE = "UzSmartKeyboard-R7.7-Full.zip"
URL = "https://github.com/komilovravshan/UzSmartKeyboard/releases/download/R7.7/" + ARCHIVE
SHA = "75f7ec6b147b2612e7c62a980ad165294a958f8ca3d0ad09faf09412945b6b40"
ROOT_HASH = "b1e92b5486b36ccf96020412adf1d582412211971bd2348a86562a322a386db9"
PREFIX = "UzSmartKeyboard-R7.7/"


def sha(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
        return h.hexdigest()


def archive_path():
    path = Path(os.getenv("USK_FULL_ZIP", ROOT / "build" / ARCHIVE))
    if not path.is_file():
        if "USK_FULL_ZIP" in os.environ:
            raise FileNotFoundError(path)
        print("Downloading verified R7.7 build inputs", flush=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            part = Path(tmp) / ARCHIVE
            with urllib.request.urlopen(URL, timeout=180) as src, part.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            if sha(part) != SHA:
                raise ValueError("R7.7 release archive checksum mismatch")
            part.replace(path)
    elif sha(path) != SHA:
        raise ValueError(f"Wrong R7.7 archive: {path}")
    return path


def prepare():
    RUNTIME.mkdir(parents=True, exist_ok=True)
    roots = ROOT / "roots.gz"
    if sha(roots) != ROOT_HASH:
        raise ValueError("roots.gz checksum mismatch")
    with gzip.open(roots, "rt", encoding="utf8") as f:
        main, pairs = json.load(f)
    print("Verified roots.gz", len(main), len(pairs), flush=True)
    shutil.copyfile(roots, RUNTIME / roots.name)
    for name in ("weights7.gz", "ken3.gz"):
        shutil.copy2(ROOT / "data" / name, RUNTIME / name)
    names = ["build/app/runtime/" + name for name in ("restore99.db", "uz3.klm", "variants3.gz")]
    names += [f"build/{arch}/{dll}.dll" for arch in ("i686", "x86_64") for dll in ("usk_ken", "usk_tsf")]
    with zipfile.ZipFile(archive_path()) as z:
        for entry in z.namelist():
            if entry.startswith((PREFIX + "assets/", PREFIX + "native/")) and not entry.endswith("/"):
                names.append(entry[len(PREFIX):])
        for rel in names:
            dest = ROOT / rel
            if not dest.resolve().is_relative_to(ROOT):
                raise ValueError(rel)
            if dest.exists() and not rel.startswith("build/"):
                continue
            dest.parent.mkdir(exist_ok=True, parents=True)
            with z.open(PREFIX + rel) as src, dest.open("wb") as out:
                shutil.copyfileobj(src, out)
    if sys.platform == "win32":
        arch = "x86_64" if sys.maxsize > 2**32 else "i686"
        shutil.copy2(ROOT / "build" / arch / "usk_ken.dll", RUNTIME)
    print("Restored model, native code, libraries and artwork", flush=True)


if __name__ == "__main__":
    prepare()
