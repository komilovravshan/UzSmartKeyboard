"""Independent expectations from explicit Uzbek spellings, including long suffix chains."""
import sys
sys.path.insert(0,'src')
from smart_keyboard import Engine
from language import converted
e=Engine('build/app/runtime/smart_uz_kb.db')
e.ng=True
cases={}
def translit(w):
    for a,b in [("o'",'ö'),("g'",'ğ'),('sh','ş'),('ch','ç'),('ng','ŋ')]:w=w.replace(a,b)
    return w
for root in "o'rgan o'zgartir qo'y ko'rsat qo'sh ko'chir ko'tar o'rgat o'tkaz o'tir bo'l to'ldir o'stir ".split():
    for tail in 'moq dim ding gan ganimda ganingizda ganlarimizdan mayapman mayotgan mayotganimizdan moqchiman moqchimiz moqchisiz ayotgan ayotganlarimizdan adigan adiganlarimizdan masligimizni maganingizni ishingizdan yapti'.split():
        cases[root.replace("'",'')+tail]=translit(root+tail)
for root in "boshla o'lcha bog'la o'yla o'qi to'g'rila qo'lla".split():
    for tail in 'moq gan ganlarimizdan yotgan yotganlarimizdan yapsizlar yapman mayotganlaridan masligimizni maganingizni shimizdan shingizni yman ydi yotgandim'.split():
        cases[root.replace("'",'')+tail]=translit(root+tail)
for root in "o'rdak qog'oz qo'ng'iroq o'rmon o'quvchi g'oya qo'llanma o'qituvchi g'alaba o'zbek so'z".split():
    for tail in 'lar larimizdan laringizni laringizdagi larimizning larimizga laridagilar laridagilarni larining laridan'.split():
        cases[root.replace("'",'')+tail]=translit(root+tail)
for w in 'bosh boshla boshlamoq boshlanish boshlang boshlayman boshlagan boshlayotgan boshlanmagan boshlanishidan boshlayotganlarimizdan shahar shoshilish ishonchli sharm shar'.split():
    cases[w]=translit(w)
for w in 'chat short push share shop shell shopping change English english showing sharp shifting shape charging singing song chocolate strong boshqa'.split():
    cases[w]=w if w!='boshqa' else 'boşqa'
cases.update({"bo'sh":'böş',"bo'shat":'böşat','boshat':'böşat','boshatish':'böşatiş','boshatmoq':'böşatmoq',"o'gil":'öğil',"og'il":'öğil',"qo'ngiroq":'qönğiroq',"qong'iroq":'qönğiroq','ogil':'öğil','qongiroq':'qönğiroq','qolgan':'qolgan','olma':'olma','oddiy':'oddiy'})
bad=[(w,e.convert(w),v) for w,v in cases.items() if e.convert(w)!=v]
print(len(cases),'cases',len(bad),'failures',flush=True)
if bad:
    print(' '.join(w for w,_,_ in bad[:55]))
    if '--baseline' not in sys.argv:raise AssertionError(bad[:5])
if '--baseline' not in sys.argv:
    for w,v in cases.items():
        for case in (str.upper,str.capitalize):
            assert e.convert(case(w))==case(v),(w,v,e.convert(case(w)))
    for phrase,result in [
        ("bosh boshla boshlamoq boshlanish bosh","boş boşla boşlamoq boşlaniş boş"),
        ("bosh direktor. xona bosh. bosh joy. bo'sh vaqt. bosh sahifa.",'boş direktor. xona böş. böş joy. böş vaqt. boş sahifa.'),
        ("suv oqishi. kitob oqish. chiroq ochdi. eshikni ochdi.",'suv oqişi. kitob öqiş. çiroq öçdi. eşikni oçdi.'),
        ('ogilning yosh sharm shar shahar shoshilish share shop shell','öğilniŋ yoş şarm şar şahar şoşiliş share shop shell')]:
        actual=converted(phrase,e)[0]
        assert actual==result,(actual,result)
        assert converted(actual,e)[0]==result
    e.auto_restore=False
    assert e.convert('organayotganlarimizdan')=='organayotganlarimizdan'
    assert e.convert("bo'sh")=='böş'
    e.auto_restore=True
    e.custom={'bosh':'böş'}
    assert e.convert('bosh')=='böş'
    print('Case, context, idempotence, settings and overrides passed')
for base in ('bor','ol','sot','qol','och','sol','osh','yoz','bos','top','yot'):
    for suffix in ('dim','di','gan','ganda','ayotgan','yapti','aman','moqchi','adigan','mayapman','ib','ish','ishim','masdan','sin','amiz'):
        w=base+suffix
        assert e.convert(w)==translit(w),(w,e.convert(w),translit(w))
print('176 plain verb forms passed')
