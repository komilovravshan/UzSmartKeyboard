import runpy,time
from unittest.mock import patch,Mock
a=runpy.run_path('tests/rapid.py')
b,k,f=[a[x] for x in ('b','k','type_fast')]
for app in ('chrome.exe','telegram.exe','ayugram.exe','whatsapp.exe'):
    for mode in ('Auto','Ctrl+V'):
        b.mode=mode
        f('mashina\r','maşina\r',app)
        f('mashina','mashina',app)
        b.send_hit=((1,2),30,42,time.monotonic())
        assert b.click_batch(30,42)==k.tap(8)*5+k.unicode_keys('şina')
        assert not b.click_batch(30,43)
        b.pending=True
        assert not b.click_batch(30,42)
        b.pending=False
        b.send_hit=((1,2),30,42,time.monotonic()-1)
        assert not b.click_batch(30,42)
def check(label,kind):
    buf=k.C.create_unicode_buffer(label)
    def method(obj,slot,*args):
        def invoke(*values):
            if slot!=2:values[-1]._obj.value={7:10,21:kind,28:1,35:0,23:k.C.addressof(buf)}[slot]
            return 0
        return invoke
    with patch.object(k,'method',method),patch.object(k,'GetPhysicalCursorPos',return_value=True,create=True),patch.object(k,'WindowFromPhysicalPoint',return_value=2,create=True),patch.object(k,'GetAncestor',return_value=1,create=True),patch.object(k.C,'WinDLL',return_value=Mock(),create=True):
        return k.send_button(3,(1,2))
for name in ('Send message','Отправить','Yuborish'):assert check(name,50000)
assert not check('Cancel',50000) and not check('Send',50004)
print('R7 mashina immediate Enter, confirmed Send, wrong position, non-button, stale and pending tests passed')
