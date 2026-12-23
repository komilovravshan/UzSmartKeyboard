"""Per-user startup preferences and bounded, text-free launch diagnostics.

Windows Run is used only on an explicit Settings/installer choice. No service,
no elevation, no Task Scheduler, no override of Windows Startup Apps policy.
"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

NAME = 'UzSmartKeyboard'
PREFS = r'Software\UzSmartKeyboard'
RUN = r'Software\Microsoft\Windows\CurrentVersion\Run'


def startup_command(app, executable=None):
    app = Path(app).resolve()
    launcher = app.parent / 'UzSmartKeyboard.exe'
    if app.name != 'src' and launcher.is_file():
        return subprocess.list2cmdline([str(launcher), '--startup'])
    if app.name == 'src' and (app / 'launch.pyw').is_file():
        python = Path(executable or sys.executable).resolve()
        # The source version may be used for testing on Windows. Do not
        # leave a registry entry pointing to the console Python executable.
        if python.name.lower() == 'python.exe':
            python = python.with_name('pythonw.exe')
        if python.name.lower() == 'pythonw.exe' and python.is_file():
            return subprocess.list2cmdline([str(python), str(app / 'launch.pyw'), '--startup'])
    raise FileNotFoundError('UzSmartKeyboard launcher/pythonw.exe topilmadi.')


def read_enabled(reg):
    """New installs default ON; unreadable or invalid preferences fail OFF."""
    try:
        with reg.OpenKey(reg.HKEY_CURRENT_USER, PREFS) as key:
            value, kind = reg.QueryValueEx(key, 'Enabled')
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return kind == reg.REG_DWORD and value == 1


def read_command(reg):
    try:
        with reg.OpenKey(reg.HKEY_CURRENT_USER, RUN) as key:
            value, kind = reg.QueryValueEx(key, NAME)
        if kind != reg.REG_SZ or not isinstance(value, str):
            return ''
        return value
    except FileNotFoundError:
        return ''


def registration_state(app, reg):
    """Registration only, not a claim that Windows has enabled Startup Apps."""
    try:
        value = read_command(reg)
    except OSError:
        return 'registry_unavailable'
    if not value:
        return 'not_registered'
    try:
        expected = startup_command(app)
    except OSError:
        return 'launcher_missing'
    # Normalize the harmless quotes around a path without spaces; installer
    # always quotes it, whereas list2cmdline only quotes when needed.
    def normalized(s):
        if s.startswith('"') and s.count('"') == 2:
            pos = s.index('"', 1)
            if ' ' not in s[1:pos]:
                s = s[1:pos] + s[pos+1:]
        return s.casefold()
    return 'registered' if normalized(value) == normalized(expected) else 'path_mismatch'


def set_autostart(app, enabled, reg):
    """The user clicked Save. Verify the actual Run value after writing."""
    desired = startup_command(app) if enabled else ''
    if len(desired) > 260:
        raise OSError('Windows Run: işga tuşiriş manzili 260 belgidan uzun.')
    if read_command(reg) != desired:
        with reg.CreateKey(reg.HKEY_CURRENT_USER, RUN) as key:
            if enabled:
                reg.SetValueEx(key, NAME, 0, reg.REG_SZ, desired)
            else:
                try:
                    reg.DeleteValue(key, NAME)
                except FileNotFoundError:
                    pass
    if read_command(reg) != desired:
        raise OSError('Windows bilan işga tuşiriş sozlamasi saqlanmadi.')


class LaunchReport:
    """One atomic JSON snapshot per launch. Only fixed states/counters.

    No entered text, names of foreground windows, URLs or credentials. Do not
    use as a telemetry stream. Nothing is transmitted outside this computer.
    """
    def __init__(self, auto, path=None):
        self.path = Path(path) if path is not None else Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local') / NAME / 'startup-status.json'
        self.data = {'schema': 1, 'release': 'R7.7', 'started': int(time.time()), 'autostart_launch': bool(auto), 'stage': 'starting'}
        self.lock = threading.Lock()
        self.last = None
        self.update()

    def update(self, **fields):
        with self.lock:
            self.data.update(fields)
            if self.data == self.last:
                return
            payload = dict(self.data, updated=int(time.time()))
            tmp = self.path.with_name(self.path.name + '.' + str(os.getpid()) + '.tmp')
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf8')
                os.replace(str(tmp), str(self.path))
                self.last = self.data.copy()
            except OSError:
                try:tmp.unlink()
                except OSError:pass

    def health(self, kb):
        field=kb.ready
        approved=bool(field and kb.allowed(field[0]) and not kb.selection_only and not kb.address)
        if not kb.active: state = 'off'
        elif kb.locked: state = 'session_wait'
        elif not kb.hook_bound or kb.awaiting_bind is not None or kb.hook_error: state = 'hook_wait'
        elif kb.inspection_stalled or not kb.inspector_ready: state = 'field_inspector_wait'
        elif not kb.automatic: state = 'selection_only'
        elif not kb.groups: state = 'no_app_groups_enabled'
        else: state = 'ready'
        self.update(stage=state, desired_on=bool(kb.active), hook_bound=bool(kb.hook_bound),
                    inspector_ready=bool(kb.inspector_ready), session_locked=bool(kb.locked),
                    wts_registered=bool(kb.wts_registered), automatic=bool(kb.automatic),
                    enabled_groups=len(kb.groups),
                    approved_field=approved, provider_retries=int(getattr(kb,'uia_retries',0)),
                    monitor_restarts=int(getattr(kb,'repairs',0)),
                    input_seen=bool(kb.input_sequence), submitted_replacement=bool(kb.submitted_batches),
                    bind_acks=int(kb.bind_acks),
                    inspector_failures=int(kb.probe_failures))


_report = None


def begin(auto):
    global _report
    _report = LaunchReport(auto)
    return _report


def current():
    return _report


def failure(error):
    report = current() or begin('--startup' in sys.argv)
    code = getattr(error, 'winerror', None)
    report.update(stage='error', error_type=type(error).__name__, winerror=code if isinstance(code, int) else None)
