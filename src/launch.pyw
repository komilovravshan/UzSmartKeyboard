"""Windows app entry point. No keystrokes or user content are logged."""
import sys,os
sys.dont_write_bytecode=True
base=os.path.dirname(os.path.abspath(__file__))
os.chdir(base)
os.environ['TCL_LIBRARY']=os.path.join(base,'tcl','tcl8.6')
os.environ['TK_LIBRARY']=os.path.join(base,'tcl','tk8.6')
def report(kind,error,trace):
    import ctypes
    where=''
    if trace:
        while trace.tb_next:
            trace=trace.tb_next
        where=os.path.basename(trace.tb_frame.f_code.co_filename)+'  '+str(trace.tb_lineno)
    ctypes.windll.user32.MessageBoxW(None,where+'\n'+kind.__name__+' — '+str(error)[:460],
                                    'UzSmartKeyboard 2.1.3 — Xato',0x10010)
sys.excepthook=report
try:
    import smart_keyboard
    smart_keyboard.gui()
except Exception:
    report(*sys.exc_info())
    sys.exit(1)
