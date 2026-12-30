# -*- coding: utf-8 -*-
"""
DZ-сервер — менеджер сервера DayZ
=================================
Возможности:
  • Запуск / остановка / перезапуск сервера, консоль в реальном времени
  • Редактор лута (types.xml): множители количества, фильтры по типам зданий,
    бэкапы и откат
  • Редактор serverDZ.cfg в удобном виде
  • Просмотр логов сервера

Запуск:   python DZServer.py
Требования:  pip install customtkinter
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import queue
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path

APP_TITLE = "DZ-сервер — Менеджер сервера DayZ"
APP_VERSION = "1.0.0"

# Текст пользовательского соглашения (окно при первом запуске;
# полный файл — EULA.txt в репозитории).
EULA_TEXT = """DZ-сервер (DZServer) — бесплатная утилита для администрирования
выделенных серверов DayZ.

1. СТОИМОСТЬ И ИСПОЛЬЗОВАНИЕ. Программа распространяется БЕСПЛАТНО
   («как есть»). Разрешено: личное/служебное использование,
   копирование, модификация. ЗАПРЕЩЕНО: любое коммерческое
   использование — продажа, включение в платные продукты/услуги,
   монетизация или иное коммерческое использование программы или
   её исходного кода.

2. ОТКАЗ ОТ ГАРАНТИЙ. Программа предоставляется БЕЗ ЛЮБЫХ ГАРАНТИЙ:
   разработчик не гарантирует отсутствие ошибок и совместимость с
   любыми версиями игры и сервера.

3. ОГРАНИЧЕНИЕ ОТВЕТСТВЕННОСТИ. Разработчик НЕ НЕСЁТ ОТВЕТСТВЕННОСТИ
   за любой ущерб, включая потерю данных и сбой сервера. Все
   операции с файлами сервера (вайп, правка cfg/types.xml, установка
   модов) выполняются НА ОТВЕТСТВЕННОСТЬ ПОЛЬЗОВАТЕЛЯ. Делайте бэкапы!

4. ТОВАРНЫЕ ЗНАКИ. DayZ и Bohemia Interactive — товарные знаки
   Bohemia Interactive a.s. Программа не аффилирована с ними и не
   содержит игровых файлов.

5. АНТИВИРУСЫ. Exe собирается через PyInstaller и не подписан
   сертификатом — антивирусы могут давать ложные срабатывания.
   Исходники доступны: программу можно собрать локально.

Нажимая «Принять», вы подтверждаете согласие с условиями и
действия на свой риск."""

EULA_TEXT_EN = """DZ-server (DZServer) is a free utility for managing dedicated
DayZ servers.

1. PRICE & USAGE. The software is FREE ("as-is"). Allowed: personal
   and internal use, copying, modification. PROHIBITED: ANY
   commercial use — selling, inclusion in paid products/services,
   monetization, or any other commercial use of the program or its
   source code.

2. NO WARRANTY. The software is provided WITHOUT ANY WARRANTY: the
   author does not guarantee error-free operation or compatibility
   with any game/server version.

3. LIMITATION OF LIABILITY. The author is NOT LIABLE for any damage,
   including data loss and server failures. All server file
   operations (wipe, editing cfg/types.xml, mod installation) are at
   the USER'S OWN RISK. Make backups!

4. TRADEMARKS. DayZ and Bohemia Interactive are trademarks of
   Bohemia Interactive a.s. This tool is not affiliated with them
   and contains no game files.

5. ANTIVIRUS. The exe is built with PyInstaller and unsigned —
   antivirus software may raise false positives. Sources are
   available: you can build the program locally.

