"""Mount Sheet Sync 2.3: addon languages — game language when known (ru/de/fr/es/pt), English otherwise;
the settings window (right-click on the icon, /mss settings, /mss lang) switches it at once."""
import os
import re
import time
from lupa import lua51
import paths

ADDON_DIR = paths.ADDON_DIR
HERE = os.path.dirname(os.path.abspath(__file__))
NOW = int(time.time())
checks = []


def check(name, cond, extra=None):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)[:1500]))


def new_game(locale, saved_db=None):
    L = lua51.LuaRuntime(unpack_returned_tuples=True)
    L.execute(open(os.path.join(HERE, "wow_mock.lua"), encoding="utf-8").read())
    L.execute(r"""
    MOCK_LOCALE = "%s"
    function issecretvalue() return false end
    C_DateAndTime = { GetSecondsUntilWeeklyReset = function() return 3 * 86400 end }
    function time() return %d end
    function GetTime() return 1000 end
    date = os.date
    function UnitName() return "Eira" end
    function GetRealmName() return "Silvermoon" end
    function UnitGUID() return "Player-1602-0ABCDEF1" end
    function GetDifficultyInfo() return nil end
    function GetInstanceInfo() return "Stormwind", "none", 0, "", 5, 0, false, 0 end
    function RequestRaidInfo() end
    function ReloadUI() RELOADED = true end
    function GetNumSavedInstances() return 0 end
    function GetNumSavedWorldBosses() return 0 end
    """ % (locale, NOW))
    if saved_db:
        L.execute(saved_db)
    g = L.globals()
    toc = open(os.path.join(ADDON_DIR, "MountSheetSync.toc"), encoding="utf-8").read().splitlines()
    files = [ln.strip().replace("\\", "/") for ln in toc if ln.strip() and not ln.startswith("#")]
    ns = L.table()
    loader = L.eval("function(src, name) return assert(loadstring(src, '@' .. name)) end")
    for name in files:
        loader(open(os.path.join(ADDON_DIR, name), encoding="utf-8").read(), name)("MountSheetSync", ns)
    L.eval("function(n) n.UsesListWords = function() return false end end")(ns)   # the texts of a player with a Google sheet
    global LUA_RAWGET
    LUA_RAWGET = L.eval("rawget")
    g.Fire("ADDON_LOADED", "MountSheetSync")
    g.Fire("PLAYER_LOGIN")
    g.RunTimers()
    return L, g, ns


def chat(g, n=None):
    lines = [str(g.CHAT[i]) for i in range(1, len(g.CHAT) + 1)]
    return lines if n is None else lines[-n:]


def window_texts(g):
    return {str(r._text) for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)] if r._text is not None}


def rg(r, k):
    return r._keys[k] if r._keys[k] is not None else LUA_RAWGET(r, k)


LUA_RAWGET = None


def lua_list(t):
    return [t[i] for i in range(1, len(t) + 1)]


# ---------------------------------------------------------------- 1. every language has every text
L, g, ns = new_game("ruRU")
T = ns.TRANSLATIONS
langs = lua_list(ns.LANGUAGES)
check("six languages: en, ru, de, fr, es, pt", langs == ["enUS", "ruRU", "deDE", "frFR", "esES", "ptBR"], langs)
en = T["enUS"]
keys = sorted(k for k in en.keys())
spec = re.compile(r"%[sd]")
for code in langs:
    t = T[code]
    missing = [k for k in keys if t[k] is None]
    extra = [k for k in t.keys() if en[k] is None]
    bad = [k for k in keys if t[k] is not None and spec.findall(str(t[k])) != spec.findall(str(en[k]))]
    check("%s: all %d texts, same %%s/%%d in the same order" % (code, len(keys)), not missing and not extra and not bad,
          (missing, extra, bad))

