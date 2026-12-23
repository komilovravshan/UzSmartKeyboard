"""Backspace after a generated or explicit period must not delete a letter."""
import runpy,time
a=runpy.run_path('tests/rapid.py')
b,out=a['b'],a['out']
b.double_space=True;b.capitalize=True;b.engine.english=True
def replay(raw,expected):
    out.clear();b.reset()
    for c in raw:
        b.ready=((1,2),'winword.exe',time.monotonic())
        vk=190 if c=='.' else ord(c.upper())
        if not b.key(vk,False):
            if vk==8:out.pop()
            else:out.append(c)
        b.key(vk,True)
    assert ''.join(out)==expected,(''.join(out),expected)
replay('shahar  \b\b  choy ','şahar. Çoy ')
replay('shahar. \b\b  choy ','şahar. Çoy ')
replay('shahar  \b\b choy ','şahar çoy ')
replay('shahar  \b  ','şahar.  ')
print('Period removal and re-arm passed')
