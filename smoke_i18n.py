# -*- coding: utf-8 -*-
"""Smoke i18n: RU и EN через временный конфиг."""
import os, sys, json, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(os.path.join(HERE, "tcl_copy", "tcl8.6")):
    os.environ["TCL_LIBRARY"] = os.path.join(HERE, "tcl_copy", "tcl8.6")
if os.path.exists(os.path.join(HERE, "tcl_copy", "tk8.6")):
    os.environ["TK_LIBRARY"] = os.path.join(HERE, "tcl_copy", "tk8.6")
os.chdir(os.path.join(HERE, "dz_admin"))
sys.path.insert(0, os.getcwd())
import DZServer

def check(lang, expect, unexpected=None):
    tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    json.dump({"lang": lang, "eula_accepted": True}, tmp); tmp.close()
    DZServer.CONFIG_FILE = __import__("pathlib").Path(tmp.name)
    app = DZServer.App(); app.withdraw()
    title = app.title()
    navs = [app._nav_btns[k].cget("text") for k in app._nav_btns]
    app.show_section("server"); app.update_idletasks()
    app.destroy(); os.unlink(tmp.name)
    ok = all(any(e in n for e in expect) for n in ["".join(navs)])
    bad = [n for n in navs if unexpected and any(u in n for u in unexpected)]
    print(f"lang={lang}: title={title!r}")
    print("  меню:", navs)
    print("  OK" if ok and not bad else f"  ПРОВАЛ bad={bad}")

check("en", ["Server", "Item Spawner", "cfg Settings", "Update", "Install", "Mods", "Steam Account"],
      unexpected=["Сервер"])
check("ru", ["Сервер", "Спавн", "Настройки", "Обновление", "Установка", "Моды", "Аккаунт"],
      unexpected=["Item Spawner"])

# --- перестроение на месте: RU -> (ввод) -> EN -> RU ---
tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
json.dump({"lang": "ru", "eula_accepted": True}, tmp); tmp.close()
DZServer.CONFIG_FILE = __import__("pathlib").Path(tmp.name)
app = DZServer.App(); app.withdraw()
app.e_modids.insert("1.0", "1559212036\n1623711988")
app.e_serverdir.insert(0, "E:\\TestDir")
app._lang_change("EN")
app.update_idletasks()
navs_en = "".join(app._nav_btns[k].cget("text") for k in app._nav_btns)
mods_ok = "Server" in navs_en and "Item Spawner" in navs_en
keep_ok = ("1559212036" in app.e_modids.get("1.0", "end")
           and app.e_serverdir.get() == "E:\\TestDir")
kids = {k: len(fr.winfo_children()) for k, fr in app.sections.items()}
all_have_kids = all(v > 0 for v in kids.values())
print("после EN: меню англ.", mods_ok, "| ввод сохранён", keep_ok, "| виджеты", kids)
app._lang_change("RU")
app.update_idletasks()
navs_ru = "".join(app._nav_btns[k].cget("text") for k in app._nav_btns)
back_ok = "Сервер" in navs_ru and "Спавн" in navs_ru
keep_ok2 = "1559212036" in app.e_modids.get("1.0", "end")
print("после RU: меню рус.", back_ok, "| ввод сохранён", keep_ok2)
print("title:", app.title())
app.destroy(); os.unlink(tmp.name)
assert mods_ok and keep_ok and all_have_kids and back_ok and keep_ok2
print("i18n smoke завершён: ПЕРЕСТРОЕНИЕ OK")

# --- позиция меню после перестроения (баг «меню улетает вниз») ---
tmp2 = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
json.dump({"lang": "ru", "eula_accepted": True}, tmp2); tmp2.close()
DZServer.CONFIG_FILE = __import__("pathlib").Path(tmp2.name)
app2 = DZServer.App()          # БЕЗ withdraw — чтобы геометрия считалась
app2.update_idletasks()
def geo():
    app2.update()
    bar = app2._sidebar_frame
    return (bar.winfo_x(), bar.winfo_width(), app2.content.winfo_x())
x_before = geo()
app2._lang_change("EN"); x_mid = geo()
app2._lang_change("RU"); x_after = geo()
app2.destroy(); os.unlink(tmp2.name)
print("(x_меню, ширина_меню, x_контента) до:", x_before, "| EN:", x_mid, "| RU:", x_after)
for name, g in (("до", x_before), ("EN", x_mid), ("RU", x_after)):
    assert g[0] < 10, f"[{name}] меню не у левого края: {g}"
    assert g[1] > 200, f"[{name}] меню сжато (ширина {g[1]}) — улетело!"
    assert g[2] > 200, f"[{name}] контент не сдвинут вправо: {g}"
print("позиция меню: OK")