# a key written twice in one language: Lua keeps the last one silently (3.0 nearly lost the /mss chars title this way)
src = "\n".join(open(os.path.join(paths.ADDON_DIR, "Locale.%s.lua" % code), encoding="utf-8").read()
                for code in ("enUS", "ruRU", "deDE", "frFR", "esES", "ptBR"))
check("3.0.7: one text file per language", len(re.findall(r"^T\.\w+ = \{", src, re.M)) == 6)
for block in re.findall(r"^T\.(\w+) = \{\n(.*?)^\}", src, re.S | re.M):
    names = re.findall(r"^  (\w+) = ", block[1], re.M)
    dups = sorted({k for k in names if names.count(k) > 1})
    check("%s: no key written twice in its file" % block[0], not dups, dups)

# ---------------------------------------------------------------- 2. language picked from the game client
for locale, want, sample in [("ruRU", "ruRU", "открыть окно"), ("deDE", "deDE", "Fenster öffnen"),
                             ("frFR", "frFR", "ouvrir la fenêtre"), ("esMX", "esES", "abrir la ventana"),
                             ("esES", "esES", "abrir la ventana"), ("ptBR", "ptBR", "abrir a janela"),
                             ("enGB", "enUS", "open the window"), ("zhCN", "enUS", "open the window"),
                             ("koKR", "enUS", "open the window")]:
    L, g, ns = new_game(locale)
    g.SlashCmdList["MOUNTSHEETSYNC"]("help")
    out = "\n".join(chat(g, 19))   # the whole /mss help (it grows with commands)
    check("client %s → addon in %s (help: “%s”)" % (locale, want, sample), ns.CurrentLanguage() == want and sample in out, out[-400:])

# ---------------------------------------------------------------- 3. window, tooltip and records in German
L, g, ns = new_game("deDE")
g.SlashCmdList["MOUNTSHEETSYNC"]("")
texts = window_texts(g)
check("German window: buttons, tab, hint", {"An Tabelle senden", "In Sperren suchen", "Protokoll", "Von Hand markieren:",
                                           "Versuche"} <= texts, sorted(t for t in texts if len(t) < 40))
check("…no Russian left in the window", not any(re.search("[А-Яа-яЁё]", t) for t in texts if "Eira" not in t),
      [t for t in texts if re.search("[А-Яа-яЁё]", t)])
obj = L.eval("LibStub('LibDataBroker-1.1'):GetDataObjectByName('MountSheetSync')")
g.GameTooltip.lines = L.table()
obj.OnTooltipShow(g.GameTooltip)
tt = [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
check("German tooltip: left / right click hints", tt[-2] == "Linksklick — Fenster öffnen" and tt[-1] == "Rechtsklick — Einstellungen", tt)
ns.AddManual("Sha des Zorns")
check("German chat for a manual mark", "Sha des Zorns — von Hand für Eira markiert." in chat(g, 1)[0], chat(g, 2))

# ---------------------------------------------------------------- 4. settings: right click, radio buttons, live switch
obj.OnClick(None, "RightButton")
sf = g.MountSheetSyncSettingsFrame
check("right click on the DataBroker icon opens the settings", sf is not None and sf._shown)
check("settings title in German", sf.titleText._text == "Mount Sheet Sync — Einstellungen", sf.titleText._text)


def in_settings(r):
    """On one of the pages of the settings window."""
    while r is not None:
        if r._uid == sf._uid:
            return True
        r = r._parent
    return False


def choices(button):
    """The entries of the menu a click on this button opens: text, ticked, the entry itself."""
    button.MockClick(button)
    items = g.MENUS[len(g.MENUS)]["items"]
    return [(str(items[i].text), bool(items[i].on()), items[i]) for i in range(1, len(items) + 1)]


def choose(button, text):
    [i for t, _, i in choices(button) if t == text][0].cb()


lang = sf.language
labels = choices(lang)
check("language list: game language + 6", labels[0][0] == "Spielsprache (Deutsch)" and {"Русский", "Português"} <= {t for t, _, _ in labels}
      and len(labels) == 7, [t for t, _, _ in labels])
check("“game language” is the ticked one, and on the button", [t for t, on, _ in labels if on] == ["Spielsprache (Deutsch)"] and lang._text == labels[0][0], lang._text)
choose(lang, "Русский")
texts = window_texts(g)
check("pick Русский: the open window switches at once", {"Отправить в таблицу", "Найти в сохранениях", "Журнал",
                                                         "Не писать в чат"} <= texts and "An Tabelle senden" not in texts)
check("…the settings too, and only Русский is ticked", sf.titleText._text == "Mount Sheet Sync — настройки"
      and [t for t, on, _ in choices(lang) if on] == ["Русский"] and lang._text == "Русский")
check("…saved in SavedVariables", g.MountSheetSyncDB.language == "ruRU")
check("auto label follows the new language", choices(lang)[0][0] == "Язык игры (Deutsch)")
L2, g2, ns2 = new_game("deDE", 'MountSheetSyncDB = { language = "ruRU", kills = {} }')
check("after a relog the choice stays (German client, Russian addon)", ns2.CurrentLanguage() == "ruRU")
LUA_RAWGET = L.eval("rawget")
choose(lang, "Язык игры (Deutsch)")
check("back to “game language”: German again, setting cleared", ns.CurrentLanguage() == "deDE" and g.MountSheetSyncDB.language is None
      and "An Tabelle senden" in window_texts(g))
choose(lang, "Français")
scan = [r for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)]
        if r._type == "Button" and r._text == "Chercher dans les verrouillages"]
