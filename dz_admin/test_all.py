
# -*- coding: utf-8 -*-
"""Автотесты логики DZ-сервер (без GUI)."""
import importlib.util, os, re, shutil, sys, tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location("dz", "DZServer.py")
dz = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dz)

passed = failed = 0
def check(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1; print(f"  OK   {name}")
    else:
        failed += 1; print(f" FAIL  {name}  {extra}")

print("== 1. serverDZ.cfg ==")
text = 'Hostname = "Test";\nMaxPlayers = 60;\n// comment\nPassword="";'
vals = dz.parse_server_cfg(text)
check("parse_server_cfg", vals.get("Hostname") == '"Test"' and vals.get("MaxPlayers") == "60", str(vals))
new, changed = dz.apply_cfg_edits(text, {"Hostname": "New Name", "MaxPlayers": "80"})
check("apply_cfg_edits", 'Hostname = "New Name"' in new and "MaxPlayers = 80" in new and "// comment" in new)
check("format_cfg_value число", dz.format_cfg_value("60") == "60")
check("format_cfg_value текст", dz.format_cfg_value("hi") == '"hi"')
cfg = dz.make_server_cfg("MyServer", "PASS123")
check("make_server_cfg", 'Hostname = "MyServer"' in cfg and 'PasswordAdmin = "PASS123"' in cfg)

print("== 2. Папки сервера/миссии/storage ==")
tmp = tempfile.mkdtemp()
srv = Path(tmp) / "srv"
mis = srv / "mpmissions" / "dayzOffline.chernarusplus" / "db"
mis.mkdir(parents=True)
(mis / "types.xml").write_text("<types></types>", encoding="utf-8")
deep = srv / "steamcmd" / "steamapps" / "common" / "DayZServer"
deep.mkdir(parents=True)
(deep / "DayZServer_x64.exe").write_text("")
check("find_missions", [p.name for p in dz.find_missions(str(srv))] == ["dayzOffline.chernarusplus"])
check("find_exe", dz.find_exe(str(deep)).endswith("DayZServer_x64.exe"))
check("find_server_dir_smart", dz.find_server_dir_smart(str(srv)) == str(deep))
st = mis.parent / "storage_1" / "data"
st.mkdir(parents=True)
(st / "events.bin").write_text("")
check("find_storage_dirs", [p.name for p in dz.find_storage_dirs(str(srv), "dayzOffline.chernarusplus")] == ["storage_1"])
(srv / "serverDZ.cfg").write_text("instanceId = 2;\n", encoding="utf-8")
check("cfg_instance_id", dz.cfg_instance_id(str(srv), "serverDZ.cfg") == 2)

print("== 3. Маскировка пароля ==")
m = dz.mask_args(["sc", "+login", "user", "SEKRIT", "+quit"])
check("mask_args full", "SEKRIT" not in m and "***" in m, str(m))
m2 = dz.mask_args(["sc", "+login", "user", "+quit"])
check("mask_args token", m2 == ["sc", "+login", "user", "+quit"], str(m2))
m3 = dz.mask_args(["sc", "+login", "anonymous", "+quit"])
check("mask_args anon", m3 == ["sc", "+login", "anonymous", "+quit"], str(m3))

print("== 4. Bat-файл запуска ==")
bat = dz.make_server_bat(r"E:\Мой сервер\DZ", "DayZServer_x64.exe", "serverDZ.cfg", "2302", ["CF"], "-nolog")
check("bat кириллица+chcp", ("Мой сервер" in bat) and ("chcp 65001" in bat) and ("-mod=@CF" in bat) and ("-nolog" in bat))
pb = Path(tmp) / "t.bat"
pb.write_text(bat, encoding="utf-8", newline="")
check("bat utf-8 roundtrip", "Мой сервер" in pb.read_text(encoding="utf-8"))
check("bat порт/конфиг", "-port=2302" in bat and "-config=serverDZ.cfg" in bat and "-freezecheck" in bat)

print("== 5. DPAPI шифрование ==")
enc = dz.dpapi_encrypt("user\npass123")
check("dpapi roundtrip", bool(enc) and dz.dpapi_decrypt(enc) == "user\npass123")
check("dpapi пустой", dz.dpapi_decrypt("") == "")

print("== 6. ACF мастерской ==")
acf = '"appworkshop_221100.acf"\n{\n"AppId" 221100\n"Items"\n{\n"1559212036"\n{\n"title" "CF - Community"\n}\n"2956974408"\n{\n"title" "BaseBuildingPlus"\n}\n}\n}'
pa = Path(tmp) / "a.acf"; pa.write_text(acf, encoding="utf-8")
items = dz.parse_appworkshop_acf(pa)
check("acf parse", items == {"1559212036": "CF - Community", "2956974408": "BaseBuildingPlus"}, str(items))
check("acf пустой файл", dz.parse_appworkshop_acf(Path(tmp) / "no_such.acf") == {})

print("== 7. types.xml — оба формата ==")
xml_attr = '<types><type name="A" nominal="10" min="5" lifetime="100"/><type name="B" nominal="0" usage="Military"/></types>'
xml_child = '<types><type name="C"><nominal>4</nominal><min>2</min><lifetime>50</lifetime><usage name="Food"/></type></types>'
for label, xml, n_exp in (("attr", xml_attr, 2), ("child", xml_child, 1)):
    p3 = Path(tmp) / f"t_{label}.xml"; p3.write_text(xml, encoding="utf-8")
    root = dz.load_types(str(p3))
    total, counter = dz.types_stats(root)
    check(f"types_stats {label}", total == n_exp, str(total))
    n = dz.preview_loot(root, "*", "")
    check(f"preview_loot {label}", n == n_exp, str(n))
    changed = dz.apply_loot(root, 2.0, 1.0, "*", "")
    check(f"apply_loot count {label}", changed == n_exp, str(changed))
    dz.save_types(root, str(p3))
    txt = Path(p3).read_text(encoding="utf-8")
    if label == "attr":
        check("apply attr ×2", 'nominal="20"' in txt and 'min="10"' in txt, txt[:200])
    else:
        check("apply child ×2", "<nominal>8</nominal>" in txt and "<min>4</min>" in txt, txt[:200])
# фильтр по usage
root5 = dz.load_types(str(Path(tmp) / "t_attr.xml")) if False else None
p5 = Path(tmp) / "t_f.xml"; p5.write_text(xml_attr, encoding="utf-8")
r5 = dz.load_types(str(p5))
nf = dz.preview_loot(r5, "Military", "")
check("фильтр usage=Military", nf == 1, str(nf))
nf2 = dz.preview_loot(r5, "*", "B")
check("фильтр поиск B", nf2 == 1, str(nf2))
# min никогда > nominal
p6 = Path(tmp) / "t_min.xml"; p6.write_text('<types><type name="D" nominal="5" min="4"/></types>', encoding="utf-8")
r6 = dz.load_types(str(p6)); dz.apply_loot(r6, 0.5, 1.0, "*", ""); dz.save_types(r6, str(p6))
t6 = p6.read_text(encoding="utf-8")
nom = float(re.search(r'nominal="([^"]+)"', t6).group(1)); mn = float(re.search(r'min="([^"]+)"', t6).group(1))
check("min<=nominal ×0.5", abs(nom - 2.5) < 1e-9 and abs(mn - 2.0) < 1e-9, t6)
# lifetime множитель
p7 = Path(tmp) / "t_lt.xml"; p7.write_text('<types><type name="E" nominal="1" lifetime="100"/></types>', encoding="utf-8")
r7 = dz.load_types(str(p7)); dz.apply_loot(r7, 1.0, 3.0, "*", ""); dz.save_types(r7, str(p7))
t7 = p7.read_text(encoding="utf-8")
check("lifetime ×3", 'lifetime="300"' in t7, t7)

print("== 8. Бэкапы types.xml ==")
p8 = Path(tmp) / "db8" / "types.xml"; p8.parent.mkdir(exist_ok=True); p8.write_text("v1", encoding="utf-8")
b = dz.backup_types(p8)
p8.write_text("v2", encoding="utf-8")
check("list_backups", len(dz.list_backups(p8)) == 1)
dz.restore_backup(b, p8)
check("restore_backup", p8.read_text(encoding="utf-8") == "v1")
check("после restore 2 бэкапа", len(dz.list_backups(p8)) == 2)

print("== 9. QR-картинка (локально) ==")
try:
    img = dz.steam_qr_image("https://example.com/challenge", 200)
    check("qr image size", img.size == (200, 200), str(img.size))
except Exception as e:
    check("qr image", False, repr(e))

print("== 10. Библиотеки Steam / локальная мастерская ==")
libs = dz._steam_libraries()
check("_steam_libraries list", isinstance(libs, list) and len(libs) >= 1, str(libs))
res = dz.find_local_workshop()
check("find_local_workshop tuple", isinstance(res, tuple) and len(res) == 2)

print("== 11. cfg день/ночь + погода ==")
t11 = 'Hostname = "T";\nMaxPlayers = 60;\n'
_, added11 = dz.cfg_append_missing(t11, {"Hostname": "T2",
                                         "serverTimeAcceleration": "2",
                                         "lightingConfig": "1"})
check("cfg_append: только отсутствующие", added11 == ["serverTimeAcceleration", "lightingConfig"], str(added11))
t11b, _ = dz.cfg_append_missing(t11, {"Hostname": "T2", "serverTime": "SystemTime"})
check("cfg_append: строка дописана", 'serverTime = "SystemTime";' in t11b)
check("cfg_append: существующий не тронут", t11b.count('Hostname') == 1)
t11c, _ = dz.apply_cfg_edits(t11, {"Hostname": "T2"})
check("apply_cfg_edits: замена", 'Hostname = "T2";' in t11c)
wx = ('<?xml version="1.0"?>\n<weather reset="0" enable="0">\n'
      '    <overcast>\n        <current actual="0.45" time="120" duration="240" />\n'
      '        <limits min="0.0" max="1.0" />\n    </overcast>\n'
      '    <fog>\n        <current actual="0.05" time="120" duration="240" />\n    </fog>\n'
      '    <rain>\n        <current actual="0.0" time="120" duration="240" />\n    </rain>\n'
      '    <windMagnitude>\n        <current actual="8.0" time="120" duration="240" />\n    </windMagnitude>\n</weather>')
attrs, cur = dz.weather_parse(wx)
check("weather_parse: attrs", attrs.get("enable") == "0" and attrs.get("reset") == "0", str(attrs))
check("weather_parse: current", cur.get("overcast") == "0.45" and cur.get("windMagnitude") == "8.0", str(cur))
wx2 = dz.weather_apply(wx, "1", "1", {"overcast": "0.9", "rain": "0.7"})
a2, c2 = dz.weather_parse(wx2)
check("weather_apply: enable/reset", a2.get("enable") == "1" and a2.get("reset") == "1", str(a2))
check("weather_apply: overcast", c2.get("overcast") == "0.9", str(c2))
check("weather_apply: rain", c2.get("rain") == "0.7")
check("weather_apply: fog не тронут", c2.get("fog") == "0.05")
check("weather_apply: limits не тронуты", '<limits min="0.0" max="1.0" />' in wx2)

shutil.rmtree(tmp, ignore_errors=True)
print()
print(f"ИТОГ: PASSED={passed}  FAILED={failed}")
sys.exit(1 if failed else 0)
