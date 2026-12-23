"""Deterministic event replay. No native hooks or actual user text."""
import sys,threading,time,queue,statistics
sys.path.insert(0,'src')
import smart_keyboard as k
from language import converted
engine=k.Engine('build/app/runtime/smart_uz_kb.db')
engine.ng=True
b=k.Keyboard.__new__(k.Keyboard)
b.engine=engine;b.serial=0;b.target=(1,2);b.active=True;b.pending=False
b.wakeup=threading.Event();b.jobs=queue.Queue();b.status=queue.Queue()
k.focus_id=lambda:(1,2)
k.GetKeyState=lambda n:0
k.GetKeyboardLayout=lambda n:0x409
k.GetWindowThreadProcessId=lambda *a:1
k.down=lambda n:False
out=[]
def simulate(events):
    cursor=len(out)
    for key,flag in events:
        if flag==1 and key==37:cursor-=1
        elif flag==1 and key==39:cursor+=1
        elif flag==0 and key==8:cursor-=1;out.pop(cursor)
        elif flag in (0,4):out.insert(cursor,chr(key));cursor+=1
        assert 0<=cursor<=len(out)
    assert cursor==len(out)
    return len(events)
k.count_sent=simulate
timings=[]
def type_fast(raw,expected,app):
    b.reset()
    out.clear()
    for c in raw:
        b.ready=((1,2),app,time.monotonic())
        vk={"'":222,chr(96):192,'.':190,',':188}.get(c,ord(c.upper()))
        start=time.perf_counter_ns()
        eaten=b.key(vk,False)
        if c in ' ,.':timings.append(time.perf_counter_ns()-start)
        if not eaten:out.append(c)
        b.key(vk,True)
    from diagnostics8 import classify_case
    error=classify_case(raw,expected,''.join(out),'transport')
    assert error is None,(error,''.join(out),expected)
    assert b.jobs.empty()
raw="wordda yozsam ishlayapti. ctrl alt r ishlamayapti . mana hozirgi senga yozgan xabarimda ham toliq ishlagani yoq "
expected='wordda yozsam işlayapti. ctrl alt r işlamayapti . mana hozirgi seŋa yozgan xabarimda ham töliq işlagani yöq '
for app in ('chrome.exe','telegram.exe','ayugram.exe','ayugramdesktop.exe'):
    type_fast(raw,expected,app)
    type_fast("o' g' sh ch ng shahar choy yangi o'zbekiston o"+chr(96)+"rik bolmaydi boladi bolmayapti chiroqni yoq ",'ö ğ ş ç ŋ şahar çoy yaŋi özbekiston örik bölmaydi böladi bölmayapti çiroqni yoq ',app)
for i in range(1000):
    type_fast("shahar choy yangi o'zbek bolmaydi toliq ishlayapti. ","şahar çoy yaŋi özbek bölmaydi töliq işlayapti. ",'chrome.exe')
assert converted(raw,engine)[0]==expected
assert converted("toliq TO'LIQ O‘ZBEK Oʻrik Gʻalaba sh ch ng yoq chiroqni yoq",engine)[0]=='töliq TÖLIQ ÖZBEK Örik Ğalaba ş ç ŋ yoq çiroqni yoq'
engine.auto_restore=False
assert engine.convert('bolmaydi')=='bolmaydi' and engine.convert("o'")=='ö'
engine.auto_restore=True;engine.disabled=frozenset(("o'",))
assert engine.convert('toliq')=='toliq' and engine.convert("o'")=="o'"
print('7000 replacements, simulated fast typing, 4 app IDs passed. Delimiter median / p95 us',statistics.median(timings)/1000,sorted(timings)[int(.95*len(timings))]/1000)
type_fast("sh ch ng o' g' ","ş ç ŋ o' ğ ",'chrome.exe')
engine.disabled=frozenset()
type_fast("shu choy uchun ish eng tong senga oylayman oyin ogriq bolsin ","şu çoy uçun iş eŋ toŋ seŋa öylayman öyin oğriq bölsin ",'ayugram.exe')
for key in (187,113,107):
    out.clear()
    b.ready=((1,2),'excel.exe',time.monotonic())
    assert not b.key(key,False)
    for vk in [83,72,65,72,65,82,32,13]:
        assert not b.key(vk,False)
    assert not out and b.jobs.empty()
