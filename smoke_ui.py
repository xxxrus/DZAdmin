# -*- coding: utf-8 -*-
# Smoke-тест: открыть каждый раздел нового интерфейса и проверить,
# что он строится, включается и содержит виджеты.
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(HERE, 'dz_admin')
if os.path.exists(os.path.join(HERE, 'tcl_copy', 'tcl8.6')):
    os.environ['TCL_LIBRARY'] = os.path.join(HERE, 'tcl_copy', 'tcl8.6')
if os.path.exists(os.path.join(HERE, 'tcl_copy', 'tk8.6')):
    os.environ['TK_LIBRARY'] = os.path.join(HERE, 'tcl_copy', 'tk8.6')
sys.path.insert(0, PROJ)
os.chdir(PROJ)

import DZServer

app = DZServer.App()
app.withdraw()

ok = 0
for key, icon, label in DZServer.NAV_ITEMS:
    try:
        app.show_section(key)
        app.update_idletasks()
        fr = app.sections[key]
        kids = fr.winfo_children()
        mapped = sum(1 for w in kids if w.winfo_ismapped())
        title = app.section_title.cget('text')
        active = app._nav_btns[key].cget('fg_color')
        print(f'{key:8s} kids={len(kids):3d} mapped={mapped:3d} title={title!r} nav_fg={active}')
        if len(kids) > 0:
            ok += 1
    except Exception as e:
        print(f'{key:8s} FAIL {e!r}')

# иконки: у каждой кнопки меню должна быть картинка, у активного — оранжевая
imgs_ok = 0
for key, _icon, _label in DZServer.NAV_ITEMS:
    b = app._nav_btns[key]
    has_img = bool(b.cget('image'))
    imgs_ok += 1 if has_img else 0
print('иконки у кнопок:', imgs_ok, 'из', len(DZServer.NAV_ITEMS))
print('логотип:', 'OK' if getattr(app, '_logo_ci', None) is not None else 'фолбэк (текст)')

# проверка переключения назад и статуса
app.show_section('server')
app.update_idletasks()
print('statusbar:', app.sb_left.cget('text')[:60])
print('side_status:', app.side_status.cget('text'))
print('иконка активного пункта:', 'оранжевая' if app._icon_image('server', True) is not None else 'нет')

app.destroy()
print('ИТОГ: разделов работает', ok, 'из', len(DZServer.NAV_ITEMS))
