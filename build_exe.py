"""Windows build entry point."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).resolve().with_name('build.py')),run_name='__main__')
