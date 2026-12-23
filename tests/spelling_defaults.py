import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from smart_keyboard import Engine
from language import converted, old_spelling

engine = Engine('build/app/runtime/smart_uz_kb.db')
assert converted('bilaan shahar', engine)[0] == 'bilan şahar'
engine.autocorrect = False
assert converted('bilaan shahar', engine)[0] == 'bilaan şahar'
for mark in "'ʻʼ’‘´`ʹ":
    assert old_spelling('O' + mark + 'ÇDI') == 'ochdi'
assert old_spelling('O\u0308C\u0327DI') == 'ochdi'
print('Default spelling, explicit opt-out and Unicode context forms passed')
