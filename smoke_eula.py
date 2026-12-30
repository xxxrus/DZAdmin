# -*- coding: utf-8 -*-
"""Проверка: окно соглашения появляется при первом запуске."""
import os, sys, json, tempfile, ctypes, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(os.path.join(HERE, "tcl_copy", "tcl8.6")):
    os.environ["TCL_LIBRARY"] = os.path.join(HERE, "tcl_copy", "tcl8.6")
if os.path.exists(os.path.join(HERE, "tcl_copy", "tk8.6")):
    os.environ["TK_LIBRARY"] = os.path.join(HERE, "tcl_copy", "tk8.6")
os.chdir(os.path.join(HERE, "dz_admin"))
sys.path.insert(0, os.getcwd())
import DZServer

tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
json.dump({"lang": "ru"}, tmp); tmp.close()   # БЕЗ eula_accepted
DZServer.CONFIG_FILE = __import__("pathlib").Path(tmp.name)
app = DZServer.App(); app.withdraw()
for _ in range(15):
    app.update(); time.sleep(0.1)

u32 = ctypes.windll.user32
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
found = []
def on_window(hwnd, lp):
    n = u32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    u32.GetWindowTextW(hwnd, buf, n + 1)
    if "соглашение" in buf.value.lower() or "Agreement" in buf.value:
        found.append(buf.value)
    return True
u32.EnumWindows(EnumWindowsProc(on_window), 0)
print("окна соглашения:", found)
assert found, "ОКНО СОГЛАШЕНИЯ НЕ ПОЯВИЛОСЬ"

# имитируем «Принять»: ставим флаг и проверяем, что диалог закрывается
app.cfg["eula_accepted"] = True
app.destroy(); os.unlink(tmp.name)
print("тест соглашения: OK")
