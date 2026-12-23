"""Deterministic Office dispatch tests. No installed Office required."""
import sys
sys.path.insert(0,'src')
import selection as s
from smart_keyboard import Engine
e=Engine('build/app/runtime/smart_uz_kb.db')
e.ng=True
class D:
    def __init__(self,**params):self.__dict__.update(params)
    def GetIDsOfNames(self,lcid,key):return key
    def Invoke(self,key,loc,mode,out,*args):
        if mode==4:
            setattr(self,key,args[0]);return
        val=getattr(self,key)
        return val(*args) if callable(val) else val
class Span(D):
    @property
    def Text(self):
        return self.obj.Value2[self.i:self.i+self.n]
    @Text.setter
    def Text(self,value):
        src=self.obj.Value2
        self.obj.Value2=src[:self.i]+value+src[self.i+self.n:]
class Cell(D):
    def Characters(self,start,length):return Span(obj=self,i=start-1,n=length)
def cell(v,formula=False,merge=False,link=False):
    return Cell(Value2=v,HasFormula=formula,MergeCells=merge,Hyperlinks=D(Count=int(link)))
rows=[cell('Chiroq ochdi'),cell('shahar',True),cell(123),cell('=shahar'),cell('choy',merge=True),cell('yangi',link=True),cell('shahar qogoz'),cell('qogoz',True),cell(None)]
sel=D(Areas=D(Count=1),Cells=D(CountLarge=len(rows),Item=lambda n:rows[n-1]))
sheet=D(Selection=sel,ActiveWorkbook=D(ReadOnly=False),ActiveSheet=D(ProtectContents=False,UsedRange=sel))
assert s.sheets(sheet,e,lambda:None)>0
assert [c.Value2 for c in rows]==['Çiroq öçdi','shahar',123,'=shahar','choy','yangi','şahar qoğoz','qogoz',None]
sheet.ActiveSheet.ProtectContents=True
try:s.sheets(sheet,e,lambda:None);assert False
except s.Cancelled:pass
print('Excel simulated formulas, mixed cells, protection, hyperlinks and numeric guards OK')
class Slide(Cell):
    @property
    def Text(self):return self.Value2
    @property
    def Length(self):return len(self.Value2)
slide=Slide(Value2='Eshikni ochdi. Chiroq ochdi.')
history=[]
ppt=D(ActiveWindow=D(Selection=D(Type=3,TextRange=slide)),StartNewUndoEntry=lambda:history.append(1))
assert s.slides(ppt,e,lambda:None)>0
assert slide.Text=='Eşikni oçdi. Çiroq öçdi.' and history==[1]
ppt.ActiveWindow.Selection.Type=1
try:s.slides(ppt,e,lambda:None);assert False
except s.Cancelled:pass
print('PowerPoint simulated text ranges and non-text selection guard OK')
pc=D(IID_IDispatch='dispatch',GetActiveObject=lambda name:D(QueryInterface=lambda i:D(ActiveWindow=D(Hwnd=100))))
assert s.active_office(pc,'Word',(100,200),lambda:None)
s.handle=lambda hwnd:'unrelated'
try:s.active_office(pc,'Word',(102,202),lambda:None);assert False
except s.Cancelled:pass
print('Window identity guard OK')