By clicking "Accept", you confirm your agreement with these terms
and that you act at your own risk."""
CONFIG_FILE = Path.home() / ".dz_server_config.json"

# ==================== ЛОКАЛИЗАЦИЯ ====================
_cur_lang = "ru"

LANG_EN = {
    # --- меню и заголовки ---
    "DZ-сервер — Менеджер сервера DayZ": "DZ-server — DayZ Server Manager",
    "DZ-сервер": "DZ-server",
    "менеджер сервера DayZ": "DayZ server manager",
    "Сервер": "Server",
    "Спавн предметов": "Item Spawner",
    "Настройки cfg": "cfg Settings",
    "Обновление": "Update",
    "Установка": "Install",
    "Моды": "Mods",
    "Аккаунт Steam": "Steam Account",
    "● сервер не запущен": "● server not running",
    "● Сервер не запущен": "● Server not running",
    "папка сервера не указана": "server folder not set",
    "Порт": "Port",
    # --- Аккаунт Steam ---
    "Аккаунт Steam (один на всё)": "Steam Account (one for everything)",
    "логин Steam": "Steam login",
    "пароль Steam": "Steam password",
    "💾 Сохранить": "💾 Save",
    "📱 Войти по QR-коду": "📱 QR code login",
    "SteamCMD не принимает QR-токены.\nУстановка сервера и модов использует аккаунт.":
        "SteamCMD does not accept QR tokens.\nServer and mod installation uses your Steam account.",
    "📱  Вход через Steam": "📱  Login via Steam",
    "Открой Steam на телефоне и наведи камеру\nна QR-код (в приложении: щит / «Войти по QR»).\nПароль вводить НЕ нужно.":
        "Open Steam on your phone and point the camera\nat the QR code (in the app: shield / \"Log in with QR\").\nNo password needed.",
    "⏳ Запрашиваю QR у Steam…": "⏳ Requesting QR from Steam…",
    "🔄 Новый QR": "🔄 New QR",
    "Закрыть": "Close",
    # --- Сервер ---
    "Папка сервера:": "Server folder:",
    "определяется автоматически": "detected automatically",
    "Конфиг:": "Config:",
    "Порт:": "Port:",
    "Доп. аргументы:": "Extra args:",
    "например: -mod=CFEAC; -dologs -adminlog": "e.g.: -mod=CFEAC; -dologs -adminlog",
    "▶  Запустить сервер": "▶  Start server",
    "■  Остановить": "■  Stop",
    "⟳  Перезапустить": "⟳  Restart",
    "📄 Bat запуска": "📄 Startup bat",
    "🧹 Вайп": "🧹 Wipe",
    "Консоль сервера": "Server console",
    "🖥 Запустить через bat (окно сервера)": "🖥 Run via bat (server window)",
    "Команда консоли сервера. Пример: #broadcast Текст": "Server console command. Example: #broadcast Text",
    "Отправить": "Send",
    "🧹  Вайп сервера": "🧹  Server wipe",
    "Программа переносит данные в бэкап.\nПапка бэкапа: wipe_backups. Данные можно вернуть.\ntypes.xml и настройки лута не меняются.":
        "The program moves data to a backup.\nBackup folder: wipe_backups. Data can be restored.\ntypes.xml and loot settings are not changed.",
    "💥 Полный вайп — всё заново": "💥 Full wipe — start over",
    "👤 Только персонажи (базы и лут остаются)": "👤 Characters only (bases and loot stay)",
    "🌍 Только мир (базы+лут, персонажи остаются)": "🌍 World only (bases+loot, characters stay)",
    "Отмена": "Cancel",
    "Миссия (карта):": "Mission (map):",
    # --- Спавн предметов ---
    "⟳ Обновить список": "⟳ Refresh list",
    "Множитель лута (nominal + min):": "Loot multiplier (nominal + min):",
    "Множитель времени жизни (lifetime):": "Lifetime multiplier:",
    "Тип зданий (usage):": "Building type (usage):",
    "Поиск по названию предмета:": "Search item by name:",
    "например: AK, M4, Bandage…": "e.g.: AK, M4, Bandage…",
    "📊 Загрузить types.xml": "📊 Load types.xml",
    "📂 Выбрать types.xml вручную": "📂 Choose types.xml manually",
    "👁 Предпросмотр": "👁 Preview",
    "💾 Применить и сохранить": "💾 Apply and save",
    "🔄 К ванильному (BI)": "🔄 To vanilla (BI)",
    "Множитель лута на всём сервере (активна только одна кнопка):": "Loot multiplier for the whole server (only one button is active):",
    "🧹 Ваниль": "🧹 Vanilla",
    "types.xml не загружен": "types.xml not loaded",
    "● Сейчас на сервере: чистый (ванильный) лут": "● Currently on server: clean (vanilla) loot",
    "Бэкапы:": "Backups:",
    "♻ Восстановить": "♻ Restore",
    "📌 Сохранить чистую копию": "📌 Save clean copy",
    "↩ Откатить к чистой копии": "↩ Revert to clean copy",
    # --- Настройки cfg ---
    "📂 Загрузить serverDZ.cfg": "📂 Load serverDZ.cfg",
    "Нажмите «Загрузить serverDZ.cfg» — откроются все параметры сервера с понятными названиями.":
        "Click \"Load serverDZ.cfg\" — all server parameters will open with clear names.",
    # --- Обновление ---
    "steamcmd.exe (ищите автоматически)": "steamcmd.exe (searched automatically)",
    "⬇ Скачать SteamCMD": "⬇ Download SteamCMD",
    "SteamCMD обновляет сервер DayZ (Steam app 223350, 'DayZ Server') до последней версии.\nОстановите сервер перед обновлением!":
        "SteamCMD updates the DayZ server (Steam app 223350, 'DayZ Server') to the latest version.\nStop the server before updating!",
    "🔄 Обновить сервер": "🔄 Update server",
    "Процесс обновления": "Update process",
    # --- Установка ---
    "Куда устанавливать (папка):": "Install location (folder):",
    "любая папка, например F:\\Dayz  —  внутри создаст steamcmd и server":
        "any folder, e.g. F:\\Dayz  —  steamcmd and server will be created inside",
    "Обзор…": "Browse…",
    "Установка с нуля: SteamCMD → файлы сервера → конфиг → порты.\nСтруктура: <папка>\\steamcmd — SteamCMD,   <папка>\\server — сервер.":
        "Fresh install: SteamCMD → server files → config → ports.\nStructure: <folder>\\steamcmd — SteamCMD,   <folder>\\server — server.",
    "🪄 Установить всё автоматически": "🪄 Install everything automatically",
    "2. Сервер": "2. Server",
    "3. Конфиг": "3. Config",
    "4. Порты": "4. Ports",
    "Журнал установки": "Install log",
    # --- Моды ---
    "ID модов из Workshop:": "Workshop mod IDs:",
    "📥 Мои подписки": "📥 My subscriptions",
    "Открыть в браузере": "Open in browser",
    "⬇ Установить/обновить введённые": "⬇ Install/update entered",
    "⟳ Обновить все установленные": "⟳ Update all installed",
    "🛠 Админ-тулзы": "🛠 Admin tools",
    "Мои подписки Workshop — отметь галочкой и добавь:": "My Workshop subscriptions — check and add:",
    "✔ Добавить выбранные в установку": "✔ Add selected to install list",
    "📦 Мои подписки Steam": "📦 My Steam subscriptions",
    "Найденные в Steam-клиенте на этом ПК подписки — ставятся на сервер копированием":
        "Subscriptions found in the Steam client on this PC — installed to the server by copying",
    "⬇ Установить отмеченные на сервер": "⬇ Install checked on server",
    "Установленные моды:": "Installed mods:",
    "🗑 Удалить из списка": "🗑 Remove from list",
    "Журнал модов": "Mod log",
    "🔑 Пароль Steam": "🔑 Steam password",
    "Пока пусто — подпишись на моды в клиенте Steam": "Empty for now — subscribe to mods in the Steam client",
    # --- прочее ---
    # --- соглашение ---
    "Пользовательское соглашение": "User Agreement",
    "Лицензионное соглашение": "License Agreement",
    "Принять": "Accept",
    "Отказаться": "Decline",
    # --- cfg-раздел: метки параметров ---
    "Название сервера": "Server name",
    "Пароль на вход": "Login password",
    "Админ-пароль (RCON)": "Admin password (RCON)",
    "Максимум игроков": "Max players",
    "BattlEye (1 = включён)": "BattlEye (1 = enabled)",
    "Запрет 3-го лица (1 = включён)": "Disable 3rd person (1 = enabled)",
    "Сообщение при входе": "Login message",
    "announce-сообщение": "announce message",
    "Скорость времени": "Time speed",
    "Туман": "Fog",
    "Дальность прорисовки": "View distance",
    "Дальность слышимости": "Audible range",
    "Обычная посадка (1 = вкл)": "Normal landing (1 = on)",
    "Режим сервера": "Server mode",
    # --- день/ночь ---
    "Время и дата запуска (дата = время года)": "Startup time & date (date = season)",
    "Скорость дня": "Day speed",
    "Скорость ночи": "Night speed",
    "Сохранять время при рестарте": "Keep time across restarts",
    "Темнота ночи (0/1/2)": "Night darkness (0/1/2)",
    "Личный фонарь выкл (1 = вкл)": "Personal light off (1 = on)",
    "Загружено параметров": "Parameters loaded",
    "к добавлению": "to add",
    "Сохранено": "Saved",
    "изменено": "changed",
    "добавлено": "added",
    "Бэкап": "Backup",
    "Ошибка": "Error",
    # --- погода ---
    "🌦 Погода": "🌦 Weather",
    "cfgweather.xml не найден — укажи папку сервера": "cfgweather.xml not found — set the server folder",
    "Погода (cfgweather.xml)": "Weather (cfgweather.xml)",
    "Миссия:": "Mission:",
    "Погода вкл (enable: 0/1)": "Weather enabled (enable: 0/1)",
    "Сброс из файла (reset: 0/1)": "Reload from file (reset: 0/1)",
    "Облачность (0.0–1.0)": "Overcast (0.0–1.0)",
    "Туман (0.0–1.0)": "Fog (0.0–1.0)",
    "Дождь (0.0–1.0)": "Rain (0.0–1.0)",
    "Ветер (м/с)": "Wind (m/s)",
    "Загружено из ": "Loaded from ",
    "✔ Погода применена. Перезапусти сервер. Бэкап: ": "✔ Weather applied. Restart the server. Backup: ",
    "Применить": "Apply",
}

def set_lang(lang):
    global _cur_lang
    _cur_lang = "en" if lang == "en" else "ru"


def _tr(text):
    if not isinstance(text, str) or _cur_lang != "en":
        return text
    return LANG_EN.get(text, text)

STEAMCMD_URL = "https://steamcdn-a.akamaihd.net/client/installer/steamcmd.zip"
DAYZ_APP_ID = "221100"          # DayZ (игра) — под этим app-id лежит Workshop модов
DAYZ_SERVER_APP_ID = "223350"   # DayZ Server — ФАЙЛЫ СЕРВЕРА (tool, parent=221100).
# ВАЖНО (проверено живым тестом SteamCMD, дек. 2026):
#   221100 — ИГРА; anonymous на ней → "Missing configuration".
#   223350 — сервер; anonymous на нём → "No subscription".
#   Вывод: установка сервера требует АККАУНТ, владеющий DayZ (221100).

DEFAULT_CFG = {
    "server_dir": "",
    "server_exe": "",
    "server_config": "serverDZ.cfg",
    "port": "2302",
    "extra_args": "",
    "mission": "",
    "steamcmd": "",
    "steam_user": "",
    "steam_pass": "",
    "steam_pass_enc": "",
    "steam_qr_account": "",
    "steam_steamid": "",
    "steam_refresh_enc": "",
    "parent_dir": "",
    "mods": [],
    "loot_guard_on": True,
    "loot_applied": {},
    "steam_sc_token_ok": False,
}

# Понятные названия основных параметров serverDZ.cfg
CFG_LABELS = {
    "Hostname": "Название сервера",
    "Password": "Пароль на вход",
    "PasswordAdmin": "Админ-пароль (RCON)",
    "MaxPlayers": "Максимум игроков",
    "VerifySolutions": "BattlEye (1 = включён)",
    "DisableThirdPerson": "Запрет 3-го лица (1 = включён)",
    "ServerMessage": "Сообщение при входе",
    "AnnounceMessage": "announce-сообщение",
    "ServerTime": "Скорость времени",
    "ServerFog": "Туман",
    "ServerMaxViewDistance": "Дальность прорисовки",
    "ServerMaxAudibleRange": "Дальность слышимости",
    "NormalLanding": "Обычная посадка (1 = вкл)",
    "ServerMode": "Режим сервера",
    # день/ночь и освещение (добавляются в файл, если их нет)
    "serverTime": "Время и дата запуска (дата = время года)",
    "serverTimeAcceleration": "Скорость дня",
    "serverNightTimeAcceleration": "Скорость ночи",
    "serverTimePersistent": "Сохранять время при рестарте",
    "lightingConfig": "Темнота ночи (0/1/2)",
    "disablePersonalLight": "Личный фонарь выкл (1 = вкл)",
}

# Ключи дня/ночи, которых НЕТ в файле → показать с дефолтом и
# дописать при сохранении (apply_cfg_edits умеет только менять существующие).
CFG_TIME_DEFAULTS = (
    ("serverTime", "SystemTime"),
    ("serverTimeAcceleration", "2"),
    ("serverNightTimeAcceleration", "4"),
    ("serverTimePersistent", "1"),
    ("lightingConfig", "0"),
    ("disablePersonalLight", "0"),
)


def load_config() -> dict:
    cfg = dict(DEFAULT_CFG)
    try:
        if CONFIG_FILE.exists():
            cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
    except Exception:
        pass
    return cfg


def save_config(cfg: dict):
    try:
        CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


# ==================== serverDZ.cfg ====================

CFG_LINE_RE = re.compile(r'^(\s*([A-Za-z0-9_]+)\s*=\s*)([^;]*)(;.*)?$')


def parse_server_cfg(text: str) -> dict:
    """Вернуть {ключ: значение} из текста serverDZ.cfg (значения как есть)."""
    result = {}
    for line in text.splitlines():
        m = CFG_LINE_RE.match(line)
        if m:
            result[m.group(2)] = m.group(3).strip()
    return result


def format_cfg_value(raw: str) -> str:
    """Число — без кавычек, текст — в кавычках."""
    v = raw.strip()
    if v == "":
        return "0"
    if re.fullmatch(r"-?\d+(\.\d+)?", v):
        return v
    if v.startswith('"') and v.endswith('"'):
        return v
    return '"' + v.replace('"', "'") + '"'


def apply_cfg_edits(text: str, edits: dict):
    """Заменить значения указанных ключей, сохранив форматирование и комментарии.
    Возвращает (новый_текст, список_изменённых_ключей)."""
    out, changed = [], []
    for line in text.splitlines():
        m = CFG_LINE_RE.match(line)
        if m and m.group(2) in edits:
            key = m.group(2)
            out.append(f"{m.group(1)}{format_cfg_value(str(edits[key]))}{m.group(4) or ''}")
            changed.append(key)
        else:
            out.append(line)
    return "\n".join(out) + "\n", changed


def cfg_missing_keys(text: str):
    """Ключи serverDZ.cfg, уже присутствующие в тексте."""
    have = set()
    for line in text.splitlines():
        m = CFG_LINE_RE.match(line)
        if m:
            have.add(m.group(2))
    return have


def cfg_append_missing(text: str, edits: dict):
    """Дописать в конец файла ключи, которых в нём нет.
    Возвращает (новый_текст, список_добавленных_ключей)."""
    have = cfg_missing_keys(text)
    added = []
    out = text if text.endswith("\n") else text + "\n"
    for k, v in edits.items():
        if k in have:
            continue
        out += f"{k} = {format_cfg_value(str(v))};\n"
        added.append(k)
    return out, added


# ==================== погода (cfgweather.xml) ====================

WEATHER_SECTIONS = ("overcast", "fog", "rain", "windMagnitude")


def weather_parse(text: str):
    """Из cfgweather.xml → (атрибуты <weather>, {секция: current actual})."""
    import re as _re
    m = _re.search(r"<weather\b([^>]*)>", text)
    attrs = dict(_re.findall(r'(\w+)="([^"]*)"', m.group(1))) if m else {}
    cur = {}
    for sec in WEATHER_SECTIONS:
        mm = _re.search(r"<" + sec + r">.*?<current actual=\"([^\"]+)\"", text, _re.S)
        cur[sec] = mm.group(1) if mm else ""
    return attrs, cur


def weather_apply(text: str, enable: str, reset: str, vals: dict):
    """Правит enable/reset в <weather> и current actual в секциях.
    Остальное (limits, timelimits, комментарии) не трогает."""
    import re as _re
    def tag_sub(m):
        a = m.group(1)
        for name, val in (("enable", enable), ("reset", reset)):
            if val == "":
                continue
            if name + "=" in a:
                a = _re.sub(name + r'="[^"]*"', name + f'="{val}"', a)
            else:
                a += f' {name}="{val}"'
        return "<weather" + a + ">"
    if enable != "" or reset != "":
        text = _re.sub(r"<weather\b([^>]*)>", tag_sub, text, count=1)
    for sec, v in vals.items():
        if not v:
            continue
        pat = r"(<" + sec + r">.*?<current actual=\")[^\"]+(\")"
        text = _re.sub(pat, lambda m: m.group(1) + v + m.group(2), text, count=1, flags=_re.S)
    return text


# ==================== types.xml (лут) ====================

def find_missions(server_dir: str):
    """Список папок миссий с types.xml в <server>/mpmissions.
    Если стандартная схема db/types.xml не найдена — ищем рекурсивно."""
    base = Path(server_dir) / "mpmissions"
    if not server_dir or not base.exists():
        return []
    res = sorted(p for p in base.iterdir() if p.is_dir() and (p / "db" / "types.xml").exists())
    if not res:
        seen = set()
        try:
            for m in base.rglob("types.xml"):
                top = m.relative_to(base).parts[0]
                p = base / top
                if p.is_dir() and top not in seen:
                    seen.add(top)
                    res.append(p)
        except Exception:
            pass
    return res


def mask_args(args):
    """Замаскировать пароль SteamCMD в логах: +login user pass → +login user ***.
    НИКОГДА не печатаем реальные аргументы логина в консоль/журнал.
    В режиме токена (+login user +quit) маскировать нечего: следующий
    токен начинается с '+' — это команда, а не пароль."""
    out = list(args)
    for i, a in enumerate(out):
        if a == "+login" and i + 2 < len(out) and out[i + 1] != "anonymous" \
                and not str(out[i + 2]).startswith("+"):
            out[i + 2] = "***"
    return out


AUTH_FAIL_MARKERS = ("Invalid Password", "Invalid password", "Cached credentials not found",
                     "No subscription", "LogonFail", "Account login denied",
                     "Too many attempts", "confirmation timed out", "Failed to log in")


def steamcmd_auth_failed(text: str) -> bool:
    """Признаки неудачного ВХОДА в Steam. Важно: steamcmd может вернуть код 0
    даже при неверном пароле — без этой проверки ошибка входа считалась успехом
    и программа рапортовала «установлено», хотя файлов нет."""
    return any(m in text for m in AUTH_FAIL_MARKERS)


def find_server_dir_smart(base_dir: str) -> str:
    """Авто-поиск папки сервера. SteamCMD часто ставит файлы в
    <server>/steamcmd/steamapps/common/DayZServer — ищем там же.
    Приоритет: каталог с DayZServer*.exe, затем с serverDZ.cfg/mpmissions."""
    if not base_dir:
        return ""
    base = Path(base_dir)
    subs = ("server",
            "steamcmd/steamapps/common/DayZServer",
            "steamcmd/steamapps/common/DayZ Server",
            "steamapps/common/DayZServer",
            "DayZServer", "")
    cands = []
    roots = [base]
    if base.parent and base.parent != base:
        roots.append(base.parent)
    for r in roots:
        for sub in subs:
            cands.append(r / sub if sub else r)
    seen = set()
    for weak in (False, True):
        for c in cands:
            key = str(c).lower()
            if key in seen or not c.exists():
                continue
            seen.add(key)
            if not weak and (find_exe(str(c))):
                return str(c)
            if weak and ((c / "serverDZ.cfg").exists() or (c / "mpmissions").exists()):
                return str(c)
    return ""


def find_storage_dirs(server_dir: str, mission: str):
    """Папки storage_<instanceId> миссии (персистент: базы, лут, персонажи)."""
    if not server_dir or not mission:
        return []
    base = Path(server_dir) / "mpmissions" / mission
    if not base.exists():
        return []
    return sorted(p for p in base.glob("storage_*") if p.is_dir())


def cfg_instance_id(server_dir: str, cfg_name: str) -> int:
    """instanceId из serverDZ.cfg (какой storage_* использует сервер)."""
    p = Path(server_dir) / cfg_name if server_dir else None
    if not p or not p.exists():
        return 1
    try:
        vals = parse_server_cfg(p.read_text(encoding="utf-8", errors="replace"))
        return int(str(vals.get("instanceId", "1") or 1).strip())
    except Exception:
        return 1


def find_exe(server_dir: str) -> str:
    if not server_dir:
        return ""
    d = Path(server_dir)
    for name in ("DayZServer.exe", "DayZServer_x64.exe"):
        if (d / name).exists():
            return str(d / name)
    return ""


def find_steamcmd(server_dir: str) -> str:
    """Поиск steamcmd.exe в типичных местах."""
    candidates = []
    if server_dir:
        d = Path(server_dir)
        candidates += [d / "steamcmd" / "steamcmd.exe",
                       d / "steamcmd.exe",
                       d.parent / "steamcmd" / "steamcmd.exe"]   # <root>\steamcmd (новая структура)
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    candidates += [Path(pf86) / "Steam" / "steamcmd.exe",
                   Path(pf) / "Steam" / "steamcmd.exe"]
    for c in candidates:
        if c.exists():
            return str(c)
    return ""


def load_types(path: str):
    return ET.parse(str(path))


def _get_val(el, tag):
    """Значение из атрибута ИЛИ из дочернего элемента — поддержка ДВУХ форматов types.xml."""
    if tag in el.attrib:
        return el.attrib[tag]
    for ch in el:
        if ch.tag == tag:
            return ch.text
    return None


def _set_val(el, tag, value):
    """Записать значение в тот же формат, в котором оно было."""
    if tag in el.attrib:
        el.attrib[tag] = value
        return
    for ch in el:
        if ch.tag == tag:
            ch.text = value
            return
    ET.SubElement(el, tag).text = value


def _get_usage_list(el):
    """Все типы зданий (usage) записи: атрибут или несколько дочерних <usage name=.../>."""
    vals = []
    if "usage" in el.attrib:
        vals.append(el.attrib["usage"])
    for ch in el:
        if ch.tag == "usage":
            if ch.attrib:
                vals.extend(v for v in ch.attrib.values() if v)
            elif ch.text and ch.text.strip():
                vals.append(ch.text.strip())
    return vals


def types_stats(root):
    """(всего_записей, Counter по usage)."""
    entries = list(root.getroot())
    counter = Counter()
    for e in entries:
        us = _get_usage_list(e)
        if us:
            for u in us:
                counter[u] += 1
        else:
            counter["—"] += 1
    return len(entries), counter


# Параметры, за которые отвечает количество лута (разные форматы types.xml)
LOOT_ATTRS = ("nominal", "min", "amount")


def types_attr_report(root, limit=16):
    """Какие атрибуты/теги встречаются в записях types.xml и сколько раз."""
    counter = Counter()
    for el in root.getroot():
        for k in el.attrib:
            counter[k] += 1
        for ch in el:
            counter[f"<{ch.tag}>"] += 1
    return counter.most_common(limit)


def match_entry(el, usage_filter: str, name_query: str) -> bool:
    name = el.get("name") or ""
    if name_query and name_query.lower() not in name.lower():
        return False
    if usage_filter and usage_filter != "*" and usage_filter not in _get_usage_list(el):
        return False
    return True


def _fmt_num(v: float) -> str:
    return f"{v:.6g}"


def preview_loot(root, usage_filter, name_query) -> int:
    n = 0
    for el in root.getroot():
        if match_entry(el, usage_filter, name_query) and any(_get_val(el, a) is not None for a in LOOT_ATTRS):
            n += 1
    return n


def apply_loot(root, mult: float, lifetime_mult: float, usage_filter: str, name_query: str) -> int:
    """Умножить nominal и min у подходящих записей; при желании — lifetime.
    min никогда не становится больше nominal. Возвращает число изменённых записей."""
    changed = 0
    for el in root.getroot():
        if not match_entry(el, usage_filter, name_query):
            continue
        touched = False
        nom_s = _get_val(el, "nominal")
        if nom_s is not None:
            try:
                nom = float(nom_s) * mult
                _set_val(el, "nominal", _fmt_num(nom))
                mn_s = _get_val(el, "min")
                if mn_s is not None:
                    _set_val(el, "min", _fmt_num(min(float(mn_s) * mult, nom)))
                touched = True
            except ValueError:
                pass
        elif _get_val(el, "min") is not None:
            try:
                _set_val(el, "min", _fmt_num(float(_get_val(el, "min")) * mult))
                touched = True
            except ValueError:
                pass
        amt_s = _get_val(el, "amount")
        if amt_s is not None:
            try:
                _set_val(el, "amount", _fmt_num(float(amt_s) * mult))
                touched = True
            except ValueError:
                pass
        lt_s = _get_val(el, "lifetime")
        if lifetime_mult and lifetime_mult != 1.0 and lt_s is not None:
            try:
                _set_val(el, "lifetime", _fmt_num(float(lt_s) * lifetime_mult))
            except ValueError:
                pass
        if touched:
            changed += 1
    return changed


def save_types(root, path: str):
    root.write(str(path), encoding="utf-8", xml_declaration=True)


def backup_dir_for(db_dir: Path) -> Path:
    d = db_dir / "types_backups"
    d.mkdir(exist_ok=True)
    return d


def backup_types(types_path: Path) -> Path:
    d = backup_dir_for(types_path.parent)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dst = d / f"types_{stamp}.xml"
    if dst.exists():   # два бэкапа в одну секунду — НЕ перезаписываем, добавляем суффикс
        n = 1
        while (d / f"types_{stamp}_{n}.xml").exists():
            n += 1
        dst = d / f"types_{stamp}_{n}.xml"
    shutil.copy2(types_path, dst)
    return dst


def list_backups(types_path: Path):
    d = backup_dir_for(types_path.parent)
    return sorted(d.glob("types_*.xml"), reverse=True)


def restore_backup(backup: Path, types_path: Path):
    backup_types(types_path)  # на всякий случай сохраняем текущую версию
    shutil.copy2(backup, types_path)


# ==================== АВТО-УСТАНОВКА ====================

def make_server_cfg(hostname: str, admin_pass: str, max_players: int = 60,
                    template: str = "dayzOffline.chernarusplus", password: str = "",
                    instance_id: str = "1") -> str:
    """Создать serverDZ.cfg.
    Секция Missions/template обязательна.
    Без неё DayZServer не найдёт карту и упадёт при запуске."""
    return f'''// ==============================================
// serverDZ.cfg — сгенерировано DZ-сервер {datetime.now():%d.%m.%Y %H:%M}
// ==============================================
Hostname = "{hostname}";              // Имя сервера
Password = "{password}";               // Пароль на вход. Пусто = без пароля
PasswordAdmin = "{admin_pass}";      // Админский пароль. Сохрани его!
MaxPlayers = {max_players};              // Число слотов для игроков
ServerMessage = "Добро пожаловать на сервер!";
VerifySolutions = 1;                 // BattlEye: 1 = включён
DisableThirdPerson = 0;              // 1 = запретить 3-е лицо
AnnounceMessage = "Наш сервер работает!";
AnnounceDuration = 300;              // Интервал announce-сообщения, сек
storageAutoFix = 1;                  // Авто-починка повреждённых сейвов
instanceId = {instance_id};          // ID инстанса. Обязательный параметр.
                                     // Без него сервер не запустится.
                                     // "instanceId parameter is mandatory"

// ==== Время, дата (время года) и освещение ====
serverTime = "SystemTime";           // Время при запуске: SystemTime или
                                     // "ГГГГ/ММ/ДД/ЧЧ/ММ" — дата задаёт время года
serverTimeAcceleration = 2;          // Скорость ДНЯ (0.1–24)
serverNightTimeAcceleration = 4;     // Скорость НОЧИ — УМНОЖАЕТСЯ на скорость дня
                                     // (2×4 = ночь идёт в 8 раз быстрее)
serverTimePersistent = 1;            // 1 = время сохраняется между рестартами
lightingConfig = 0;                  // Темнота ночи: 0/1/2
disablePersonalLight = 0;            // 1 = выключить личный фонарь игрока

// ==== Карта. Обязательная секция. ====
class Missions
{{
    class DayZ
    {{
        template = "{template}";      // Карта. Без неё сервер не запустится.
        // Список карт: dayzOffline.chernarusplus, dayzOffline.enoch,
        // dayzOffline.nasdara, dayzOffline.sakhal
    }}
}};
'''


def make_server_bat(server_dir: str, exe_name: str, cfg_name: str, port: str,
                    mods=None, extra_args: str = "") -> str:
    """Создать Start DZServer.bat для ручного запуска сервера.
    Кодировка: UTF-8. Первая строка: chcp 65001.
    Это защищает кириллические пути от превращения в «?»."""
    args = [f"-config={cfg_name}", f"-port={port}"]
    mods = mods or []
    if mods:
        args.append("-mod=" + ";".join(f"@{m}" for m in mods))
    args += [a for a in (extra_args or "").split() if a]
    args += ["-profiles=profiles", "-dologs", "-adminlog", "-netlog", "-freezecheck"]
    # переносим длинные строки на ^ для читаемости
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        'cd /d "%s"' % server_dir,
        "echo ============================================",
        "echo   DayZ Server — запуск",
        "echo ============================================",
        "REM Изменяемые параметры: -port=XXXX, -mod=@..., -cpuCount=N",
        "REM Чтобы ограничить ядра CPU, убери REM в следующей строке:",
        "REM %s -cpuCount=4 ..." % exe_name,
        "%s ^" % exe_name,
    ]
    for i, a in enumerate(args):
        lines.append((" " * 2) + a + (" ^" if i < len(args) - 1 else ""))
    lines += ["pause"]
    return "\r\n".join(lines) + "\r\n"


# ==================== ЧТЕНИЕ КОНСОЛИ СЕРВЕРА (WinAPI) ====================
# DayZ пишет боевые логи только в свою консоль (не в файлы и не в stdout),
# поэтому читаем её экран напрямую и зеркалим в logs\dz_server_console.log.

def _dayz_server_pids():
    """PID всех процессов DayZServer* (для AttachConsole). Пустой список — нет."""
    try:
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.windll.kernel32

        class PE32(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                        ("th32ProcessID", wintypes.DWORD),
                        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
                        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                        ("th32ParentProcessID", wintypes.DWORD),
                        ("pcPriClassBase", wintypes.LONG), ("dwFlags", wintypes.DWORD),
                        ("szExeFile", ctypes.c_char * 260)]

        snap = k32.CreateToolhelp32Snapshot(0x00000002, 0)
        if snap == -1 or snap == 0xFFFFFFFF:
            return []
        e = PE32()
        e.dwSize = ctypes.sizeof(e)
        pids = []
        ok = k32.Process32First(snap, ctypes.byref(e))
        while ok:
            name = e.szExeFile.decode("utf-8", "replace")
            if name.lower().startswith("dayzserver"):
                pids.append(e.th32ProcessID)
            ok = k32.Process32Next(snap, ctypes.byref(e))
        k32.CloseHandle(snap)
        return pids
    except Exception:
        return []


def _read_console_lines(pid, max_rows=400):
    """Видимая часть консоли процесса pid как список строк.
    Возвращает (lines, err): err — код ошибки WinAPI (0 — успех)."""
    import ctypes
    from ctypes import wintypes
    try:
        k32 = ctypes.WinDLL('kernel32', use_last_error=True)
        # если у нашего процесса ЕСТЬ своя консоль — AttachConsole откажет
        # с ERROR_INVALID_HANDLE: освобождаем её перед подключением
        try:
            if k32.GetConsoleWindow():
                k32.FreeConsole()
        except Exception:
            pass
        if not k32.AttachConsole(pid):
            return None, ('attach', ctypes.get_last_error())
    except Exception:
        return None, ('call', -1)
    try:
        class COORD(ctypes.Structure):
            _fields_ = [("X", wintypes.SHORT), ("Y", wintypes.SHORT)]

        class SMALL_RECT(ctypes.Structure):
            _fields_ = [("Left", wintypes.SHORT), ("Top", wintypes.SHORT),
                        ("Right", wintypes.SHORT), ("Bottom", wintypes.SHORT)]

        class CSBI(ctypes.Structure):
            _fields_ = [("dwSize", COORD), ("dwCursorPosition", COORD),
                        ("wAttributes", wintypes.WORD), ("srWindow", SMALL_RECT),
                        ("dwMaximumWindowSize", COORD)]

        h = k32.GetStdHandle(-11)                     # STD_OUTPUT_HANDLE
        info = CSBI()
        if not k32.GetConsoleScreenBufferInfo(h, ctypes.byref(info)):
            return None, ('csbi', ctypes.get_last_error())
        bw = max(1, info.dwSize.X)
        top, bottom = info.srWindow.Top, info.srWindow.Bottom
        rows = min(bottom - top + 1, max_rows)
        n = rows * bw
        buf = ctypes.create_unicode_buffer(n)
        got = wintypes.DWORD(0)
        if not k32.ReadConsoleOutputCharacterW(h, buf, n, COORD(0, top),
                                               ctypes.byref(got)):
            return None, ('read', ctypes.get_last_error())
        raw = buf[:got.value]
        lines = [raw[i:i + bw].rstrip() for i in range(0, len(raw) - bw + 1, bw)]
        while lines and lines[-1] == "":
            lines.pop()
        return lines, 0
    finally:
        try:
            k32.FreeConsole()
        except Exception:
            pass


def _console_window_pids(title_hint="DayZ Console"):
    """Пиды владельцев окон консоли с таким заголовком (консоль может
    принадлежать дочернему процессу DayZ, а не самому DayZServer*)."""
    import ctypes
    from ctypes import wintypes
    try:
        user32 = ctypes.windll.user32
        EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND,
                                             wintypes.LPARAM)
        found = []

        def cb(hwnd, _l):
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                if title_hint.lower() in buf.value.lower():
                    pid = wintypes.DWORD(0)
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    if pid.value and pid.value not in found:
                        found.append(pid.value)
            return True

        user32.EnumWindows(EnumWindowsProc(cb), 0)
        return found
    except Exception:
        return []


def _console_diff(prev, cur, cap=200):
    """Новые строки после прокрутки экрана: overlap-матчинг prev/cur."""
    if not prev:
        return cur[-cap:]
    n = min(len(prev), len(cur))
    for s in range(0, n + 1):
        if prev[s:] == cur[:len(prev) - s]:
            return cur[len(prev) - s:][:cap]
    return cur[-cap:]


# ==================== ШИФРОВАНИЕ ПАРОЛЯ (Windows DPAPI) ====================

import base64
import ctypes
import ctypes.wintypes


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.wintypes.DWORD),
                ("pbData", ctypes.POINTER(ctypes.c_char))]


def _blob(data: bytes):
    buf = ctypes.create_string_buffer(data, len(data))
    return _DATA_BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf


def dpapi_encrypt(text: str) -> str:
    """Зашифровать строку через Windows DPAPI (привязано к текущему пользователю ПК)."""
    if not text or os.name != "nt":
        return ""
    try:
        blob, _buf = _blob(text.encode("utf-16-le"))
        out = _DATA_BLOB()
        if ctypes.windll.crypt32.CryptProtectData(ctypes.byref(blob), None, None, None, None, 0, ctypes.byref(out)):
            result = ctypes.string_at(out.pbData, out.cbData)
            ctypes.windll.kernel32.LocalFree(out.pbData)
            return base64.b64encode(result).decode()
    except Exception:
        pass
    return ""


def dpapi_decrypt(enc: str) -> str:
    if not enc or os.name != "nt":
        return ""
    try:
        blob, _buf = _blob(base64.b64decode(enc))
        out = _DATA_BLOB()
        if ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(blob), None, None, None, None, 0, ctypes.byref(out)):
            result = ctypes.string_at(out.pbData, out.cbData)
            ctypes.windll.kernel32.LocalFree(out.pbData)
            return result.decode("utf-16-le")
    except Exception:
        pass
    return ""


# ==================== STEAM QR-ВХОД ====================
# Современная аутентификация Steam (IAuthenticationService):
#   1. BeginAuthSessionViaQR — Steam выдаёт challenge_url (содержимое QR)
#   2. пользователь сканирует QR приложением Steam Mobile
#   3. PollAuthSessionStatus — опрашиваем, пока не придут токены
# Результат: access_token + refresh_token (сохраняем зашифрованными через DPAPI).
# ВАЖНО: SteamCMD токены не принимает — он логинится паролем/кодом или anonymous.
# QR-вход = вход аккаунта в саму программу без пароля + запоминание аккаунта.

STEAM_QR_START_URL = "https://api.steampowered.com/IAuthenticationService/BeginAuthSessionViaQR/v1"
STEAM_QR_POLL_URL = "https://api.steampowered.com/IAuthenticationService/PollAuthSessionStatus/v1"
QR_TIMEOUT = 300   # секунд живёт QR-сессия


def _steam_http_post(url, payload, as_json=True):
    """POST в Steam Web API (только stdlib, без зависимостей)."""
    import urllib.request
    if as_json:
        data = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json; charset=utf-8",
                   "Accept": "application/json", "User-Agent": "Mozilla/5.0"}
    else:
        import urllib.parse
        data = urllib.parse.urlencode(payload).encode("utf-8")
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                   "Accept": "application/json", "Origin": "https://steamcommunity.com",
                   "Referer": "https://steamcommunity.com/login/home/?goto=",
                   "User-Agent": "Mozilla/5.0"}
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as r:
        body = json.loads(r.read().decode("utf-8", "replace"))
    return body.get("response", body) if isinstance(body, dict) else body


def steam_qr_start(device_name="DZ-сервер"):
    """Начать QR-сессию: вернуть client_id/request_id/interval/challenge_url."""
    s = _steam_http_post(STEAM_QR_START_URL, {
        "device_details": {"device_friendly_name": device_name,
                           "platform_type": 2, "os_type": 20}})
    return {"client_id": int(s["client_id"]), "request_id": str(s["request_id"]),
            "interval": float(s.get("interval", 5.0)),
            "challenge_url": str(s["challenge_url"])}


def steam_qr_poll(session):
    """Один опрос статуса: пока пусто — ждём подтверждение телефона."""
    return _steam_http_post(STEAM_QR_POLL_URL,
                            {"client_id": session["client_id"],
                             "request_id": session["request_id"]}, as_json=False)


def steam_qr_image(challenge_url, size=260):
    """PIL-картинка QR-кода. Локально (qrcode), при отсутствии — онлайн-сервис."""
    from PIL import Image
    try:
        import qrcode
        qr = qrcode.QRCode(box_size=6, border=2)
        qr.add_data(challenge_url)
        qr.make(fit=True)
        return qr.make_image(fill_color="black", back_color="white").convert("RGB").resize((size, size))
    except ImportError:
        import io, urllib.parse, urllib.request
        u = (f"https://api.qrserver.com/v1/create-qr-code/?size={size}x{size}&data="
             + urllib.parse.quote(challenge_url, safe=""))
        raw = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}),
                                     timeout=20).read()
        return Image.open(io.BytesIO(raw)).convert("RGB")


# ==================== ПОДПИСКИ WORKSHOP (ЧЕРЕЗ QR-ТОКЕН) ====================
# Цепочка (всё на stdlib, по мотивам пакета steam-cookies):
#   refresh_token (QR-вход) → REST GenerateAccessTokenForApp → access_token
#   → cookies steamLoginSecure → страница «Мои подписки» → список модов.

STEAM_SUBSCRIBED_URL = "https://steamcommunity.com/my/workshop/subscribed/"
GEN_ACCESS_TOKEN_URL = "https://api.steampowered.com/IAuthenticationService/GenerateAccessTokenForApp/v1/"
PUBFILE_DETAILS_URL = "https://api.steampowered.com/IPublishedFileService/GetPublishedFileDetails/v1/"
_WSMOD_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) DZServer"


def _ws_jwt_steamid(token: str):
    """SteamID64 из JWT-клаима 'sub' refresh/access-токена (без проверки подписи)."""
    import base64
    parts = token.split(".")
    if len(parts) != 3:
        return None
    seg = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(seg))
        return int(payload["sub"]) if payload.get("sub") else None
    except Exception:
        return None


def steam_web_cookies(refresh_token: str, steamid=None):
    """Refresh-токен → web-куки steamcommunity.com. Возвращает (cookie, steamid)."""
    import secrets, urllib.parse, urllib.request
    if not steamid:
        steamid = _ws_jwt_steamid(refresh_token)
    if not steamid:
        raise RuntimeError("не удалось определить SteamID из токена — войди по QR заново")
    data = urllib.parse.urlencode({"refresh_token": refresh_token,
                                   "steamid": str(steamid)}).encode()
    req = urllib.request.Request(GEN_ACCESS_TOKEN_URL, data=data, headers={
        "Content-Type": "application/x-www-form-urlencoded",
        "Referer": "https://steamcommunity.com", "User-Agent": _WSMOD_UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        body = json.loads(r.read().decode("utf-8", "replace"))
    access = (body.get("response") or {}).get("access_token")
    if not access:
        raise RuntimeError("Steam отклонил токен — войди по QR-коду заново")
    cookie = f"steamLoginSecure={steamid}||{access}; sessionid={secrets.token_hex(12)}"
    return cookie, str(steamid)


def fetch_subscribed_workshop(cookies: str):
    """Список подписок Workshop аккаунта: [(id, название), ...]."""
    import urllib.request
    req = urllib.request.Request(STEAM_SUBSCRIBED_URL, headers={
        "Cookie": cookies, "User-Agent": _WSMOD_UA, "Accept-Language": "ru,en"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    if "filedetails" not in html:
        raise RuntimeError("страница подписок недоступна (сессия истекла или скрыта настройками приватности)")
    items, seen = [], set()
    for m in re.finditer(r'filedetails/\?id=(\d+)"[^>]*>\s*([^<\n]{2,140})', html):
        mid, title = m.group(1), m.group(2).strip()
        if mid not in seen and title and "http" not in title.lower():
            seen.add(mid)
            items.append((mid, title))
    return items


def filter_dayz_items(items):
    """Отфильтровать подписки по app 221100 (DayZ). Если API недоступен — вернуть всё.
    Возвращает (список_dayz, всего, dayz_или_None)."""
    import urllib.parse, urllib.request
    try:
        ids = ",".join(i for i, _ in items)
        data = urllib.parse.urlencode({"publishedfileids": ids,
                                       "language": "ru"}).encode()
        req = urllib.request.Request(PUBFILE_DETAILS_URL, data=data,
                                     headers={"User-Agent": _WSMOD_UA})
        body = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace"))
        details = (body.get("response") or {}).get("publishedfiledetails", [])
        dayz = {d.get("publishedfileid") for d in details if str(d.get("appid")) == DAYZ_APP_ID}
        return [(i, t) for i, t in items if i in dayz], len(items), len(dayz)
    except Exception:
        return items, len(items), None


# ==================== ЛОКАЛЬНАЯ МАСТЕРСКАЯ STEAM ====================
# Steam-клиент на этом же ПК сам скачивает ВСЕ подписанные моды в
# <библиотека>/steamapps/workshop/content/<appid>. Читаем список подписок
# оттуда + названия из appworkshop_<appid>.acf — без Steam Web API.

def _steam_libraries():
    """Все пути библиотек Steam: из реестра + libraryfolders.vdf."""
    roots = []
    try:
        import winreg
        for hp in (r"SOFTWARE\WOW6432Node\Valve\Steam", r"SOFTWARE\Valve\Steam"):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, hp) as key:
                    sp, _ = winreg.QueryValueEx(key, "InstallPath")
                    if sp:
                        roots.append(Path(sp))
            except OSError:
                pass
    except Exception:
        pass
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    roots += [Path(pf86) / "Steam", Path(pf) / "Steam"]
    # дополнительные библиотеки из libraryfolders.vdf
    seen_roots = set()
    out = []
    for r in roots:
        k = str(r).lower()
        if k in seen_roots:
            continue
        seen_roots.add(k)
        out.append(r)
        vdf = r / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            try:
                text = vdf.read_text(encoding="utf-8", errors="replace")
                for m in re.finditer(r'"path"\s+"([^"]+)"', text):
                    p = Path(m.group(1).replace("\\\\", "\\"))
                    kk = str(p).lower()
                    if kk not in seen_roots:
                        seen_roots.add(kk)
                        out.append(p)
            except Exception:
                pass
    return out


def find_local_workshop(app_id=DAYZ_APP_ID, extra_dirs=()):
    """Ищет локальную мастерскую DayZ. Возвращает (steam_root, content_dir)."""
    cands = []
    for r in _steam_libraries():
        cands.append(r)
    for extra in extra_dirs:
        if extra:
            cands.append(Path(extra))
            cands.append(Path(extra) / "steamcmd")
    seen = set()
    for c in cands:
        k = str(c).lower()
        if k in seen:
            continue
        seen.add(k)
        try:
            w = c / "steamapps" / "workshop" / "content" / str(app_id)
            if w.exists():
                return c, w
        except OSError:   # недоступный диск/папка — пропускаем, а не падаем
            continue
    return None, None


def fetch_workshop_title(mid):
    """Название предмета мастерской со страницы Steam (без логина).
    Фолбэк, когда нет appworkshop_<appid>.acf."""
    import urllib.request
    url = f"https://steamcommunity.com/workshop/filedetails/?id={mid}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "replace")
    m = re.search(r"<title>([^<]+)</title>", html)
    if not m:
        return ""
    t = m.group(1).strip()
    t = re.sub(r"\s*(?:on Steam|\|\s*Steam)\s*$", "", t)
    return t


def parse_appworkshop_acf(path):
    """Названия подписок из appworkshop_<appid>.acf → {id: title}."""
    items = {}
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return items
    m = re.search(r'"Items"\s*\{', text)
    if not m:
        return items
    start = m.end() - 1
    depth = 0
    end = len(text)
    for idx in range(start, len(text)):
        if text[idx] == '{':
            depth += 1
        elif text[idx] == '}':
            depth -= 1
            if depth == 0:
                end = idx
                break
    block = text[start + 1:end]
    for mm in re.finditer(r'"(\d{3,})"\s*\{', block):
        d = 0
        for j in range(mm.end() - 1, len(block)):
            if block[j] == '{':
                d += 1
            elif block[j] == '}':
                d -= 1
                if d == 0:
                    sub = block[mm.end():j]
                    tm = re.search(r'"title"\s+"((?:[^"\\]|\\.)*)"', sub)
                    title = tm.group(1) if tm else ""
                    if mm.group(1) not in items:   # внешняя запись важнее вложенной
                        items[mm.group(1)] = title
                    break
    return items


# ==================== БРАНДМАУЭР ====================

def open_firewall_ports(port: int, log=print) -> bool:
    """Открыть порты port..port+3 (UDP+TCP) в брандмауэре Windows."""
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    ok = True
    for proto in ("UDP", "TCP"):
        for p in range(port, port + 4):
            cmd = ["netsh", "advfirewall", "firewall", "add", "rule",
                   f"name=DZ-сервер: порт {p} {proto}", "dir=in", "action=allow",
                   f"protocol={proto}", f"localport={p}"]
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, creationflags=flags)
                if r.returncode == 0:
                    log(f"  ✔ порт {p} {proto} открыт")
                else:
                    ok = False
                    log(f"  ✖ порт {p} {proto}: {(r.stdout or r.stderr).strip()}")
            except Exception as ex:
                ok = False
                log(f"  ✖ {ex}")
    return ok


# ==================== GUI ====================

try:
    import customtkinter as ctk
except ImportError:
    ctk = None


if ctk is not None:

    ACCENT = "#e8760a"      # оранжей DayZ
    ACCENT_HOVER = "#ff8c1a"
    OK_GREEN = "#3fae6a"
    ERR_RED = "#d64545"

    # Пункты левого меню: (ключ, иконка, подпись)
    NAV_ITEMS = (
        ("server", "🚀", "Сервер"),
        ("loot", "🎒", "Спавн предметов"),
        ("cfg", "⚙️", "Настройки cfg"),
        ("update", "🔄", "Обновление"),
        ("setup", "🧙", "Установка"),
        ("mods", "🧩", "Моды"),
        ("account", "👤", "Аккаунт Steam"),
    )

    class App(ctk.CTk):
        def __init__(self):
            super().__init__(fg_color=("#1a1a1f", "#1a1a1f"))
            self.title(_tr(APP_TITLE))
            self._set_window_icon()
            self.geometry("1240x780")
            self.minsize(1020, 660)

            self.cfg = load_config()
            set_lang(self.cfg.get("lang", "ru"))
            self.title(_tr(APP_TITLE))   # cfg уже прочитан — заголовок на нужном языке
            self.proc = None
            self.upd_proc = None
            self.log_queue = queue.Queue()
            self.upd_queue = queue.Queue()
            self.types_tree = None
            self.types_path = None
            self.cfg_edits = {}   # ключ -> Entry виджета

            # ---- Раскладка: статус-бар + левое меню + рабочая область ----
            self.statusbar = ctk.CTkFrame(self, corner_radius=0, height=28,
                                          fg_color=("#141418", "#141418"))
            self.statusbar.pack(side="bottom", fill="x")
            self.statusbar.pack_propagate(False)
            self.sb_left = self._clabel(self.statusbar, text="", font=("Segoe UI", 11),
                                        text_color="#8a8a94")
            self.sb_left.pack(side="left", padx=14)
            self._clabel(self.statusbar, text=APP_TITLE, font=("Segoe UI", 11),
                         text_color="#55555f").pack(side="right", padx=14)

            self.sections = {}
            self._nav_btns = {}

            self._build_sidebar()

            topbar = ctk.CTkFrame(self, fg_color="transparent")
            topbar.pack(side="top", fill="x", padx=16, pady=(10, 0))
            self.section_title = self._clabel(topbar, text="",
                                              font=("Segoe UI", 18, "bold"),
                                              text_color=("#e8e8ee", "#e8e8ee"))
            self.section_title.pack(side="left")
            self.status_dot = self._clabel(topbar, text="● сервер не запущен",
                                           font=("Segoe UI", 13), text_color="#8a8a94")
            self.status_dot.pack(side="right")
            self.lang_menu = ctk.CTkOptionMenu(topbar, values=["RU", "EN"], width=70,
                                               command=self._lang_change,
                                               fg_color=("#2b2b33", "#2b2b33"),
                                               button_color=("#2b2b33", "#2b2b33"),
                                               button_hover_color=("#3a3a44", "#3a3a44"))
            self.lang_menu.set("EN" if self.cfg.get("lang") == "en" else "RU")
            self.lang_menu.pack(side="right", padx=(10, 0))

            self.content = ctk.CTkFrame(self, fg_color="transparent")
            self.content.pack(side="top", fill="both", expand=True, padx=14, pady=(6, 10))

            for key, _icon, _label in NAV_ITEMS:
                self.sections[key] = ctk.CTkFrame(self.content, fg_color="transparent")

            self._build_header()          # раздел «Аккаунт Steam"
            self._build_server_tab()
            self._build_loot_tab()
            self._build_cfg_tab()
            self._build_update_tab()
            self._build_setup_tab()
            self._build_mods_tab()

            self.show_section("server")
            self._update_statusbar()

            self.after(300, self._refresh_server_fields)
            self.after(400, self._check_eula)
            self.after(500, self._poll_status)
            self.after(100, self._poll_log_queue)
            self.after(100, self._poll_upd_queue)

        def _set_window_icon(self):
            """Значок в заголовке и на панели задач (иконка внутри exe)."""
            try:
                if getattr(sys, "frozen", False):
                    base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
                else:
                    base = os.path.dirname(os.path.abspath(__file__))
                ico = os.path.join(base, "icon.ico")
                if os.path.exists(ico):
                    self.iconbitmap(ico)
            except Exception:
                pass

        # ---------- общий виджет-помощник ----------
        @staticmethod
        def _btn(parent, text, command, color=ACCENT, hover=ACCENT_HOVER, **kw):
            return ctk.CTkButton(parent, text=_tr(text), command=command,
                                 fg_color=color, hover_color=hover,
                                 corner_radius=8, font=("Segoe UI", 13, "bold"), **kw)

        def _clabel(self, master=None, text=None, **kw):
            return ctk.CTkLabel(master, text=_tr(text), **kw)

        def _cbutton(self, master, text=None, **kw):
            return ctk.CTkButton(master, text=_tr(text), **kw)

        def _check_eula(self):
            """Первый запуск: пользовательское соглашение (принять/отказ)."""
            if self.cfg.get("eula_accepted"):
                return
            dlg = ctk.CTkToplevel(self)
            dlg.title(_tr("Пользовательское соглашение"))
            dlg.geometry("600x540")
            dlg.transient(self)
            dlg.configure(fg_color="#1a1a1f")
            dlg.grab_set()
            self._clabel(dlg, text=_tr("Лицензионное соглашение") + f"  v{APP_VERSION}",
                         font=("Segoe UI", 15, "bold"), text_color=ACCENT).pack(pady=(14, 6))
            scroll = ctk.CTkScrollableFrame(dlg, corner_radius=8, fg_color=("#22222a", "#22222a"))
            scroll.pack(fill="both", expand=True, padx=14)
            text = EULA_TEXT_EN if _cur_lang == "en" else EULA_TEXT
            self._clabel(scroll, text=text, font=("Segoe UI", 11),
                         text_color="#c8c8d0", justify="left",
                         anchor="w").pack(padx=10, pady=8, anchor="w")
            btns = ctk.CTkFrame(dlg, fg_color="transparent")
            btns.pack(pady=12)

            def accept():
                self.cfg["eula_accepted"] = True
                save_config(self.cfg)
                dlg.destroy()

            def decline():
                dlg.destroy()
                self.destroy()

            self._cbutton(btns, text="✔ " + _tr("Принять"), command=accept,
                          fg_color=ACCENT, hover_color=ACCENT_HOVER, width=180).pack(side="left", padx=6)
            self._cbutton(btns, text=_tr("Отказаться"), command=decline,
                          fg_color="#55555f", hover_color="#6a6a76", width=160).pack(side="left", padx=6)

        def _lang_change(self, choice):
            """RU/EN: сохранить и ПЕРЕСТРОИТЬ интерфейс на месте.

            Перезапуск процесса НЕ делаем: в песочнице one-file exe
            ненадёжно стартует («Failed to load Python DLL» из _MEI-папки —
            распаковку может вырезать внешний чистильщик), поэтому все
            виджеты уничтожаются и строятся заново с новым языком."""
            lang = "en" if choice == "EN" else "ru"
            if lang == self.cfg.get("lang", "ru"):
                return
            self.cfg["lang"] = lang
            save_config(self.cfg)
            set_lang(lang)
            try:
                self._rebuild_ui()
            except Exception as ex:
                self.lang_menu.set("RU" if lang == "ru" else "EN")
                self._mod_line(f"⚠ Не удалось сменить язык на месте: {ex}\n"
                               "  Перезапустите программу вручную.")

        def _rebuild_ui(self):
            """Полная пересборка разделов и меню (смена языка на месте)."""
            # 1) сохранить введённое пользователем
            keep = {}
            for attr in ("e_modids", "e_serverdir", "e_exe", "e_cfgfile",
                         "e_port", "e_extra", "e_steamcmd", "e_guser",
                         "e_gpass", "e_search", "e_mult", "e_life",
                         "e_wizdir", "e_cmd"):
                w = getattr(self, attr, None)
                if w is None:
                    continue
                try:
                    keep[attr] = (w.get("1.0", "end").strip()
                                  if isinstance(w, ctk.CTkTextbox) else w.get())
                except Exception:
                    pass
            # 2) уничтожить содержимое разделов и боковое меню
            for fr in self.sections.values():
                for w in fr.winfo_children():
                    w.destroy()
            sb = getattr(self, "_sidebar_frame", None)
            if sb is not None:
                # Фрейм меню НЕ уничтожаем — он занимает законное место
                # слева; пересоздаём только содержимое (иначе новый фрейм
                # pack'ится последним и меню улетает вниз под контент).
                for w in sb.winfo_children():
                    w.destroy()
                self._fill_sidebar(sb)
            # 3) построить разделы заново (уже на новом языке)
            self._build_header()
            self._build_server_tab()
            self._build_loot_tab()
            self._build_cfg_tab()
            self._build_update_tab()
            self._build_setup_tab()
            self._build_mods_tab()
            # 4) вернуть введённое
            for attr, val in keep.items():
                w = getattr(self, attr, None)
                if w is None or not val:
                    continue
                try:
                    if isinstance(w, ctk.CTkTextbox):
                        w.delete("1.0", "end"); w.insert("1.0", val)
                    else:
                        w.delete(0, "end"); w.insert(0, val)
                except Exception:
                    pass
            # 5) заголовок / статус / активный раздел
            self.title(_tr(APP_TITLE))
            self._update_statusbar()
            self.show_section(getattr(self, "_current_section", "server"))

        def _status(self, label_widget, text, color=None):
            label_widget.configure(text=text,
                                   text_color=color or ("#c8c8d0", "#c8c8d0"))

        # ---------- иконки разделов ----------
        def _app_base(self):
            """Папка ресурсов: в exe — _MEIPASS, в исходниках — каталог файла."""
            if getattr(sys, "frozen", False):
                return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
            return os.path.dirname(os.path.abspath(__file__))

        def _icon_image(self, key, active=False):
            """PNG-иконка раздела (CTkImage). None — если файлы/PIL недоступны."""
            ck = (key, bool(active))
            cache = getattr(self, "_icon_cache", None)
            if cache is None:
                cache = self._icon_cache = {}
            if ck in cache:
                return cache[ck]
            try:
                from PIL import Image
                path = os.path.join(self._app_base(), "icons", f"{key}.png")
                img = Image.open(path).convert("RGBA")
                ci = ctk.CTkImage(light_image=img, dark_image=img, size=(40, 40))
                cache[ck] = ci
                return ci
            except Exception:
                return None

        def _logo_image(self):
            """Логотип для шапки меню: icons/logo.png, фолбэк — icon.ico."""
            try:
                from PIL import Image
                base = self._app_base()
                for cand in (os.path.join(base, "icons", "logo.png"),
                             os.path.join(base, "icon.ico")):
                    if os.path.exists(cand):
                        img = Image.open(cand).convert("RGBA").resize((128, 128), Image.LANCZOS)
                        self._logo_ci = ctk.CTkImage(light_image=img, dark_image=img, size=(64, 64))
                        return self._logo_ci
            except Exception:
                pass
            return None

        # ---------- левое меню ----------
        def _build_sidebar(self):
            bar = ctk.CTkFrame(self, width=248, corner_radius=0,
                               fg_color=("#141418", "#141418"))
            bar.pack(side="left", fill="y")
            bar.pack_propagate(False)
            self._sidebar_frame = bar   # для _rebuild_ui (смена языка)
            self._fill_sidebar(bar)

        def _fill_sidebar(self, bar):
            """Наполнение бокового меню (отдельно от создания — для
            перестроения при смене языка фрейм НЕ пересоздаём, иначе
            новый pack'ится последним и улетает вниз под контент)."""
            logo = ctk.CTkFrame(bar, fg_color="transparent")
            logo.pack(fill="x", padx=16, pady=(20, 12))
            limg = self._logo_image()
            if limg is not None:
                self._clabel(logo, text="DZ-сервер", image=limg, compound="left",
                             font=("Segoe UI", 20, "bold"), text_color=ACCENT).pack(anchor="w")
            else:
                self._clabel(logo, text="☣  DZ-СЕРВЕР", font=("Segoe UI", 20, "bold"),
                             text_color=ACCENT).pack(anchor="w")
            self._clabel(logo, text="менеджер сервера DayZ", font=("Segoe UI", 11),
                         text_color="#8a8a94").pack(anchor="w")

            for key, icon, label in NAV_ITEMS:
                label = _tr(label)
                img = self._icon_image(key, False)
                if img is not None:
                    b = self._cbutton(bar, text=f"  {label}", image=img, compound="left",
                                      anchor="w", height=48,
                                      fg_color="transparent", hover_color="#232329",
                                      text_color="#c8c8d0", corner_radius=8,
                                      font=("Segoe UI", 13, "bold"),
                                      command=lambda k=key: self.show_section(k))
                else:
                    b = self._cbutton(bar, text=f" {icon}   {label}", anchor="w", height=48,
                                      fg_color="transparent", hover_color="#232329",
                                      text_color="#c8c8d0", corner_radius=8,
                                      font=("Segoe UI", 13, "bold"),
                                      command=lambda k=key: self.show_section(k))
                b.pack(fill="x", padx=10, pady=2)
                self._nav_btns[key] = b

            self.side_status = self._clabel(bar, text="● Сервер не запущен",
                                            font=("Segoe UI", 12, "bold"),
                                            text_color="#8a8a94")
            self.side_status.pack(side="bottom", anchor="w", padx=16, pady=(4, 2))
            self._clabel(bar, text="DZ-сервер 1.0.0", font=("Segoe UI", 10),
                         text_color="#55555f").pack(side="bottom", anchor="w",
                                                    padx=16, pady=(0, 10))

        def show_section(self, key):
            """Показать раздел и подсветить активный пункт меню."""
            self._current_section = key
            for k, fr in self.sections.items():
                if k == key:
                    fr.pack(fill="both", expand=True)
                else:
                    fr.pack_forget()
            for k, b in self._nav_btns.items():
                if k == key:
                    b.configure(fg_color="#232329", text_color=ACCENT)
                    img = self._icon_image(k, True)
                else:
                    b.configure(fg_color="transparent", text_color="#c8c8d0")
                    img = self._icon_image(k, False)
                if img is not None:
                    b.configure(image=img)
            for k, _icon, label in NAV_ITEMS:
                if k == key:
                    self.section_title.configure(text=_tr(label))
                    break

        def _update_statusbar(self):
            port = self.cfg.get("port", "2302")
            sdir = (self.cfg.get("server_dir") or "").strip() or _tr("папка сервера не указана")
            self.sb_left.configure(text=f"{_tr('Порт')}: {port}   |   {sdir}")

        # ---------- раздел «Аккаунт Steam» ----------
        def _build_header(self):
            par = self.sections["account"]

            card = ctk.CTkFrame(par, corner_radius=12, fg_color=("#22222a", "#22222a"))
            card.pack(fill="x", pady=(0, 10))
            self._clabel(card, text="Аккаунт Steam (один на всё)",
                         font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(12, 6))
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=(0, 12))
            self.e_guser = ctk.CTkEntry(row, width=220, placeholder_text=_tr("логин Steam"))
            self.e_guser.pack(side="left", padx=(0, 8))
            self.e_gpass = ctk.CTkEntry(row, width=220, placeholder_text=_tr("пароль Steam"), show="*")
            self.e_gpass.pack(side="left", padx=(0, 8))
            self._btn(row, "💾 Сохранить", self._save_steam_account, width=110,
                      color="#55555f", hover="#6a6a76").pack(side="left")
            self.g_status = self._clabel(row, text="", font=("Segoe UI", 12))
            self.g_status.pack(side="left", padx=8)

            qr_card = ctk.CTkFrame(par, corner_radius=12, fg_color=("#22222a", "#22222a"))
            qr_card.pack(fill="x", pady=(0, 10))
            self._btn(qr_card, "📱 Войти по QR-коду", self._qr_open, width=190,
                      color="#55555f", hover="#6a6a76").pack(side="left", padx=14, pady=12)
            self.qr_status = self._clabel(qr_card, text="", font=("Segoe UI", 12))
            self.qr_status.pack(side="left", padx=8)
            if self.cfg.get("steam_qr_account"):
                self.qr_status.configure(text=f"✔ QR-вход: {self.cfg['steam_qr_account']}",
                                         text_color=OK_GREEN)

            self._clabel(par, text="SteamCMD не принимает QR-токены.\n"
                                   "Установка сервера и модов использует аккаунт.",
                         font=("Segoe UI", 11), text_color="#8a8a94",
                         justify="left").pack(anchor="w", pady=(4, 0))

        def _save_steam_account(self):
            user = self.e_guser.get().strip()
            pw = self.e_gpass.get().strip()
            enc = dpapi_encrypt(user + "\n" + pw)
            if enc:
                self.cfg["steam_pass_enc"] = enc
                self.cfg.pop("steam_pass", None)   # старый открытый пароль убираем
                self.cfg["steam_user"] = ""
                self.g_status.configure(text="✔ сохранено (зашифровано Windows)", text_color=OK_GREEN)
            else:
                self.cfg["steam_pass"] = pw   # фолбэк: шифрование недоступно
                self.cfg["steam_user"] = user
                self.g_status.configure(text="⚠ шифрование недоступно — сохранено открыто", text_color=ERR_RED)
            self.cfg["steam_sc_token_ok"] = False   # сменился пароль → старый токен недействителен
            save_config(self.cfg)

        # ================= STEAM QR-ВХОД (GUI) =================
        def _qr_open(self):
            if getattr(self, "_qr_win", None) and self._qr_win.winfo_exists():
                self._qr_win.lift()
                return
            win = ctk.CTkToplevel(self)
            self._qr_win = win
            win.title("Steam — вход по QR-коду")
            win.geometry("380x560")
            win.transient(self)
            win.configure(fg_color="#1a1a1f")
            self._clabel(win, text="📱  Вход через Steam",
                         font=("Segoe UI", 17, "bold"), text_color=ACCENT).pack(pady=(16, 4))
            self._clabel(win, text="Открой Steam на телефоне и наведи камеру\nна QR-код (в приложении: щит / «Войти по QR»).\nПароль вводить НЕ нужно.",
                         text_color="#8a8a94", font=("Segoe UI", 12), justify="center").pack(pady=(0, 6))
            self._qr_img_label = self._clabel(win, text="⏳ Запрашиваю QR у Steam…")
            self._qr_img_label.pack(pady=4)
            self._qr_status = self._clabel(win, text="", font=("Segoe UI", 12), text_color="#c8c8d0")
            self._qr_status.pack(pady=6)
            row = ctk.CTkFrame(win, fg_color="transparent")
            row.pack(pady=8)
            self._btn(row, "🔄 Новый QR", self._qr_restart, color="#3d7bd6", hover="#5590e8", width=130).pack(side="left", padx=4)
            self._btn(row, "Закрыть", self._qr_close, color="#55555f", hover="#6a6a76", width=110).pack(side="left", padx=4)
            self._qr_stop = False
            self._qr_start()

        def _qr_close(self):
            self._qr_stop = True
            try:
                self._qr_win.destroy()
            except Exception:
                pass

        def _qr_restart(self):
            self._qr_stop = True
            try:
                self._qr_img_label.configure(image=None, text="⏳ Запрашиваю новый QR…")
                self._qr_set_status("")
            except Exception:
                pass
            self._qr_start()

        def _qr_set_status(self, text, color="#c8c8d0"):
            """Безопасно из любого потока (=tkinter не любит чужие потоки)."""
            self.after(0, lambda: self._qr_status.configure(text=text, text_color=color))

        def _qr_show(self, pil_img):
            from PIL import ImageTk
            try:
                self._qr_tk = ImageTk.PhotoImage(pil_img)
                self._qr_img_label.configure(image=self._qr_tk, text="")
            except Exception:
                pass

        def _qr_start(self):
            self._qr_stop = False

            def work():
                try:
                    s = steam_qr_start("DZ-сервер")
                except Exception as ex:
                    self._qr_set_status(f"✖ Не удалось получить QR: {ex}", ERR_RED)
                    return
                try:
                    img = steam_qr_image(s["challenge_url"])
                    self.after(0, lambda: self._qr_show(img))
                except Exception:
                    self.after(0, lambda: self._qr_img_label.configure(
                        text="(QR не нарисован — проверь интернет)"))
                self._qr_set_status("⏳ Жду подтверждение в приложении Steam…", ACCENT)
                import time as _t
                start = _t.monotonic()
                while not self._qr_stop:
                    if _t.monotonic() - start > QR_TIMEOUT:
                        self._qr_set_status("✖ Время вышло — нажми «🔄 Новый QR»", ERR_RED)
                        return
                    try:
                        poll = steam_qr_poll(s)
                    except Exception as ex:
                        self._qr_set_status(f"✖ Опрос Steam: {ex}\nВозможно, QR устарел — «🔄 Новый QR»", ERR_RED)
                        return
                    if poll.get("refresh_token") and poll.get("access_token"):
                        name = str(poll.get("account_name") or poll.get("steamid") or "аккаунт")
                        self.cfg["steam_refresh_enc"] = dpapi_encrypt(str(poll["refresh_token"]))
                        self.cfg["steam_steamid"] = str(poll.get("steamid", ""))
                        self.cfg["steam_qr_account"] = name
                        save_config(self.cfg)
                        self.after(0, lambda: self._qr_finish(name))
                        return
                    self.after(0, lambda iv=s["interval"]:
                               self._qr_status.configure(
                                   text=f"⏳ Жду подтверждение в приложении Steam… (опрос каждые {iv:.0f} с)",
                                   text_color=ACCENT))
                    _t.sleep(s["interval"])

            threading.Thread(target=work, daemon=True).start()

        def _qr_finish(self, name):
            self._qr_set_status(f"✔ Вход выполнен: {name}", OK_GREEN)
            self.qr_status.configure(text=f"✔ QR-вход: {name} (token сохранён)", text_color=OK_GREEN)
            # авто-заполнение логина из QR — чтобы поля SteamCMD не были пустыми
            try:
                if name and not self.e_guser.get().strip():
                    self.e_guser.delete(0, "end")
                    self.e_guser.insert(0, name)
                self.cfg["steam_qr_account"] = name
                save_config(self.cfg)
            except Exception:
                pass
            try:
                self._mod_line(f"📥 QR-вход выполнен ({name}). Теперь на вкладке «🧩 Моды»\n"
                               "   кнопка «📥 Мои подписки» покажет все твои подписанные моды.")
            except Exception:
                pass
            self.after(1800, self._qr_close)

        # ================= ВКЛАДКА: СЕРВЕР =================
        def _build_server_tab(self):
            tab = self.sections["server"]
            tab.grid_columnconfigure(0, weight=1)

            box = ctk.CTkFrame(tab, corner_radius=12, fg_color=("#22222a", "#22222a"))
            box.pack(fill="x", pady=(0, 10))
            box.grid_columnconfigure(1, weight=1)

            self._clabel(box, text="Папка сервера:", font=("Segoe UI", 13, "bold")).grid(
                row=0, column=0, sticky="w", padx=12, pady=(12, 4))
            self.e_serverdir = ctk.CTkEntry(box)
            self.e_serverdir.grid(row=0, column=1, sticky="ew", padx=8, pady=(12, 4))
            self._btn(box, "…", self._pick_serverdir, width=36).grid(row=0, column=2, padx=(0, 12), pady=(12, 4))

            self._clabel(box, text="DayZServer.exe:", font=("Segoe UI", 13, "bold")).grid(
                row=1, column=0, sticky="w", padx=12, pady=4)
            self.e_exe = ctk.CTkEntry(box, placeholder_text=_tr("определяется автоматически"))
            self.e_exe.grid(row=1, column=1, sticky="ew", padx=8, pady=4)
            self._btn(box, "…", self._pick_exe, width=36).grid(row=1, column=2, padx=(0, 12), pady=4)

            self._clabel(box, text="Конфиг:", font=("Segoe UI", 13, "bold")).grid(
                row=2, column=0, sticky="w", padx=12, pady=4)
            self.e_cfgfile = ctk.CTkEntry(box)
            self.e_cfgfile.grid(row=2, column=1, sticky="ew", padx=8, pady=4)

            self._clabel(box, text="Порт:", font=("Segoe UI", 13, "bold")).grid(
                row=2, column=2, sticky="e", padx=(12, 0), pady=4)
            self.e_port = ctk.CTkEntry(box, width=90)
            self.e_port.grid(row=2, column=3, sticky="w", padx=(8, 12), pady=4)

            self._clabel(box, text="Доп. аргументы:", font=("Segoe UI", 13, "bold")).grid(
                row=3, column=0, sticky="w", padx=12, pady=(4, 12))
            self.e_extra = ctk.CTkEntry(box, placeholder_text=_tr("например: -mod=CFEAC; -dologs -adminlog"))
            self.e_extra.grid(row=3, column=1, columnspan=3, sticky="ew", padx=8, pady=(4, 12))

            ctrl = ctk.CTkFrame(tab, fg_color="transparent")
            ctrl.pack(fill="x", pady=(0, 10))
            self._btn(ctrl, "▶  Запустить сервер", self.start_server, width=200).pack(side="left", padx=(0, 8))
            self._btn(ctrl, "■  Остановить", self.stop_server, color=ERR_RED, hover="#ff5c5c", width=160).pack(side="left", padx=8)
            self._btn(ctrl, "⟳  Перезапустить", self.restart_server, color="#3d7bd6", hover="#5590e8", width=180).pack(side="left", padx=8)
            self._btn(ctrl, "📄 Bat запуска", self.create_launch_bat, color="#55555f", hover="#6a6a76", width=130).pack(side="left", padx=8)
            self._btn(ctrl, "🧹 Вайп", self.server_wipe, color="#a33b3b", hover="#c45050", width=100).pack(side="left", padx=8)
            self.srv_status = self._clabel(ctrl, text="", font=("Segoe UI", 13, "bold"))
            self.srv_status.pack(side="right")

            head = ctk.CTkFrame(tab, fg_color="transparent")
            head.pack(fill="x")
            self._clabel(head, text="Консоль сервера", font=("Segoe UI", 14, "bold")).pack(side="left")
            self._btn(head, "🖥 Запустить через bat (окно сервера)", self.start_server_bat,
                      color="#3d7bd6", hover="#5590e8", width=270).pack(side="right")
            self.console = ctk.CTkTextbox(tab, font=("Consolas", 12), fg_color=("#141418", "#141418"),
                                          corner_radius=10)
            self.console.pack(fill="both", expand=True, pady=(4, 6))

            send = ctk.CTkFrame(tab, fg_color="transparent")
            send.pack(fill="x")
            self.e_cmd = ctk.CTkEntry(send, placeholder_text=_tr("Команда консоли сервера. Пример: #broadcast Текст"))
            self.e_cmd.pack(side="left", fill="x", expand=True, padx=(0, 8))
            self.e_cmd.bind("<Return>", self.send_command)
            self._btn(send, "Отправить", self.send_command, width=110).pack(side="right")

        def create_launch_bat(self):
            """Создать/обновить 'Start DZServer.bat' в папке сервера."""
            server_dir = self.e_serverdir.get().strip()
            if not server_dir or not Path(server_dir).exists():
                self._console_line("✖ Ошибка: не указана папка сервера. Откройте вкладку «Сервер».")
                return
            self._save_server_fields()
            exe = Path(self.cfg["server_exe"] or find_exe(server_dir))
            exe_name = exe.name if exe.name else "DayZServer_x64.exe"
            mods = self.cfg.get("mods") or []
            text = make_server_bat(server_dir, exe_name, self.cfg["server_config"],
                                   self.cfg["port"], mods, self.cfg["extra_args"])
            dst = Path(server_dir) / "Start DZServer.bat"
            try:
                dst.write_text(text, encoding="utf-8", newline="")
                self._console_line(f"📄 Создан bat-файл: {dst}")
                self._console_line("   Двойной клик по файлу запускает сервер.")
                if not (Path(server_dir) / exe_name).exists():
                    self._console_line(f"⚠ ВНИМАНИЕ: файл {exe_name} не найден.")
                    self._console_line("   Установите сервер: вкладка «🧙 Авто-установка». Нужен аккаунт с игрой DayZ.")
            except Exception as ex:
                self._console_line(f"✖ Ошибка создания bat-файла: {ex}")

        def start_server_bat(self):
            """Запустить сервер через bat-файл — в отдельном окне консоли
            (классический способ, как двойной клик по bat). Если bat'а нет —
            создать автоматически."""
            server_dir = self.e_serverdir.get().strip() or self.cfg.get("server_dir", "")
            if not server_dir or not Path(server_dir).exists():
                self._console_line("✖ Ошибка: не указана папка сервера.")
                return
            if self.proc and self.proc.poll() is None:
                self._console_line("⚠ Сервер уже запущен. Сначала нажмите «Остановить».")
                return
            self._save_server_fields()
            bat = Path(server_dir) / "Start DZServer.bat"
            if not bat.exists():
                try:
                    exe = Path(self.cfg["server_exe"] or find_exe(server_dir))
                    exe_name = exe.name if exe.name else "DayZServer_x64.exe"
                    text = make_server_bat(server_dir, exe_name, self.cfg["server_config"],
                                           self.cfg["port"], self.cfg.get("mods") or [],
                                           self.cfg.get("extra_args", ""))
                    bat.write_text(text, encoding="utf-8", newline="")
                    self._console_line(f"📄 Bat-файл не найден. Программа создала его: {bat}")
                except Exception as ex:
                    self._console_line(f"✖ Ошибка создания bat-файла: {ex}")
                    return
            try:
                flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                subprocess.Popen(["cmd.exe", "/c", "start", "", str(bat)],
                                 cwd=server_dir, creationflags=flags)
                self._console_line(f"▶ Запуск сервера: {bat.name}")
                self._console_line("   Откроется отдельное окно консоли.")
                self._console_line("   Чтобы остановить сервер, закройте это окно.")
            except Exception as ex:
                self._console_line(f"✖ {ex}")

        def _pick_serverdir(self):
            from tkinter import filedialog
            d = filedialog.askdirectory(initialdir=self.e_serverdir.get() or None)
            if d:
                self.e_serverdir.delete(0, "end")
                self.e_serverdir.insert(0, d)
                self._save_server_fields()
                self._refresh_server_fields()

        def _pick_exe(self):
            from tkinter import filedialog
            d = self.e_serverdir.get()
            f = filedialog.askopenfilename(initialdir=d or None,
                                           filetypes=[("DayZServer", "DayZServer*.exe"), ("Все файлы", "*.*")])
            if f:
                self.e_exe.delete(0, "end")
                self.e_exe.insert(0, f)
                self._save_server_fields()

        def _auto_server_dir(self):
            """Авто-определение реальной папки сервера (в т.ч. steamapps/common)."""
            sd = self.cfg.get("server_dir", "")
            found = find_server_dir_smart(sd) if sd else ""
            if not found:
                found = find_server_dir_smart(self.cfg.get("parent_dir", ""))
            if found and found != sd:
                self.cfg["server_dir"] = found
                self.cfg["server_exe"] = ""
                save_config(self.cfg)
                return found
            return sd or found

        def _refresh_server_fields(self):
            sd = self._auto_server_dir()
            self.e_serverdir.delete(0, "end"); self.e_serverdir.insert(0, sd)
            # Корень = parent_dir; если неизвестен и server_dir — «<корень>\server», берём родителя
            # (иначе получалась петля: ...server → ...server\server → ...)
            root = self.cfg.get("parent_dir", "")
            if not root:
                sd0 = self.cfg.get("server_dir", "")
                root = str(Path(sd0).parent) if sd0 and Path(sd0).name.lower() == "server" else sd0
            self.e_wizdir.delete(0, "end")
            self.e_wizdir.insert(0, root)
            self._upd_dir_label()
            exe = self.cfg.get("server_exe", "")
            if not exe or not Path(exe).exists():
                exe = find_exe(sd)
            if exe:
                self.cfg["server_exe"] = exe
            self.e_exe.delete(0, "end"); self.e_exe.insert(0, exe)
            self.e_cfgfile.delete(0, "end"); self.e_cfgfile.insert(0, self.cfg.get("server_config", "serverDZ.cfg"))
            self.e_port.delete(0, "end"); self.e_port.insert(0, self.cfg.get("port", "2302"))
            self.e_extra.delete(0, "end"); self.e_extra.insert(0, self.cfg.get("extra_args", ""))
            enc = self.cfg.get("steam_pass_enc", "")
            if enc:
                dec = dpapi_decrypt(enc)
                user, _, pw = dec.partition("\n")
            else:
                # миграция со старого открытого хранения → шифруем и стираем открытый
                user = self.cfg.get("steam_user", "")
                pw = self.cfg.get("steam_pass", "")
                if pw:
                    self.cfg["steam_pass_enc"] = dpapi_encrypt(user + "\n" + pw)
                    self.cfg.pop("steam_pass", None)
                    self.cfg["steam_user"] = ""
                    save_config(self.cfg)
            if not user:
                user = self.cfg.get("steam_qr_account", "")   # аккаунт из QR-входа
            self.e_guser.delete(0, "end"); self.e_guser.insert(0, user)
            self.e_gpass.delete(0, "end"); self.e_gpass.insert(0, pw)
            if self.cfg.get("steam_pass_enc"):
                self.g_status.configure(text="✔ сохранено (зашифровано Windows)", text_color=OK_GREEN)
            self.e_steamcmd.delete(0, "end")
            self.e_steamcmd.insert(0, self.cfg.get("steamcmd", "") or find_steamcmd(self.cfg.get("server_dir", "")))

        def _save_server_fields(self):
            self.cfg.update(server_dir=self.e_serverdir.get().strip(),
                            server_exe=self.e_exe.get().strip(),
                            server_config=self.e_cfgfile.get().strip() or "serverDZ.cfg",
                            port=self.e_port.get().strip() or "2302",
                            extra_args=self.e_extra.get().strip(),
                            steamcmd=self.e_steamcmd.get().strip())
            save_config(self.cfg)

        def _server_args(self):
            self._save_server_fields()
            exe = self.cfg["server_exe"] or find_exe(self.cfg["server_dir"])
            if not exe or not Path(exe).exists():
                # пробую найти реальную папку сервера (steamcmd/steamapps/common/...)
                sd2 = find_server_dir_smart(self.cfg["server_dir"])
                if sd2 and sd2 != self.cfg["server_dir"]:
                    self.cfg["server_dir"] = sd2
                    self.cfg["server_exe"] = find_exe(sd2)
                    save_config(self.cfg)
                    exe = self.cfg["server_exe"]
            if not exe or not Path(exe).exists():
                return None, "Не найден DayZServer.exe — укажите путь на вкладке «Сервер»"
            args = [exe, f"-config={self.cfg['server_config']}", f"-port={self.cfg['port']}"]
            args += self.cfg["extra_args"].split()
            mods = self.cfg.get("mods") or []
            if mods:
                args.append("-mod=" + ";".join(f"@{m}" for m in mods))
            # флаги логов: profiles + adminlog + dologs (ADM и script_*.log)
            joined = " ".join(args)
            if "-profiles=" not in joined:
                args.append("-profiles=profiles")
            if "-adminlog" not in joined:
                args.append("-adminlog")
            if "-dologs" not in joined:
                args.append("-dologs")
            return args, None

        def start_server(self):
            if self.proc and self.proc.poll() is None:
                self._console_line("⚠ Сервер уже запущен.")
                return
            args, err = self._server_args()
            if err:
                self._console_line("✖ " + err)
                return
            cfgp = Path(self.cfg["server_dir"]) / self.cfg.get("server_config", "serverDZ.cfg")
            if not cfgp.exists():
                self._console_line(f"⚠ ВНИМАНИЕ: конфиг не найден: {cfgp}")
                self._console_line("  Сервер может сразу остановиться. Создайте конфиг:")
                self._console_line("  «🧙 Авто-установка» → «3. Конфиг» (или «Установить всё автоматически»).")
            try:
                flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                self.proc = subprocess.Popen(
                    args, cwd=self.cfg["server_dir"],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace", creationflags=flags)
                threading.Thread(target=self._read_pipe, daemon=True).start()
                self._srv_log_open()
                self._console_line(f"▶ Сервер запускается: {' '.join(args)}")
                self._console_line("   Если сервер остановится, программа покажет причину из .RPT или error-лога.")
                self.after(25000, self._check_early_exit)
            except Exception as ex:
                self._console_line(f"✖ Ошибка запуска: {ex}")

        def stop_server(self):
            if not self.proc or self.proc.poll() is not None:
                self._console_line("⚠ Сервер не запущен.")
                return
            self._console_line("■ Остановка сервера…")
            self.proc.terminate()
            threading.Thread(target=self._force_kill, daemon=True).start()

        def _force_kill(self):
            import time as _t
            for _ in range(15):
                if self.proc.poll() is not None:
                    return
                _t.sleep(1)
            if self.proc.poll() is None:
                self.proc.kill()
                self._console_line("✖ Сервер не ответил. Процесс завершён принудительно.")

        def restart_server(self):
            self.stop_server()
            self.after(3000, self.start_server)

        def send_command(self, event=None):
            text = self.e_cmd.get().strip()
            if not text:
                return
            self.e_cmd.delete(0, "end")
            if self.proc and self.proc.poll() is None and self.proc.stdin:
                try:
                    self.proc.stdin.write(text + "\n")
                    self.proc.stdin.flush()
                    self._console_line(f">>> {text}")
                except Exception as ex:
                    self._console_line(f"✖ {ex}")
            else:
                self._console_line("⚠ Сервер не запущен.")

        # ================= ВАЙП СЕРВЕРА =================
        def server_wipe(self):
            """Вайп персистента: storage_<instanceId> миссии.
            types.xml и конфиги НЕ трогаются (они лежат вне storage)."""
            server_dir = self.e_serverdir.get().strip() or self.cfg.get("server_dir", "")
            if not server_dir or not Path(server_dir).exists():
                self._console_line("✖ Ошибка вайпа: не указана папка сервера.")
                return
            mission = None
            menu = getattr(self, "mission_menu", None)
            if menu is not None:
                name = menu.get()
                if name and name != "— нет миссий —":
                    mission = name
            if not mission:
                missions = find_missions(server_dir)
                mission = missions[0].name if missions else None
            if not mission:
                self._console_line("✖ Ошибка вайпа: папка миссии (mpmissions/…) не найдена.")
                return
            storages = find_storage_dirs(server_dir, mission)
            if not storages:
                self._console_line(f"⚠ {mission}: папки storage_* не найдены — "
                                   "сервер ещё не запускался.")
                return
            iid = cfg_instance_id(server_dir, self.cfg.get("server_config", "serverDZ.cfg"))
            target = None
            for s in storages:
                try:
                    if int(s.name.split("_", 1)[1]) == iid:
                        target = s
                        break
                except Exception:
                    pass
            if target is None:
                target = storages[0]
            self._wipe_confirm(server_dir, mission, target)

        def _wipe_confirm(self, server_dir, mission, target):
            dlg = ctk.CTkToplevel(self)
            dlg.title("🧹 Вайп сервера")
            dlg.geometry("520x330")
            dlg.transient(self)
            dlg.configure(fg_color="#1a1a1f")
            self._clabel(dlg, text="🧹  Вайп сервера", font=("Segoe UI", 16, "bold"),
                         text_color=ACCENT).pack(pady=(14, 4))
            self._clabel(dlg, text=f"Миссия: {mission}\nХранилище: {target}",
                         text_color="#8a8a94", font=("Segoe UI", 11),
                         justify="left").pack(pady=(0, 8))
            self._clabel(dlg, text="Программа переносит данные в бэкап.\n"
                                   "Папка бэкапа: wipe_backups. Данные можно вернуть.\n"
                                   "types.xml и настройки лута не меняются.",
                         text_color="#c8c8d0", font=("Segoe UI", 12),
                         justify="center").pack(pady=(0, 10))

            def choose(kind):
                dlg.destroy()
                self._do_wipe(server_dir, mission, target, kind)

            self._btn(dlg, "💥 Полный вайп — всё заново", lambda: choose("full"),
                      color=ERR_RED, hover="#ff5c5c", width=300).pack(pady=4)
            self._btn(dlg, "👤 Только персонажи (базы и лут остаются)",
                      lambda: choose("players"), color="#55555f", hover="#6a6a76",
                      width=300).pack(pady=4)
            self._btn(dlg, "🌍 Только мир (базы+лут, персонажи остаются)",
                      lambda: choose("world"), color="#55555f", hover="#6a6a76",
                      width=300).pack(pady=4)
            self._btn(dlg, "Отмена", dlg.destroy, color="#3d7bd6", hover="#5590e8",
                      width=140).pack(pady=(8, 12))

        def _do_wipe(self, server_dir, mission, target, kind):
            import time as _t
            # 1) сервер должен быть ОСТАНОВЛЕН (файлы персистента открыты)
            if self.proc and self.proc.poll() is None:
                self._console_line("🧹 Вайп: остановка сервера (корректное сохранение)…")
                self.stop_server()
                for _ in range(30):
                    if self.proc.poll() is not None:
                        break
                    _t.sleep(1)
                if self.proc.poll() is None:
                    self._console_line("✖ Вайп отменён: сервер не остановился. "
                                       "Нельзя менять файлы при работающем сервере.")
                    return
            try:
                bkp = Path(server_dir) / "wipe_backups"
                bkp.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                moved = []
                if kind == "full":
                    dst = bkp / f"{target.name}_{stamp}"
                    shutil.move(str(target), str(dst))
                    moved.append(f"{target.name} → wipe_backups/{dst.name}")
                elif kind == "players":
                    dst = bkp / f"players_{stamp}"
                    dst.mkdir(exist_ok=True)
                    for f in ("players.db", "players.db-journal"):
                        src = target / f
                        if src.exists():
                            shutil.move(str(src), str(dst / f))
                            moved.append(f"{f} → wipe_backups/{dst.name}/")
                    if not moved:
                        self._console_line("⚠ Файл players.db не найден. Сервер не создавал персонажей.")
                        return
                else:  # "world" — содержимое data/
                    data = target / "data"
                    if not data.exists():
                        self._console_line("⚠ Папка data/ не найдена. Вайпить нечего.")
                        return
                    dst = bkp / f"data_{stamp}"
                    dst.mkdir(exist_ok=True)
                    for f in list(data.iterdir()):
                        shutil.move(str(f), str(dst / f.name))
                        moved.append(f"data/{f.name}")
                what = {"full": "ПОЛНЫЙ ВАЙП", "players": "ВАЙП ПЕРСОНАЖЕЙ",
                        "world": "ВАЙП МИРА (базы+лут)"}[kind]
                self._console_line(f"🧹 {what}: готово")
                for mm in moved[:20]:
                    self._console_line(f"   перенесено: {mm}")
                if len(moved) > 20:
                    self._console_line(f"   … и ещё {len(moved) - 20} файл(ов)")
                self._console_line(f"   Бэкап: {bkp}")
                self._console_line("▶ Запустите сервер. Первый запуск после вайпа медленный:")
                self._console_line("  экономика заново наполняет карту лутом.")
            except Exception as ex:
                self._console_line(f"✖ Ошибка вайпа: {ex}")

        def _check_early_exit(self):
            """Сервер, вылетевший в первые ~25 секунд, обычно молчит в консоли —
            показываем причину из последнего .RPT или error-лога."""
            if self.proc is not None and self.proc.poll() is not None:
                self._console_line("⚠ Сервер остановился сразу после запуска.")
                self._show_latest_rpt()

        def _show_latest_rpt(self):
            server_dir = self.cfg.get("server_dir", "") or self.e_serverdir.get().strip()
            try:
                d = Path(server_dir)
                cands = list(d.glob("*.RPT")) + list(d.glob("*.rpt")) + \
                        [p for p in d.iterdir() if p.name.lower().startswith("error_") and p.suffix.lower() == ".log"]
                cands = sorted(cands, key=lambda p: p.stat().st_mtime, reverse=True)
                if not cands:
                    self._console_line("  Отчёты (.RPT или error-логи) не найдены.")
                    self._console_line("  Частая причина: в serverDZ.cfg нет карты (template).")
                    self._console_line("  Решение: «🧙 Авто-установка» → «3. Конфиг».")
                    return
                lines = cands[0].read_text(encoding="utf-8", errors="replace").splitlines()[-25:]
                self._console_line(f"  ── последние строки {cands[0].name} ──")
                for l in lines:
                    self._console_line("  " + l.rstrip())
            except Exception as ex:
                self._console_line(f"  ✖ Ошибка чтения отчёта: {ex}")

        def _mirror_console_loop(self):
            r"""Зеркало консоли сервера в logs\dz_server_console.log (раз в 2 сек).
            Пишет в файл диагностику: удалось ли подключиться к консоли и почему нет."""
            import time as _t
            prev = []
            diag = set()
            ok_reported = False
            pids_reported = False
            while True:
                try:
                    pids = []
                    if self.proc and self.proc.poll() is None:
                        pids.append(self.proc.pid)
                    pids += [p for p in _dayz_server_pids() if p not in pids]
                    pids += [p for p in _console_window_pids() if p not in pids]
                    if pids:
                        got = None
                        last_err = ('none', 0)
                        for pid in pids:
                            lines, err = _read_console_lines(pid)
                            if lines is not None:
                                got = lines
                                break
                            last_err = err
                        if got is not None:
                            if not ok_reported:
                                ok_reported = True
                                self._mirror_append(
                                    [f"=== mirror: консоль подключена (pid {pids[0]}) ==="])
                            appended = _console_diff(prev, got)
                            if appended:
                                prev = got
                                self._mirror_append(appended)
                        else:
                            key = last_err
                            if key not in diag:
                                diag.add(key)
                                self._mirror_append(
                                    [f"=== mirror: сбой pid={pids[0]} шаг={key[0]} "
                                     f"err={key[1]} ==="])
                            if not pids_reported:
                                pids_reported = True
                                self._mirror_append(
                                    [f"=== mirror: пиды сервера: {pids} ==="])
                    else:
                        prev = []
                except Exception:
                    pass
                _t.sleep(2)

        def _mirror_append(self, lines):
            sd = self.e_serverdir.get().strip() or self.cfg.get("server_dir", "")
            if not sd:
                return
            try:
                d = Path(sd) / "logs"
                d.mkdir(parents=True, exist_ok=True)
                with open(d / "dz_server_console.log", "a", encoding="utf-8",
                          errors="replace") as f:
                    for ln in lines:
                        f.write(ln + "\n")
            except Exception:
                pass

        def _srv_log_open(self):
            r"""Открыть файл живой консоли сервера: logs\dz_server_console.log.
            Файл автоматически попадает в список вкладки «📜 Логи»."""
            self._srv_log_f = None
            try:
                d = Path(self.cfg["server_dir"]) / "logs"
                d.mkdir(parents=True, exist_ok=True)
                self._srv_log_f = open(d / "dz_server_console.log", "a",
                                       encoding="utf-8", errors="replace")
                self._srv_log_f.write(
                    f"=== Запуск сервера через DZ-сервер "
                    f"{datetime.now():%d.%m.%Y %H:%M:%S} ===\n")
                self._srv_log_f.flush()
            except Exception:
                self._srv_log_f = None

        def _read_pipe(self):
            try:
                for line in iter(self.proc.stdout.readline, ""):
                    text = line.rstrip("\n")
                    self.log_queue.put(text)
                    f = getattr(self, "_srv_log_f", None)
                    if f is not None:
                        try:
                            f.write(text + "\n")
                            f.flush()
                        except Exception:
                            pass
            except Exception:
                pass
            f = getattr(self, "_srv_log_f", None)
            if f is not None:
                try:
                    f.close()
                except Exception:
                    pass
                self._srv_log_f = None
            self.log_queue.put(None)

        def _poll_log_queue(self):
            lines = []
            try:
                while len(lines) < 300:
                    lines.append(self.log_queue.get_nowait())
            except queue.Empty:
                pass
            if lines:
                self.console.configure(state="normal")
                for l in lines:
                    if l is None:
                        self._console_line("— сервер остановлен —")
                    else:
                        self.console.insert("end", l + "\n")
                # ограничиваем историю
                try:
                    total = int(self.console.index("end-1c").split(".")[0])
                    if total > 3000:
                        self.console.delete("1.0", f"{total-2000}.0")
                except Exception:
                    pass
                self.console.configure(state="disabled")
                self.console.see("end")
            self.after(100, self._poll_log_queue)

        def _console_line(self, text):
            self.console.configure(state="normal")
            self.console.insert("end", text + "\n")
            self.console.configure(state="disabled")
            self.console.see("end")

        def _poll_status(self):
            running = bool(self.proc and self.proc.poll() is None)
            if running:
                self.status_dot.configure(text="● сервер работает", text_color=OK_GREEN)
                self.srv_status.configure(text="РАБОТАЕТ", text_color=OK_GREEN)
                self.side_status.configure(text="● Сервер работает", text_color=OK_GREEN)
            else:
                self.status_dot.configure(text="● сервер не запущен", text_color="#8a8a94")
                self.srv_status.configure(text="ОСТАНОВЛЕН", text_color="#8a8a94")
                self.side_status.configure(text="● Сервер не запущен", text_color="#8a8a94")
            self._update_statusbar()
            self.after(1000, self._poll_status)

        # ================= ВКЛАДКА: ЛУТ =================
        def _build_loot_tab(self):
            tab = self.sections["loot"]

            top = ctk.CTkFrame(tab, corner_radius=12, fg_color=("#22222a", "#22222a"))
            top.pack(fill="x", pady=(0, 10))
            top.grid_columnconfigure(1, weight=1)

            self._clabel(top, text="Миссия (карта):", font=("Segoe UI", 13, "bold")).grid(
                row=0, column=0, sticky="w", padx=12, pady=(12, 6))
            self.mission_menu = ctk.CTkOptionMenu(top, values=["— нет миссий —"], dynamic_resizing=False,
                                                  fg_color=("#2b2b33", "#2b2b33"))
            self.mission_menu.grid(row=0, column=1, sticky="ew", padx=8, pady=(12, 6))
            self._btn(top, "⟳ Обновить список", self._load_missions, width=160).grid(
                row=0, column=2, padx=(0, 12), pady=(12, 6))

            self.types_label = self._clabel(top, text="types.xml не загружен", anchor="w",
                                            text_color="#8a8a94", font=("Segoe UI", 12))
            self.types_label.grid(row=1, column=0, columnspan=3, sticky="ew", padx=12, pady=(0, 12))

            mid = ctk.CTkFrame(tab, corner_radius=12, fg_color=("#22222a", "#22222a"))
            mid.pack(fill="x", pady=(0, 10))
            mid.grid_columnconfigure((1, 3, 5), weight=1)

            self._clabel(mid, text="Множитель лута (nominal + min):", font=("Segoe UI", 13, "bold")).grid(
                row=0, column=0, sticky="w", padx=12, pady=(12, 6))
            self.e_mult = ctk.CTkEntry(mid, width=90)
            self.e_mult.insert(0, "2")
            self.e_mult.grid(row=0, column=1, sticky="w", padx=8)
            self._clabel(mid, text="Множитель времени жизни (lifetime):", font=("Segoe UI", 13, "bold")).grid(
                row=0, column=2, sticky="w", padx=12)
            self.e_life = ctk.CTkEntry(mid, width=90)
            self.e_life.insert(0, "1")
            self.e_life.grid(row=0, column=3, sticky="w", padx=8)

            self._clabel(mid, text="Тип зданий (usage):", font=("Segoe UI", 13, "bold")).grid(
                row=1, column=0, sticky="w", padx=12, pady=6)
            self.usage_menu = ctk.CTkOptionMenu(mid, values=["*"], dynamic_resizing=False,
                                                fg_color=("#2b2b33", "#2b2b33"))
            self.usage_menu.set("*")
            self.usage_menu.grid(row=1, column=1, sticky="w", padx=8, pady=6)
            self._clabel(mid, text="Поиск по названию предмета:", font=("Segoe UI", 13, "bold")).grid(
                row=1, column=2, sticky="w", padx=12)
            self.e_search = ctk.CTkEntry(mid, placeholder_text=_tr("например: AK, M4, Bandage…"))
            self.e_search.grid(row=1, column=3, columnspan=3, sticky="ew", padx=(8, 12), pady=6)

            btns = ctk.CTkFrame(mid, fg_color="transparent")
            btns.grid(row=2, column=0, columnspan=6, sticky="ew", padx=12, pady=(4, 12))
            self._btn(btns, "📊 Загрузить types.xml", self.load_types_file, width=190).pack(side="left", padx=(0, 8))
            self._btn(btns, "📂 Выбрать types.xml вручную", self._pick_types_file, color="#55555f", hover="#6a6a76", width=220).pack(side="left", padx=(0, 8))
            self._btn(btns, "👁 Предпросмотр", self.preview_loot, color="#3d7bd6", hover="#5590e8", width=150).pack(side="left", padx=8)
            self._btn(btns, "💾 Применить и сохранить", self.apply_loot, width=210).pack(side="left", padx=8)
            self._btn(btns, "🔄 К ванильному (BI)", self.loot_reset_vanilla, color="#55555f", hover="#6a6a76", width=170).pack(side="left", padx=8)
            self.guard_chb = ctk.CTkCheckBox(btns, text="🛡 Защита от накопления (всегда от чистого файла)",
                                             font=("Segoe UI", 11), command=self._save_guard,
                                             fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                             checkbox_width=20, checkbox_height=20)
            if self.cfg.get("loot_guard_on", True):
                self.guard_chb.select()
            self.guard_chb.pack(side="left", padx=8)
            self.loot_status = self._clabel(btns, text="", font=("Segoe UI", 12, "bold"))
            self.loot_status.pack(side="right")

            quick = ctk.CTkFrame(tab, corner_radius=12, fg_color=("#22222a", "#22222a"))
            quick.pack(fill="x", pady=(0, 10))
            row1 = ctk.CTkFrame(quick, fg_color="transparent")
            row1.pack(fill="x", padx=12, pady=(8, 0))
            self._clabel(row1, text="Множитель лута на всём сервере (активна только одна кнопка):",
                         font=("Segoe UI", 13, "bold")).pack(side="left")
            self._btn(row1, "🧹 Ваниль", self.loot_reset_mult, width=95,
                      color="#55555f", hover="#6a6a76").pack(side="left", padx=(10, 4))
            self.preset_btns = {}
            for v in (2, 3, 5, 10):
                b = self._btn(row1, f"×{v}", lambda vv=v: self.loot_preset(vv), width=64,
                              color="#55555f", hover="#6a6a76")
                b.pack(side="left", padx=4)
                self.preset_btns[v] = b
            self.loot_active_label = self._clabel(quick, text="● Сейчас на сервере: чистый (ванильный) лут",
                                                  font=("Segoe UI", 12, "bold"), text_color="#8a8a94")
            self.loot_active_label.pack(anchor="w", padx=12, pady=(2, 8))

            self.loot_stats = ctk.CTkTextbox(tab, height=170, font=("Consolas", 12),
                                             fg_color=("#141418", "#141418"), corner_radius=10)
            self.loot_stats.pack(fill="x", pady=(0, 10))
            self._loot_stats_line("Загрузите types.xml, чтобы увидеть статистику по луту.")
            self._loot_stats_line("Множитель 2 = вдвое больше лута, 0.5 = вдвое меньше. Мин никогда не станет больше номинала.")

            bk = ctk.CTkFrame(tab, corner_radius=12, fg_color=("#22222a", "#22222a"))
            bk.pack(fill="x")
            self._clabel(bk, text="Бэкапы:", font=("Segoe UI", 13, "bold")).pack(side="left", padx=(12, 8), pady=10)
            self.backup_menu = ctk.CTkOptionMenu(bk, values=["— нет бэкапов —"], dynamic_resizing=False,
                                                 fg_color=("#2b2b33", "#2b2b33"))
            self.backup_menu.pack(side="left", fill="x", expand=True, pady=10)
            self._btn(bk, "♻ Восстановить", self.restore_selected_backup, color="#3d7bd6", hover="#5590e8", width=150).pack(side="right", padx=(8, 12), pady=10)
            self._btn(bk, "📌 Сохранить чистую копию", self.save_vanilla, color="#55555f", hover="#6a6a76", width=200).pack(side="right", padx=8, pady=10)
            self._btn(bk, "↩ Откатить к чистой копии", self.reset_to_vanilla, color="#55555f", hover="#6a6a76", width=210).pack(side="right", padx=8, pady=10)

            self.after(400, self._load_missions)

        def _loot_stats_line(self, text):
            self.loot_stats.configure(state="normal")
            self.loot_stats.insert("end", text + "\n")
            self.loot_stats.see("end")

        def _load_missions(self):
            missions = find_missions(self.e_serverdir.get().strip() or self.cfg.get("server_dir", ""))
            names = [m.name for m in missions] or ["— нет миссий —"]
            self.mission_menu.configure(values=names)
            saved = Path(self.cfg.get("mission", ""))
            idx = 0
            for i, m in enumerate(missions):
                if m.name == saved.name:
                    idx = i
                    break
            self.mission_menu.set(names[idx])
            self._refresh_preset_visuals()
            if names[0] != "— нет миссий —":
                self._loot_stats_line(f"Найдено миссий: {len(missions)}. Выберите миссию и нажмите «Загрузить types.xml».")

        def _types_file(self):
            name = self.mission_menu.get()
            server_dir = self.e_serverdir.get().strip() or self.cfg.get("server_dir", "")
            if not name or name == "— нет миссий —" or not server_dir:
                return None
            base = Path(server_dir) / "mpmissions" / name
            for cand in (base / "db" / "types.xml", base / "types.xml"):
                if cand.exists():
                    return cand
            try:
                hits = list(base.rglob("types.xml"))
                return hits[0] if hits else None
            except Exception:
                return None

        def _open_types(self, p):
            """Открыть конкретный types.xml (общий для автозагрузки и выбора вручную)."""
            self.types_tree = load_types(str(p))
            self.types_path = p
            total, counter = types_stats(self.types_tree)
            usages = sorted(u for u in counter if u != "—")
            self.usage_menu.configure(values=["*"] + usages)
            self.types_label.configure(text=f"✔ Загружен: {p}   ({total} записей)", text_color=OK_GREEN)
            self.loot_stats.configure(state="normal")
            self.loot_stats.delete("1.0", "end")
            self._loot_stats_line(f"Файл: {p}")
            self._loot_stats_line(f"Всего записей: {total}")
            self._loot_stats_line("Записей по типам зданий (usage):")
            for u, c in counter.most_common():
                self._loot_stats_line(f"   {u:<14} {c}")
            self._loot_stats_line("Атрибуты в записях файла:")
            for name, c in types_attr_report(self.types_tree):
                self._loot_stats_line(f"   {name:<14} в {c} записях")
            self._refresh_backups()
            self._refresh_preset_visuals()

        def load_types_file(self):
            p = self._types_file()
            if not p:
                self._status(self.loot_status,
                             "types.xml не найден — проверь папку сервера или\n"
                             "нажми «📂 Выбрать types.xml вручную»", ERR_RED)
                return
            try:
                self._open_types(p)
            except ET.ParseError as ex:
                self._status(self.loot_status, f"Ошибка XML: {ex}", ERR_RED)
            except Exception as ex:
                self._status(self.loot_status, f"Ошибка: {ex}", ERR_RED)

        def _pick_types_file(self):
            """Ручной выбор любого types.xml — работает при любой структуре папок."""
            from tkinter import filedialog
            f = filedialog.askopenfilename(
                initialdir=self.e_serverdir.get().strip() or None,
                filetypes=[("types.xml", "*.xml"), ("Все файлы", "*.*")])
            if not f:
                return
            try:
                self._open_types(Path(f))
                self._status(self.loot_status, "✔ Загружен выбранный файл", OK_GREEN)
            except ET.ParseError as ex:
                self._status(self.loot_status, f"Ошибка XML: {ex}", ERR_RED)
            except Exception as ex:
                self._status(self.loot_status, f"Ошибка: {ex}", ERR_RED)

        def _loot_params(self):
            try:
                mult = float(self.e_mult.get().replace(",", ".") or 1)
                life = float(self.e_life.get().replace(",", ".") or 1)
            except ValueError:
                return None, None, "Множитель должен быть числом (например 2 или 1.5)"
            if not (0.1 <= mult <= 10):
                return None, None, ("Множитель лута: допустимо 0.1–10.\n"
                                    "ВНИМАНИЕ: программа умножает ТЕКУЩИЙ файл — "
                                    "повторные применения НАКАПЛИВАЮТСЯ (×10 четыре раза = ×10000)!")
            if not (0.1 <= life <= 10):
                return None, None, "Множитель lifetime: допустимо 0.1–10 (тоже накопительный)"
            return mult, life, None

        def _save_guard(self):
            self.cfg["loot_guard_on"] = bool(self.guard_chb.get())
            save_config(self.cfg)

        def _cumulative_ratio(self):
            """Отношение текущих nominal к САМОМУ СТАРОМУ бэкапу —
            накопительный множитель. Защита от «×10 четыре раза подряд»."""
            if self.types_path is None or self.types_tree is None:
                return None
            bks = list_backups(self.types_path)
            if not bks:
                return None
            try:
                old_root = load_types(str(bks[-1]))   # список от новых к старым
            except Exception:
                return None

            def maxnom(root):
                mx = 0.0
                for el in root.getroot():
                    v = _get_val(el, "nominal")
                    if v:
                        try:
                            mx = max(mx, float(v))
                        except ValueError:
                            pass
                return mx

            cur, old = maxnom(self.types_tree), maxnom(old_root)
            return cur / old if old > 0 else None

        def loot_reset_vanilla(self):
            """Скачать нетронутый types.xml из официального репозитория BI.
            Текущий файл сохраняется в бэкапы перед заменой."""
            mission = self.mission_menu.get()
            if not mission or mission == "— нет миссий —" or self.types_path is None:
                self._status(self.loot_status, "Сначала выбери миссию и загрузи types.xml", ERR_RED)
                return
            url = ("https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/"
                   f"master/{mission}/db/types.xml")
            self._status(self.loot_status, "⏳ Скачиваю ванильный types.xml из репозитория BI…", ACCENT)

            def work():
                try:
                    import urllib.request
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    data = urllib.request.urlopen(req, timeout=180).read()
                    if len(data) < 1000:
                        raise RuntimeError("сервер вернул пустой/чужой ответ")
                    backup_types(self.types_path)
                    self.types_path.write_bytes(data)
                    self.after(0, self.load_types_file)
                    self.after(0, lambda: self._status(self.loot_status, "✔ Сброшено к ванильному (бэкап создан)", OK_GREEN))
                except Exception as ex:
                    self.after(0, lambda _e=ex: self._status(self.loot_status, f"✖ Не скачалось: {_e}", ERR_RED))

            threading.Thread(target=work, daemon=True).start()

        # --- какие кнопки пресетов активны и что применено на сервере ---
        def _applied_key(self):
            return self.mission_menu.get() if getattr(self, "mission_menu", None) else ""

        def _applied_mult(self):
            """Какой множитель сейчас применён для ЭТОЙ миссии (None = чистый)."""
            d = self.cfg.get("loot_applied") or {}
            try:
                v = float(d.get(self._applied_key()) or 0)
            except (TypeError, ValueError):
                return None
            return v if v > 0 else None

        def _record_applied(self, v):
            d = self.cfg.setdefault("loot_applied", {})
            key = self._applied_key()
            if not key:
                return
            if v:
                d[key] = float(v)
            else:
                d.pop(key, None)
            save_config(self.cfg)

        def _refresh_preset_visuals(self):
            """Активный пресет светится оранжевым, остальные — серые."""
            cur = self._applied_mult()
            for v, b in getattr(self, "preset_btns", {}).items():
                try:
                    if cur is not None and abs(cur - v) < 1e-9:
                        b.configure(fg_color=ACCENT, hover_color=ACCENT_HOVER)
                    else:
                        b.configure(fg_color="#55555f", hover_color="#6a6a76")
                except Exception:
                    pass
            label = getattr(self, "loot_active_label", None)
            if label is None:
                return
            try:
                if cur:
                    label.configure(text=f"● Сейчас на сервере: множитель ×{cur:g}  "
                                         "(переключение других кнопок стирает прошлое — накопления нет)",
                                    text_color=OK_GREEN)
                else:
                    label.configure(text="● Сейчас на сервере: чистый (ванильный) лут — множитель не применён",
                                    text_color="#8a8a94")
            except Exception:
                pass

        def loot_reset_mult(self):
            """🧹 Ваниль: стереть множитель — вернуть чистый (ванильный) лут."""
            if self.types_path is None or self.types_tree is None:
                self._status(self.loot_status, "Сначала загрузите types.xml", ERR_RED)
                return
            try:
                src = self.types_path.parent / "types_vanilla.xml"
                bks = list_backups(self.types_path)
                if src.exists():
                    backup_types(self.types_path)
                    shutil.copy2(src, self.types_path)
                elif bks:
                    restore_backup(bks[-1], self.types_path)
                else:
                    self._status(self.loot_status,
                                 "Нет ни «чистой копии», ни бэкапов — нечего восстанавливать", ERR_RED)
                    return
                self.types_tree = load_types(str(self.types_path))
                self._record_applied(None)
                self._refresh_preset_visuals()
                self._status(self.loot_status, "✔ Лут возвращён к чистому (ванильному)", OK_GREEN)
                self._loot_stats_line(f"[{datetime.now():%H:%M:%S}] 🧹 Ваниль: множитель стёрт, лут чистый")
            except Exception as ex:
                self._status(self.loot_status, f"Ошибка: {ex}", ERR_RED)

        def loot_preset(self, v):
            """ИСКЛЮЧИТЕЛЬНЫЙ пресет: стереть прошлое (вернуть чистый файл)
            и применить ×v ко всему луту. Повторные клики дают ТОТ ЖЕ результат —
            ничего не суммируется. Повторный клик по активной кнопке игнорируется."""
            if self.types_tree is None or self.types_path is None:
                self._status(self.loot_status, "Сначала загрузите types.xml", ERR_RED)
                return
            cur = self._applied_mult()
            if cur is not None and abs(cur - v) < 1e-9:
                self._status(self.loot_status, f"×{v:g} уже применён — нажимать не нужно", ACCENT)
                return
            try:
                bks = list_backups(self.types_path)
                if bks:
                    self._status(self.loot_status,
                                 "🧹 Стираю прошлый множитель (восстановление чистого)…", ACCENT)
                    restore_backup(bks[-1], self.types_path)
                    self.types_tree = load_types(str(self.types_path))
                else:
                    backup_types(self.types_path)
                self.usage_menu.set("*")
                self.e_search.delete(0, "end")
                changed = apply_loot(self.types_tree, v, 1.0, "*", "")
                save_types(self.types_tree, str(self.types_path))
                self._record_applied(v)
                self._refresh_preset_visuals()
                self._status(self.loot_status,
                             f"✔ На сервере теперь ×{v:g} ({changed} записей). ПЕРЕЗАПУСТИ сервер!", OK_GREEN)
                self._loot_stats_line(f"[{datetime.now():%H:%M:%S}] Пресет ×{v:g}: прошлое состояние стёрто, "
                                      f"применено от ЧИСТОГО файла ({changed} записей). Lifetime не тронут.")
                self._refresh_backups()
            except Exception as ex:
                self._status(self.loot_status, f"Ошибка: {ex}", ERR_RED)

        def preview_loot(self):
            if self.types_tree is None:
                self._status(self.loot_status, "Сначала загрузите types.xml", ERR_RED)
                return
            mult, life, err = self._loot_params()
            if err:
                self._status(self.loot_status, err, ERR_RED)
                return
            n = preview_loot(self.types_tree, self.usage_menu.get(), self.e_search.get().strip())
            self._status(self.loot_status, f"Будет затронуто записей: {n}", ACCENT)

        def apply_loot(self):
            if self.types_tree is None or self.types_path is None:
                self._status(self.loot_status, "Сначала загрузите types.xml", ERR_RED)
                return
            mult, life, err = self._loot_params()
            if err:
                self._status(self.loot_status, err, ERR_RED)
                return
            usage = self.usage_menu.get()
            query = self.e_search.get().strip()
            # Если стоит фильтр (тип зданий / поиск) — это ТОЧЕЧНАЯ правка:
            # откат к чистому делать НЕЛЬЗЯ, иначе сотрётся общесерверный пресет.
            filtered = bool(query) or (usage and usage != "*")

            # 🛡 ЗАЩИТА ОТ НАКОПЛЕНИЯ: для применения на ВЕСЬ сервер — от чистого файла.
            guard_restored = False
            guard = bool(getattr(self, "guard_chb", None) and self.guard_chb.get())
            ratio = self._cumulative_ratio()
            if guard and not filtered and ratio and ratio >= 1.2:
                bks = list_backups(self.types_path)
                if bks:
                    self._status(self.loot_status,
                                 f"🛡 Защита: файл уже ×{ratio:g} — восстанавливаю чистый, потом ×{mult:g}…", ACCENT)
                    try:
                        restore_backup(bks[-1], self.types_path)
                        self.types_tree = load_types(str(self.types_path))
                        guard_restored = True
                    except Exception as ex:
                        self._status(self.loot_status, f"✖ Защита: не восстановилось: {ex}", ERR_RED)
                        return

            n = preview_loot(self.types_tree, usage, query)
            if n == 0:
                self._status(self.loot_status, "Нет записей под фильтр", ERR_RED)
                attrs = ", ".join(f"{name} ({c})" for name, c in types_attr_report(self.types_tree))
                self._loot_stats_line(f"⚠ В файле нет записей с {', '.join(LOOT_ATTRS)}. Что есть на самом деле: {attrs}")
                self._loot_stats_line("  Пришли первые строки types.xml (Блокнот) — подстрою множитель под твой формат.")
                return
            from tkinter import messagebox
            warn = ""
            scope = ""
            if filtered:
                scope = (f"\nФильтр: {usage if usage and usage != '*' else 'все типы'}"
                         f"{(', поиск «' + query + '»') if query else ''}\n"
                         f"Изменятся ТОЛЬКО {n} записей этого фильтра,\nостальной лут (и активный пресет) НЕ тронутся.")
            elif not guard and ratio and ratio >= 5:
                warn = (f"\n\n⚠ ВНИМАНИЕ: защита от накопления ВЫКЛЮЧЕНА,\n"
                        f"а файл уже умножен ≈ ×{ratio:g}! Новый ×{mult:g} даст ≈ ×{ratio * mult:g}\n"
                        "— лут переполнит сервер («бесконечный спавн»).\n"
                        "Продолжить?")
            if not messagebox.askyesno("Применение лута",
                                       f"Изменить {n} записей (множитель ×{mult:g})?{scope}\n"
                                       "Будет создан бэкап. Продолжить?" + warn):
                return
            try:
                backup = backup_types(self.types_path)
                changed = apply_loot(self.types_tree, mult, life, usage, query)
                save_types(self.types_tree, str(self.types_path))
                if filtered:
                    pass                      # точечная правка — состояние пресета не меняем
                elif guard:
                    self._record_applied(mult)
                else:
                    self._record_applied(None)
                self._refresh_preset_visuals()
                self._status(self.loot_status,
                             f"✔ Готово: изменено {changed} записей. ПЕРЕЗАПУСТИ сервер!", OK_GREEN)
                self._loot_stats_line(f"[{datetime.now():%H:%M:%S}] Применено: ×{mult:g} к nominal/min "
                                      f"(lifetime ×{life:g}), затронуто {changed} записей. Бэкап: {backup.name}")
                if guard_restored:
                    self._loot_stats_line(f"🛡 Защита от накопления: применено от ЧИСТОГО файла → "
                                          f"итог ровно ×{mult:g} (повторные нажатия дадут тот же результат)")
                else:
                    ratio2 = self._cumulative_ratio()
                    if ratio2 and ratio2 >= 5:
                        self._loot_stats_line(f"⚠ НАКОПИТЕЛЬНО к первому бэкапу: ×{ratio2:g} — "
                                              "файл сильно умножен! Включи «🛡 Защита от накопления» "
                                              "или восстанови старый бэкап («♻»)")
            except Exception as ex:
                self._status(self.loot_status, f"Ошибка сохранения: {ex}", ERR_RED)

        def _refresh_backups(self):
            if self.types_path is None:
                return
            bks = list_backups(self.types_path)
            self.backup_menu.configure(values=[b.name for b in bks] or ["— нет бэкапов —"])
            if bks:
                self.backup_menu.set(bks[0].name)

        def restore_selected_backup(self):
            if self.types_path is None:
                return
            bks = {b.name: b for b in list_backups(self.types_path)}
            name = self.backup_menu.get()
            if name not in bks:
                self._status(self.loot_status, "Выберите бэкап", ERR_RED)
                return
            from tkinter import messagebox
            if messagebox.askyesno("Восстановление", f"Восстановить {name}?\nТекущая версия тоже будет сохранена в бэкапы."):
                try:
                    restore_backup(bks[name], self.types_path)
                    self.load_types_file()
                    self._status(self.loot_status, f"✔ Восстановлено: {name}", OK_GREEN)
                except Exception as ex:
                    self._status(self.loot_status, f"Ошибка: {ex}", ERR_RED)

        def save_vanilla(self):
            p = self._types_file()
            if not p:
                return
            dst = p.parent / "types_vanilla.xml"
            shutil.copy2(p, dst)
            self._status(self.loot_status, "✔ Чистая копия сохранена", OK_GREEN)

        def reset_to_vanilla(self):
            p = self._types_file()
            if not p:
                return
            src = p.parent / "types_vanilla.xml"
            if not src.exists():
                self._status(self.loot_status, "Сначала сохраните чистую копию", ERR_RED)
                return
            from tkinter import messagebox
            if messagebox.askyesno("Откат", "Вернуть лут к чистой (ванильной) копии?"):
                backup_types(p)
                shutil.copy2(src, p)
                self.load_types_file()
                self._status(self.loot_status, "✔ Откат к ванильным значениям", OK_GREEN)

        # ================= ВКЛАДКА: CFG =================
        def _build_cfg_tab(self):
            tab = self.sections["cfg"]
            bar = ctk.CTkFrame(tab, fg_color="transparent")
            bar.pack(fill="x", pady=(0, 8))
            self._btn(bar, "📂 Загрузить serverDZ.cfg", self.load_cfg, width=210).pack(side="left", padx=(0, 8))
            self._btn(bar, "💾 Сохранить", self.save_cfg, color=OK_GREEN, hover="#4cc77e", width=140).pack(side="left", padx=8)
            self._btn(bar, "🌦 Погода", self.weather_open, color="#3d7bd6", hover="#5590e8", width=140).pack(side="left", padx=8)
            self.cfg_status = self._clabel(bar, text="", font=("Segoe UI", 12, "bold"))
            self.cfg_status.pack(side="right")

            self.cfg_frame = ctk.CTkScrollableFrame(tab, corner_radius=12, fg_color=("#22222a", "#22222a"))
            self.cfg_frame.pack(fill="both", expand=True)
            self._clabel(self.cfg_frame, text="Нажмите «Загрузить serverDZ.cfg» — откроются все параметры сервера с понятными названиями.",
                         text_color="#8a8a94").pack(padx=16, pady=16)

        def _cfg_path(self):
            server_dir = self.e_serverdir.get().strip() or self.cfg.get("server_dir", "")
            name = self.e_cfgfile.get().strip() or "serverDZ.cfg"
            p = Path(server_dir) / name if server_dir else Path(name)
            return p

        def load_cfg(self):
            p = self._cfg_path()
            if not p.exists():
                self._status(self.cfg_status, f"Не найден: {p}", ERR_RED)
                return
            text = p.read_text(encoding="utf-8", errors="replace")
            values = parse_server_cfg(text)
            for w in self.cfg_frame.winfo_children():
                w.destroy()
            self.cfg_edits = {}
            self._cfg_path_shown = p
            # ключи дня/ночи, которых нет в файле, — показать с дефолтом (✚),
            # при сохранении допишутся в конец файла
            have = set(values)
            items = list(values.items()) + [
                (k, d) for k, d in CFG_TIME_DEFAULTS if k not in have]
            for key, val in items:
                missing = key not in have
                row = ctk.CTkFrame(self.cfg_frame, fg_color="transparent")
                row.pack(fill="x", padx=10, pady=2)
                row.grid_columnconfigure(1, weight=1)
                label = _tr(CFG_LABELS.get(key, key))
                if missing:
                    label += "  ✚"
                self._clabel(row, text=label, font=("Segoe UI", 13, "bold"),
                             anchor="w").grid(row=0, column=0, sticky="w", padx=(6, 10), pady=3)
                self._clabel(row, text=f"({key})", text_color="#6a6a74", font=("Segoe UI", 11)).grid(
                    row=0, column=1, sticky="w")
                e = ctk.CTkEntry(row)
                e.insert(0, val)
                e.grid(row=0, column=2, sticky="ew", padx=6)
                self.cfg_edits[key] = e
            n_add = len(items) - len(values)
            msg = f"✔ {_tr('Загружено параметров')}: {len(values)}"
            if n_add:
                msg += f" (+{n_add} {_tr('к добавлению')})"
            self._status(self.cfg_status, msg, OK_GREEN)

        def save_cfg(self):
            if not self.cfg_edits:
                self._status(self.cfg_status, "Сначала загрузите cfg", ERR_RED)
                return
            p = getattr(self, "_cfg_path_shown", None)
            if not p or not p.exists():
                return
            text = p.read_text(encoding="utf-8", errors="replace")
            edits = {k: e.get() for k, e in self.cfg_edits.items()}
            new_text, changed = apply_cfg_edits(text, edits)
            new_text, added = cfg_append_missing(new_text, edits)
            try:
                shutil.copy2(p, p.with_suffix(".cfg.bak"))
                p.write_text(new_text, encoding="utf-8")
                msg = f"✔ {_tr('Сохранено')} ({_tr('изменено')}: {len(changed)}"
                if added:
                    msg += f", {_tr('добавлено')}: {len(added)}"
                msg += f"). {_tr('Бэкап')}: {p.name}.bak"
                self._status(self.cfg_status, msg, OK_GREEN)
            except Exception as ex:
                self._status(self.cfg_status, f"{_tr('Ошибка')}: {ex}", ERR_RED)

        def weather_open(self):
            """Диалог «Погода»: правка cfgweather.xml миссии (enable/reset,
            облачность/туман/дождь/ветер — current actual)."""
            sd = (self.cfg.get("server_dir") or "").strip()
            mp = Path(sd) / "mpmissions" if sd else None
            missions = []
            if mp and mp.is_dir():
                missions = sorted(d.name for d in mp.iterdir()
                                  if d.is_dir() and (d / "cfgweather.xml").exists())
            if not missions:
                self._status(self.cfg_status,
                             _tr("cfgweather.xml не найден — укажи папку сервера"), ERR_RED)
                return
            # миссия по умолчанию — из template в загруженном cfg
            tpl = ""
            try:
                tpl = self.cfg_edits["template"].get().strip().strip('"')
            except Exception:
                pass
            default = missions[0]
            for mname in missions:
                if tpl and (tpl == mname or mname.startswith(tpl)):
                    default = mname
                    break
            dlg = ctk.CTkToplevel(self)
            dlg.title(_tr("Погода (cfgweather.xml)"))
            dlg.geometry("480x440")
            dlg.transient(self)
            dlg.configure(fg_color="#1a1a1f")
            dlg.grab_set()
            row = ctk.CTkFrame(dlg, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=(12, 6))
            self._clabel(row, text=_tr("Миссия:"), font=("Segoe UI", 12, "bold")).pack(side="left")
            w_mission = ctk.CTkOptionMenu(row, values=missions, width=270,
                                          command=lambda _m: w_load())
            w_mission.pack(side="right")
            w_mission.set(default)
            grid = ctk.CTkFrame(dlg, fg_color="transparent")
            grid.pack(fill="x", padx=14)
            grid.grid_columnconfigure(0, weight=1)
            fields = {}
            defs = (("enable", "Погода вкл (enable: 0/1)"),
                    ("reset", "Сброс из файла (reset: 0/1)"),
                    ("overcast", "Облачность (0.0–1.0)"),
                    ("fog", "Туман (0.0–1.0)"),
                    ("rain", "Дождь (0.0–1.0)"),
                    ("windMagnitude", "Ветер (м/с)"))
            for i, (key, label) in enumerate(defs):
                self._clabel(grid, text=_tr(label), font=("Segoe UI", 12)).grid(
                    row=i, column=0, sticky="w", pady=3)
                e = ctk.CTkEntry(grid, width=110)
                e.grid(row=i, column=1, sticky="e", padx=8)
                fields[key] = e
            w_status = self._clabel(dlg, text="", font=("Segoe UI", 11), text_color="#8a8a94")
            w_status.pack(fill="x", padx=14, pady=(6, 0))

            def w_load(*_a):
                p = mp / w_mission.get() / "cfgweather.xml"
                try:
                    attrs, cur = weather_parse(p.read_text(encoding="utf-8", errors="replace"))
                    for key, e in fields.items():
                        val = attrs.get(key, "") if key in ("enable", "reset") else cur.get(key, "")
                        e.delete(0, "end"); e.insert(0, val)
                    w_status.configure(text=_tr("Загружено из ") + p.parent.name,
                                       text_color=OK_GREEN)
                except Exception as ex:
                    w_status.configure(text=f"✖ {ex}", text_color=ERR_RED)

            def w_save():
                p = mp / w_mission.get() / "cfgweather.xml"
                try:
                    text = p.read_text(encoding="utf-8", errors="replace")
                    vals = {k: fields[k].get().strip() for k in WEATHER_SECTIONS}
                    new_text = weather_apply(text,
                                             fields["enable"].get().strip(),
                                             fields["reset"].get().strip(), vals)
                    shutil.copy2(p, p.with_suffix(".xml.bak"))
                    p.write_text(new_text, encoding="utf-8")
                    w_status.configure(
                        text=_tr("✔ Погода применена. Перезапусти сервер. Бэкап: ") + p.name + ".bak",
                        text_color=OK_GREEN)
                except Exception as ex:
                    w_status.configure(text=f"✖ {ex}", text_color=ERR_RED)

            btns = ctk.CTkFrame(dlg, fg_color="transparent")
            btns.pack(pady=12)
            self._cbutton(btns, text="💾 " + _tr("Применить"), command=w_save,
                          fg_color=ACCENT, hover_color=ACCENT_HOVER).pack(side="left", padx=6)
            self._cbutton(btns, text=_tr("Закрыть"), command=dlg.destroy,
                          fg_color="#55555f", hover_color="#6a6a76").pack(side="left", padx=6)
            w_load()

        # ================= ВКЛАДКА: ОБНОВЛЕНИЕ =================
        def _build_update_tab(self):
            tab = self.sections["update"]

            box = ctk.CTkFrame(tab, corner_radius=12, fg_color=("#22222a", "#22222a"))
            box.pack(fill="x", pady=(0, 10))
            box.grid_columnconfigure(1, weight=1)

            self._clabel(box, text="SteamCMD:", font=("Segoe UI", 13, "bold")).grid(
                row=0, column=0, sticky="w", padx=12, pady=(12, 4))
            self.e_steamcmd = ctk.CTkEntry(box, placeholder_text=_tr("steamcmd.exe (ищите автоматически)"))
            self.e_steamcmd.grid(row=0, column=1, sticky="ew", padx=8, pady=(12, 4))
            self._btn(box, "…", self._pick_steamcmd, width=36).grid(row=0, column=2, padx=(0, 6), pady=(12, 4))
            self._btn(box, "⬇ Скачать SteamCMD", self.download_steamcmd, color="#3d7bd6", hover="#5590e8", width=180).grid(
                row=0, column=3, padx=(0, 12), pady=(12, 4))

            self._clabel(box, text="SteamCMD обновляет сервер DayZ (Steam app 223350, 'DayZ Server') до последней версии.\n"
                                   "Остановите сервер перед обновлением!", text_color="#8a8a94",
                         font=("Segoe UI", 12), justify="left").grid(
                row=1, column=0, columnspan=4, sticky="w", padx=12, pady=(0, 8))

            self.validate_chb = ctk.CTkCheckBox(box, text="Проверять целостность файлов (validate) — медленнее, но надёжнее")
            self.validate_chb.select()
            self.validate_chb.grid(row=2, column=0, columnspan=3, sticky="w", padx=12, pady=(0, 12))

            ctrl = ctk.CTkFrame(box, fg_color="transparent")
            ctrl.grid(row=3, column=0, columnspan=4, sticky="ew", padx=12, pady=(0, 12))
            self._btn(ctrl, "🔄 Обновить сервер", self.start_update, width=200).pack(side="left")
            self.upd_status = self._clabel(ctrl, text="", font=("Segoe UI", 13, "bold"))
            self.upd_status.pack(side="left", padx=16)

            self._clabel(tab, text="Процесс обновления", font=("Segoe UI", 14, "bold")).pack(anchor="w")
            self.upd_console = ctk.CTkTextbox(tab, font=("Consolas", 12), fg_color=("#141418", "#141418"),
                                              corner_radius=10, state="disabled")
            self.upd_console.pack(fill="both", expand=True, pady=(4, 0))

        def _pick_steamcmd(self):
            from tkinter import filedialog
            f = filedialog.askopenfilename(filetypes=[("steamcmd", "steamcmd.exe"), ("Все файлы", "*.*")])
            if f:
                self.e_steamcmd.delete(0, "end")
                self.e_steamcmd.insert(0, f)
                self._save_server_fields()

        def _upd_line(self, text):
            self.upd_console.configure(state="normal")
            self.upd_console.insert("end", text + "\n")
            self.upd_console.see("end")
            self.upd_console.configure(state="disabled")

        def _poll_upd_queue(self):
            lines = []
            try:
                while len(lines) < 300:
                    lines.append(self.upd_queue.get_nowait())
            except queue.Empty:
                pass
            if lines:
                for l in lines:
                    if l is None:
                        break
                    self._upd_line(l)
            self.after(150, self._poll_upd_queue)

        def _download_steamcmd_sync(self, server_dir, log):
            """Скачать и распаковать SteamCMD (синхронно, для потока установки)."""
            import urllib.request, zipfile, tempfile
            dst = self._steamcmd_dir()
            tmp = Path(tempfile.mkdtemp())
            zip_path = tmp / "steamcmd.zip"
            log("Скачиваю SteamCMD с серверов Steam…")
            urllib.request.urlretrieve(STEAMCMD_URL, str(zip_path))
            log("Распаковываю SteamCMD…")
            dst.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zip_path) as z:
                z.extractall(dst)
            return dst / "steamcmd.exe"

        def download_steamcmd(self):
            server_dir = self.e_serverdir.get().strip() or self.cfg.get("server_dir", "")
            if not server_dir:
                self._status(self.upd_status, "Сначала укажите папку сервера", ERR_RED)
                return
            self._status(self.upd_status, "⏳ Скачиваю SteamCMD…", ACCENT)
            threading.Thread(target=self._dl_worker, args=(server_dir,), daemon=True).start()

        def _dl_worker(self, server_dir):
            try:
                exe = self._download_steamcmd_sync(server_dir, self._upd_line)
                self.after(0, lambda: (self.e_steamcmd.delete(0, "end"),
                                       self.e_steamcmd.insert(0, str(exe)),
                                       self._save_server_fields()))
                self.after(0, lambda: self._status(self.upd_status, "✔ SteamCMD установлен", OK_GREEN))
                self._upd_line(f"SteamCMD скачан и распакован в: {Path(server_dir) / 'steamcmd'}")
            except Exception as ex:
                self.after(0, lambda _e=ex: self._status(self.upd_status, f"✖ Ошибка загрузки: {_e}", ERR_RED))
                self._upd_line(f"Ошибка скачивания SteamCMD: {ex}")
                self._upd_line("Попробуйте скачать вручную: https://steamcdn-a.akamaihd.net/client/installer/steamcmd.zip")

        def start_update(self):
            if self.proc and self.proc.poll() is None:
                self._status(self.upd_status, "⚠ Сначала остановите сервер!", ERR_RED)
                return
            if self.upd_proc and self.upd_proc.poll() is None:
                self._status(self.upd_status, "⚠ Обновление уже идёт", ACCENT)
                return
            sc = self.e_steamcmd.get().strip()
            server_dir = self.e_serverdir.get().strip() or self._effective_dir()
            # если в папке «Сервер» нет файлов сервера — обновляем в <root>\server
            if server_dir and not (find_exe(server_dir) or (Path(server_dir) / "mpmissions").exists()):
                server_dir = self._effective_dir() or server_dir
            if not server_dir:
                self._status(self.upd_status, "Укажите папку сервера", ERR_RED)
                return
            if not sc or not Path(sc).exists():
                self._status(self.upd_status, "SteamCMD не найден — нажмите «Скачать SteamCMD»", ERR_RED)
                return
            if not self._ensure_steam_password(self._upd_line):
                self._status(self.upd_status, "Нужен пароль Steam", ERR_RED)
                return
            validate = " validate" if self.validate_chb.get() else ""
            # force_install_dir — ДВУМЯ аргументами, без кавычек:
            # со встроенными кавычками steamcmd не парсит путь и ставит
            # сервер в своё steamapps/common по умолчанию!
            upd_mode, upd_login = self._steamcmd_login_mode()
            if upd_mode == "token":
                self._upd_line("🔑 Вход по сохранённому токену Steam — без подтверждений телефона.")
            args = [sc, "+force_install_dir", server_dir] + upd_login + \
                   [f"+app_update {DAYZ_SERVER_APP_ID}{validate}", "+quit"]
            self._status(self.upd_status, "⏳ Обновление…", ACCENT)
            self._upd_line(f"▶ {' '.join(mask_args(args))}")   # пароль маскируется!
            try:
                flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                self.upd_proc = subprocess.Popen(
                    args, cwd=str(Path(sc).parent),
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace", creationflags=flags)
            except Exception as ex:
                self._status(self.upd_status, f"✖ {ex}", ERR_RED)
                return

            def worker():
                seen, hinted = [], False
                try:
                    for line in iter(self.upd_proc.stdout.readline, ""):
                        seen.append(line)
                        low = line.lower()
                        if not hinted and ("confirmation" in low or "steam guard" in low):
                            hinted = True
                            self.upd_queue.put("📱 STEAM GUARD: открой Steam Mobile → подтверди вход (уведомление / Approve)!")
                        self.upd_queue.put(line.rstrip("\n"))
                except Exception:
                    pass
                code = self.upd_proc.wait()
                self.upd_queue.put(None)
                joined = "".join(seen)
                # SteamCMD иногда возвращает ненулевой код после «launching»,
                # хотя обновление прошло успешно — верим логам, а не коду.
                ok = any(m in joined for m in ("Update complete", "fully installed", "Success!")) \
                    or (code == 0 and not steamcmd_auth_failed(joined))
                if ok and upd_mode == "full" and self._mark_token_ok():
                    self._upd_line("🔑 Вход сохранён! Следующие обновления — без подтверждений на телефоне.")
                if ok:
                    self._relocate_install(Path(sc).parent, server_dir, self._upd_line)
                if code == 0 and ok:
                    self.after(0, lambda: self._status(self.upd_status, "✔ Сервер обновлён! Перезапустите сервер.", OK_GREEN))
                    self._upd_line("✔ Обновление завершено успешно.")
                elif ok:
                    self.after(0, lambda: self._status(self.upd_status, f"✔ Сервер обновлён (код {code} — можно игнорировать)", OK_GREEN))
                    self._upd_line(f"✔ Обновление завершено. SteamCMD вернул код {code}, но файлы уже обновлены — это не ошибка.")
                else:
                    self.after(0, lambda: self._status(self.upd_status, f"✖ Ошибка (код {code})", ERR_RED))
                    self._upd_line(f"✖ SteamCMD завершился с кодом {code} и без признака успеха — проверь лог выше.")
                    if upd_mode == "token" and self.e_guser.get().strip():
                        self.cfg["steam_sc_token_ok"] = False
                        save_config(self.cfg)
                        self._upd_line("↻ Сохранённый вход Steam истёк. Нажми «Обновить сервер» ещё раз —")
                        self._upd_line("  в этот раз войду с паролем и ОДНИМ подтверждением в Steam Mobile.")
                    if self._handle_bad_password(joined):
                        self._upd_line("✖ Steam отклонил ПАРОЛЬ — сохранённый пароль очищен.")
                        self._upd_line("  Нажми «Обновить сервер» ещё раз — окно спросит пароль заново.")
                    if "No subscription" in joined:
                        self._upd_line("✖ Steam требует аккаунт с игрой DayZ: введите логин/пароль на вкладках")
                        self._upd_line("  «🧙 Авто-установка» или «🧩 Моды» и повторите обновление.")
                    if "Steam Guard" in joined or "confirmation" in joined or "Timeout" in joined:
                        self._upd_line("📱 Вход с аккаунтом не подтверждён (Steam Guard/таймаут).")
                        self._upd_line("  Подтверди вход в Steam Mobile (Approve), подожди 10–30 минут")
                        self._upd_line("  (Steam временно блокирует частые попытки) и нажми «Обновить сервер».")

            threading.Thread(target=worker, daemon=True).start()

        # ================= ВКЛАДКА: АВТО-УСТАНОВКА =================
        def _build_setup_tab(self):
            tab = self.sections["setup"]
            box = ctk.CTkFrame(tab, corner_radius=12, fg_color=("#22222a", "#22222a"))
            box.pack(fill="x", pady=(0, 10))

            row = ctk.CTkFrame(box, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=(12, 4))
            self._clabel(row, text="Куда устанавливать (папка):", font=("Segoe UI", 13, "bold")).pack(side="left")
            self.e_wizdir = ctk.CTkEntry(row, placeholder_text=_tr("любая папка, например F:\\Dayz  —  внутри создаст steamcmd и server"))
            self.e_wizdir.pack(side="left", fill="x", expand=True, padx=8)
            self._btn(row, "Обзор…", self._pick_wizdir, width=90).pack(side="left")
            self.e_wizdir.bind("<KeyRelease>", lambda e: self._upd_dir_label())
            self.dir_label = self._clabel(box, text="", font=("Segoe UI", 12), text_color=("#8a8a94", "#8a8a94"))
            self.dir_label.pack(anchor="w", padx=14, pady=(0, 4))

            self._clabel(box, text="Установка с нуля: SteamCMD → файлы сервера → конфиг → порты.\n"
                                   "Структура: <папка>\\steamcmd — SteamCMD,   <папка>\\server — сервер.",
                         font=("Segoe UI", 12), text_color=("#8a8a94", "#8a8a94")).pack(anchor="w", padx=14, pady=(0, 8))
            btns = ctk.CTkFrame(box, fg_color="transparent")
            btns.pack(fill="x", padx=14, pady=(0, 12))
            self._btn(btns, "🪄 Установить всё автоматически", self.wiz_run_all, width=270).pack(side="left", padx=(0, 10))
            self._btn(btns, "1. SteamCMD", lambda: self._run_step_async(self.wiz_step1), color="#3d7bd6", hover="#5590e8", width=120).pack(side="left", padx=4)
            self._btn(btns, "2. Сервер", lambda: self._run_step_async(self.wiz_step2), color="#3d7bd6", hover="#5590e8", width=110).pack(side="left", padx=4)
            self._btn(btns, "3. Конфиг", lambda: self._run_step_async(self.wiz_step3), color="#3d7bd6", hover="#5590e8", width=110).pack(side="left", padx=4)
            self._btn(btns, "4. Порты", lambda: self._run_step_async(self.wiz_step4), color="#3d7bd6", hover="#5590e8", width=100).pack(side="left", padx=4)
            self._clabel(tab, text="Журнал установки", font=("Segoe UI", 14, "bold")).pack(anchor="w")
            self.wiz_log = ctk.CTkTextbox(tab, font=("Consolas", 12), fg_color=("#141418", "#141418"),
                                          corner_radius=10, state="disabled")
            self.wiz_log.pack(fill="both", expand=True, pady=(4, 0))

        def _pick_wizdir(self):
            from tkinter import filedialog
            d = filedialog.askdirectory(initialdir=self.e_wizdir.get() or None)
            if d:
                self._set_parent_dir(d)

        def _set_parent_dir(self, d):
            self.e_wizdir.delete(0, "end"); self.e_wizdir.insert(0, d)
            eff = self._effective_dir()
            self.e_serverdir.delete(0, "end"); self.e_serverdir.insert(0, eff)
            self.cfg["parent_dir"] = d
            self.cfg["server_dir"] = eff
            save_config(self.cfg)
            self._upd_dir_label()
            self._wiz_line(f"Папка установки: {d}  →  сервер будет в: {eff}")

        def _effective_dir(self):
            """Папка сервера. Структура: <root>\\server — сервер, <root>\\steamcmd — SteamCMD.
            Если папка УЖЕ содержит файлы сервера (exe/mpmissions) — это и есть сервер."""
            parent = self.e_wizdir.get().strip() or self.cfg.get("parent_dir") or self.cfg.get("server_dir", "")
            if not parent:
                return ""
            p = Path(parent)
            if (p / "DayZServer_x64.exe").exists() or (p / "DayZServer.exe").exists() or (p / "mpmissions").exists():
                return str(p)
            if p.name.lower() == "server":
                return str(p)          # уже в папке «server» — не вкладываем глубже
            return str(p / "server")

        def _upd_dir_label(self):
            try:
                eff = self._effective_dir()
                if eff:
                    sc = self._steamcmd_dir()
                    self.dir_label.configure(
                        text=f"Сервер: {eff}   |   SteamCMD: {sc}\n"
                             f"(SteamCMD и сервер — в разных папках, искать ничего не надо)")
                else:
                    self.dir_label.configure(text="— выберите папку —")
            except Exception:
                pass

        def _wiz_ins(self, text):
            self.wiz_log.configure(state="normal")
            self.wiz_log.insert("end", text + "\n")
            self.wiz_log.see("end")
            self.wiz_log.configure(state="disabled")

        def _wiz_line(self, text):
            self.after(0, lambda t=text: self._wiz_ins(t))

        def _wiz_dir(self):
            return self._effective_dir()

        def _steamcmd_dir(self):
            """Папка SteamCMD: <root>\\steamcmd — РЯДОМ с папкой server, отдельно от сервера."""
            sd = self._wiz_dir()
            if not sd:
                return Path("steamcmd")
            p = Path(sd)
            root = p.parent if p.name.lower() == "server" else p
            return root / "steamcmd"

        def _run_steamcmd(self, args, log, idle_timeout=300):
            """Запустить steamcmd, стримить лог в журнал; вернуть (код_возврата, весь_вывод).
            Чтение — в отдельном потоке + watchdog: если steamcmd молчит idle_timeout
            секунд (например, запустил сервер и тот держит консоль) — процесс
            добивается, программа НЕ зависает."""
            import queue as _q, time as _t
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            p = subprocess.Popen(args, cwd=str(Path(args[0]).parent),
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, encoding="utf-8", errors="replace",
                                 creationflags=flags)
            lines_q = _q.Queue()

            def reader():
                try:
                    for ln in iter(p.stdout.readline, ""):
                        lines_q.put(ln)
                except Exception:
                    pass
                finally:
                    lines_q.put(None)

            threading.Thread(target=reader, daemon=True).start()
            seen, hinted, hinted_launch = [], False, False
            last = _t.monotonic()
            while True:
                try:
                    line = lines_q.get(timeout=10)
                except _q.Empty:
                    if _t.monotonic() - last > idle_timeout:
                        log(f"⏳ SteamCMD молчит больше {idle_timeout // 60} мин — вероятно, он "
                            "запустил сервер и тот держит консоль. Завершаю процесс…")
                        self._kill_stray_server(log)
                        try:
                            p.kill()
                        except Exception:
                            pass
                        break
                    continue
                if line is None:
                    break
                last = _t.monotonic()
                seen.append(line)
                low = line.lower()
                if not hinted and ("confirmation" in low or "steam guard" in low):
                    hinted = True
                    log("📱 STEAM GUARD: открой Steam Mobile → подтверди вход (уведомление / Approve)!")
                if "launching" in low and "update complete" in low and not hinted_launch:
                    hinted_launch = True
                    log("⚠ SteamCMD сам запустил сервер после обновления — останавливаю его "
                        "(во время установки сервер не нужен).")
                    self._kill_stray_server(log)
                log(line.rstrip("\n"))
            p.wait()
            return p.returncode, "".join(seen)

        def _kill_stray_server(self, log):
            """Остановить DayZServer, который steamcmd запустил сам («Update complete,
            launching...»). Серверы, запущенные ИЗ программы, не трогаем."""
            if self.proc is not None and self.proc.poll() is None:
                log("⚠ Сервер запущен из программы — лишний процесс не трогаю.")
                return
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            killed = False
            for im in ("DayZServer_x64.exe", "DayZServer.exe"):
                try:
                    r = subprocess.run(["taskkill", "/f", "/im", im],
                                       capture_output=True, text=True, creationflags=flags)
                    if r.returncode == 0:
                        killed = True
                except Exception:
                    pass
            if killed:
                log("✔ Лишний сервер (запущенный SteamCMD) остановлен — файлы на месте.")

        def wiz_step1(self):
            server_dir = self._wiz_dir()
            if not server_dir:
                self._wiz_line("✖ Сначала укажите папку сервера на вкладке «🚀 Сервер»")
                return False
            try:
                Path(server_dir).mkdir(parents=True, exist_ok=True)
            except Exception as ex:
                self._wiz_line(f"✖ Не удалось создать папку {server_dir}: {ex}")
                return False
            sc = self.e_steamcmd.get().strip()
            if sc and Path(sc).exists():
                self._wiz_line(f"✔ SteamCMD уже установлен: {sc}")
                return True
            try:
                exe = self._download_steamcmd_sync(server_dir, self._wiz_line)
                self.after(0, lambda: (self.e_steamcmd.delete(0, "end"),
                                       self.e_steamcmd.insert(0, str(exe)),
                                       self._save_server_fields()))
                self._wiz_line(f"✔ SteamCMD установлен: {exe}")
                self.cfg["steam_sc_token_ok"] = False   # у нового SteamCMD нет кэша входа
                save_config(self.cfg)
                return True
            except Exception as ex:
                self._wiz_line(f"✖ Не удалось скачать SteamCMD: {ex}")
                return False

        def wiz_step2(self):
            sc = self.e_steamcmd.get().strip()
            server_dir = self._wiz_dir()
            if not sc or not Path(sc).exists():
                self._wiz_line("✖ Сначала шаг 1 (SteamCMD)")
                return False
            if not server_dir:
                self._wiz_line("✖ Укажите папку сервера")
                return False
            if self.proc is not None and self.proc.poll() is None:
                self._wiz_line("✖ Сервер сейчас запущен — остановите его перед установкой.")
                return False
            self._fix_nested_install(server_dir, self._wiz_line)
            if not self._ensure_steam_password(self._wiz_line):
                return False
            self._wiz_line("⏳ Скачиваю/обновляю файлы сервера DayZ (app 223350 'DayZ Server')… это займёт несколько минут")
            mode, login_args = self._steamcmd_login_mode()
            if mode == "token":
                self._wiz_line("🔑 Вход по сохранённому токену Steam — без подтверждений телефона.")
            elif mode == "full":
                self._wiz_line("📱 Первый вход с аккаунтом: подтверди в Steam Mobile — это ПОСЛЕДНИЙ раз,")
                self._wiz_line("   дальше SteamCMD сам запомнит вход и больше не будет спрашивать.")
            args = [sc, "+force_install_dir", server_dir] + login_args + \
                   [f"+app_update {DAYZ_SERVER_APP_ID} validate", "+quit"]
            try:
                rc, joined = self._run_steamcmd(args, self._wiz_line)
                # Признаки УСПЕХА важнее маркеров ошибок входа: steamcmd мог
                # запустить сервер, и его вывод «испачкал» общий лог.
                ok = any(m in joined for m in ("Update complete", "fully installed", "Success!")) \
                    or (rc == 0 and not steamcmd_auth_failed(joined))
                # Токен истёк/не подошёл → ОДИН повтор с полным логином (одно подтверждение)
                if not ok and mode == "token" and self.e_guser.get().strip():
                    self._wiz_line("↻ Сохранённый вход Steam не сработал (токен истёк). Вхожу с паролем…")
                    self._wiz_line("  📱 Подтверди в Steam Mobile — дальше он снова запомнится.")
                    args = [sc, "+force_install_dir", server_dir, "+login",
                            self.e_guser.get().strip(), self.e_gpass.get().strip(),
                            f"+app_update {DAYZ_SERVER_APP_ID} validate", "+quit"]
                    rc, joined = self._run_steamcmd(args, self._wiz_line)
                    ok = any(m in joined for m in ("Update complete", "fully installed", "Success!")) \
                        or (rc == 0 and not steamcmd_auth_failed(joined))
                if self._handle_bad_password(joined):
                    self._wiz_line("✖ Steam отклонил ПАРОЛЬ — сохранённый пароль очищен.")
                    self._wiz_line("  Нажми «2. Сервер» ещё раз — окно спросит пароль заново (без опечаток).")
                    return False
                if ok and self._mark_token_ok():
                    self._wiz_line("🔑 Вход сохранён! В следующий раз — без подтверждений на телефоне.")
                # Аккаунт не пустил (Steam Guard / таймаут) → подсказка подтвердить вход.
                # ВАЖНО: anonymous для установки НЕ подходит (тест SteamCMD, дек. 2026:
                # app 223350 anonymous → "No subscription"). Поэтому сюда НЕ откатываемся.
                if not ok and self.e_guser.get().strip() and \
                        any(m in joined for m in ("Steam Guard", "confirmation", "Timeout", "Too many", "code 5")):
                    self._wiz_line("✖ Вход с аккаунтом не подтверждён (Steam Guard/таймаут).")
                    self._wiz_line("  1) Открой Steam Mobile и подтверди вход (уведомление / Approve).")
                    self._wiz_line("  2) Подожди 10–30 минут — Steam временно блокирует частые попытки.")
                    self._wiz_line("  3) Нажми «2. Сервер» ещё раз.")
                    self._wiz_line("  Анонимно сервер НЕ ставится: Valve требует аккаунт с игрой DayZ.")
                if ok:
                    self._relocate_install(Path(sc).parent, server_dir, self._wiz_line)
                    self._wiz_line("✔ Файлы сервера установлены/обновлены")
                    self.after(0, self._refresh_server_fields)
                    self.after(0, self._load_missions)
                    return True
                if "No subscription" in joined:
                    self._wiz_line("✖ No subscription: для скачивания сервера DayZ (app 223350) нужен")
                    self._wiz_line("  АККАУНТ Steam, владеющий игрой DayZ (221100). Анонимно Valve не отдаёт.")
                    self._wiz_line("  Введите логин/пароль вверху окна и повторите установку.")
                    self._wiz_line("  При входе подтвердите запрос в Steam Mobile (📱 подсказка в журнале).")
                else:
                    self._wiz_line(f"✖ SteamCMD завершился с кодом {rc} — смотрите лог выше")
                    if "Timeout" in joined or "code 5" in joined or "confirmation" in joined:
                        self._wiz_line("  Это ошибка Steam Guard: подтверди вход в Steam Mobile и подожди")
                        self._wiz_line("  10–30 минут (Steam временно блокирует частые попытки), затем повтори.")
                return False
            except Exception as ex:
                self._wiz_line(f"✖ {ex}")
                return False

        def wiz_step3(self):
            server_dir = self._wiz_dir()
            if not server_dir:
                self._wiz_line("✖ Укажите папку сервера")
                return False
            import secrets, string
            cfg_path = Path(server_dir) / "serverDZ.cfg"
            old_text = ""
            if cfg_path.exists():
                try:
                    old_text = cfg_path.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    old_text = ""
            # сохраняем значения пользователя (имя, пароли, слоты) — чтобы не потерять
            def _keep(key, default=""):
                mm = re.search(rf'{key}\s*=\s*"([^"]*)"', old_text)
                return mm.group(1) if mm else default
            hostname = _keep("Hostname", "Мой сервер DayZ")
            password = _keep("Password", "")
            admin_pass = _keep("PasswordAdmin", "")
            if not admin_pass:
                admin_pass = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(10))
            mm = re.search(r"MaxPlayers\s*=\s*(\d+)", old_text)
            max_players = int(mm.group(1)) if mm else 60
            # instanceId — обязательный параметр (иначе сервер вылетает при старте)
            mm = re.search(r"instanceId\s*=\s*(\d+)", old_text)
            instance_id = mm.group(1) if mm else "1"
            # карта: из старого конфига, иначе первая доступная в mpmissions
            template = _keep("template", "")
            if not template:
                try:
                    mis = Path(server_dir) / "mpmissions"
                    subs = [p.name for p in mis.iterdir() if p.is_dir()] if mis.exists() else []
                    for pref in ("dayzOffline.chernarusplus", "dayzOffline.enoch",
                                 "dayzOffline.nasdara", "dayzOffline.sakhal"):
                        if pref in subs:
                            template = pref
                            break
                    if not template and subs:
                        template = subs[0]
                except Exception:
                    template = ""
            if not template:
                template = "dayzOffline.chernarusplus"
            if old_text:
                shutil.copy2(cfg_path, cfg_path.with_suffix(".cfg.bak"))
                self._wiz_line("Старый serverDZ.cfg сохранён как serverDZ.cfg.bak")
            cfg_path.write_text(make_server_cfg(hostname, admin_pass, max_players,
                                                template=template, password=password,
                                                instance_id=instance_id),
                                encoding="utf-8")
            self._wiz_line(f"✔ Создан конфиг: {cfg_path}   (карта: {template})")
            self._wiz_line(f"   Админ-пароль: {admin_pass}. Сохраните его!")
            self._wiz_line(f"   Имя сервера: {hostname}   Пароль на вход: {password or '—'}")
            # сразу создаём bat-файл для ручного запуска сервера
            try:
                bat_text = make_server_bat(server_dir, "DayZServer_x64.exe", "serverDZ.cfg",
                                           str(self.cfg.get("port", "2302")),
                                           self.cfg.get("mods") or [],
                                           self.cfg.get("extra_args", ""))
                bat = Path(server_dir) / "Start DZServer.bat"
                bat.write_text(bat_text, encoding="utf-8", newline="")
                self._wiz_line(f"📄 Создан bat-файл: {bat}")
            except Exception as ex:
                self._wiz_line(f"⚠ Ошибка создания bat-файла: {ex}")
            return True

        def wiz_step4(self):
            try:
                port = int(self.e_port.get().strip() or 2302)
            except ValueError:
                port = 2302
            self._wiz_line(f"⏳ Открытие портов {port}–{port + 3} (UDP+TCP) в брандмауэре Windows…")
            ok = open_firewall_ports(port, self._wiz_line)
            if ok:
                self._wiz_line("✔ Все порты открыты")
            else:
                self._wiz_line("⚠ Программа не открыла часть портов. Вероятно, нужны права администратора.")
                self._wiz_line("  Перезапустите DZ-сервер от имени администратора или откройте порты вручную:")
                self._wiz_line(f'  netsh advfirewall firewall add rule name="DZ-сервер {port}" dir=in action=allow protocol=UDP localport={port}')
            return ok

        def _run_step_async(self, fn):
            """Запустить шаг визарда в рабочем потоке — GUI не зависает на минуты.
            Для шагов с логином пароль пречекит на ГЛАВНОМ потоке (окно ввода)."""
            if fn in (self.wiz_step1, self.wiz_step2) and not self._ensure_steam_password(self._wiz_line):
                return
            def work():
                try:
                    fn()
                except Exception as ex:
                    self._wiz_line(f"✖ {ex}")
            threading.Thread(target=work, daemon=True).start()

        def wiz_run_all(self):
            if not self._ensure_steam_password(self._wiz_line):
                return
            def work():
                self._wiz_line("=" * 46)
                self._wiz_line("=== АВТО-УСТАНОВКА СЕРВЕРА DAYZ ===")
                for name, fn in (("SteamCMD", self.wiz_step1), ("Файлы сервера", self.wiz_step2),
                                 ("Конфиг", self.wiz_step3), ("Порты", self.wiz_step4)):
                    self._wiz_line(f"--- Шаг: {name} ---")
                    try:
                        res = fn()
                    except Exception as ex:
                        res = False
                        self._wiz_line(f"✖ {ex}")
                    if not res and name != "Порты":
                        self._wiz_line(f"✖ Остановлено на шаге «{name}»")
                        return
                self._wiz_line("=" * 46)
                self._wiz_line("=== ГОТОВО! Вкладка «🚀 Сервер» → «▶ Запустить сервер» ===")
            threading.Thread(target=work, daemon=True).start()

        # ================= ВКЛАДКА: МОДЫ =================
        def _build_mods_tab(self):
            tab = self.sections["mods"]
            # ЕДИНЫЙ общий скроллинг всей вкладки — всё видно даже на маленьком экране
            scroll = ctk.CTkScrollableFrame(tab, corner_radius=0, fg_color="transparent")
            scroll.pack(fill="both", expand=True)
            box = ctk.CTkFrame(scroll, corner_radius=12, fg_color=("#22222a", "#22222a"))
            box.pack(fill="x", pady=(0, 10))
            grid = ctk.CTkFrame(box, fg_color="transparent")
            grid.pack(fill="x", padx=14, pady=(0, 8))
            grid.grid_columnconfigure(1, weight=1)
            self._clabel(grid, text="ID модов из Workshop:", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 8))
            self.e_modids = ctk.CTkTextbox(grid, height=56, font=("Consolas", 12))
            self.e_modids.grid(row=0, column=1, columnspan=2, sticky="ew", padx=4)
            br = ctk.CTkFrame(box, fg_color="transparent")
            br.pack(fill="x", padx=14, pady=(0, 8))
            self._btn(br, "📥 Мои подписки", self.ws_my_subscriptions, color="#3d7bd6", hover="#5590e8", width=170).pack(side="left", padx=(4, 8))
            self._btn(br, "Открыть в браузере", self.ws_open_browser, color="#55555f", hover="#6a6a76", width=150).pack(side="left", padx=4)
            btns = ctk.CTkFrame(box, fg_color="transparent")
            btns.pack(fill="x", padx=14, pady=(4, 12))
            self._btn(btns, "⬇ Установить/обновить введённые", self.mods_install, width=250).pack(side="left", padx=(0, 8))
            self._btn(btns, "⟳ Обновить все установленные", self.mods_update_all, color="#3d7bd6", hover="#5590e8", width=230).pack(side="left", padx=8)
            self._btn(btns, "🛠 Админ-тулзы", self.mods_add_vpp, color="#55555f", hover="#6a6a76", width=150).pack(side="left", padx=8)

            self._clabel(scroll, text="Мои подписки Workshop — отметь галочкой и добавь:", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(6, 2))
            # Каталог — обычный фрейм: без внутреннего скролла, вся вкладка едет одним скроллом
            self.ws_frame = ctk.CTkFrame(scroll, corner_radius=12, fg_color=("#22222a", "#22222a"))
            self.ws_frame.pack(fill="x", pady=(0, 6))
            self.ws_vars = {}
            btn2 = ctk.CTkFrame(scroll, fg_color="transparent")
            btn2.pack(fill="x", pady=(0, 6))
            self._btn(btn2, "✔ Добавить выбранные в установку", self.ws_add_selected, width=280).pack(side="left")

            loc = ctk.CTkFrame(scroll, corner_radius=12, fg_color=("#22222a", "#22222a"))
            loc.pack(fill="x", pady=(0, 6))
            lrow = ctk.CTkFrame(loc, fg_color="transparent")
            lrow.pack(fill="x", padx=14, pady=(8, 4))
            self._btn(lrow, "📦 Мои подписки Steam", self._ws_scan_local, width=210).pack(side="left")
            self.loc_status = self._clabel(lrow, text="Найденные в Steam-клиенте на этом ПК подписки — ставятся на сервер копированием",
                                           font=("Segoe UI", 11), text_color="#8a8a94")
            self.loc_status.pack(side="left", padx=8)
            self.loc_frame = ctk.CTkFrame(loc, corner_radius=12, fg_color=("#2b2b33", "#2b2b33"))
            self.loc_frame.pack(fill="x", padx=14, pady=(0, 4))
            self.loc_vars = {}
            lrow2 = ctk.CTkFrame(loc, fg_color="transparent")
            lrow2.pack(fill="x", padx=14, pady=(0, 8))
            self._btn(lrow2, "⬇ Установить отмеченные на сервер", self._ws_install_local, width=290).pack(side="left")

            inst = ctk.CTkFrame(scroll, corner_radius=12, fg_color=("#22222a", "#22222a"))
            inst.pack(fill="x", pady=(0, 10))
            self._clabel(inst, text="Установленные моды:", font=("Segoe UI", 13, "bold")).pack(side="left", padx=12, pady=8)
            self.mods_list = ctk.CTkOptionMenu(inst, values=["— нет —"], dynamic_resizing=False, fg_color=("#2b2b33", "#2b2b33"))
            self.mods_list.pack(side="left", fill="x", expand=True, pady=8)
            self._btn(inst, "🗑 Удалить из списка", self.mods_remove, color=ERR_RED, hover="#ff5c5c", width=180).pack(side="right", padx=12, pady=8)

            self._clabel(scroll, text="Журнал модов", font=("Segoe UI", 14, "bold")).pack(anchor="w")
            self.mod_log = ctk.CTkTextbox(scroll, font=("Consolas", 12), fg_color=("#141418", "#141418"), corner_radius=10, state="disabled", height=220)
            self.mod_log.pack(fill="x", pady=(4, 12))
            self._refresh_mods_list()

        def _mod_ins(self, text):
            self.mod_log.configure(state="normal")
            self.mod_log.insert("end", text + "\n")
            self.mod_log.see("end")
            self.mod_log.configure(state="disabled")

        def _mod_line(self, text):
            self.after(0, lambda t=text: self._mod_ins(t))

        def _refresh_mods_list(self):
            mods = list(self.cfg.get("mods") or [])
            self.mods_list.configure(values=mods or ["— нет —"])
            if mods:
                self.mods_list.set(mods[0])

        def _ensure_steam_password(self, log):
            """SteamCMD НЕ принимает QR-токены — для первого входа нужен пароль.
            Если логин известен (например, из QR-входа), но пароль пуст и токена
            steamcmd ещё нет — один раз спрашиваем пароль в окне (сохраняется
            зашифрованным DPAPI). Возвращает True, если можно работать."""
            u = self.e_guser.get().strip()
            if not u:
                return True                        # логина нет — пойдём anonymous
            if self.cfg.get("steam_sc_token_ok") or self.e_gpass.get().strip():
                return True                        # есть токен или пароль — работаем
            if threading.current_thread() is not threading.main_thread():
                return False                       # из рабочего потока окно не открываем
            log("🔑 SteamCMD не принимает QR-токены — нужен пароль Steam ОДИН раз.")
            log("   После первого входа steamcmd сохранит токен и больше не спросит.")
            dlg = ctk.CTkToplevel(self)
            dlg.title("Пароль Steam (один раз)")
            dlg.geometry("480x260")
            dlg.transient(self)
            dlg.configure(fg_color="#1a1a1f")
            dlg.grab_set()
            self._clabel(dlg, text="🔑 Пароль Steam", font=("Segoe UI", 16, "bold"),
                         text_color=ACCENT).pack(pady=(14, 4))
            self._clabel(dlg, text=f"Аккаунт: {u}  (из QR-входа)\n"
                                   "Введите пароль — он сохранится ЗАШИФРОВАННЫМ (Windows DPAPI).\n"
                                   "SteamCMD один раз спросит подтверждение в Steam Mobile,\n"
                                   "а дальше запомнит вход и больше не будет спрашивать.",
                         text_color="#8a8a94", font=("Segoe UI", 11), justify="center").pack(pady=(0, 8))
            e = ctk.CTkEntry(dlg, show="*", width=300)
            e.pack(pady=4)
            e.focus_set()
            res = {"ok": False}

            def ok():
                pw = e.get().strip()
                if pw:
                    self.e_gpass.delete(0, "end")
                    self.e_gpass.insert(0, pw)
                    self._save_steam_account()
                    res["ok"] = True
                dlg.destroy()

            e.bind("<Return>", lambda ev: ok())
            btns = ctk.CTkFrame(dlg, fg_color="transparent")
            btns.pack(pady=12)
            self._cbutton(btns, text="💾 Сохранить", command=ok, fg_color=ACCENT,
                          hover_color=ACCENT_HOVER, corner_radius=8,
                          font=("Segoe UI", 13, "bold"), width=140).pack(side="left", padx=6)
            self._cbutton(btns, text="Отмена", command=dlg.destroy, fg_color="#55555f",
                          hover_color="#6a6a76", corner_radius=8,
                          font=("Segoe UI", 13, "bold"), width=120).pack(side="left", padx=6)
            self.wait_window(dlg)
            if not res["ok"]:
                log("✖ Пароль не введён — операции Steam приостановлены.")
            return res["ok"]

        def _steamcmd_login_mode(self):
            """('token'|'full'|'anon', login_args) — КАК логиниться в SteamCMD.

            token — только +login имя: SteamCMD использует СОХРАНЁННЫЙ токен
                    входа (config/config.vdf в папке steamcmd) — БЕЗ пароля
                    и БЕЗ подтверждений на телефоне. Это обычный режим.
            full  — +login имя пароль: первый вход или когда токен истёк.
                    Нужно ОДНО подтверждение Steam Guard; после успеха SteamCMD
                    сам сохранит токен → следующий вход снова 'token'.
            anon  — аккаунт не введён."""
            u = self.e_guser.get().strip()
            if not u:
                return "anon", ["+login", "anonymous"]
            if self.cfg.get("steam_sc_token_ok"):
                return "token", ["+login", u]
            return "full", ["+login", u, self.e_gpass.get().strip()]

        def _mark_token_ok(self):
            """Вызывать после УСПЕШНОГО полного входа: SteamCMD сохранил токен.
            Возвращает True, если флаг только что установлен (для сообщения)."""
            if self.e_guser.get().strip() and not self.cfg.get("steam_sc_token_ok"):
                self.cfg["steam_sc_token_ok"] = True
                save_config(self.cfg)
                return True
            return False

        def _handle_bad_password(self, joined):
            """Steam отклонил пароль: сбросить флаг токена и стёрть пароль,
            чтобы при следующем запуске окно спросило пароль заново."""
            if ("Invalid Password" in joined) or ("Invalid password" in joined):
                self.cfg["steam_sc_token_ok"] = False
                self.cfg.pop("steam_pass_enc", None)
                self.cfg["steam_user"] = ""
                save_config(self.cfg)
                try:
                    self.e_gpass.delete(0, "end")
                except Exception:
                    pass
                return True
            return False

        def _relocate_install(self, steamcmd_dir, server_dir, log):
            """Подстраховка: если SteamCMD проигнорировал force_install_dir и положил
            сервер в свой steamapps/common — переносим файлы в папку сервера."""
            try:
                common = Path(steamcmd_dir) / "steamapps" / "common"
                if not common.exists():
                    return
                dst = Path(server_dir)
                for cand in list(common.iterdir()):
                    if not cand.is_dir():
                        continue
                    if not ((cand / "DayZServer_x64.exe").exists() or (cand / "DayZServer.exe").exists()):
                        continue
                    if str(cand).lower() == str(dst).lower():
                        continue
                    log(f"↻ SteamCMD положил сервер в {cand} — переношу в {dst}…")
                    dst.mkdir(parents=True, exist_ok=True)
                    for item in list(cand.iterdir()):
                        target = dst / item.name
                        if target.exists():
                            if target.is_dir():
                                shutil.rmtree(target)
                            else:
                                target.unlink()
                        shutil.move(str(item), str(target))
                    try:
                        cand.rmdir()
                    except Exception:
                        pass
                    log("✔ Файлы сервера перенесены в нужную папку")
            except Exception as ex:
                log(f"⚠ Не удалось перенести установку: {ex}")

        def _fix_nested_install(self, server_dir, log):
            r"""Починка путаницы папок: если сервер установился на уровень глубже
            (<dir>\server) — поднимаем файлы на правильный уровень."""
            try:
                inner = Path(server_dir) / "server"
                if not inner.is_dir():
                    return
                if not ((inner / "DayZServer_x64.exe").exists() or (inner / "DayZServer.exe").exists()):
                    return
                log(f"↻ Файлы сервера лежат на уровень глубже ({inner}) — поднимаю выше…")
                dst = Path(server_dir)
                moved = 0
                for item in list(inner.iterdir()):
                    target = dst / item.name
                    if target.exists():
                        log(f"⚠ {item.name} уже есть на уровне выше — пропускаю")
                        continue
                    shutil.move(str(item), str(target))
                    moved += 1
                try:
                    inner.rmdir()
                except Exception:
                    pass
                log(f"✔ Поднято {moved} файл(ов)/папок — путь стал короче")
            except Exception as ex:
                log(f"⚠ Не удалось поднять вложенные файлы: {ex}")

        def _steam_login_args(self):
            return self._login_args_for_install()

        def _login_args_for_install(self, anon=False):
            mode, args = self._steamcmd_login_mode()
            if anon or mode == "anon":
                return ["+login", "anonymous"]
            return list(args)

        # --- Мои подписки Workshop (через QR-токен) ---
        def ws_my_subscriptions(self):
            """Подтянуть Workshop-подписки аккаунта (нужен QR-вход: refresh_token)."""
            enc = self.cfg.get("steam_refresh_enc", "")
            if not enc:
                self._mod_line("✖ Нет QR-токена. Войди один раз: вкладка «👤 Аккаунт Steam» → «📱 Войти по QR-коду».\n"
                               "  После этого подписки запоминаются навсегда.")
                return
            refresh = dpapi_decrypt(enc)
            if not refresh:
                self._mod_line("✖ Не удалось расшифровать токен — войди по QR-коду заново.")
                return
            self._mod_line("⏳ Достаю твои подписки Workshop из Steam…")
            threading.Thread(target=self._ws_subs_worker, args=(refresh,), daemon=True).start()

        def _ws_subs_worker(self, refresh):
            try:
                cookies, sid = steam_web_cookies(refresh, self.cfg.get("steam_steamid") or None)
                items = fetch_subscribed_workshop(cookies)
                if not items:
                    self._mod_line("⚠ Подписок не найдено — либо ты ни на что не подписан,\n"
                                   "  либо список скрыт настройками приватности Steam.")
                    return
                dayz, total, ndayz = filter_dayz_items(items)
                info = f"из них DayZ (221100): {ndayz}" if ndayz is not None else ""
                self._mod_line(f"✔ Подписок всего: {total}. {info}")
                show = dayz if dayz else items
                self._mod_line("Отметь галочками нужные → «Добавить выбранные в установку».")
                self.after(0, lambda: self._ws_render(show[:80]))
            except Exception as ex:
                msg = str(ex)
                if ("отклонил" in msg or "SteamID" in msg
                        or "HTTP Error" in msg or "timed out" in msg):
                    # Сессия старая — вычистить мёртвый токен, чтобы кнопка
                    # не спамила одинаковые ошибки при каждом нажатии.
                    self.cfg["steam_refresh_enc"] = ""
                    save_config(self.cfg)
                    self._mod_line("✖ Сессия Steam истекла (токен отклонён и удалён).")
                    self._mod_line("  Войди заново один раз: «👤 Аккаунт Steam» → «📱 Войти по QR-коду».")
                else:
                    self._mod_line(f"✖ Не удалось получить подписки: {ex}")
                    self._mod_line("  Поможет: «👤 Аккаунт Steam» → «📱 Войти по QR-коду» или «📥 Мои подписки Steam» (локально).")

        # --- каталог Workshop ---
        def ws_open_browser(self):
            import webbrowser
            webbrowser.open(f"https://steamcommunity.com/app/{DAYZ_APP_ID}/workshop/")

        def _ws_render(self, items):
            for w in self.ws_frame.winfo_children():
                w.destroy()
            self.ws_vars = {}
            for mid, title in items:
                var = ctk.BooleanVar(value=False)
                ctk.CTkCheckBox(self.ws_frame, text=f"{title}   [ID: {mid}]",
                                variable=var, font=("Segoe UI", 12),
                                checkbox_width=20, checkbox_height=20).pack(anchor="w", padx=8, pady=2)
                self.ws_vars[mid] = var

        def ws_add_selected(self):
            ids = [mid for mid, v in self.ws_vars.items() if v.get()]
            if not ids:
                self._mod_line("✖ Ничего не отмечено — сначала «Мои подписки» или введи ID выше.")
                return
            cur = self.e_modids.get("1.0", "end").strip()
            self.e_modids.delete("1.0", "end")
            self.e_modids.insert("1.0", (cur + "\n" if cur else "") + "\n".join(ids))
            self._mod_line(f"✔ Добавлено в список установки: {len(ids)} мод(ов)")

        # --- мои подписки Steam (локальный клиент) ---
        def _ws_scan_local(self):
            self._mod_line("⏳ Ищу подписанные моды DayZ в Steam-клиентах на этом ПК…")
            threading.Thread(target=self._ws_scan_local_bg, daemon=True).start()

        def _ws_scan_local_bg(self):
            extra = [d for d in (self.e_serverdir.get().strip(), self._wiz_dir()) if d]
            root, content = find_local_workshop(DAYZ_APP_ID, extra_dirs=extra)
            if not content:
                self._mod_line("✖ Локальная мастерская DayZ не найдена.")
                self._mod_line("  Подпишись на моды в клиенте Steam (Workshop → DayZ Server) —")
                self._mod_line("  он скачает их на этот ПК, и программа их увидит.")
                return
            acf = root / "steamapps" / f"appworkshop_{DAYZ_APP_ID}.acf"
            titles = parse_appworkshop_acf(acf) if acf.exists() else {}
            ids = sorted(p.name for p in content.iterdir() if p.is_dir() and p.name.isdigit())
            # нет локального файла с названиями — берём их со страниц Steam
            for mid in ids:
                if not titles.get(mid):
                    try:
                        t = fetch_workshop_title(mid)
                        if t:
                            titles[mid] = t
                    except Exception:
                        pass
            self._mod_line(f"✔ Steam: {root}")
            self._mod_line(f"✔ Подписок/скачанных модов: {len(ids)}")
            self.after(0, lambda: self._ws_render_local(ids, titles))

        def _ws_render_local(self, ids, titles):
            for w in self.loc_frame.winfo_children():
                w.destroy()
            self.loc_vars = {}
            if not ids:
                self._clabel(self.loc_frame, text="Пока пусто — подпишись на моды в клиенте Steam",
                             text_color="#8a8a94").pack(anchor="w", padx=8, pady=4)
                return
            for mid in ids:
                title = titles.get(mid) or "(название неизвестно — обнови подписки в Steam)"
                var = ctk.BooleanVar(value=True)
                ctk.CTkCheckBox(self.loc_frame, text=f"{title}   [ID: {mid}]",
                                variable=var, font=("Segoe UI", 12),
                                checkbox_width=20, checkbox_height=20).pack(anchor="w", padx=8, pady=2)
                self.loc_vars[mid] = var
            self.loc_status.configure(text=f"Найдено модов: {len(ids)} — отметь нужные и жми «Установить»",
                                      text_color=OK_GREEN)

        def _ws_install_local(self):
            ids = [mid for mid, v in self.loc_vars.items() if v.get()]
            if not ids:
                self._mod_line("✖ Ничего не отмечено — сначала «📦 Мои подписки Steam»")
                return
            threading.Thread(target=self._ws_install_local_bg, args=(ids,), daemon=True).start()

        def _ws_install_local_bg(self, ids):
            server_dir = self.e_serverdir.get().strip() or self._wiz_dir()
            if not server_dir:
                self._mod_line("✖ Укажи папку сервера")
                return
            extra = [d for d in (server_dir, self._wiz_dir()) if d]
            root, content = find_local_workshop(DAYZ_APP_ID, extra_dirs=extra)
            if not content:
                self._mod_line("✖ Мастерская Steam не найдена")
                return
            ok_n = 0
            for mid in ids:
                src = content / mid
                dest = Path(server_dir) / f"@{mid}"
                if not src.exists():
                    self._mod_line(f"✖ Мод {mid}: нет локальных файлов — Steam ещё не докачал подписку")
                    continue
                try:
                    if dest.exists():
                        shutil.rmtree(dest)
                    shutil.copytree(src, dest)
                    keys_src = src / "keys"
                    if keys_src.exists():
                        keys_dst = Path(server_dir) / "keys"
                        keys_dst.mkdir(exist_ok=True)
                        for k in keys_src.glob("*.bikey"):
                            shutil.copy2(k, keys_dst / k.name)
                    self._mod_line(f"✔ Мод {mid} → {dest.name} (+ключи в keys/)")
                    if mid not in self.cfg.setdefault("mods", []):
                        self.cfg["mods"].append(mid)
                    save_config(self.cfg)
                    ok_n += 1
                except Exception as ex:
                    self._mod_line(f"✖ Мод {mid}: ошибка копирования: {ex}")
            self._mod_line(f"Готово: установлено {ok_n} из {len(ids)}. Перезапусти сервер — "
                           "моды подхватятся автоматически (-mod=…).")
            self.after(0, self._refresh_mods_list)

        def _parse_mod_ids(self):
            raw = self.e_modids.get("1.0", "end")
            ids = [t for t in re.split(r"[\s,;]+", raw) if t.strip().isdigit()]
            return list(dict.fromkeys(ids))

        def mods_install(self):
            ids = self._parse_mod_ids()
            if not ids:
                self._mod_line("✖ Введите ID модов (числа из ссылки Workshop, например 1559212036)")
                return
            if not self._ensure_steam_password(self._mod_line):
                return
            threading.Thread(target=self._mods_run, args=(ids,), daemon=True).start()

        def mods_update_all(self):
            ids = list(self.cfg.get("mods") or [])
            if not ids:
                self._mod_line("✖ Установленных модов пока нет")
                return
            if not self._ensure_steam_password(self._mod_line):
                return
            threading.Thread(target=self._mods_run, args=(ids,), daemon=True).start()

        def mods_remove(self):
            name = self.mods_list.get()
            mods = list(self.cfg.get("mods") or [])
            if name in mods:
                mods.remove(name)
                self.cfg["mods"] = mods
                save_config(self.cfg)
                self._mod_line(f"Мод {name} удалён из списка (папка @ на диске осталась — удалите вручную при желании)")
            self._refresh_mods_list()

        def _mods_run(self, ids):
            sc = self.e_steamcmd.get().strip() or find_steamcmd(self._wiz_dir())
            server_dir = self._wiz_dir()
            if not sc or not Path(sc).exists():
                self._mod_line("✖ SteamCMD не найден — сначала вкладка «🧙 Авто-установка» шаг 1")
                return
            if not server_dir:
                self._mod_line("✖ Укажите папку сервера")
                return
            mode, login = self._steamcmd_login_mode()
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            if mode == "token":
                self._mod_line("🔑 Вход по сохранённому токену Steam — без подтверждений телефона.")
            elif mode == "full" and ids:
                self._mod_line("📱 Вход с паролем: подтверди в Steam Mobile ОДИН раз — дальше он запомнится.")
            # ВСЕ моды одним процессом steamcmd = ОДИН вход (и одно подтверждение,
            # даже если токен истёк — раньше было по процессу на каждый мод)
            args = [sc] + login
            for mid in ids:
                args.append(f"+workshop_download_item {DAYZ_APP_ID} {mid} validate")
            args.append("+quit")
            try:
                r = subprocess.run(args, cwd=str(Path(sc).parent), capture_output=True,
                                   text=True, encoding="utf-8", errors="replace", creationflags=flags)
            except Exception as ex:
                self._mod_line(f"✖ {ex}")
                return
            out = (r.stdout or "") + (r.stderr or "")
            for line in out.splitlines()[-10:]:
                self._mod_line("   " + line)
            # Токен истёк / вход не сработал → один повтор с полным логином (одно подтверждение)
            if mode == "token" and steamcmd_auth_failed(out) and self.e_guser.get().strip():
                self._mod_line("↻ Сохранённый вход Steam истёк — вхожу с паролем (одно подтверждение)…")
                args2 = [sc, "+login", self.e_guser.get().strip(), self.e_gpass.get().strip()]
                for mid in ids:
                    args2.append(f"+workshop_download_item {DAYZ_APP_ID} {mid} validate")
                args2.append("+quit")
                try:
                    r = subprocess.run(args2, cwd=str(Path(sc).parent), capture_output=True,
                                       text=True, encoding="utf-8", errors="replace", creationflags=flags)
                    out = (r.stdout or "") + (r.stderr or "")
                    mode = "full"
                except Exception as ex:
                    self._mod_line(f"✖ {ex}")
                    return
            if mode == "anon" and "No subscription" in out:
                self._mod_line("✖ Анонимный вход не пускает в Workshop DayZ — укажите аккаунт владельца игры вверху.")
            if self._handle_bad_password(out):
                self._mod_line("✖ Steam отклонил ПАРОЛЬ — сохранённый пароль очищен.")
                self._mod_line("  Повтори установку — окно спросит пароль заново.")
            if mode == "full" and not steamcmd_auth_failed(out) and ("success" in out.lower() or "complete" in out.lower()):
                if self._mark_token_ok():
                    self._mod_line("🔑 Вход сохранён! Следующая установка модов — без подтверждений.")
            ok_n = 0
            for mid in ids:
                cand = Path(sc).parent / "steamapps" / "workshop" / "content" / DAYZ_APP_ID / mid
                if not cand.exists():
                    alts = list(Path(server_dir).glob(f"steamapps/workshop/content/{DAYZ_APP_ID}/{mid}")) \
                         + list(Path(sc).parent.glob(f"steamapps/workshop/content/{DAYZ_APP_ID}/{mid}"))
                    cand = alts[0] if alts else None
                if not cand or not cand.exists():
                    self._mod_line(f"✖ Мод {mid}: Steam не отдал предмет (проверь аккаунт/подписку)")
                    continue
                dest = Path(server_dir) / f"@{mid}"
                try:
                    if dest.exists():
                        shutil.rmtree(dest)
                    shutil.copytree(cand, dest)
                    keys_src = cand / "keys"
                    if keys_src.exists():
                        keys_dst = Path(server_dir) / "keys"
                        keys_dst.mkdir(exist_ok=True)
                        for k in keys_src.glob("*.bikey"):
                            shutil.copy2(k, keys_dst / k.name)
                        self._mod_line(f"✔ Мод {mid} → {dest.name} + ключи в keys/")
                    else:
                        self._mod_line(f"✔ Мод {mid} → {dest.name} (без ключей)")
                    if mid not in self.cfg.setdefault("mods", []):
                        self.cfg["mods"].append(mid)
                    save_config(self.cfg)
                    ok_n += 1
                except Exception as ex:
                    self._mod_line(f"✖ Мод {mid}: ошибка копирования: {ex}")
                    continue
            self._mod_line(f"Готово: {ok_n} из {len(ids)}. При следующем запуске сервера моды подхватятся автоматически (-mod=…).")
            self.after(0, self._refresh_mods_list)

        def mods_add_vpp(self):
            cur = self.e_modids.get("1.0", "end").strip()
            vpp = "1828439124"
            if vpp not in cur:
                self.e_modids.delete("1.0", "end")
                self.e_modids.insert("1.0", (cur + "\n" if cur else "") + vpp)
            self._mod_line("✔ VPPAdminTools добавлен в список установки — это админ-тулзы в игре: телепорт,\n"
                           "  спавн предметов, кик/бан, погода. Без него в DayZ телепорта нет вообще.")

def main():
    if ctk is None:
        print("Не установлена библиотека customtkinter.")
        print("Установите:  pip install customtkinter")
        sys.exit(1)
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