check("long French button text: the button grows", scan and scan[0]._w > 156, scan and scan[0]._w)

# ---------------------------------------------------------------- 5. quiet and minimap in the settings
q = [r for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)]
     if r._type == "CheckButton" and in_settings(r) and rg(r, "view") is None and rg(r, "mode") is None and rg(r, "move") is None]
modes = [r for r in (g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1))
         if r._type == "CheckButton" and rg(r, "mode") is not None]
check("source selector", [rg(r, "mode") for r in modes] == ["auto", "local", "program"]
      and [rg(r, "mode") for r in modes if r._checked] == [g.MountSheetSyncDB.mode or "auto"])
check("sixteen ticks by section: minimap button, Mapzeroth | rows nobody farms, farming tips, weekly recap, old mounts in the guild, the line of the killed | the drop notice, its sound, not with Rarity, tell the group, tell the guild, chat messages, the login line, the mounts on entering, the window at the door",
      len(q) == 16, len(q))
check("weekly recap defaults on", q[4].GetChecked(q[4]))
q[4].MockClick(q[4])
check("weekly recap disabled", g.MountSheetSyncDB.weeklyReport is False)
q[4].MockClick(q[4])
check("weekly recap back to default", g.MountSheetSyncDB.weeklyReport is None)
q[5].MockClick(q[5])
check("old mounts in the guild (3.2.0): off until ticked", g.MountSheetSyncDB.guildOld is True)
q[5].MockClick(q[5])
check("the line «Killed» of «Remaining» (3.3.0): off until ticked", not q[6].GetChecked(q[6]))
q[6].MockClick(q[6])
check("…remembered", g.MountSheetSyncDB.showKilled is True)
q[6].MockClick(q[6])
check("…and off again: nothing saved", g.MountSheetSyncDB.showKilled is None)
check("…the line on entering starts ticked", q[14].GetChecked(q[14]))
check("…the drop is told to the group / guild only when turned on: both start unticked", not q[10].GetChecked(q[10]) and not q[11].GetChecked(q[11]))
q[11].MockClick(q[11])
check("…the guild tick alone: tellGuild, the group stays off", g.MountSheetSyncDB.tellGuild is True and g.MountSheetSyncDB.tellGroup is None)
q[11].MockClick(q[11])
q[2].MockClick(q[2])
check("«show rows nobody farms» from the settings: remembered", g.MountSheetSyncDB.showOff is True)
q[2].MockClick(q[2])
check("…and off again (the default: nothing saved)", g.MountSheetSyncDB.showOff is None)
q[12].MockClick(q[12])
check("“no chat messages” from the settings", g.MountSheetSyncDB.quiet is True)
q[0].MockClick(q[0])
check("minimap button hidden from the settings", g.MountSheetSyncMinimapButton._shown is False)
q[0].MockClick(q[0])
check("…and shown again", g.MountSheetSyncMinimapButton._shown is True)
q[1].MockClick(q[1])
check("«route through Mapzeroth» off from the settings: remembered", g.MountSheetSyncDB.mapzeroth is False)
q[1].MockClick(q[1])
check("…and on again (the default: nothing saved)", g.MountSheetSyncDB.mapzeroth is None)
example = [r for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)]
           if r._type == "Button" and in_settings(r) and r._text == "Montrer un exemple"]
