"""Run Windows dependency and GUI initialization without hooks or real input."""
import os,sys
from pathlib import Path
runtime=Path(__file__).resolve().parents[1]/'build/app/runtime'
sys.path.insert(0,str(runtime))
for var,folder in [('TCL_LIBRARY','tcl8.6'),('TK_LIBRARY','tk8.6')]:
    os.environ[var]=str(runtime/'tcl'/folder)
import tkinter as tk
import smart_keyboard as k
k.native()
app=tk.Tk()
app.withdraw()
app.iconbitmap(default=str(runtime/'Uz.ico'))
app.update_idletasks()
app.destroy()
assert k.Engine(runtime/'smart_uz_kb.db').convert("O'zbekiston")=='Özbekiston'
print('Windows ABI, Tk, ICO and bundled database OK')
