"""Physical key simulation. Counts test transport, not lexical accuracy."""
import runpy,random,statistics
a=runpy.run_path('tests/rapid.py')
b,e,f,t=[a[x] for x in ('b','engine','type_fast','timings')]
e.autocorrect=True
b.double_space=True;b.capitalize=True;e.english=True
t.clear()
pairs=list(zip("shahar shoshilinch shoshilish shoshqaloqlik osha qogoz yangi girt yol mashina shag choy galaba togirladi to'girlab o'zbekiston shchngxyz sh ch ng".split(),"şahar şoşilinç şoşiliş şoşqaloqlik öşa qoğoz yaŋi ğirt yöl maşina şag çoy ğalaba töğriladi töğrilab özbekiston şçŋxyz ş ç ŋ".split()))
assert len(pairs)==20
rng=random.Random(74)
for app in ('chrome.exe','telegram.exe','whatsapp.exe','powerpnt.exe','winword.exe'):
 for i in range(20):
    seq=pairs*50
    rng.shuffle(seq)
    f(''.join(x+' ' for x,y in seq),''.join(y+' ' for x,y in seq),app)
 print(app,20000,'ok')
assert len(t)==100000
print('Mock delimiter p95 (microseconds)',sorted(t)[94999]/1000)
