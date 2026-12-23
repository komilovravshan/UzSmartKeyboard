"""Offline checks for bounded COM discovery retry and diagnostic export."""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, 'src')
import office_native as office
from diagnostics8 import export

calls=[]
def clsid(name, ident):
    return 0
def active(ident, reserved, out):
    calls.append(1)
    if len(calls) < 3:
        return -2147417846  # RPC_E_SERVERCALL_RETRYLATER
    out._obj.value = 1
    return 0

with patch.object(office, 'clsid', clsid, create=True), patch.object(office, 'active', active, create=True):
    with patch.object(office, 'Dispatch', lambda value: value):
        assert office.GetActiveObject('Word.Application') == 1
assert len(calls) == 3

with tempfile.TemporaryDirectory() as folder:
    target=Path(folder)/'nested'/'diagnostics.json'
    export(type('Owner', (), {})(), target)
    assert json.loads(target.read_text())['schema'] == 1
print('COM active-object retry and nested diagnostics export passed')
