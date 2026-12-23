"""Exercise service ownership and retry timing without creating a native window."""
import queue
import sys
import threading
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, 'src')
import smart_keyboard as k

owner = Mock()
owner.stop = threading.Event()
owner.session_events.get.side_effect = queue.Empty
clock = [0]
def service():
    clock[0] += 1
    if clock[0] == 12:
        owner.stop.set()
owner.service.side_effect = service
host = Mock()
with patch.object(k, 'os', SimpleNamespace(name='nt')), patch.object(
    k.time, 'monotonic', side_effect=lambda: clock[0]
), patch.object(k, 'SessionHost', side_effect=[OSError('window unavailable'), host]) as create:
    k.Keyboard.session_loop(owner)
assert create.call_count == 2
assert host.pump.call_count == 2
owner.note_skip.assert_called_once_with('session_window')
host.close.assert_called_once_with()
print('Transient session window failure recovered after 10 simulated seconds')

def check_desktop(name, is_input):
    api = Mock()
    api.GetThreadDesktop.return_value = 1
    def query(handle, kind, dest, size, needed):
        if kind == 2:
            if name is None:
                return 0
            dest.value = name
        else:
            dest._obj.value = is_input
        return 1
    api.GetUserObjectInformationW.side_effect = query
    with patch.object(k, 'os', SimpleNamespace(name='nt')), patch.object(
        k, 'user', api, create=True
    ), patch.object(k, 'GetCurrentThreadId', return_value=1, create=True):
        return k.input_desktop_active()

for name in ('Winlogon', 'Disconnect', 'Screen-Saver'):
    assert check_desktop(name, True) is False
assert check_desktop(None, True) is None
assert check_desktop('Default', False) is False
assert check_desktop('Default', True) is True
print('Secure and unidentified desktops blocked in simulated Win32 responses')