check("the settings have a button that shows an example of the drop notice (3.0.7)", len(example) == 1, len(example))
keys = choices(sf.details)
check("3.0.7: the key of the row tooltip's details — Alt, Shift, Ctrl or always; Alt is ticked", len(keys) == 4
      and [on for _, on, _ in keys] == [True, False, False, False] and "Alt" in keys[0][0] and sf.details._text == keys[0][0], [k[:2] for k in keys])
keys[3][2].cb()
check("…«always show everything»: remembered, the only one ticked", g.MountSheetSyncDB.detailsKey == "always"
      and [on for _, on, _ in choices(sf.details)] == [False, False, False, True] and sf.details._text == keys[3][0], g.MountSheetSyncDB.detailsKey)
keys[0][2].cb()
check("…back to Alt: nothing kept in the saved variables", g.MountSheetSyncDB.detailsKey is None, g.MountSheetSyncDB.detailsKey)

# five sections: one page at a time, the last one stays for the session
pages = list(sf.pages.values())
check("the settings open on the first of five sections", len(pages) == 5 and [bool(p.frame._shown) for p in pages] == [True, False, False, False, False])
pages[2].nav.MockClick(pages[2].nav)
check("…a click on the left shows another page only", [bool(p.frame._shown) for p in pages] == [False, False, True, False, False])
ns.ToggleSettings(); ns.ToggleSettings()
ns.SetLanguage("deDE")
check("…closed, opened again and in another language: the same section", sf._shown and pages[2].frame._shown and pages[2].nav.label._text == "Meldungen", pages[2].nav.label._text)
usable = lambda c: c._enabled is not False and (c._alpha or 1) == 1
q[7].MockClick(q[7])
check("no drop notice: its sound and Rarity are dimmed, telling the group is not", not usable(q[8]) and not usable(q[9]) and usable(q[10]) and usable(q[11]))
q[7].MockClick(q[7])
check("the messages were switched off above: still ticked", q[12].GetChecked(q[12]))
check("no chat messages: the lines on login and on entering are dimmed, their ticks stay", not usable(q[13]) and not usable(q[14]) and q[13].GetChecked(q[13]))
q[12].MockClick(q[12])
check("…back on: everything can be ticked again", all(usable(c) for c in q))
wide = []
for code in ("ruRU", "enUS", "deDE", "esES", "frFR", "ptBR"):
    ns.SetLanguage(code)
    wide += [(code, str(p.nav.label._text)) for p in pages if p.nav.label.GetStringWidth(p.nav.label) > 126]