print('Formula mode passthrough OK')
raw5='osha yani bitta sozda alishtirish bolsa ishlamayapti masalan osha. inglizchani ham alishtirish off bolsa osha bazadagi sozdan chiqmasa faqat harfni alishtiradi. juda kop sozlarda ishlamayapti. '
expected5='öşa yani bitta sözda aliştiriş bölsa işlamayapti masalan öşa. iŋlizçani ham aliştiriş off bölsa öşa bazadagi sözdan çiqmasa faqat harfni aliştiradi. juda köp sözlarda işlamayapti. '
for app in ('winword.exe','chrome.exe','telegram.exe','ayugram.exe','msedge.exe'):
    type_fast(raw5,expected5,app)
    type_fast("o'sha osha oglim ogir dost yol qoshish sozdan kop ozbekcha shchngxyz shop chat short shell change shopping ", "öşa öşa öğlim oğir döst yöl qöşiş sözdan köp özbekça şçŋxyz shop chat short shell change shopping ",app)
assert converted(raw5,engine)[0]==expected5
assert converted('Osha OSHA oşa ösha shşchŋ qongiroq',engine)[0]=='Öşa ÖŞA öşa öşa şşçŋ qönğiroq'
engine.disabled=frozenset(["o'"])
assert engine.convert('osha')=='oşa' and engine.convert('ogil')=='oğil'
engine.disabled=frozenset(['sh'])
assert engine.convert('osha')=='ösha'
engine.disabled=frozenset()
assert engine.stats['expanded_forms']>7000000
print('V5 message, 5 simulated clients, partial conversion, English OFF, independent switches OK')
raw501='qoyadigan sozi sozini sozining sozidan sozidagi qoyadiganlar qoyaman qoyasiz qoyayotgan qoyayapti qoyilganini qoymaslik sozlama sozlamalar qoyil shop '
expected501='qöyadigan sözi sözini söziniŋ sözidan sözidagi qöyadiganlar qöyaman qöyasiz qöyayotgan qöyayapti qöyilganini qöymaslik sozlama sozlamalar qoyil shop '
for app in ('telegram.exe','chrome.exe','winword.exe','ayugram.exe','msedge.exe'):
    type_fast(raw501,expected501,app)
assert converted(raw501,engine)[0]==expected501
assert converted('QOYADIGAN Sozi SOZI',engine)[0]=='QÖYADIGAN Sözi SÖZI'
engine.auto_restore=False
assert engine.convert('sozi')=='sozi' and engine.convert('qoyadigan')=='qoyadigan'
engine.auto_restore=True
print('V501 forms, case, exclusions and auto-restore toggle passed')
for app in ('telegram.exe','chrome.exe','winword.exe','ayugram.exe','msedge.exe'):
    type_fast('ozim sharm shar mana buni ozing kor shar shari sharni sharlar share sharing sharp ', 'özim şarm şar mana buni öziŋ kör şar şari şarni şarlar share sharing sharp ',app)
assert converted('özim şarm shar mana buni öziŋ kor shar ?',engine)[0]=='özim şarm şar mana buni öziŋ kör şar ?'
assert converted('SHAR Shar share Share sharp',engine)[0]=='ŞAR Şar share Share sharp'
engine.disabled=frozenset(['sh'])
assert engine.convert('shar')=='shar'
print('V502 shar, shari, ozing kor and English protections passed')
engine.disabled=frozenset()
for app in ('winword.exe','telegram.exe','chrome.exe','ayugram.exe','msedge.exe'):
    type_fast("bosh boshla boshlamoq boshlanish boshlayotganlarimizdan boshatmoq bo'sh xona bosh. organayotganlarimizdan qoshganingizda qogozlarimizdan ", "boş boşla boşlamoq boşlaniş boşlayotganlarimizdan böşatmoq böş xona böş. örganayotganlarimizdan qöşganiŋizda qoğozlarimizdan ",app)
print('V6 physical-key replay on five simulated clients passed')
message='chiroq yana birdan ochdi. eshikni sekin ochdi. xona hozir ham bosh. shoshilish yangi choy osha qogoz qongiroq ogil qishloq shop share '
result='çiroq yana birdan öçdi. eşikni sekin oçdi. xona hozir ham böş. şoşiliş yaŋi çoy öşa qoğoz qönğiroq öğil qişloq shop share '
for app in ('winword.exe','telegram.exe','ayugram.exe','msedge.exe','chrome.exe'):
    type_fast(message,result,app)
assert converted(message,engine)[0]==result
print('V7 mixed sentences, context reset, three prior words, 5 app mocks passed')
if '--stress' in sys.argv:
    timings.clear()
    apps=('winword.exe','telegram.exe','ayugram.exe','msedge.exe','chrome.exe')
    for it in range(5000):type_fast(message,result,apps[it%5])
    print('Repeated phrase words',len(message.split())*5000,'p95 simulated delimiter us',sorted(timings)[int(.95*len(timings))]/1000)
