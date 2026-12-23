import runpy,sys
from unittest.mock import patch
a=runpy.run_path('tests/rapid.py')
b,e,fast,converted=[a[x] for x in ('b','engine','type_fast','converted')]
e.autocorrect=True
from language import context
assert len(e.ken_model)==64 and len(e.ken_tri)>2000
assert context(e,'tola','ehtiyojlarini',chosen='ehtiyojlarini')=='töla'
b.double_space=b.capitalize=True
for app in ['powerpnt.exe','winword.exe','chrome.exe','telegram.exe','ayugram.exe']:
 fast('yaxsshi  bilaan  shahar.  ozbekiston ','yaxşi. Bilan. Şahar.  Özbekiston ',app)
 fast('shahar  yangi ','şahar. Yaŋi ',app)
 fast('salom. choy  qoyadigan osha ','salom. Çoy. Qöyadigan öşa ',app)
b.double_space=False
fast('shahar  yangi ','şahar  yaŋi ',app)
b.double_space=True;b.capitalize=False
fast('shahar  yangi ','şahar. yaŋi ',app)
assert converted('yaxsşi yaxsshi yaxshhi bilaan shshahar bollmaydimi bolmaydmi bolmaydimi ozbekistonn tushuntirsh ishllayapti',e)[0]=='yaxşi yaxşi yaxşi bilan şahar bölmaydimi bölmaydimi bölmaydimi özbekiston tuşuntiriş işlayapti'
d='katta ikki muammo albatta millat sakkiz tabassum'
assert converted(d,e)[0]==d
e.autocorrect=False
fast('bilaan ','bilaan ',app)
print('V8 live switches and spelling passed')
import selection as s,office_native as pc
m=runpy.run_path('tests/office_v4.py')
D=m['D']
sel=D(Type=3)
with patch.object(pc,'active',create=True),patch.object(s,'active_office',return_value=D(ActiveWindow=D(Selection=sel))):
 assert s.slide_editing((1,2))
 sel.Type=1
 assert not s.slide_editing((1,2))
print('PowerPoint editing-state simulation passed')