check("the section names fit in six languages", not wide, wide)
low = []
view = sf.load
for code in ("ruRU", "enUS", "deDE", "esES", "frFR", "ptBR"):
    ns.SetLanguage(code)
    for i, b in enumerate(view.presets.values()):
        if b.GetFontString(b).GetStringWidth(b.GetFontString(b)) > 100: low.append((code, "preset", i + 1))
    if view.custom.GetStringWidth(view.custom) > 84: low.append((code, "custom"))
    if view.limit.GetStringWidth(view.limit) > 208: low.append((code, "limit"))
    if view.measure.GetFontString(view.measure).GetStringWidth(view.measure.GetFontString(view.measure)) > 200: low.append((code, "measure"))
    for key, row in view.rows.items():
        if row.name.GetStringWidth(row.name) > row.room: low.append((code, key, row.name.GetStringWidth(row.name), row.room))
        for b in (row[i] for i in (1, 2, 3) if row[i] is not None):
            if b.GetFontString(b).GetStringWidth(b.GetFontString(b)) > b.GetWidth(b) - 6: low.append((code, key, str(b.GetFontString(b)._text)))
check("“Optimization”: names and buttons fit in six languages", not low, low)
ns.SetLanguage("auto")

# ---------------------------------------------------------------- 6. chat commands
L, g, ns = new_game("zhCN")
g.SlashCmdList["MOUNTSHEETSYNC"]("lang ru")
check("/mss lang ru", ns.CurrentLanguage() == "ruRU" and "Язык: Русский." in chat(g, 1)[0], chat(g, 2))
g.SlashCmdList["MOUNTSHEETSYNC"]("lang Español")
check("/mss lang Español", ns.CurrentLanguage() == "esES" and "Idioma: Español." in chat(g, 1)[0], chat(g, 2))
g.SlashCmdList["MOUNTSHEETSYNC"]("lang klingon")
check("/mss lang unknown: explained with the list", "klingon" in chat(g, 1)[0] and "de (Deutsch)" in chat(g, 1)[0], chat(g, 1))
g.SlashCmdList["MOUNTSHEETSYNC"]("lang auto")
check("/mss lang auto: Chinese client → English", ns.CurrentLanguage() == "enUS" and "Language: English." in chat(g, 1)[0], chat(g, 1))
g.SlashCmdList["MOUNTSHEETSYNC"]("settings")
check("/mss settings opens the settings", g.MountSheetSyncSettingsFrame is not None and g.MountSheetSyncSettingsFrame._shown)
g.MountSheetSync_OnAddonCompartmentClick("MountSheetSync", "RightButton")
check("addon compartment right click toggles the settings", not g.MountSheetSyncSettingsFrame._shown)
check("no Lua errors reported in chat", not any("error:" in t or "ошибка" in t for t in chat(g)), [t for t in chat(g) if "rror" in t])

# glyphs WoW's fonts do not have (the Russian client draws a box): middle dot, arrows
import glob, re
bad = []
for f in sorted(glob.glob(os.path.join(ADDON_DIR, "*.lua"))):
    in_block = False
    for n, line in enumerate(open(f, encoding="utf-8"), 1):
        code = line
        if in_block:
            if "]]" in code:
                in_block = False
            continue
        if code.lstrip().startswith("--[["):
            in_block = "]]" not in code
            continue
        code = re.sub(r"--.*$", "", code) if not re.search(r'"[^"]*--[^"]*"', code) else code
        for ch in "·→←↑↓":
            if ch in code:
                bad.append("%s:%d %r" % (os.path.basename(f), n, ch))
# words for a player without a Google sheet
LIST = ns.LIST_WORDS
codes = ["enUS", "ruRU", "deDE", "frFR", "esES", "ptBR"]
list_keys = {c: set(LIST[c].keys()) for c in codes}
check("list words: every language has the same keys", all(list_keys[c] == list_keys["enUS"] for c in codes), {c: sorted(list_keys["enUS"] ^ list_keys[c]) for c in codes})
base = ns.TRANSLATIONS
check("list words replace existing texts", all(base.enUS[k] is not None for k in list_keys["enUS"]))
fmt = lambda t: re.findall(r"%[sd]", str(t))
check("list words: the same %s / %d in the same order as the texts they replace",
      all(fmt(LIST[c][k]) == fmt(base.enUS[k]) for c in codes for k in list_keys["enUS"]), [(c, k) for c in codes for k in list_keys["enUS"] if fmt(LIST[c][k]) != fmt(base.enUS[k])][:5])
