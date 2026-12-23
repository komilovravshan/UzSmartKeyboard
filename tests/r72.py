import runpy
a=runpy.run_path('tests/rapid.py')
b,k,e,f=[a[x] for x in ('b','k','engine','type_fast')]
from language import converted
from file_converter import xml_copy
e.autocorrect=True
for app in ('winword.exe','powerpnt.exe','whatsapp.exe','telegram.exe','chrome.exe','ayugram.exe'):
    f("shag togirladi to'girlab yol girt shchngxyz shahar. shahar.uz shahar.txt ", "şag töğriladi töğrilab yöl ğirt şçŋxyz şahar. shahar.uz shahar.txt ",app)
    b.double_space=True
    f('shahar  choy  ','şahar. çoy. ',app)
    b.double_space=False
    f('shahar choy yangi '*100,'şahar çoy yaŋi '*100,app)
assert converted('shop #shahar shahar@mail.uz https://shahar.uz sh-123 Photoshop',e)[0]=='shop #shahar shahar@mail.uz https://shahar.uz sh-123 Photoshop'
doc=b'<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:r><w:t>shahar &amp; choy</w:t></w:r></w:p>'
assert xml_copy(doc,'word',e,lambda:True)[0]==doc.replace(b'shahar','şahar'.encode()).replace(b'choy','çoy'.encode())
print('R7.2 language, boundaries, Office cursor replay and XML OK')
