"""Windows app entry point. No keystrokes or user content are logged."""
import sys,os
sys.dont_write_bytecode=True
base=os.path.dirname(os.path.abspath(__file__))
os.chdir(base)
# Do not overwrite working system Python paths when running source.
for variable,folder in (('TCL_LIBRARY','tcl8.6'),('TK_LIBRARY','tk8.6')):
    path=os.path.join(base,'tcl',folder)
    if os.path.isdir(path):os.environ[variable]=path
def report(kind,error,trace):
    import ctypes
    try:
        import startup
        startup.failure(error)
    except Exception:pass
    where=''
    if trace:
        while trace.tb_next:
            trace=trace.tb_next
        where=os.path.basename(trace.tb_frame.f_code.co_filename)+'  '+str(trace.tb_lineno)
    ctypes.windll.user32.MessageBoxW(None,where+'\n'+kind.__name__+' — '+str(error)[:460],
                                    'UzSmartKeyboard R7.7 — Xato',0x10010)
sys.excepthook=report
try:
    import panel
    if 'R7.7 Professional' not in panel.TITLE:
        raise RuntimeError('Oyna versiyasi mos kelmadi. R7.7 ni qayta örnatiŋ.')
    import smart_keyboard
    smart_keyboard.gui()
except Exception:
    report(*sys.exc_info())
    sys.exit(1)
