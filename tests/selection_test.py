import sys,time,statistics
sys.path.insert(0,'src')
from language import converted,context
from smart_keyboard import Engine
import selection as s
e=Engine('build/app/runtime/smart_uz_kb.db')
e.ng=True
samples=[
 ('Eshikni ochdi. Kitobni ochdi. Chiroq ochdi. Chiroqni ochirdi. Ot yugurdi. Ot yoqdi. ochdi','Eşikni oçdi. Kitobni oçdi. Çiroq öçdi. Çiroqni öçirdi. Ot yugurdi. Öt yoqdi. oçdi'),
 ('ysxshi yaxwi yaxsi wahar sahar','ysxşi yaxwi yaxsi wahar sahar'),
 ('ozbek ozbekiston qogoz kongil ogil galaba ordak tog qongiroq gozallik oqituvchi oquvchilar ordaklarimizga mustaqillik','özbek özbekiston qoğoz köŋil öğil ğalaba ördak toğ qönğiroq gözallik öqituvçi öquvçilar ördaklarimizga mustaqillik'),
 ('yaxshi. yaxshi, yaxshi! yaxshi? yaxshi/ yaxshi: yaxshi; (yaxshi) ozbek. qogoz! kongil?', 'yaxşi. yaxşi, yaxşi! yaxşi? yaxşi/ yaxşi: yaxşi; (yaxşi) özbek. qoğoz! köŋil?')]
for a,b in samples:
    assert converted(a,e)[0]==b,converted(a,e)
    assert converted(b,e)[0]==b
for c in "'‘’ʻʼ´":
    assert converted("o"+c+"rik g"+c+"alaba",e)[0]=='örik ğalaba'
for v in ['https://shahar.uz/ochdi','user@shahar.uz','10.1000/shahar',r'C:\shahar\yangi.docx','shahar_ish','chat shell shopping short','shahar.docx','shahar()','10.1234/shahar','şahar']:
    assert converted(v,e)[0]==v,v
assert s.positions('🙂a',6,9)(1)==8
class Obj:
    def __init__(self,**props):self.__dict__.update(props)
    def GetIDsOfNames(self,lcid,name):return name
    def Invoke(self,name,lcid,flags,ret,*args):
        if flags==4:setattr(self,name,args[0]);return
        if flags==2:return getattr(self,name)
        return getattr(self,name)(*args)
class Range(Obj):
    def SetRange(self,a,b):
        assert a>=3 and b<=len(doc.value)-4
        self.Start,self.End=a,b
    @property
    def Duplicate(self):
        return Range(**self.__dict__)
    @property
    def Text(self):return doc.value[self.Start:self.End]
    @Text.setter
    def Text(self,v):doc.value=doc.value[:self.Start]+v+doc.value[self.End:]
empty=Obj(Count=0)
doc=Obj(value='sh '+samples[0][0]+' end',ReadOnly=False,ProtectionType=-1,TrackRevisions=False)
r=Range(Start=3,End=len(doc.value)-4,Fields=empty,Hyperlinks=empty,OMaths=empty,ContentControls=empty)
actions=[]
undo=Obj(CustomRecordLevel=0,StartCustomRecord=lambda name:actions.append('start'),EndCustomRecord=lambda:actions.append('end'))
app=Obj(ActiveWindow=Obj(Document=doc,Selection=Obj(Range=r)),ScreenUpdating=True,UndoRecord=undo)
old=doc.value
s.word(app,e,lambda:None)
assert doc.value=='sh '+samples[0][1]+' end'
assert actions==['start','end'] and app.ScreenUpdating
doc.value=old
doc.ReadOnly=True
try:s.word(app,e,lambda:None);assert False
except s.Cancelled:pass
assert doc.value==old
doc.ReadOnly=False
def cancel():
    if actions.count('start')==2:raise s.Cancelled
try:s.word(app,e,cancel);assert False
except s.Cancelled:pass
assert doc.value==old and actions==['start','end']*2 and app.ScreenUpdating
print('Context, protected tokens, simulated Word ranges, read-only, cancellation and UndoRecord pairing passed.')
times=[]
for word in ('shahar','ishxona','qogoz','oquvchilar','share','ordaklarimizga','qongiroq','kitob','yangi','Chiroq')*1000:
    t=time.perf_counter_ns()
    context(e,word)
    times.append(time.perf_counter_ns()-t)
print('10k word CPU median and p95 in microseconds',statistics.median(times)/1000,sorted(times)[9499]/1000)
from file_converter import xml_copy,NS
for kind,prefix,tag in [('sheet','x','si'),('slide','a','p')]:
    xml=('<p:'+tag+' xmlns:p="'+NS[prefix]+'"><p:r><p:t>sha</p:t></p:r><p:r><p:t>har</p:t></p:r></p:'+tag+'>').encode()
    fixed,n=xml_copy(xml,kind,e,lambda:True)
    assert n==1 and fixed==xml.replace(b'>sha<','>şa<'.encode())
xml=('<w:p xmlns:w="'+NS['w']+'"><w:r><w:instrText>shahar</w:instrText></w:r><w:r><w:t>sh</w:t></w:r><w:r><w:t>ahar</w:t></w:r></w:p>').encode()
assert xml_copy(xml,'word',e,lambda:True)[0]==xml.replace(b'>sh<','>ş<'.encode())
print('Office XML run boundaries and field exclusions passed')
class Omitted(Range):
    @property
    def Duplicate(self):return Omitted(**self.__dict__)
    @property
    def Text(self):
        return doc.value[self.Start:self.End].replace('#','')
    @Text.setter
    def Text(self,v):Range.Text.fset(self,v)
doc.value='sh shahar ### qogoz end'
lock=Obj(Range=Obj(Start=10,End=13))
r=Omitted(Start=3,End=len(doc.value)-4,Fields=empty,Hyperlinks=Obj(Count=1,Item=lambda n:lock),OMaths=empty,ContentControls=empty)
app.ActiveWindow.Selection.Range=r
s.word(app,e,lambda:None)
assert doc.value=='sh şahar ### qoğoz end',doc.value
assert actions[-2:]==['start','end'] and app.ScreenUpdating
print('Word with hidden protected span and independent offsets passed')

for size in (1001,501,500,350):
    doc.value='sh '+' '.join(['osha']*size)+' end'
    original=doc.value
    app.ActiveWindow.Selection.Range=Range(Start=3,End=len(doc.value)-4,Fields=empty,Hyperlinks=empty,OMaths=empty,ContentControls=empty)
    before=len(actions)
    count=s.word(app,e,lambda:None)
    assert count==size*2 and doc.value==original.replace('osha','öşa') and actions[before:]==['start','end']
print('Word simulated 350/500/501/1001 passed with one undo group')