SHEET_WORD = re.compile(r"таблиц|sheet|Tabelle|tableau|tabla|planilha|Google", re.I)
check("list words don't name a sheet", not [(c, k) for c in codes for k in list_keys["enUS"] if SHEET_WORD.search(str(LIST[c][k]).replace("Mount Sheet Sync", ""))], [(c, k) for c in codes for k in list_keys["enUS"] if SHEET_WORD.search(str(LIST[c][k]).replace("Mount Sheet Sync", ""))][:5])
check("no glyphs missing from WoW fonts in list words", not [(c, k) for c in codes for k in list_keys["enUS"] if re.search("[·→←↑↓]", str(LIST[c][k]))])
# the difficulty column is narrow: a longer word is cut to "Torgh..."
long_diff = [(c, k, str(ns.TRANSLATIONS[c][k])) for c in ["enUS", "ruRU", "deDE", "frFR", "esES", "ptBR"]
             for k in ("diff_ach", "diff_any", "diff_removed", "diff_torghast") if len(str(ns.TRANSLATIONS[c][k])) > 5]
check("short difficulty words fit the column: at most 5 letters", not long_diff, long_diff)
check("no glyphs missing from WoW fonts in addon texts (· → … shown as a box)", not bad, bad[:5])

# every row the window shows has its boss and place in the six languages (reward rows go by their achievement; their place is not shown)
import json as _json
_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
_names = _json.load(open(os.path.join(_root, "tools", "catalog", "game_names.json"), encoding="utf-8"))
_catalog = _json.load(open(os.path.join(_root, "program", "catalog.json"), encoding="utf-8"))
_reward = re.compile(r"achievement|достижен|ahead of the curve|mythic\+|challenge mode|timed / chest", re.I)
_four, _gaps = ("de", "fr", "es", "pt"), []
for _sheet in _catalog["sheets"]:
    _cols = _sheet["columns"]
    _col = lambda name: _cols.index(name) if name in _cols else -1
    _boss = next(i for i, c in enumerate(_cols) if c.startswith("Босс"))
    for _r in _sheet["rows"]:
        if _col("Тип источника") >= 0 and _reward.search(str(_r[_col("Тип источника")] or "")):
            continue
        _j = re.findall(r"\d+", str(_r[_col("ID в журнале")] or ""))
        _m = re.findall(r"\d+", str(_r[_col("ID места")] or ""))
        _b = _names["texts"].get(_r[_boss]) or (len(_j) == 1 and _names["bosses"].get(_j[0])) or {}
        _p = (len(_m) == 1 and _names["places"].get(_m[0])) or _names["texts"].get(_r[1]) or {}
        if not all(_b.get(l) for l in _four):
            _gaps.append("boss: " + _r[_boss])
        if not all(_p.get(l) for l in _four + ("ru",)):
            _gaps.append("place: " + _r[1])
check("every row of the window has its boss and place translated into all six languages", not _gaps, sorted(set(_gaps)))
_rare = [s for s in _catalog["sheets"] if s["key"] == "rare"][0]
_rid = _rare["columns"].index("ID в игре")
_untranslated = [_r[2] for _r in _rare["rows"] if len(_names["mounts"].get(str(_r[_rid]), {})) != 6]
check("every rare monster's mount has its name in all six languages (game_names.json)", len(_rare["rows"]) > 40 and not _untranslated, _untranslated)
check("every reward achievement has its requirement in all six languages", all(len(_names["conditions"].get(str(r["id"]), {})) == 6 for r in _names["rewards"].values()),
      [r["id"] for r in _names["rewards"].values() if len(_names["conditions"].get(str(r["id"]), {})) != 6])

passed = sum(1 for _, ok in checks if ok)
print("\n%d/%d checks passed" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
