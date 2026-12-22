"""Mount Sheet Sync 1.4: «Осталось» tab (list from the sheet + live ticks) and new-mount records.

The list is the real reply of Code.gs action "status" for the fixture workbook, turned into
SheetData.lua the way the tray app does it (sheet_lua below mirrors SheetData.Build in C#).
Usage: test_addon_left.py [<SheetData.lua written by the exe>] [<layout out json>]
"""
import json
import os
import re
import subprocess
import sys
import time
from lupa import lua51
import paths
import fixtures

ADDON_DIR = paths.ADDON_DIR
HERE = os.path.dirname(os.path.abspath(__file__))
SHEET_FILE = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "-" else None
OUT_LAYOUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "layout_left.json")
NOW = int(time.time())
UNTIL_RESET = 3 * 86400 + 1234

checks = []


def check(name, cond, extra=None):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)))


from addon_env import lua_str, sheet_lua   # the sheet's status reply -> SheetData.lua


if SHEET_FILE:
    sheet_src = open(SHEET_FILE, encoding="utf-8").read()
else:
    # made in the scratch folder; the copies in git (other addon tests read status_left.json) are only compared
    wb_made, status_made = fixtures.scratch("wb_left.json"), fixtures.scratch("status_left.json")
    subprocess.run([sys.executable, os.path.join(HERE, "make_fixture.py"), wb_made, "real"], check=True)
    subprocess.run(["node", os.path.join(HERE, "dump_status.js"), wb_made, status_made], check=True)
    status = json.load(open(status_made, encoding="utf-8"))
    sheet_src = "MountSheetSyncSheet = " + sheet_lua(status) + "\n"
    for name, made in (("wb_left.json", wb_made), ("status_left.json", status_made)):
        ok, note = fixtures.compare(name, made)
        check("the fixture %s in git is up to date" % name, ok, note)

L = lua51.LuaRuntime(unpack_returned_tuples=True)
L.execute(open(os.path.join(HERE, "wow_mock.lua"), encoding="utf-8").read())
L.execute(r"""
MOCK = {
  now = %d, gt = 1000, untilReset = %d,
  name = "Эйра", realm = "Ревущий фьорд", guid = "Player-1602-0ABCDEF1",
  inst = { name = "Гробница Предвечных", type = "raid", diff = 16, max = 20, id = 2481 },
  saved = {}, world = {},
  mounts = {
    [363] = { "Синий протодракон", 59996, "|cFFFFD200Добыча:|r Скади Безжалостный|n|cFFFFD200Подземелье:|r Вершина Утгард|n|cFFFFD200Сложность:|r Героический" },
    [1587] = { "Смотритель Зерета", 368158, "|cFFFFD200Добыча:|r Тюремщик|n|cFFFFD200Рейд:|r Гробница Предвечных" },
  },
}
SECRET = setmetatable({}, { __tostring = function() error("addon touched a secret value!") end })
function issecretvalue(v) return rawequal(v, SECRET) end
C_DateAndTime = { GetSecondsUntilWeeklyReset = function() return MOCK.untilReset end }
function time() return MOCK.now end
function GetTime() return MOCK.gt end
date = os.date
function UnitName() return MOCK.name end
function GetRealmName() return MOCK.realm end
function UnitGUID() return MOCK.guid end
local DIFF = { [1] = "Обычный", [2] = "Героический", [14] = "Обычный", [15] = "Героический", [16] = "Эпохальный",
               [24] = "Путешествие во времени", [167] = "Торгаст" }
function GetDifficultyInfo(id) return DIFF[id] end
function GetInstanceInfo() local i = MOCK.inst; return i.name, i.type, i.diff, DIFF[i.diff], i.max, 0, false, i.id end
function RequestRaidInfo() REQ = REQ + 1 end
function ReloadUI() RELOADED = true end
function GetNumSavedInstances() return 0 end
function GetNumSavedWorldBosses() return 0 end
C_MountJournal = {
  GetMountInfoByID = function(id)
    local m = MOCK.mounts[id]
    if not m then return nil end
    return m[1], m[2], 132226, false, true, 0, false, false, nil, false, true, id, false
  end,
  GetMountInfoExtraByID = function(id)
    local m = MOCK.mounts[id]
    return 12345, "Описание", m and m[3], false, 230, 4, 0, 0, false
  end,
}
function Advance(sec) MOCK.now = MOCK.now + sec; MOCK.gt = MOCK.gt + sec; MOCK.untilReset = MOCK.untilReset - sec end
-- characters that logged in on this account before (class for the colours on the left, GUID for their own kills)
MountSheetSyncDB = { version = 1, kills = {}, chars = {
  ["Эйра-Ревущий фьорд"] = { name = "Эйра", realm = "Ревущий фьорд", classFile = "HUNTER" },
  ["Элтара-Ревущий фьорд"] = { name = "Элтара", realm = "Ревущий фьорд", classFile = "MAGE", guid = "Player-1602-0E1715" },
  ["Мирна-Ревущий фьорд"] = { name = "Мирна", realm = "Ревущий фьорд", classFile = "PRIEST" },
  ["Каэлия-Ревущий фьорд"] = { name = "Каэлия", realm = "Ревущий фьорд", classFile = "WARLOCK" },
  ["Эллин-Ревущий фьорд"] = { name = "Эллин", realm = "Ревущий фьорд", classFile = "PALADIN" },
} }
RAID_CLASS_COLORS = { HUNTER = { colorStr = "ffaad372" }, MAGE = { colorStr = "ff3fc7eb" }, PRIEST = { colorStr = "ffffffff" },
                      WARLOCK = { colorStr = "ff8788ee" }, PALADIN = { colorStr = "fff48cba" } }
""" % (NOW, UNTIL_RESET))
g = L.globals()

toc = open(os.path.join(ADDON_DIR, "MountSheetSync.toc"), encoding="utf-8").read().splitlines()
files = [ln.strip().replace("\\", "/") for ln in toc if ln.strip() and not ln.startswith("#")]
check("SheetData.lua is loaded before the core, Match.lua > Remaining.lua > Attempts.lua before the window",
      files.index("SheetData.lua") < files.index("MountSheetSync.lua") < files.index("Match.lua") < files.index("Remaining.lua")
      < files.index("Attempts.lua") < files.index("UI.lua"), files)
ns = L.table()
loader = L.eval("function(src, name) return assert(loadstring(src, '@' .. name)) end")
for name in files:
    src = sheet_src if name == "SheetData.lua" else open(os.path.join(ADDON_DIR, name), encoding="utf-8").read()
    loader(src, name)("MountSheetSync", ns)
L.eval("function(n) n.UsesListWords = function() return false end end")(ns)   # the texts of a player with a Google sheet
shipped = open(os.path.join(ADDON_DIR, "SheetData.lua"), encoding="utf-8").read()
check("shipped SheetData.lua is valid Lua and empty", "MountSheetSyncSheet = nil" in shipped and loader(shipped, "x") is not None)

g.Fire("ADDON_LOADED", "MountSheetSync")
g.Fire("PLAYER_LOGIN"); g.RunTimers()


def lua_list(t):
    return [t[i] for i in range(1, len(t) + 1)]


def all_head_rows():
    heads = [plain(x._text) for x in regions("FontString") if under_window(x) and x._shown and x._text is not None and "Ещё убить на этой неделе" in plain(x._text)]
    return int(heads[0].split("строк ")[1].split(",")[0])


def chat_all():
    return "\n".join(str(g.CHAT[i]) for i in range(1, len(g.CHAT) + 1))


def remaining():
    r = ns.GetRemaining()
    return r


r = remaining()
check("list for Эйра: 31 rows left (Девятка N/H/M counts as 3 attempts), 5 rows already «Да», nothing ticked yet",
      r.state == "ok" and r.name == "Эйра" and r.total == 35 and r.left == 30 and len(r["items"]) == 31, (r.state, r.total, r.left))


def kill(boss, inst_name, inst_type, diff, event="ENCOUNTER_END", eid=None):
    L.execute("Advance(200)")
    g.MOCK.inst = L.table_from({"name": inst_name, "type": inst_type, "diff": diff, "max": 20, "id": 1})
    if event == "ENCOUNTER_END":
        g.Fire("ENCOUNTER_END", eid or (abs(hash(boss)) % 100000), boss, diff, 20, 1)
    else:
        g.Fire("BOSS_KILL", eid or (abs(hash(boss)) % 100000), boss)
    g.RunTimers()


def done_bosses():
    out = []
    rr = remaining()
    for i in range(1, len(rr["items"]) + 1):
        e = rr["items"][i]
        if e.done:
            out.append(str(e.item.boss))
    return sorted(out)


kill("Тюремщик", "Гробница Предвечных", "raid", 16)
check("Mythic kill ticks the Mythic row", done_bosses() == ["Тюремщик"], done_bosses())
kill("Сильвана Ветрокрылая", "Святилище Господства", "raid", 15)
check("Heroic kill does not tick a Mythic-only row", "Сильвана Ветрокрылая" not in done_bosses())
kill("Девятка", "Святилище Господства", "raid", 14)
def nine():
    rr = remaining()
    return [rr["items"][i] for i in range(1, len(rr["items"]) + 1) if str(rr["items"][i].item.boss) == "Девятка"][0]


check("3.0.3: Normal kill on a Normal/Heroic/Mythic row: not ticked, H and M are left", "Девятка" not in done_bosses() and nine().partsLeft == 2 and nine().killed["N"] is True)
check("…the chat line names what is left", "(H, M)" in str(ns.FormatRemaining(nine())), str(ns.FormatRemaining(nine())))
kill("Фиракк Пылающий", "Амирдрассил, Надежда Сна", "raid", 16)
check("«Фиракк» in the sheet = «Фиракк Пылающий» in the game", "Фиракк" in done_bosses())
kill("Король Имирон", "Вершина Утгард", "party", 24)
check("any boss in Timewalking ticks «Любой босс … путешествий во времени»", "Любой босс подземелий путешествий во времени" in done_bosses())
kill("Скади Безжалостный", "Вершина Утгард", "party", 24)
check("…but a Timewalking Skadi does not tick the Heroic Skadi row", "Скади Безжалостный" not in done_bosses())
kill("Мастер оков", "Торгаст, Башня Проклятых", "scenario", 167)
check("«Боссы Торгаста»: any boss inside Torghast (unknown difficulty, row allows any)", "Боссы Торгаста" in done_bosses())
kill("Галлеон", "Долина Четырех Ветров", "none", 0, event="BOSS_KILL")
check("world boss ticks the world row", "Галлеон" in done_bosses())
ns.AddManual("Ундаста")
check("manual mark ticks the world row by name", "Ундаста" in done_bosses())
kill("Ша Злости", "Вершина Кунь-Лай", "raid", 14)
check("a raid record never ticks a world row", "Ша Злости" not in done_bosses())
r = remaining()
check("6 ticked, 23 attempts left", r.left == 23 and r.total == 35, (r.left, r.total))

# ---- the window: tabs
obj = L.eval('(LibStub("LibDataBroker-1.1"))').GetDataObjectByName(L.eval('(LibStub("LibDataBroker-1.1"))'), "MountSheetSync")
obj.OnClick(g.UIParent, "LeftButton")
win = g.MountSheetSyncFrame


def regions(kind=None):
    return [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1) if kind is None or g.ALL_REGIONS[i]._type == kind]


def under_window(x):
    p = x._parent
    while p is not None:
        if p._uid == win._uid:
            return True
        p = p._parent
    return False


tabs = [x for x in regions("Button") if x._isTab]
check("seven tabs above the list, «План» and «Группа» after «Выпавшие» (3.2.0)", [str(t._text) for t in tabs] == ["Осталось (23)", "Достижения", "Попытки", "Журнал", "Выпавшие", "План", "Группа"],
      [str(t._text) for t in tabs])
check("3.0: «Осталось» selected by default", win.selectedTab == 1 and not tabs[0].IsEnabled(tabs[0]) and tabs[3].IsEnabled(tabs[3]))


def boxes(extent):
    """ScrollBox lists of the window: 22 px rows — the main list, 24 px — the characters on the left."""
    return [x for x in regions("Frame") if x._template == "WowScrollBoxList" and under_window(x) and x._view._extent == extent]


def pool(extent):
    box = boxes(extent)[0]
    return [box._pool[i] for i in range(1, len(box._pool) + 1) if box._pool[i]._shown]


ROW, CHAR = 22, 24


def row_text(f):
    """A plain line as it is; a table row: its cells joined with « | »."""
    if f.elem.cols is None:
        return str(f.text._text)
    cells = [f.cells[i] for i in range(1, len(f.cells) + 1)]
    return " | ".join(str(c._text) for c in cells if c._shown)


def rg(x, key):
    return L.eval("rawget")(x, key)


def head_cells():
    """Shown cells of the table header, left to right."""
    return [x for x in regions("Button") if rg(x, "arrow") is not None and x._shown and under_window(x)]


def click_all():
    row = pool(CHAR)[0]
    row.MockClick(row)
    g.RunTimers()


def shown_rows():
    head = [str(win.summaryText._text)] if win.summaryText._shown and win.summaryText._text else []
    return head + [row_text(f) for f in pool(ROW)]


def plain(text):
    return re.sub(r"\|c[0-9a-fA-F]{8}|\|r", "", str(text))


def char_rows():
    return [(plain(f.name._text), str(f.count._text), bool(f.sel._shown)) for f in pool(CHAR)]


check("two ScrollBox lists with a scroll bar each", len(boxes(ROW)) == 1 and len(boxes(CHAR)) == 1 and boxes(ROW)[0]._managedBar)
tabs[3].MockClick(tabs[3]); g.RunTimers()
check("journal tab shows the journal", any("Тюремщик" in t for t in shown_rows()) and not any("Осталось" in t for t in shown_rows()))
tabs[0].MockClick(tabs[0]); g.RunTimers()
rows = shown_rows()
REPEAT = "|cffffd200Можно повторять - не в счёте недели|r"
check("«Осталось» tab: info line first", (rows[0].startswith("|cff8c8c8cОсталось 23 из 35 - список из таблицы сегодня в ") or rows[0].startswith("|cff8c8c8cОсталось 23 из 35 - список из таблицы вчера в ")), rows[0])
check("no reset this week known: orange reminder under it", rows[1] == "|cffff9a4dНа этой неделе таблицу ещё не сбрасывали — в ней могут быть «Да» прошлой недели.|r", rows[1])
check("group headers in order", [t for t in rows if t.startswith("|cffffd200")] == ["|cffffd200Рейды|r", "|cffffd200Подземелья|r", "|cffffd200Мировые боссы|r", REPEAT])
check("3.0.3: row in columns: boss, short difficulty, mount, place, attempts, chance",
      any(t.startswith("Сильвана Ветрокрылая | |cffb7ae9aM|r | |cffc9a0ffМесть|r | |cff8c8c8cSanctum of Domination|r | ") for t in rows), [t for t in rows if "Сильвана" in t])
first_row = [f for f in pool(ROW) if f.elem.cols is not None][0]
check("…a mount icon slot and the columns stay inside the list",
      first_row.iconBack._shown and all(c.x + c.w <= 842 for c in [first_row.elem.cols[i] for i in range(1, len(first_row.elem.cols) + 1)]))
check("…the header names the columns", [str(c.text._text) for c in head_cells()] == ["Босс", "Слож.", "Маунт", "Где", "Попыток", "Шанс"], [str(c.text._text) for c in head_cells()])
raid = rows[rows.index("|cffffd200Рейды|r") + 1: rows.index("|cffffd200Подземелья|r")]
check("killed rows go to the bottom of their group with a check mark", raid[0].startswith("Сильвана") and "убит, ждёт таблицы" in raid[-1]
      and [f for f in pool(ROW) if row_text(f) == raid[-1]][0].icon._texture == "Interface\\RaidFrame\\ReadyCheck-Ready", raid)
check("selected tab is remembered", g.MountSheetSyncDB.tab == "left" and win.selectedTab == 1)
check("list scrolled to the top on tab switch", boxes(ROW)[0]._vscroll == 0)

# ---- 3.0: characters on the left, any character's «Осталось», «Все персонажи», «Попытки»
all_row = char_rows()[0]
chars = char_rows()[1:]
allr = ns.GetAllRemaining()
check("3.0.3: «Все персонажи» — first row on the left, not selected", all_row[0] == "Все персонажи" and not all_row[2], all_row)
check("…with the total of everybody", all_row[1] == str(sum(allr[i].r.left for i in range(1, len(allr) + 1))), all_row)
check("3.0: characters from the sheet on the left, the current one first and selected",
      chars and chars[0][0] == "Эйра" and chars[0][2] and not any(c[2] for c in chars[1:]), chars)
check("…what is left next to each name", chars[0][1] == "23" and len(chars) == len(allr), chars)
check("…every character of the sheet", "Элтара" in [c[0] for c in chars] and any(c[0].startswith("Каэлия") for c in chars), chars)
lefts = [allr[i].r.left for i in range(2, len(allr) + 1)]
check("…then the ones with more left first", lefts == sorted(lefts, reverse=True), lefts)
box = boxes(ROW)[0]
inits = box._inits
win.Hide(win); win.Show(win); g.RunTimers()
check("reopening the window with nothing changed rebuilds no rows", box._inits == inits, (inits, box._inits))
eltara = [f for f in pool(CHAR) if plain(f.name._text) == "Элтара"][0]
eltara.MockClick(eltara); g.RunTimers()
rows = shown_rows()
check("click on Элтара: her «Осталось» (14 of 18; Эйра's kills do not count)", rows[0].startswith("|cff8c8c8cОсталось 14 из 18"), rows[:1])
check("…she is selected on the left", [c[0] for c in char_rows() if c[2]] == ["Элтара"], char_rows())
check("…no «не фармлю» menu on another character's rows", not [f for f in pool(ROW) if f.elem.entry is not None])
check("…the tab title counts the selected character", tabs[0]._text == "Осталось (14)", tabs[0]._text)
check("…her name in her class colour: the sheet's key is just «элтара», found among this account's characters",
      str(eltara.name._text) == "|cff3fc7ebЭлтара|r", str(eltara.name._text))
L.execute("MSS_NS = ...", ns)
L.execute("""
local r
for _, c in ipairs(MSS_NS.GetAllRemaining()) do if c.name == "Элтара" then r = c.r end end
for _, e in ipairs(r.items) do
  if not e.done and e.item.kind == "world" then
    table.insert(MountSheetSyncDB.kills, { id = "M-eltara-test", kind = "manual", boss = e.item.boss, char = "Элтара",
      charKey = "Player-1602-0E1715", time = MOCK.now, weekEnd = MountSheetSyncDB.kills[1].weekEnd })
    break
  end
end
""")
L.execute("MSS_NS.OnChange()")   # what a new record does in the game: the open window refreshes
g.RunTimers()
check("…a kill Элтара made on this account (her GUID) ticks her own list", shown_rows()[0].startswith("|cff8c8c8cОсталось 13 из 18"),
      shown_rows()[:1])
L.execute("table.remove(MountSheetSyncDB.kills)")
g.RunTimers()
click_all()
rows = shown_rows()
summ = ns.GetSummary()
week = [summ[i] for i in range(1, len(summ) + 1) if summ[i].kind != "repeat"]   # repeatable dungeons are not the week's
check("«Все персонажи»: head line with rows and characters",
      rows[0] == "|cff8c8c8cЕщё убить на этой неделе: строк %d, попыток %d - персонажей в таблице: %d|r" % (len(week), sum(x.total for x in week), len(allr)), rows[0])
check("…grouped by kind", [t for t in rows if t.startswith("|cffffd200")] == ["|cffffd200Рейды|r", "|cffffd200Подземелья|r", "|cffffd200Мировые боссы|r", REPEAT],
      [t for t in rows if t.startswith("|cffffd200")])
check("…selected on the left, the tab counts everybody", char_rows()[0][2] and tabs[0]._text == "Осталось (%s)" % char_rows()[0][1], tabs[0]._text)
first = next(summ[i] for i in range(1, len(summ) + 1) if not summ[i].item.sep)
gr = [f for f in pool(ROW) if f.elem.names is not None and str(f.elem["values"]["boss"]) == str(first.item.boss)][0]
check("…a row of the sheet with the number of characters left",
      plain(row_text(gr)).startswith(str(first.item.boss)) and plain(row_text(gr)).endswith(" | %d" % len(first.names)), row_text(gr))
alive = [gr.dots[i]._w == 10 for i in range(1, len(allr) + 1)]
want = [allr[i].name in [first.names[j] for j in range(1, len(first.names) + 1)] for i in range(1, len(allr) + 1)]
check("…one column per character: a dot if the boss is still to kill, a dash if killed", alive == want, (alive, want))


def cell_kinds(f):
    out = []
    for i in range(1, len(allr) + 1):
        d, name = f.dots[i], allr[i].name
        got = "dot" if d._w == 10 else "dash" if d._w == 8 and d._h == 2 else "cross" if str(d._texture).endswith("Media\\Close") else "?"
        killed = f.elem.killed and f.elem.killed[name]
        want = "letters" if killed else "dot" if f.elem.names[name] else "dash" if (f.elem.done and f.elem.done[name]) else "cross"
        out.append((name, got if not killed else "letters", want))
    return out


grid_cells = [k for f in pool(ROW) if f.elem and f.elem.names is not None and f.dots for k in cell_kinds(f)]
check("…killed this week is a dash, a row the character doesn't have at all is a faint cross", all(got == want for _, got, want in grid_cells),
      [c for c in grid_cells if c[1] != c[2]][:5])
check("…both kinds are in the sample, so the check above means something", {"dash", "cross"} <= {w for _, _, w in grid_cells}, sorted({w for _, _, w in grid_cells}))
check("…the header: boss, difficulty, mount, a column per character, total",
      [plain(c.text._text) for c in head_cells()][:4] == ["Босс", "Слож.", "Маунт", "Всего"] and len(head_cells()) == 4 + len(allr)
      and plain(head_cells()[4].text._text) == str(allr[1].name)[:3], [plain(c.text._text) for c in head_cells()])
check("…all fit: no scroll bar under the columns", not win.gridSlider._shown)
gr._scripts.OnEnter(gr)
tt = [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
check("3.0.7: hover — a long list of names is short, the clicks are behind Alt",
      any("(%d)" % len(first.names) in t for t in tt) and tt[-1].startswith("Alt") and not any("щелчок" in t for t in tt), tt)
g.MOCK_ALT = True
gr._scripts.OnEvent(gr, "MODIFIER_STATE_CHANGED")
tt = [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
g.MOCK_ALT = False
g.MountSheetSyncDB.detailsKey = "shift"
gr._scripts.OnEnter(gr)
check("…another key from the settings: the reminder names it", str(g.GameTooltip.lines[len(g.GameTooltip.lines)]).startswith("Shift"), str(g.GameTooltip.lines[len(g.GameTooltip.lines)]))
g.MountSheetSyncDB.detailsKey = "always"
gr._scripts.OnEnter(gr)
check("…«always»: the long tooltip without any key, as before 3.0.7",
      any("щелчок" in str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)))
g.MountSheetSyncDB.detailsKey = None
check("…with Alt held: every name in the tooltip, and what the clicks do",
      ", ".join(str(first.names[i]) for i in range(1, len(first.names) + 1)) in tt and any("щелчок" in t for t in tt), tt)
others = [str(allr[i].name) for i in range(1, len(allr) + 1) if not first.names or str(allr[i].name) not in [str(first.names[j]) for j in range(1, len(first.names) + 1)]]
check("…and the rest: who killed it this week, who doesn't farm it", all(any(n in line and ("Убит на этой неделе" in line or "Не фармят" in line) for line in tt) for n in others), (others, tt))
gr._scripts.OnLeave(gr)
# a raid with separate lockouts: the program marks the row, the difficulties killed are in item.k
sep_ch = None
for ci in range(1, len(g.MountSheetSyncSheet.chars) + 1):
    if g.MountSheetSyncSheet.chars[ci].name == allr[2].name:
        sep_ch = g.MountSheetSyncSheet.chars[ci]
g.MSS_SEP_CH = sep_ch
L.execute("""SEP_ITEM = { kind = "raid", boss = "Тестовая Девятка", diff = "Normal/Heroic/Mythic", mount = "Тестовый скакун", place = "Тест", names = { "тестовая девятка" }, d = { 14, 15, 16 }, sep = true, k = "N" }
table.insert(MSS_SEP_CH.items, SEP_ITEM)
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1""")
L.execute("MSS_NS.OnChange()"); g.RunTimers()
sep_row = [f for f in pool(ROW) if f.elem.names is not None and str(f.elem["values"]["boss"]) == "Тестовая Девятка"]
sep_name = str(sep_ch.name)
check("3.0.3: N/H/M row in the grid: the letters instead of a dot, the total counts attempts",
      len(sep_row) == 1 and plain(row_text(sep_row[0])).endswith(" | 2"), [row_text(f) for f in sep_row])
sep_slot = [i for i in range(1, len(ns.GetAllRemaining()) + 1) if str(ns.GetAllRemaining()[i].name) == sep_name][0]
sep_mark = sep_row[0].marks[sep_slot]
check("…N is dark, H and M in the character's colour", plain(sep_mark._text) == "N H M" and "|cff5f5a4eN|r" in str(sep_mark._text), str(sep_mark._text))
sep_row[0]._scripts.OnEnter(sep_row[0])
tt = [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
check("…the tooltip says what is left", any("(H, M)" in t for t in tt), tt)
sep_row[0]._scripts.OnLeave(sep_row[0])
sep_entry = [e for e in pool(CHAR) if plain(e.name._text) == sep_name][0]
sep_entry.MockClick(sep_entry); g.RunTimers()
sep_text = [t for t in shown_rows() if "Тестовая Девятка" in t]
check("…on the character's list: the same letters, the row stays", len(sep_text) == 1 and "N" in plain(sep_text[0]) and "|cff5f5a4eN|r" in sep_text[0], sep_text)
L.execute("""for i, it in ipairs(MSS_SEP_CH.items) do if it == SEP_ITEM then table.remove(MSS_SEP_CH.items, i) break end end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1""")
click_all()
# many characters: scrolled columns, then all at once from the settings
L.execute("""GRID_OLD = MountSheetSyncSheet
local copy = {}
for k, v in pairs(MountSheetSyncSheet) do copy[k] = v end
copy.chars = {}
for _, c in ipairs(MountSheetSyncSheet.chars) do copy.chars[#copy.chars + 1] = c end
for i = 1, 16 do
  local c = {}
  for k, v in pairs(MountSheetSyncSheet.chars[2]) do c[k] = v end
  c.name = "Альт" .. i
  c.keys = { "альт" .. i }
  copy.chars[#copy.chars + 1] = c
end
copy.generated = copy.generated + 1
MountSheetSyncSheet = copy""")
L.execute("MSS_NS.OnChange()"); g.RunTimers()
n_chars = len(ns.GetAllRemaining())
check("%d characters: the bar under the columns, 7 of them visible" % n_chars, win.gridSlider._shown and win.gridSlider._max == n_chars - 7, win.gridSlider._max)
heads_before = [plain(c.text._text) for c in head_cells()]
inits = boxes(ROW)[0]._inits
win.gridSlider.SetValue(win.gridSlider, 2)
heads_after = [plain(c.text._text) for c in head_cells()]
check("…moving it shifts the column titles, boss and total stay", heads_after[4:] != heads_before[4:] and heads_after[:4] == heads_before[:4], heads_after)
check("…and rebuilds no rows", boxes(ROW)[0]._inits == inits)
g.SlashCmdList["MOUNTSHEETSYNC"]("settings"); g.RunTimers()
grid_sf = g.MountSheetSyncSettingsFrame
views = {str(rg(x, "view")): x for x in regions("CheckButton") if x._parent is not None and rg(x, "view") is not None}
check("settings: two views of the table, scrolling by default", set(views) == {"scroll", "all"} and views["scroll"].GetChecked(views["scroll"]) and not views["all"].GetChecked(views["all"]), list(views))
views["all"].MockClick(views["all"]); g.RunTimers()
check("«Все столбцы сразу»: remembered, 20 columns at 16 px, the bar only for the rest", g.MountSheetSyncDB.gridView == "all" and win.gridSlider._max == n_chars - 20
      and len(head_cells()) == 4 + 20 and head_cells()[4]._w == 16, len(head_cells()))
views["scroll"].MockClick(views["scroll"]); g.RunTimers()
check("…back to scrolling", g.MountSheetSyncDB.gridView is None and win.gridSlider._shown)
grid_sf.Hide(grid_sf)
# a character under the cursor lights his column - only while the grid is on screen
glow = ns.UI.state.columnGlow
second = [f for f in pool(CHAR) if f.elem.index == 2][0]
second._scripts.OnEnter(second)
lit = glow._shown
second._scripts.OnLeave(second)
others = []
for i in range(1, len(tabs)):
    tabs[i].MockClick(tabs[i]); g.RunTimers()
    second = [f for f in pool(CHAR) if f.elem.index == 2][0]
    second._scripts.OnEnter(second)
    others.append(bool(glow._shown))
    second._scripts.OnLeave(second)
tabs[0].MockClick(tabs[0]); g.RunTimers()
check("a character on the left lights his column in the grid, on the other tabs nothing", lit and len(others) >= 5 and not any(others), (lit, others))
L.execute("MountSheetSyncSheet = GRID_OLD")
L.execute("MSS_NS.OnChange()"); g.RunTimers()
eira = [f for f in pool(CHAR) if plain(f.name._text) == "Эйра"][0]
eira.MockClick(eira); g.RunTimers()
check("click on a character from another tab opens his «Осталось»", win.selectedTab == 1 and shown_rows()[0].startswith("|cff8c8c8cОсталось 23 из 35"))
tabs[2].MockClick(tabs[2]); g.RunTimers()
att = ns.GetAttemptsList()
empty = [x for x in regions("FontString") if x._font == "MSSFontDim" and under_window(x)][0]
check("«Попытки»: the counter or a word that there is none yet",
      (len(att) == 0 and empty._shown and "Счётчика попыток пока нет" in str(empty._text))
      or (len(att) > 0 and len(shown_rows()) == len(att)), len(att))
tabs[0].MockClick(tabs[0]); g.RunTimers()

LUA_RAWGET = L.eval("rawget")


# ---- layouts for the screenshots (tools/screens): the window on both tabs and the settings window
def dump_layout(root, path):
    def under(x):
        p = x._parent
        while p is not None:
            if p._uid == root._uid:
                return True
            p = p._parent
        return False
    export = [x for x in regions() if under(x)]

    indices = {region._uid: i for i, region in enumerate(export, 1)}

    def ref(x):
        if x is None:
            return None
        if x._uid == root._uid:
            return 0
        return indices.get(x._uid, "UIParent")

    def numbers(t, n=4):
        return [t[k] for k in range(1, n + 1)] if t is not None else None

    def rgba(c):
        return [c.r, c.g, c.b, c.a]

    layout = []
    for i, x in enumerate([root] + export):
        pts = []
        for j in range(1, len(x._points) + 1):
            p = x._points[j]
            pts.append({"point": p.point, "rel": ref(p.rel), "relPoint": p.relPoint, "x": p.x, "y": p.y})
        layout.append({"i": i, "type": x._type, "template": x._template, "font": x._font if x._type == "FontString" else None,
                       "text": str(x._text) if x._text is not None else None, "w": x._w, "h": x._h, "shown": x._shown,
                       "checked": bool(x._checked) if x._type == "CheckButton" else None,
                       "title": str(x._title) if x._title is not None else None,
                       "radio": x._type == "CheckButton" and (LUA_RAWGET(x, "view") or LUA_RAWGET(x, "mode")) is not None,
                       "layer": x._layer if x._type == "Texture" else None,
                       "texture": str(x._texture) if x._type == "Texture" and x._texture is not None else None,
                       "color": numbers(x._color) if x._type == "Texture" else None,
                       "vertex": numbers(x._vertex),
                       "gradient": [rgba(x._gradient[2]), rgba(x._gradient[3])] if x._gradient is not None else None,
                       "isTab": bool(x._isTab), "sublevel": x._sublevel, "level": x._level, "texcoord": numbers(x._texcoord),
                       "checkedMark": x._parent is not None and x._parent._checkedTexture is not None and x._parent._checkedTexture._uid == x._uid,
                       "hasFontString": x._fs is not None, "extent": x._parent._view._extent if x._parent is not None and x._parent._view is not None else None,
                       "justify": x._justify, "wrap": x._wrap, "textColor": numbers(x._color) if x._type == "FontString" else None,
                       "fontFile": str(g[x._font]._file) if x._font is not None and g[x._font] is not None else None,
                       "fontSize": g[x._font]._size if x._font is not None and g[x._font] is not None else None,
                       "fontColor": numbers(g[x._font]._color) if x._font is not None and g[x._font] is not None else None,
                       "parent": ref(x._parent) if i else "UIParent", "points": pts, "scrollChildOf": None})
    for i, x in enumerate(export):
        if x._type == "ScrollFrame" and x._scrollChild is not None:
            layout[ref(x._scrollChild)]["scrollChildOf"] = i + 1
    json.dump(layout, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# the pictures show an ordinary week: the program is running and the sheet was reset; the sixth fixture character gets a class
L.execute(r"""
SCREEN_RESET, SCREEN_STATE = MountSheetSyncSheet.resetAt, MSS_NS.ProgramState
MountSheetSyncSheet.resetAt = MOCK.now
MSS_NS.ProgramState = function() return "online" end
MSS_NS.UsesListWords = function() return true end   -- a new player's words; ApplyLanguage redraws the labels
MSS_NS.ApplyLanguage()
RAID_CLASS_COLORS.DRUID = { colorStr = "ffff7c0a" }
MountSheetSyncDB.chars["Каэлиия-Ревущий фьорд"] = { name = "Каэлиия", realm = "Ревущий фьорд", classFile = "DRUID" }
for _, color in pairs(RAID_CLASS_COLORS) do
  local hex = color.colorStr
  color.r, color.g, color.b = tonumber(hex:sub(3, 4), 16) / 255, tonumber(hex:sub(5, 6), 16) / 255, tonumber(hex:sub(7, 8), 16) / 255
end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()
# tools/screens/english.py: the same pictures in another language (MSS_SCREEN_LANG=enUS) — the addon's own texts switch
# with the language, the names of bosses, mounts and places come as the program sends them (`names`, from sheet-i18n.json)
SCREEN_LANG = os.environ.get("MSS_SCREEN_LANG")
if SCREEN_LANG:
    sys.path.insert(0, os.path.join(HERE, "..", "screens"))
    import names_en
    screen_words = names_en.names(SCREEN_LANG[:2])
    screen_words.setdefault("Галлеон", screen_words.get("Галеон", "Galleon"))
    # the fixture's own mount wording: by the mount's number, as the program does (SheetData.Names)
    by_id = names_en.mounts_by_id(SCREEN_LANG[:2])

    def add_items(items):
        for i in range(1, len(items) + 1 if items else 0):
            it = items[i]
            if it is not None and it["mount"] and it["id"] and str(int(it["id"])) in by_id:
                screen_words.setdefault(str(it["mount"]), by_id[str(int(it["id"]))])
    sheet = g.MountSheetSyncSheet
    for name in ("mounts", "had", "rewards"):
        add_items(sheet[name])
    for i in range(1, len(sheet.chars) + 1):
        add_items(sheet.chars[i]["items"])
        add_items(sheet.chars[i]["off"])
    json.dump(screen_words, open(os.path.join(os.path.dirname(os.path.abspath(OUT_LAYOUT)), "names.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    g.MSS_SCREEN_NAMES = L.table_from({SCREEN_LANG[:2]: L.table_from(screen_words)})
    L.execute("GetLocale = function() return '%s' end" % SCREEN_LANG)   # the settings name the game's language too
    L.execute("MountSheetSyncSheet.names = MSS_SCREEN_NAMES; MSS_NS.SetLanguage('%s'); MSS_NS.OnChange()" % SCREEN_LANG)
    g.RunTimers()
L.execute("MSS_SCREEN_STATE_SAVED = MSS_NS.ProgramState; MSS_NS.ProgramState = function() return 'online' end")
win.ShowProgramState()   # the pictures show a running program: the quiet bottom line
tabs[0].MockClick(tabs[0]); g.RunTimers()
dump_layout(win, OUT_LAYOUT)
LAYOUT_DIR = os.path.dirname(os.path.abspath(OUT_LAYOUT))
if os.getenv("MSS_GROUP_LAYOUT"):
    # Run separately for each locale, using the same fixture window and export path.
    def picture(key):
        dump_layout(win, os.path.join(LAYOUT_DIR, key + ".json"))

    L.execute("""
    local n=MSS_NS
    local instance,average=n.ItemInstance,n.RunAverage
    local ids,nextId={},9000
    n.ItemInstance=function(item)
      item.p=item.p or 0.01
      if not item.place then return instance(item) end
      if not ids[item.place] then nextId=nextId+1 ids[item.place]=nextId end
      return ids[item.place]
    end
    n.RunAverage=function() return 300,4 end
    n.UI.SelectTab(6)
    for i=1,100 do RunTimers() end
    assert(n.UI.state.planView)
    n.ItemInstance,n.RunAverage=instance,average
    """)
    picture("plan")
    g.de = SCREEN_LANG == "deDE"
    L.execute("""
    local n=MSS_NS
    ui=n.UI
    l=ui.private.L
    function press(label)
      for _,b in ipairs(ALL_REGIONS) do
        if b._type=="Button" and b:IsShown() and b:GetText()==label then b:GetScript("OnClick")() return end
      end
      error(label)
    end
    local goals={}
    local function goal(section,id,title,mount)
      table.insert(goals,{section=section,key=id,map=123,m={id=id,boss=title,mount=mount,ach=section==1 and 1}})
    end
    goal(1,117,de and "Ruhm des Schlachtzüglers" or "Слава рейдеру Полночи",de and "Zwielichtiger Verteidiger" or "Сумрачный броненосец")
    goal(1,118,de and "Ruhm des Helden" or "Слава герою",de and "Roter Protodrache" or "Красный протодракон")
    goal(2,119,"Dimensius",de and "Sternenverschlinger" or "Пожиратель звёзд")
    goal(2,120,"Ulgrax",de and "Blutgebundener Schrecken" or "Доисторический доброзмей")
    goal(3,121,de and "Sha des Zorns" or "Ша Злости",de and "Himmlische Wolkenschlange" or "Небесный облачный змей")
    n.GroupGoals=function() return goals end
    GetAchievementNumCriteria=function() return 9 end
    GetAchievementCriteriaInfo=function(_,i) return nil,nil,i<=5 end
    local titles=de and {"Alle Erfolge","Ruhm 5/9","Ruhige Runde","Noch zwei Erfolge"} or
        {"Все ачивки","Слава рейдеру 5/9","Без спешки","Добиваем 2 ачивки"}
    local names={"Torvin","Kaelia","Ellin","Eltara"}
    C_LFGList={GetAvailableCategories=function() return {3} end,GetAvailableActivities=function() return {1} end,
      GetActivityInfoTable=function() return {mapID=123,maxNumPlayers=30,fullName=de and "Der Traumriss (Heroisch)" or "Разлом Снов (героический)"} end,Search=function() end,
      GetFilteredSearchResults=function() return 4,{1,2,3,4} end,
      GetSearchResultInfo=function(i) return {name=titles[i],leaderName=names[i],activityIDs={1},
        numMembers=26-i*4,age=i*i*120,isDelisted=false} end,
      GetApplicationInfo=function(i) return i,i==1 and "applied" or "none" end}
    ui.SelectTab(7)
    press(l.gr_refresh)
    Fire("LFG_LIST_SEARCH_RESULTS_RECEIVED")
    ui.Refresh()
    """)
    picture("every")
    L.execute("""
    local function card(title)
      for _,b in ipairs(ALL_REGIONS) do
        local r=b._type=="FontString" and b:GetText()==title and b._parent:GetScript("OnClick") and b
        while r and r:IsShown() and r._parent do r=r._parent end
        if r and r:IsShown() then b._parent:GetScript("OnClick")() return end
      end
    end
    card(goals and goals[1].m.boss or de and "Ruhm des Schlachtzüglers" or "Слава рейдеру Полночи")
    Fire("LFG_LIST_SEARCH_RESULTS_RECEIVED")
    ui.Refresh()
    """)
    picture("all")
    L.execute("""
    local results,criteria,maps=C_LFGList.GetFilteredSearchResults,GetAchievementCriteriaInfo,MSS_NS.ACH_MAPS
    IsInGuild=function() return true end
    C_LFGList.GetFilteredSearchResults=function() return 0,{} end
    GetAchievementCriteriaInfo=function(_,i) return "Glory part "..i,nil,i<=5 end
    press(l.gr_refresh)
    Fire("LFG_LIST_SEARCH_RESULTS_RECEIVED")
    ui.Refresh()
    C_LFGList.GetFilteredSearchResults,GetAchievementCriteriaInfo=results,criteria
    """)
    picture("nobody")
    L.execute("""
    UnitName=function() return de and "Eira" or "Эйра" end
    UnitGUID=function() return "EiraGUID" end
    GetNormalizedRealmName=function() return "Fjord" end
    IsInGuild=function() return true end
    GetGuildInfo=function() return "Aurora" end
    C_ChatInfo={RegisterAddonMessagePrefix=function() end,SendAddonMessage=function() end}
    GetNumGuildMembers=function() return 4 end
    GetGuildRosterInfo=function(i)
      return ({"Torvin","Kaelia","Ellin","Eltara"})[i],nil,nil,nil,nil,nil,nil,nil,i~=3,nil,({"MAGE","DRUID","DRUID","MAGE"})[i]
    end
    for _,b in ipairs(ALL_REGIONS) do
      if b._type=="Button" and b._parent==ui.state.group and b._points[1].x==121 then b:GetScript("OnClick")() break end
    end
    """)
    picture("consent")
    L.execute("""
    MSS_NS.Guild.Save({true,true,true,true})
    local s=MSS_NS.Guild.Current()
    s.goals[117]=true
    for i,name in ipairs({"Torvin","Kaelia","Ellin","Eltara"}) do
      s.peers[name.."-Fjord"]={reset=time()+3600,untilTime=time()+2880,search=i==1 and {[117]=2} or nil,
        goals=i<4 and {[117]=true} or {},help=i==4,drops=i==4 and {[117]={day=math.floor(time()/86400),n=42}} or {}}
    end
    C_MountJournal.GetMountInfoByID=function() return de and "Onyxdrache" or "Ониксовый дракон" end
    s.search,s.untilTime={[117]=1,[119]=2},time()+6600
    s.peers["Torvin-Fjord"].search[121]=1
    ui.Refresh()
    """)
    picture("guild")
    L.execute("""
    for _,b in ipairs(ALL_REGIONS) do
      local r=b._type=="FontString" and b:GetText()==(de and "Sha des Zorns" or "Ша Злости") and b._parent:GetScript("OnClick") and b
      while r and r:IsShown() and r._parent do r=r._parent end
      if r and r:IsShown() then b._parent:GetScript("OnClick")() break end
    end
    """)
    picture("card")
    # my goals on top, what the achievement still asks for: one thing left, then many
    L.execute("""
    function pick(title)
      for _,b in ipairs(ALL_REGIONS) do
        local r=b._type=="FontString" and b:GetText()==title and b._parent:GetScript("OnClick") and b
        while r and r:IsShown() and r._parent do r=r._parent end
        if r and r:IsShown() then b._parent:GetScript("OnClick")() return end
      end
    end
    MSS_NS.Guild.Current().goals={[117]=true,[121]=true}
    local parts=de and {"Mimirons Schrott","Kein Regen","Knochenlos","Eisstillstand","Neun Leben","Hart wie Stein","Ohne Licht","Drei Lichter"} or
      {"Железный человек без единой ошибки","Ни капли дождя","Кости не нужны","Холодная голова","Девять жизней","Крепче камня","Без света","Три огонька"}
    GetAchievementNumCriteria=function() return 13 end
    GetAchievementCriteriaInfo=function(_,i) return parts[i] or "x",8,i>left,0,0,nil,0,2900+i end
    left=1
    pick(de and "Ruhm des Schlachtzüglers" or "Слава рейдеру Полночи")
    """)
    picture("goals")
    L.execute("left=8 MSS_NS.UI.Refresh()")
    picture("goals_many")
    L.execute("GetAchievementNumCriteria=function() return 9 end GetAchievementCriteriaInfo=function(_,i) return 'Part '..i,8,i<=5,0,0,nil,0,0 end")
    L.execute("MSS_NS.UI.SelectTab(6) for i=1,60 do RunTimers() end")
    picture("plan")
    # every step of the «?» tour of every tab: tour_<tab>_<step>.json
    L.execute("""
    function tour(view)
      local s=ui.state
      s.showHistory=view=="history"
      s.selectedChar=view=="all" and ui.private.ALL_CHARS or nil
      ui.SelectTab(({left=1,all=1,ach=2,attempts=3,log=4,drops=5,history=5,plan=6,group=7,guild=7,help=7})[view])
      if ui.GroupProbe then ui.GroupProbe.show(view=="guild",true,view=="help") ui.Refresh() end
      ui.Tour()
      return #s.tour.steps
    end
    """)
    for view in ("left", "all", "ach", "attempts", "log", "drops", "history", "plan", "group", "guild", "help"):
        for step in range(1, L.eval("tour('%s')" % view) + 1):
            picture("tour_%s_%d" % (view, step))
            L.execute("ui.TourStep(1)")
    # a rare: its own card among all players' goals
    L.execute("""
    n=MSS_NS
    local rare
    for _,m in ipairs(n.CATALOG.items) do if m.id==265 then rare=m end end
    local goals=n.GroupGoals()
    for i=#goals,3,-1 do goals[i]=nil end
    goals[3]={section=4,key="rare",m=rare}
    tour("group") ui.TourStop()
    for _,b in ipairs(ALL_REGIONS) do
      if b._type=="FontString" and b:GetText()==n.Shown(rare,"mount") and b._points[1].x==43 and b._parent:GetScript("OnClick") then b._parent:GetScript("OnClick")() break end
    end
    """)
    picture("rare")
    sys.exit(0)
click_all()
dump_layout(win, os.path.join(LAYOUT_DIR, "layout_all.json"))
eira_row = pool(CHAR)[1]
eira_row.MockClick(eira_row); g.RunTimers()
tabs[3].MockClick(tabs[3]); g.RunTimers()
dump_layout(win, os.path.join(LAYOUT_DIR, "layout_log.json"))
# «Попытки» for the picture: the fixture's sheet is older than the counter — rows like a real player's (2.9 program)
L.execute(r"""SCREEN_MOUNTS = {
  {p = 0.01, mount = "Пламенное Крыло Алисразор", d = {1, 2, 3, 4, 5, 6, 9, 14, 15, 150}, sheet = "Рейды", id = 425, boss = "Алисразор", diff = "Normal/Heroic", place = "Firelands", names = {"алисразор", "alysrazor"}, kind = "raid", row = 30, n = 105},
  {p = 0.01, mount = "Эксперимент 12-Б", d = {1, 2, 3, 4, 5, 6, 9, 14, 15, 150}, sheet = "Рейды", id = 445, boss = "Ультраксион", diff = "Normal/Heroic", place = "Dragon Soul", names = {"ультраксион", "ultraxion"}, kind = "raid", row = 31, n = 96},
  {p = 0.01, mount = "Пылающий дракон", d = {1, 2, 3, 4, 5, 6, 9, 14, 15, 150}, sheet = "Рейды", id = 442, boss = "Безумие Смертокрыла", diff = "Normal/Heroic", place = "Dragon Soul", names = {"безумие смертокрыла", "madness of deathwing"}, kind = "raid", row = 32, n = 95},
  {p = 0.01, mount = "Служанка Хранительницы жизни", d = {2, 5, 6, 15}, sheet = "Рейды", id = 444, boss = "Безумие Смертокрыла", diff = "Heroic", place = "Dragon Soul", names = {"безумие смертокрыла", "madness of deathwing"}, kind = "raid", row = 33, n = 92},
  {p = 0.01, mount = "Грозовой кобальтовый облачный змей", d = {}, sheet = "Мировые боссы", boss = "Налак", diff = "", place = "Isle of Thunder", names = {"налак", "nalak"}, kind = "world", row = 5, n = 59},
  {p = 0.01, mount = "Небесный ониксовый облачный змей", d = {}, sheet = "Мировые боссы", boss = "Ша Злости", diff = "", place = "Kun-Lai Summit", names = {"ша злости", "sha of anger"}, kind = "world", row = 2, n = 55},
  {p = 0.01, mount = "Конь смерти Ривендера", d = {1, 3, 4, 9, 14, 150}, sheet = "Подземелья", id = 69, boss = "Лорд Аурий Ривендер", diff = "Normal", place = "Stratholme", names = {"лорд аурий ривендер", "lord aurius rivendare"}, kind = "dungeon", row = 3, n = 40},
  {p = 0.01, mount = "Сын Галеона", d = {}, sheet = "Мировые боссы", boss = "Галлеон", diff = "", place = "Valley of the Four Winds", names = {"галлеон", "galleon"}, kind = "world", row = 3, n = 32},
  {p = 0.01, mount = "Призрачный крылобег", d = {8, 16, 23}, sheet = "Подземелья", id = 2805, boss = "Неспокойное Сердце", diff = "Mythic / Mythic+", place = "Windrunner Spire", names = {"неспокойное сердце", "restless heart"}, kind = "dungeon", row = 57, n = 18},
}
SCREEN_OLD = MountSheetSyncSheet
local copy = {}
for k, v in pairs(MountSheetSyncSheet) do copy[k] = v end
copy.mounts = SCREEN_MOUNTS
MountSheetSyncSheet = copy
-- 3.0.7 on the picture: the player's own run times (Runs.lua, «Мин.») and Rarity on (the «Из Rarity» button)
SCREEN_JOURNAL, SCREEN_RUNS = MountSheetSyncDB.journal, MountSheetSyncDB.runs
MountSheetSyncDB.journal = { encounters = {}, instances = { { id = 78, map = 720, raid = true }, { id = 187, map = 967, raid = true },
  { id = 236, map = 329 } } }
for _, m in ipairs(SCREEN_MOUNTS) do m.im = ({ ["Firelands"] = 720, ["Dragon Soul"] = 967, ["Stratholme"] = 329 })[m.place] end
MountSheetSyncDB.runs = { ["78"] = { { start = MOCK.now - 86400, secs = 14 * 60 }, { start = MOCK.now - 8 * 86400, secs = 16 * 60 } },
  ["187"] = { { start = MOCK.now - 86400, secs = 23 * 60 }, { start = MOCK.now - 8 * 86400, secs = 19 * 60 } },
  ["236"] = { { start = MOCK.now - 2 * 86400, secs = 9 * 60 } } }
Rarity = { db = { profile = { groups = { mounts = {} } } } }""")
if SCREEN_LANG:   # the picture's own rows: their names too
    add_items(g.SCREEN_MOUNTS)
    for k, v in screen_words.items():
        g.MSS_SCREEN_NAMES[SCREEN_LANG[:2]][k] = v
    json.dump(screen_words, open(os.path.join(os.path.dirname(os.path.abspath(OUT_LAYOUT)), "names.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
tabs[2].MockClick(tabs[2]); g.RunTimers()
check("3.0.7 on the picture: Rarity on — its button on «Попытки»", g.MSS_NS.UI.state.rarityButton._shown is True)
check("«Попытки» with rows (for the picture): most expected drops first", ns.GetAttemptsList()[1].name == "Пламенное Крыло Алисразор", ns.GetAttemptsList()[1].name)
rows = shown_rows()
check("3.0.3: «Попытки» in columns: mount, boss, difficulty, attempts, chance, characters left (3.0.7: then the average run, «-» without runs)",
      plain(rows[0]).startswith("Пламенное Крыло Алисразор | Алисразор | N/H | ") and "%" in rows[0] and "/" in plain(rows[0]).split(" | ")[-2]
      and plain(rows[0]).split(" | ")[-1] == "~15", rows[0])
check("…a chance bar next to the number", pool(ROW)[0].barFill._shown)
check("…the header", [str(c.text._text) for c in head_cells()] == ["Маунт", "Босс", "Слож.", "Попыток", "Шанс", "Осталось", "Мин."], [str(c.text._text) for c in head_cells()])
if not SCREEN_LANG:   # sorting and filters: the buttons are found by their Russian labels
    sort_by = {str(c.text._text): c for c in head_cells()}
    sort_by["Маунт"].MockClick(sort_by["Маунт"]); g.RunTimers()
    names = [plain(t).split(" | ")[0] for t in shown_rows()]
    check("click on «Маунт»: by name, A to Z", names == sorted(names), names)
    sort_by["Маунт"].MockClick(sort_by["Маунт"]); g.RunTimers()
    check("…again: Z to A", [plain(t).split(" | ")[0] for t in shown_rows()] == sorted(names, reverse=True))
    sort_by["Попыток"].MockClick(sort_by["Попыток"]); g.RunTimers()
    nums = [int(plain(t).split(" | ")[3]) for t in shown_rows()]
    check("click on «Попыток»: most first", nums == sorted(nums, reverse=True), nums)
    check("…remembered", g.MountSheetSyncDB.attemptsView.sort == "n")
    world = [x for x in regions("Button") if x._text == "Мировые боссы" and under_window(x)][0]
    world.MockClick(world); g.RunTimers()
    check("filter «Мировые боссы»: only world rows", all(str(f.elem["values"]["boss"]) in ("Налак", "Ша Злости", "Галлеон") for f in pool(ROW)) and len(pool(ROW)) == 3, shown_rows())
    every = [x for x in regions("Button") if x._text == "Все" and under_window(x)][0]
    every.MockClick(every); g.RunTimers()
    hide = [x for x in regions("CheckButton") if under_window(x)][0]
    L.execute("SCREEN_MOUNTS[9].n = 0; SCREEN_MOUNTS[9].p = 0.02; MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1")
    L.execute("MSS_NS.OnChange()"); g.RunTimers()
    check("a mount without attempts: dashes", any(" | - | - | " in plain(t) for t in shown_rows()), shown_rows())
    hide.MockClick(hide); g.RunTimers()
    check("«Скрыть без попыток»: gone", not any(" | - | - | " in plain(t) for t in shown_rows()))
    hide.MockClick(hide); g.RunTimers()
L.execute("MountSheetSyncDB.attemptsView = nil")
tabs[0].MockClick(tabs[0]); tabs[2].MockClick(tabs[2]); g.RunTimers()
dump_layout(win, os.path.join(LAYOUT_DIR, "layout_attempts.json"))
if os.getenv("MSS_HISTORY_LAYOUT"):
    # GameTooltip is a mock outside the frame tree. Paint its row text for export.
    row = next(r for r in pool(ROW) if r.elem.attempt and r.elem.attempt.n > 0)
    L.globals().historyTip = row.elem.tip
    L.execute("""
    local D=MSS_NS.UI.private.Draw
    preview=CreateFrame("Frame",nil,MSS_NS.UI.state.groupParent)
    preview:SetSize(490,176)
    preview:SetPoint("TOPLEFT",290,-140)
    D.reset(preview)
    D.fill(preview,0,0,490,20+#historyTip*21,{.035,.03,.06,1})
    for i,t in ipairs(historyTip) do D.text(preview,12,10+(i-1)*21,466,t) end
    """)
    dump_layout(win, os.path.join(LAYOUT_DIR, "tip.json"))
    L.execute("preview:Hide()")
# «Выпавшие» for the picture (3.0.7): three drops of the counter's mounts, with the attempt and the chance over all attempts
L.execute(r"""MountSheetSyncDB.drops = { ["425"] = { n = 128, time = MOCK.now - 3 * 86400, char = "Эйра" },
  ["442"] = { n = 74, time = MOCK.now - 9 * 86400, char = "Элтара" }, ["69"] = { n = 31, time = MOCK.now - 20 * 86400, char = "Мирна" },
  ["445"] = { n = 112, time = MOCK.now - 27 * 86400, char = "Эллин" }, ["444"] = { n = 9, time = MOCK.now - 34 * 86400, char = "Каэлия" },
  ["2805"] = { n = 46, time = MOCK.now - 41 * 86400, char = "Эйра" } }
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
tabs[4].MockClick(tabs[4]); g.RunTimers()
check("«Выпавшие» for the picture: three drops", len(pool(ROW)) >= 3, len(pool(ROW)))
dump_layout(win, os.path.join(LAYOUT_DIR, "layout_drops.json"))
if os.getenv("MSS_HISTORY_LAYOUT"):
    def history_picture(name):
        g.RunTimers()
        dump_layout(win, os.path.join(LAYOUT_DIR, name + ".json"))

    L.execute("""
    local n,db=MSS_NS,MountSheetSyncDB
    db.history=nil
    db.kills={}
    db.runs={}
    db.chars={}
    for i,name in ipairs({"Эйра","Элтара","Мирна","Эллин","Каэлия"}) do
      db.chars[name]={name=name,guid=name,classFile=({"MAGE","ROGUE","PRIEST","HUNTER","DRUID"})[i]}
      for j=1,10+i do
        table.insert(db.kills,{kind="raid",time=time()-7*86400,char=name,charKey=name})
        db.runs[#db.runs+1]={{start=time()-7*86400,char=name,secs=90+i*64}}
      end
    end
    db.drops["69"].time=time()-8*86400
    n.History.Init(db)
    db.history.secs,db.history.drops=12600,2
    n.UI.state.showHistory=true
    n.UI.Refresh(true)
    """)
    history_picture("history")
    L.execute("MSS_NS.UI.Weekly(false)")
    history_picture("weekly")
    L.execute("local f=MSS_NS.UI.state.weekly f.copy:MockClick()")
    history_picture("copy")
    L.execute("""
    local n=MSS_NS
    local f=n.UI.state.weekly
    assert(not f.text:find("Эйра") and not f.text:find("Элтара"))
    f.names:MockClick()
    assert(f.text:find("Эйра") and f.text:find("Элтара"))
    f:Hide()
    n.UI.Weekly(true)
    assert(not f:IsShown())
    """)
    L.execute("""
    local db=MountSheetSyncDB
    db.history,db.kills,db.runs,db.drops=nil,{},{},{}
    MSS_NS.History.Init(db)
    MSS_NS.UI.Refresh(true)
    """)
    history_picture("empty")
    sys.exit(0)
L.execute("MountSheetSyncDB.drops = nil; MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1")
L.execute("MountSheetSyncDB.journal, MountSheetSyncDB.runs, Rarity = SCREEN_JOURNAL, SCREEN_RUNS, nil")
L.execute("MountSheetSyncSheet = SCREEN_OLD")
tabs[0].MockClick(tabs[0]); g.RunTimers()
g.SlashCmdList["MOUNTSHEETSYNC"]("settings"); g.RunTimers()
sf = g.MountSheetSyncSettingsFrame
check("settings window opens for the screenshots", sf is not None and sf._shown)
dump_layout(sf, os.path.join(LAYOUT_DIR, "layout_settings.json"))
for i in range(2, 5):   # the other sections, for looking at them (tools/screens draws the first)
    sf.ShowPage(i)
    dump_layout(sf, os.path.join(LAYOUT_DIR, "layout_settings_%d.json" % i))
sf.ShowPage(1)
sf.Hide(sf)
L.execute("MSS_NS.ProgramState = MSS_SCREEN_STATE_SAVED")
win.ShowProgramState()
L.execute(r"""
MountSheetSyncSheet.resetAt, MSS_NS.ProgramState = SCREEN_RESET, SCREEN_STATE
MSS_NS.UsesListWords = function() return false end
MSS_NS.ApplyLanguage()
MountSheetSyncDB.chars["Каэлиия-Ревущий фьорд"] = nil
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()
tabs[0].MockClick(tabs[0]); g.RunTimers()

# 3.0.4: an achievement or a guaranteed drop has no attempts, yet its row gets an icon: the ID comes with the row
L.execute("""
for _, c in ipairs(MountSheetSyncSheet.chars) do
  for _, i in ipairs(c.items) do i.id = next(MOCK.mounts) end
end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()
tabs[0].MockClick(tabs[0]); g.RunTimers()
check("3.0.4: the row's own ID gives the icon", any(f.icon._shown and f.icon._texture == 132226 for f in pool(ROW)))
# left click on a row: the game's Mount Journal on this mount; our window is above it, so it steps aside until the journal closes
L.execute("""
MountJournal = {}
CollectionsJournal = CreateFrame("Frame", "CollectionsJournal")
CollectionsJournal:Hide()
function SetCollectionsJournalShown(shown, tab) MOCK_TAB = tab; CollectionsJournal:Show() end
function MountJournal_SelectByMountID(id) MOCK_SELECTED = id end""")
with_mount = [f for f in pool(ROW) if f.elem.mountID is not None][0]
check("3.0.4: a row whose mount the game knows can be opened", with_mount.elem.mountID is not None)
with_mount.MockClick(with_mount)
check("3.0.4: left click opens the Mount Journal tab on that mount", g.MOCK_TAB == 1 and g.MOCK_SELECTED == with_mount.elem.mountID, (g.MOCK_TAB, g.MOCK_SELECTED))
check("…our window steps aside", not win._shown)
g.CollectionsJournal.Hide(g.CollectionsJournal); g.RunTimers()
check("…and comes back when the journal closes", win._shown)
L.execute("""
SetCollectionsJournalShown = nil
function ToggleCollectionsJournal(tab) MOCK_TAB = tab; CollectionsJournal:Show() end
function CollectionsJournal_SetTab(frame, tab) MOCK_SET_TAB = tab end
MOCK_SELECTED = nil""")
with_mount = [f for f in pool(ROW) if f.elem.mountID is not None][0]
with_mount.MockClick(with_mount)
check("…the same with only the older way to show the journal", g.MOCK_SET_TAB == 1 and g.MOCK_SELECTED == with_mount.elem.mountID and not win._shown, (g.MOCK_SET_TAB, g.MOCK_SELECTED))
g.CollectionsJournal.Hide(g.CollectionsJournal); g.RunTimers()
L.execute("function MountJournal_SelectByMountID(id) error('no such function') end; CollectionsJournal:Hide()")
win.Show(win); g.RunTimers()
with_mount = [f for f in pool(ROW) if f.elem.mountID is not None][0]
with_mount.MockClick(with_mount)
check("a journal that fails: said so in the chat, our window stays", win._shown and "журнал маунтов" in chat_all(), chat_all()[-200:])
L.execute("CollectionsJournal:Hide(); CollectionsJournal = nil; MountJournal = nil; ToggleCollectionsJournal = nil; CollectionsJournal_SetTab = nil; MountJournal_SelectByMountID = nil")
g.RunTimers()
win.Show(win); g.RunTimers()
L.execute("""
for _, c in ipairs(MountSheetSyncSheet.chars) do
  for _, i in ipairs(c.items) do i.id = nil end
end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()

# 3.0.4: one character: nothing to compare, so no «Все персонажи» row; the first row is that character
L.execute("""
SAVED_CHARS = MountSheetSyncSheet.chars
MountSheetSyncSheet.chars = { SAVED_CHARS[1] }
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()
tabs[0].MockClick(tabs[0]); g.RunTimers()
check("3.0.4: one character: no row for all of them", not [f for f in pool(CHAR) if f._shown and f.elem.all], [f.elem.name for f in pool(CHAR) if f._shown])
L.execute("""
MountSheetSyncSheet.chars = SAVED_CHARS
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()
tabs[0].MockClick(tabs[0]); g.RunTimers()
check("…with more of them it is back", [f for f in pool(CHAR) if f._shown and f.elem.all])
# 3.0.4: what follows the boss goes to the tooltip
L.execute("""
for _, i in ipairs(MountSheetSyncSheet.chars[1].items) do
  if i.mount == "Поводья Повелителя воронов" then i.boss = "Анзу / Сундук претендента" end
end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()
tabs[0].MockClick(tabs[0]); g.RunTimers()
line = [plain(t) for t in shown_rows() if "Поводья Повелителя воронов" in plain(t)]
check("3.0.4: the column keeps only the boss", line and line[0].startswith("Анзу | ") and "Сундук" not in line[0], line)
L.execute("""
for _, i in ipairs(MountSheetSyncSheet.chars[1].items) do
  if i.mount == "Поводья Повелителя воронов" then i.boss = "Анзу" end
end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()

# 3.0.4: difficulties the catalog writes at length are short in the column
SHORT = {"Normal 10, 3 drakes up": "N10", "Heroic 25": "H25", "Achievement": "Дост.", "Любая": "Любая", "Удалённая награда": "Удал.",
         "Torghast": "Торг.", "3400+ M+ rating in current season": "3400+", "MoP Challenge Mode": "CM", "Mythic, hard mode": "M", "Mythic dungeon achievements": "Дост."}
tabs[0].MockClick(tabs[0]); g.RunTimers()
for long_text, short_text in SHORT.items():
    L.execute("""
    for _, i in ipairs(MountSheetSyncSheet.chars[1].items) do
      if i.mount == "Поводья Повелителя воронов" then i.diff = %s end
    end
    MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
    MSS_NS.OnChange()""" % lua_str(long_text))
    g.RunTimers()
    tabs[0].MockClick(tabs[0]); g.RunTimers()
    line = [plain(t) for t in shown_rows() if "Поводья Повелителя воронов" in plain(t)]
    check("3.0.4: «%s» reads «%s»" % (long_text, short_text), line and (" | %s | " % short_text) in line[0], line)
L.execute("""
for _, i in ipairs(MountSheetSyncSheet.chars[1].items) do
  if i.mount == "Поводья Повелителя воронов" then i.diff = "H" end
end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()

# 3.0.4: achievements and rewards have a group of their own at the end, in both tables
tabs[0].MockClick(tabs[0]); g.RunTimers()
before_reward = remaining()
click_all(); g.RunTimers()
head_before = all_head_rows()
tabs[0].MockClick(tabs[0]); g.RunTimers()
eira_first = pool(CHAR)[1]
eira_first.MockClick(eira_first); g.RunTimers()
L.execute("""
for _, c in ipairs(MountSheetSyncSheet.chars) do
  for _, i in ipairs(c.items) do
    if i.mount == "Поводья Повелителя воронов" then i.src = "reward"; i.ach = 4321 end
  end
end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()
tabs[0].MockClick(tabs[0]); g.RunTimers()
counted = remaining()
check("3.0.4: a reward is not counted: one less to kill and one less in all", counted.left == before_reward.left - 1 and counted.total == before_reward.total - 1, (counted.left, counted.total, before_reward.left, before_reward.total))


def after_reward_title():
    texts = [plain(t) for t in shown_rows()]
    at = [i for i, t in enumerate(texts) if "Достижения и награды" in t]
    return (texts[at[0] + 1] if at and at[0] + 1 < len(texts) else None), (len(at) == 1 and at[0] > [i for i, t in enumerate(texts) if t.startswith("Подземелья")][0])


check("3.0.4: rewards are not in a character's «Осталось» any more", not any("Поводья Повелителя воронов" in plain(t) for t in shown_rows())
      and not any("Достижения и награды" in plain(t) for t in shown_rows()), [plain(t) for t in shown_rows()][-4:])
click_all(); g.RunTimers()
check("…nor in the table of all characters", not any("Поводья Повелителя воронов" in plain(t) for t in shown_rows()), [plain(t) for t in shown_rows()][-4:])
# their own tab: the achievement, its requirement from the game, the mount, earned or not; a click on the name opens it
L.execute('''
GetAchievementInfo = function(id) if id == 4321 then return 4321, "Слава герою", 10, true, 1, 1, 24, "Выполните героические достижения" end end
MOCK_ACH = nil
AchievementFrame = CreateFrame("Frame", "AchievementFrame")
AchievementFrame:Hide()
AchievementFrame_ToggleAchievementFrame = function() AchievementFrame:Show() end
AchievementFrame_SelectAchievement = function(id) assert(AchievementFrame:IsShown(), "select before the window is shown"); MOCK_ACH = id end
''')
tabs[1].MockClick(tabs[1]); g.RunTimers()
ach_rows = [f for f in pool(ROW) if f._shown and f.elem and f.elem.achievement is not None]
ach_text = [plain(row_text(f)) for f in ach_rows]
check("3.0.4: the «Достижения» tab: the reward row with its requirement from the game, earned — grey", tabs[1]._text == "Достижения" and len(ach_rows) == 1
      and "Выполните героические достижения" in ach_text[0] and "Поводья Повелителя воронов" in ach_text[0]
      and str(ach_rows[0].elem["values"]["mount"]).startswith("|cff8c8c8c"), (tabs[1]._text, ach_text))
check("…no attempts, chance or status columns there", [plain(c.text._text) for c in head_cells()][:4] == ["Достижение", "Условие", "Маунт"], [plain(c.text._text) for c in head_cells()])
if ach_rows:
    ach_row = ach_rows[0]
    ach_row._scripts.OnEnter(ach_row)
    tt = [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
    check("…the tooltip names the click on the achievement", any("по достижению" in t for t in tt), tt)
    ach_row._scripts.OnLeave(ach_row)
    boss_col = [c for c in lua_list(ach_row.elem.cols) if c.key == "boss"][0]
    g.CURSOR[1] = boss_col.x + 1
    ach_row.MockClick(ach_row)
    check("…left click on the achievement opens it in the game's achievements window", g.MOCK_ACH == 4321 and not win._shown, g.MOCK_ACH)
    g.AchievementFrame.Hide(g.AchievementFrame); g.RunTimers()
    check("…and the window comes back", win._shown)
    g.CURSOR[1] = 100000
# the program 2.10 sends every reward row, in four tables: raids, dungeons, Mythic+, other
L.execute('''
MSS_SAVED_REWARDS = MountSheetSyncSheet.rewards
MountSheetSyncSheet.rewards = {
  { kind = "dungeon", group = "other", boss = "Безупречный мастер (16-й этаж)", mount = "Утробная крыса", diff = "Torghast", src = "reward" },
  { kind = "dungeon", group = "mplus", boss = "Мастер ключей 1-го сезона", mount = "Бронедон", diff = "M+ rating / vendor", src = "reward" },
  { kind = "raid", group = "raid", boss = "Слава рейдеру Души Дракона", mount = "Сумеречный предвестник", diff = "Achievement", src = "reward", ach = 4321 },
  { kind = "dungeon", group = "dungeon", boss = "Слава герою", mount = "Красный протодракон", diff = "Heroic achievements", src = "reward", got = true },
  { kind = "dungeon", group = "mplus", boss = "Мастер ключей 1-го сезона Dragonflight / Затерянное во времени седло", mount = "Штормовой бронедон",
    diff = "M+ rating / vendor", src = "reward", via = "saddle", ach = 4321 },
}
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()''')
g.RunTimers()
tabs[1].MockClick(tabs[1]); g.RunTimers()
heads = [plain(t) for t in shown_rows() if plain(t) in ("Рейды", "Подземелья", "Mythic+", "Другое")]
texts = [plain(t) for t in shown_rows()]
check("3.0.4: every reward from the program, in four tables: raids, dungeons, Mythic+, other", heads == ["Рейды", "Подземелья", "Mythic+", "Другое"]
      and any("Слава рейдеру Души Дракона" in t for t in texts), texts)
hero = [f for f in pool(ROW) if f._shown and f.elem and f.elem["values"] and "Красный протодракон" in str(f.elem["values"]["mount"])]
check("…a collected mount counts as earned: grey, at the bottom of its table", hero and str(hero[0].elem["values"]["mount"]).startswith("|cff8c8c8c"), texts)
saddle_row = [f for f in pool(ROW) if f._shown and f.elem and f.elem["values"] and "Штормовой бронедон" in str(f.elem["values"]["mount"])]
mplus_rows = [plain(t) for t in texts[texts.index("Mythic+") + 1:texts.index("Другое")]]
check("3.0.4: a past season's mount is under «Затерянное во времени седло», after this season's achievements, and not «earned» for the saddle's achievement",
      saddle_row and plain(str(saddle_row[0].elem["values"]["boss"])) == "Затерянное во времени седло" and mplus_rows[-1].startswith("Затерянное во времени седло")
      and not str(saddle_row[0].elem["values"]["mount"]).startswith("|cff8c8c8c"), mplus_rows)
if saddle_row:
    saddle_row[0]._scripts.OnEnter(saddle_row[0])
    tt = [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
    check("…its tooltip says whose reward it was", any("Раньше — награда за: Мастер ключей 1-го сезона Dragonflight" in t for t in tt), tt)
    saddle_row[0]._scripts.OnLeave(saddle_row[0])
L.execute("MountSheetSyncSheet.rewards = MSS_SAVED_REWARDS; MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1; MSS_NS.OnChange()")
g.RunTimers()
tabs[0].MockClick(tabs[0]); g.RunTimers()
head_now = all_head_rows()
check("…«Ещё убить» doesn't count the row of the reward", head_now == head_before - 1, (head_before, head_now))
head_text = [plain(x._text) for x in regions("FontString") if under_window(x) and x._shown and x._text is not None and "Ещё убить на этой неделе" in plain(x._text)][0]
check("…and shows rows and attempts side by side", "попыток" in head_text, head_text)
eira_again = pool(CHAR)[1]
eira_again.MockClick(eira_again); g.RunTimers()
L.execute("""
for _, c in ipairs(MountSheetSyncSheet.chars) do
  for _, i in ipairs(c.items) do i.src = nil end
end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()

# 3.0.4: clicks on a row. Left on the boss: the Adventure Guide; Ctrl + left: the way to the entrance, or a map pin if that fails
L.execute("""
SAVED_MAP, SAVED_EJ, SAVED_ST, SAVED_ENUM, SAVED_POINT = C_Map, C_EncounterJournal, C_SuperTrack, Enum, UiMapPoint
SAVED_JOURNAL = MountSheetSyncDB.journal
MountSheetSyncDB.journal = { instances = { { id = 777, name = "Тестовый рейд", raid = true, map = 2450 } }, encounters = { { id = 1, j = 555, name = "Босс", i = 777 } } }
for _, c in ipairs(MountSheetSyncSheet.chars) do
  for _, i in ipairs(c.items) do i.je = 555 end
end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
function EncounterJournal_OpenJournal(difficulty, instance, encounter) MOCK_GUIDE = { instance, encounter }; EncounterJournal:Show() end
EncounterJournal = CreateFrame("Frame", "EncounterJournal")
EncounterJournal:Hide()
function MountJournal_SelectByMountID(id) MOCK_SELECTED = id end
ROUTE = { pin = nil, entrance = true, tracks = true }
Enum = { UIMapType = { Zone = 3 }, SuperTrackingMapPinType = { AreaPOI = 0 } }
C_Map = { GetMapChildrenInfo = function() return { { mapID = 14 } } end, CanSetUserWaypointOnMap = function() return true end,
          SetUserWaypoint = function(point) ROUTE.waypoint = point end }
C_EncounterJournal = { GetDungeonEntrancesForMap = function() return ROUTE.entrance and { { journalInstanceID = 777, areaPoiID = 42, position = { x = 0.5, y = 0.25 } } } or {} end }
C_SuperTrack = { SetSuperTrackedMapPin = function(kind, id) ROUTE.pin = id end,
                 GetSuperTrackedMapPin = function() if ROUTE.tracks then return 0, ROUTE.pin end end,
                 SetSuperTrackedUserWaypoint = function(on) ROUTE.user = on end }
UiMapPoint = { CreateFromCoordinates = function(map, x, y) return { map = map, x = x, y = y } end }
MSS_NS.OnChange()""")
g.RunTimers()
tabs[0].MockClick(tabs[0]); g.RunTimers()
row = [f for f in pool(ROW) if f.elem.instance is not None][0]
check("3.0.4: a row knows its raid from the journal", row.elem.instance == 777 and row.elem.encounter == 555, (row.elem.instance, row.elem.encounter))
boss_col = [c for c in lua_list(row.elem.cols) if c.key == "boss"][0]
g.CURSOR[1] = boss_col.x + 1
g.MOCK_ALT = True
row._scripts.OnEnter(row)
g.MOCK_ALT = False
tt = [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
check("3.0.4: the tooltip names the clicks (3.0.7: with Alt held)", any("по боссу" in t for t in tt) and any("Ctrl" in t for t in tt), tt)
check("3.0.4: the tooltip stands beside the table, covering no rows", g.GameTooltip.anchor == "ANCHOR_NONE" and g.GameTooltip.relPoint == "LEFT", g.GameTooltip.anchor)
row._scripts.OnLeave(row)
row.MockClick(row)
check("3.0.4: left click on the boss opens the guide on that raid and boss", g.MOCK_GUIDE[1] == 777 and g.MOCK_GUIDE[2] == 555 and not win._shown, g.MOCK_GUIDE)
g.EncounterJournal.Hide(g.EncounterJournal); g.RunTimers()
check("…and the window comes back with it", win._shown)
row = [f for f in pool(ROW) if f.elem.instance is not None and f.elem.mountID is not None]
g.CURSOR[1] = 100000
g.MOCK_GUIDE = None
if row:
    row = row[0]
    row.MockClick(row)
    check("3.0.4: left click elsewhere on the row: the Mount Journal, not the guide", g.MOCK_GUIDE is None)
    if g.CollectionsJournal is not None:
        g.CollectionsJournal.Hide(g.CollectionsJournal)
    g.RunTimers()
win.Show(win); g.RunTimers()
row = [f for f in pool(ROW) if f.elem.route][0]
g.MOCK_CTRL = True
row.MockClick(row)
check("3.0.4: Ctrl + left click tracks the entrance", g.ROUTE.pin == 42 and g.ROUTE.waypoint is None and "Тестовый рейд" in chat_all(), g.ROUTE.pin)
L.execute("ROUTE.tracks = false; ROUTE.pin = nil")
row.MockClick(row)
check("…if the game won't track it: a map pin at the entrance, tracked", g.ROUTE.waypoint.map == 14 and g.ROUTE.waypoint.x == 0.5 and g.ROUTE.user is True, g.ROUTE.user)
check("…and the chat says so", "метка на карте" in chat_all(), chat_all()[-160:])
# 3.0.6: Mapzeroth installed — the pin goes to it (it leads through portals); no route there — as before
L.execute("""
MZ = { plan = { steps = { {}, {} } } }
MapzerothAddon = {
  GetWaypoint = function() return ROUTE.waypoint and { id = "WAYPOINT_1", mapID = ROUTE.waypoint.map, x = ROUTE.waypoint.x, y = ROUTE.waypoint.y } end,
  Journey = { PlanFromHere = function(self, entry) MZ.entry = entry; return MZ.plan end },
  Navigation = { Start = function(self, entry, plan) MZ.started = entry end },
  Navigator = { Show = function() MZ.shown = true end },
}
ROUTE.tracks = true; ROUTE.pin = nil; ROUTE.waypoint = nil""")
n_chat = len(chat_all())
row.MockClick(row)
said = chat_all()[n_chat:]
check("3.0.6: Mapzeroth installed: a map pin at the entrance and Mapzeroth's route to it, its navigator shown",
      g.MZ.started is not None and g.MZ.shown is True and g.ROUTE.waypoint is not None and g.ROUTE.waypoint.map == 14
      and g.MZ.entry.dest.id == "WAYPOINT_1" and "Mapzeroth" in said, said)
L.execute("MZ.plan = nil; MZ.started = nil; ROUTE.pin = nil")
row.MockClick(row)
check("…Mapzeroth finds no route: the game's entrance pin, as before", g.MZ.started is None and g.ROUTE.pin == 42, g.ROUTE.pin)
L.execute("MZ.plan = { steps = { {} } }; MountSheetSyncDB.mapzeroth = false; ROUTE.pin = nil")
row.MockClick(row)
check("…«Путь через Mapzeroth» off in the settings: not used", g.MZ.started is None and g.ROUTE.pin == 42, g.ROUTE.pin)
L.execute("""
MountSheetSyncDB.mapzeroth = nil; MapzerothAddon = nil; ROUTE.pin = nil
OLD_GMI, OLD_BEST = C_Map.GetMapInfo, C_Map.GetBestMapForUnit
Enum.UIMapType.Continent = 2
C_Map.GetMapInfo = function(map) return ({ [14] = { mapID = 14, mapType = 3, parentMapID = 13 }, [13] = { mapID = 13, mapType = 2 },
  [85] = { mapID = 85, mapType = 3, parentMapID = 12 }, [12] = { mapID = 12, mapType = 2 } })[map] end
C_Map.GetBestMapForUnit = function() return 85 end""")
n_chat = len(chat_all())
row.MockClick(row)
row.MockClick(row)
said = chat_all()[n_chat:]
check("…no Mapzeroth, the entrance on another continent: the game's pin, and once a session a word about Mapzeroth",
      g.ROUTE.pin == 42 and said.count("Mapzeroth") == 1, said)
L.execute("C_Map.GetMapInfo, C_Map.GetBestMapForUnit = OLD_GMI, OLD_BEST; ROUTE.pin = nil")
# 3.0.5: an entrance closed by a quest chain (Access.lua): first what to do, no pin; Ctrl + click again — the pin anyway
L.execute("""
QUEST_DONE = {}
C_QuestLog = { IsQuestFlaggedCompleted = function(id) return QUEST_DONE[id] == true end }
MSS_NS.ACCESS[777] = { quests = { 111 }, hint = "argus" }
ROUTE.tracks = true; ROUTE.pin = nil; ROUTE.waypoint = nil""")
n_chat = len(chat_all())
row.MockClick(row)
said = chat_all()[n_chat:]
check("3.0.5: a gated entrance, chain not done on this character: what to do, and no pin", g.ROUTE.pin is None and g.ROUTE.waypoint is None
      and "сначала нужно открыть Аргус" in said and "Ctrl + щелчок ещё раз" in said, said)
row.MockClick(row)
check("…Ctrl + click again: the pin anyway (the quest number may be stale)", g.ROUTE.pin == 42, g.ROUTE.pin)
L.execute("QUEST_DONE[111] = true; ROUTE.pin = nil; MSS_NS.ACCESS[777] = { quests = { 111 }, hint = \"argus\" }")
n_chat = len(chat_all())
row.MockClick(row)
check("…the chain done: straight to the entrance, no warning", g.ROUTE.pin == 42 and "сначала нужно" not in chat_all()[n_chat:], chat_all()[n_chat:])
L.execute("""
QUEST_DONE = { [222] = true }
MSS_NS.ACCESS[777] = { quests = { 222 }, account = true, hint = "argus" }
MSS_NS.RememberAccess()
QUEST_DONE = {}
ROUTE.pin = nil""")
check("3.0.5: access shared by the account, seen at login on one character: remembered", g.MountSheetSyncDB.access is not None and g.MountSheetSyncDB.access[777] is True)
n_chat = len(chat_all())
row.MockClick(row)
check("…another character without the quest goes straight to the entrance", g.ROUTE.pin == 42 and "сначала нужно" not in chat_all()[n_chat:], chat_all()[n_chat:])
L.execute('MSS_NS.ACCESS[777] = { hint = "dream" }; ROUTE.pin = nil')
n_chat = len(chat_all())
row.MockClick(row)
check("3.0.5: nothing to check: a note before the pin", g.ROUTE.pin == 42 and "учтите" in chat_all()[n_chat:] and "Изумрудный Сон" in chat_all()[n_chat:], chat_all()[n_chat:])
# the chain's next step (Ny'alotha): where to go, a pin at the quest giver, then the entrance once the last quest is taken
L.execute("""
MOCK.gt = (MOCK.gt or 0) + 1000
QUEST_DONE, QUEST_LOG = {}, {}
C_QuestLog.IsOnQuest = function(id) return QUEST_LOG[id] == true end
MSS_NS.ACCESS[777] = { quests = { 56376 }, inlog = true, hint = "nyalotha", after = "nyalotha_phase", steps = {
  { quest = 57010, name = "Harnessing the Power", where = "heart" },
  { quest = 56376, name = "Surfacing Threats", map = 1527, x = 0.548, y = 0.328 } } }
ROUTE.pin = nil; ROUTE.waypoint = nil""")
n_chat = len(chat_all())
row.MockClick(row)
said = chat_all()[n_chat:]
check("3.0.5: the chain's next step has no place: where to go, in words; no pin", g.ROUTE.pin is None and g.ROUTE.waypoint is None
      and "Harnessing the Power" in said and "в Зале Сердца" in said,
      said)
# the real first step of Ny'alotha: given inside the Chamber of Heart — a pin at the translocator in Silithus, and the words
L.execute("""
MOCK.gt = MOCK.gt + 1000
SAVED_STEPS = MSS_NS.ACCESS[777].steps
MSS_NS.ACCESS[777].steps = { MSS_NS.ACCESS[1180].steps[4] }
ROUTE.pin = nil; ROUTE.waypoint = nil""")
n_chat = len(chat_all())
row.MockClick(row)
said = chat_all()[n_chat:]
check("3.0.6: a step given inside a place (Chamber of Heart): a pin at the way in (Silithus) and where it is given, in words",
      g.ROUTE.waypoint is not None and g.ROUTE.waypoint.map == 81 and abs(g.ROUTE.waypoint.x - 0.43) < 1e-9
      and "Зале Сердца" in said and "Транслокатор титанов" in said, (g.ROUTE.waypoint, said))
# 3.0.6: the chain's real start (Essential Empowerment, before the translocator lets you in): words about Nazjatar, no pin
L.execute("""
MOCK.gt = MOCK.gt + 1000
MSS_NS.ACCESS[777].steps = MSS_NS.ACCESS[1180].steps
SAVED_FACTION = UnitFactionGroup
UnitFactionGroup = function() return "Horde" end
ROUTE.pin = nil; ROUTE.waypoint = nil""")
n_chat = len(chat_all())
row.MockClick(row)
said = chat_all()[n_chat:]
check("3.0.7: Ny'alotha with nothing done: the very start (Send the Fleet, the way to Nazjatar), ports in words, no pin",
      g.ROUTE.waypoint is None and g.ROUTE.pin is None and "Send the Fleet" in said and "Назжатар" in said and "Дазар'алора" in said, said)
L.execute("MOCK.gt = MOCK.gt + 1000; QUEST_DONE[56043] = true; QUEST_DONE[56044] = true")
n_chat = len(chat_all())
row.MockClick(row)
said = chat_all()[n_chat:]
check("…the fleet is sent: Essential Empowerment (Magni in Nazjatar) is next, no pin",
      g.ROUTE.waypoint is None and g.ROUTE.pin is None and "Essential Empowerment" in said and "Send the Fleet" not in said, said)
L.execute("MOCK.gt = MOCK.gt + 1000; QUEST_DONE[56044] = nil; QUEST_DONE[55851] = true")
n_chat = len(chat_all())
row.MockClick(row)
said = chat_all()[n_chat:]
check("…a later step is done though the game never marked the early one: on from the last done step, not back to the fleet",
      "Harnessing the Power" in said and "Send the Fleet" not in said, said)
L.execute("MOCK.gt = MOCK.gt + 1000; QUEST_DONE[57010] = true; ROUTE.waypoint = nil; ROUTE.pin = nil")
n_chat = len(chat_all())
row.MockClick(row)
said = chat_all()[n_chat:]
check("3.0.7: «Return of the Black Prince» (Horde): a pin at the letter that starts it, on the ship in the port of Zuldazar",
      g.ROUTE.waypoint is not None and g.ROUTE.waypoint.map == 862 and abs(g.ROUTE.waypoint.x - 0.585) < 1e-9 and "Натанос" in said, (g.ROUTE.waypoint, said))
L.execute("QUEST_DONE[57010] = nil")
L.execute("QUEST_DONE[56043] = nil; QUEST_DONE[55851] = nil; UnitFactionGroup = SAVED_FACTION; ROUTE.waypoint = nil")
L.execute("MSS_NS.ACCESS[777].steps = SAVED_STEPS; ROUTE.waypoint = nil")
L.execute("MOCK.gt = MOCK.gt + 1000; QUEST_DONE[57010] = true")
row.MockClick(row)
check("…the next step has a quest giver's spot: a pin there, not at the entrance", g.ROUTE.pin is None and g.ROUTE.waypoint is not None
      and g.ROUTE.waypoint.map == 1527 and abs(g.ROUTE.waypoint.x - 0.548) < 1e-9 and "метка там, где его выдают" in chat_all(), g.ROUTE.waypoint)
L.execute("MOCK.gt = MOCK.gt + 1000; QUEST_LOG[56376] = true; ROUTE.pin = nil")
n_chat = len(chat_all())
row.MockClick(row)
check("…the last quest only taken (enough for Ny'alotha): the entrance, with the note about Zidormi", g.ROUTE.pin == 42
      and "Зидорми" in chat_all()[n_chat:] and "сначала нужно" not in chat_all()[n_chat:], chat_all()[n_chat:])
# the next step's quest is already in the log: the game tracks it, no pin
L.execute("""
MOCK.gt = MOCK.gt + 1000
QUEST_DONE, QUEST_LOG = {}, { [57010] = true }
C_SuperTrack.SetSuperTrackedQuestID = function(id) ROUTE.quest = id end
ROUTE.pin = nil; ROUTE.waypoint = nil; ROUTE.quest = nil""")
n_chat = len(chat_all())
row.MockClick(row)
said = chat_all()[n_chat:]
check("3.0.5: the next step's quest is in the log: tracked, no pin", g.ROUTE.quest == 57010 and g.ROUTE.pin is None
      and g.ROUTE.waypoint is None and "уже в журнале заданий" in said, said)
# a chain with one step per faction: the step of the other faction is skipped
L.execute("""
MOCK.gt = MOCK.gt + 1000
QUEST_DONE, QUEST_LOG = { [57010] = true }, {}
OLD_UFG = UnitFactionGroup
UnitFactionGroup = function() return "Alliance" end
MSS_NS.ACCESS[777].steps = {
  { quest = 57010, name = "Harnessing the Power", where = "heart" },
  { quest = 58582, faction = "Horde", name = "Return of the Black Prince", map = 85, x = 0.1, y = 0.1 },
  { quest = 58496, faction = "Alliance", name = "An Unwelcome Advisor", map = 84, x = 0.2, y = 0.2 },
  { quest = 56376, name = "Surfacing Threats", map = 1527, x = 0.548, y = 0.328 } }
ROUTE.pin = nil; ROUTE.waypoint = nil; ROUTE.quest = nil""")
n_chat = len(chat_all())
row.MockClick(row)
said = chat_all()[n_chat:]
check("3.0.5: a step of the other faction is skipped: an Alliance character goes to its own quest", g.ROUTE.waypoint is not None
      and g.ROUTE.waypoint.map == 84 and "An Unwelcome Advisor" in said and "Black Prince" not in said, (g.ROUTE.waypoint, said))
# an entrance gated by an achievement of this character (Mechagon): its name in the warning
L.execute("""
MOCK.gt = MOCK.gt + 1000
ACH_EARNED = false
OLD_GAI = GetAchievementInfo
GetAchievementInfo = function(id)
  if id == 13553 then return id, "Мехагонская угроза", 10, true, 1, 1, 24, "", 0, 0, "", false, ACH_EARNED end
end
MSS_NS.L.access_test_ach = "получить достижение «%s»"
MSS_NS.ACCESS[777] = { ach = { 13553 }, hint = "test_ach" }
ROUTE.pin = nil; ROUTE.waypoint = nil""")
n_chat = len(chat_all())
row.MockClick(row)
said = chat_all()[n_chat:]
check("3.0.5: gated by an achievement this character has not earned: its name in what to do, no pin", g.ROUTE.pin is None
      and g.ROUTE.waypoint is None and "сначала нужно" in said and "Мехагонская угроза" in said, said)
L.execute("MOCK.gt = MOCK.gt + 1000; ACH_EARNED = true; ROUTE.pin = nil")
n_chat = len(chat_all())
row.MockClick(row)
check("…earned by this character: straight to the entrance", g.ROUTE.pin == 42 and "сначала нужно" not in chat_all()[n_chat:], chat_all()[n_chat:])
L.execute("GetAchievementInfo = OLD_GAI; UnitFactionGroup = OLD_UFG")
L.execute("MSS_NS.ACCESS[777] = nil; MountSheetSyncDB.access = nil; ROUTE.tracks = false; ROUTE.pin = nil")
missing = L.eval("""(function()
  local out = {}
  for id, a in pairs(MSS_NS.ACCESS) do
    for _, key in ipairs({ a.hint, a.after }) do
      if key and (MSS_NS.L["access_" .. key] or "") == "" then out[#out + 1] = id .. ":" .. key end
    end
    for _, s in ipairs(a.steps or {}) do
      if not s.map and (MSS_NS.L["access_where_" .. tostring(s.where)] or "") == "" then out[#out + 1] = id .. ":where" end
    end
  end
  return table.concat(out, ",")
end)()""")
check("3.0.5: every gated entrance of Access.lua has its texts (hint, note, where)", missing == "", missing)
sep = L.eval("""(function()
  QUEST_DONE = {}
  local a = MSS_NS.AccessCheck(1195)
  local s = a and a.step
  QUEST_DONE[64844] = true
  local b = MSS_NS.AccessCheck(1195)
  QUEST_DONE = {}
  return a and a.open, s and s.quest, s and s.map, b and b.open
end)""")()
check("Sepulcher: closed until «The Pilgrimage Ends» (64844), the step pins Elder Ara in Zereth Mortis; done — open",
      list(sep) == [False, 64844, 1970, True], list(sep))
und = L.eval("""(function()
  QUEST_DONE = {}
  local u, d = MSS_NS.AccessCheck(1296), MSS_NS.AccessCheck(1193)
  return u and u.open, u and u.step and u.step.quest, u and u.step and u.step.map, d and d.open, d and d.hint
end)""")()
check("Undermine: closed until «When Opportunity Explodes» (83137), the step pins Renzik in Dornogal; Sanctum: only a note",
      list(und)[:4] == [False, 83137, 2339, None] and "Утробе" in str(und[4]), list(und))
L.execute("function C_EncounterJournal.GetDungeonEntrancesForMap() return {} end")
row.elem.instance = 778
row.MockClick(row)
check("…no entrance on any map: said in the chat", "На карте не нашлось" in chat_all(), chat_all()[-160:])
L.execute("ROUTE.tracks = true; ROUTE.pin = nil; ROUTE.waypoint = nil")
row.elem.instance = 1001
row.MockClick(row)
check("…the game hides the entrance (Freehold, a character who never went there): a pin at the known point, no game pin to track",
      g.ROUTE.pin is None and g.ROUTE.waypoint is not None and g.ROUTE.waypoint.map == 895 and abs(g.ROUTE.waypoint.x - 0.8382) < 1e-9 and "метка на карте" in chat_all(), g.ROUTE.waypoint)
# an entrance only on a map inside another zone (Dragon Soul: the Caverns of Time in Tanaris) — two steps to choose from
L.execute('''
MSS_ROUTE_ENTR = { [75] = { { journalInstanceID = 187, areaPoiID = 99, position = { x = 0.6, y = 0.4 }, name = "Душа Дракона" } } }
C_Map.GetMapChildrenInfo = function() return { { mapID = 14, mapType = 3 }, { mapID = 71, mapType = 3 }, { mapID = 75, mapType = 5 } } end
C_EncounterJournal.GetDungeonEntrancesForMap = function(map) if map == 14 then error("this map breaks") end return MSS_ROUTE_ENTR[map] or {} end
C_Map.GetMapInfo = function(map)
  return ({ [75] = { mapID = 75, name = "Пещеры Времени", parentMapID = 71, mapType = 5 },
            [71] = { mapID = 71, name = "Танарис", parentMapID = 12, mapType = 3 },
            [85] = { mapID = 85, name = "Оргриммар", parentMapID = 12, mapType = 3 },
            [12] = { mapID = 12, name = "Калимдор", parentMapID = 946, mapType = 2 } })[map]
end
C_Map.GetMapRectOnMap = function(child, parent) return 0.5, 0.7, 0.2, 0.4 end
C_Map.GetBestMapForUnit = function() return MSS_PLAYER_MAP end
MSS_PLAYER_MAP = 85
ROUTE.waypoint = nil; ROUTE.pin = nil; ROUTE.tracks = true
''')
L.eval("function(ns) end")(ns)
L.execute('''
local info, kids = C_Map.GetMapInfo, C_Map.GetMapChildrenInfo
MSS_ROUTE_ENTR[77] = { { journalInstanceID = 188, areaPoiID = 97, position = { x = 0.6, y = 0.4 }, name = "Другой рейд" } }
C_Map.GetMapInfo = function(map) if map == 77 then return { mapID = 77, name = "Другая пещера", parentMapID = 71, mapType = 5 } end return info(map) end
C_Map.GetMapChildrenInfo = function() local t = kids(); t[#t + 1] = { mapID = 77, mapType = 5 }; return t end
''')
row.elem.instance = 188
row.MockClick(row)
check("3.0.4: a cave with no known mouth: the pin where the inner map lies on the zone's map", g.ROUTE.waypoint is not None and g.ROUTE.waypoint.map == 71
      and abs(g.ROUTE.waypoint.x - 0.62) < 1e-9 and abs(g.ROUTE.waypoint.y - 0.28) < 1e-9, g.ROUTE.waypoint and (g.ROUTE.waypoint.x, g.ROUTE.waypoint.y))
L.execute("ROUTE.waypoint = nil; ROUTE.pin = nil")
row.elem.instance = 187
n_menus = len(g.MENUS)
row.MockClick(row)
check("3.0.4: an entrance inside the Caverns of Time, one click: a pin at the cave's mouth on the zone's map, not over the raid, no menu; a broken map doesn't stop the search",
      len(g.MENUS) == n_menus and g.ROUTE.waypoint is not None and g.ROUTE.waypoint.map == 71 and g.ROUTE.pin is None
      and abs(g.ROUTE.waypoint.x - 0.6525) < 1e-9 and abs(g.ROUTE.waypoint.y - 0.4979) < 1e-9, g.ROUTE.waypoint and (g.ROUTE.waypoint.map, g.ROUTE.waypoint.x, g.ROUTE.waypoint.y))
check("…the chat says the way goes on inside", "Путь в Пещеры Времени (Танарис)" in chat_all() and "внутри поведу дальше" in chat_all(), chat_all()[-200:])
L.execute("MSS_PLAYER_MAP = 71")
g.Fire("ZONE_CHANGED_NEW_AREA")
check("…still in Tanaris: nothing changes yet", g.ROUTE.pin is None)
L.execute("C_SuperTrack.IsSuperTrackingAnything = function() return false end; C_SuperTrack.IsSuperTrackingUserWaypoint = function() return false end")
g.Fire("SUPER_TRACKING_CHANGED")   # the game drops the pin on arrival: the way is not forgotten
L.execute("MSS_PLAYER_MAP = 75")
g.Fire("ZONE_CHANGED")
check("…inside the Caverns of Time: the way switches to the entrance by itself", g.ROUTE.pin == 99 and "теперь путь ко входу" in chat_all(), (g.ROUTE.pin, chat_all()[-200:]))
L.execute("MSS_PLAYER_MAP = 85; ROUTE.pin = nil")
row.MockClick(row)
L.execute("C_SuperTrack.IsSuperTrackingAnything = function() return true end")
g.Fire("SUPER_TRACKING_CHANGED")   # the player picked a quest instead
L.execute("MSS_PLAYER_MAP = 75")
g.Fire("ZONE_CHANGED")
check("…but if the player chose another target meanwhile, the addon doesn't take it over", g.ROUTE.pin is None, g.ROUTE.pin)
# names that differ only in dashes, quotes and letter case still match
L.execute('''
MSS_ROUTE_ENTR[75] = { { journalInstanceID = 187, areaPoiID = 99, position = { x = 0.6, y = 0.4 }, name = "Душа Дракона" },
                       { journalInstanceID = 1490, areaPoiID = 98, position = { x = 0.2, y = 0.2 }, name = "Стратхольм - черный ход" } }
MSS_PLAYER_MAP = 75; ROUTE.pin = nil
''')
row.elem.instance = 9999
row.elem.placeName = "Стратхольм – Черный ход"
row.MockClick(row)
check("…an en dash, a hyphen and the letter case don't stop the match by name", g.ROUTE.pin == 98, g.ROUTE.pin)
before = len(g.CHAT)
g.SlashCmdList.MOUNTSHEETSYNC("route черный ход")
said = [str(g.CHAT[i]) for i in range(before + 1, len(g.CHAT) + 1)]
check("/mss route <name>: what the game gives about entrances, for «not found on the map»",
      any("route: " in t and "entrances on" in t for t in said) and any('entrance "Стратхольм - черный ход": journal 1490, map 75' in t for t in said), said)
# the zone's map has a link to the inner map (the cave's mouth): the pin goes there, not where the entrance lies inside
L.execute('''
MSS_PLAYER_MAP = 85; ROUTE.waypoint = nil; ROUTE.pin = nil
C_SuperTrack.IsSuperTrackingAnything = function() return false end
C_Map.GetMapLinksForMap = function(map) if map == 71 then return { { linkedUiMapID = 70, position = { x = 0.1, y = 0.1 } }, { linkedUiMapID = 75, position = { x = 0.66, y = 0.49 } } } end return {} end
''')
row.elem.instance = 187
row.MockClick(row)
check("…the pin stands at the cave's mouth on the zone's map when the game gives it", g.ROUTE.waypoint is not None and g.ROUTE.waypoint.map == 71
      and abs(g.ROUTE.waypoint.x - 0.66) < 1e-9 and abs(g.ROUTE.waypoint.y - 0.49) < 1e-9, g.ROUTE.waypoint and (g.ROUTE.waypoint.x, g.ROUTE.waypoint.y))
L.execute("MSS_PLAYER_MAP = 75; ROUTE.pin = nil")
n_menus = len(g.MENUS)
row.MockClick(row)
check("…already inside: straight to the entrance, no menu", len(g.MENUS) == n_menus and g.ROUTE.pin == 99, (len(g.MENUS), g.ROUTE.pin))
L.execute('''
local info = C_Map.GetMapInfo
C_Map.GetMapInfo = function(map)
  if map == 76 then return { mapID = 76, name = "Пещеры Времени", parentMapID = 71, mapType = 5 } end
  return info(map)
end
MSS_PLAYER_MAP = 76; ROUTE.pin = nil; ROUTE.waypoint = nil
''')
row.MockClick(row)
check("…on the other map of the same place (the Caverns of Time have two): inside too, not sent back to the cave's mouth", g.ROUTE.pin == 99 and g.ROUTE.waypoint is None, (g.ROUTE.pin, g.ROUTE.waypoint))
L.execute("MSS_PLAYER_MAP = 85; ROUTE.pin = nil; ROUTE.waypoint = nil")
row.MockClick(row)
L.execute("MSS_PLAYER_MAP = 76")
g.Fire("ZONE_CHANGED")
check("…clicked outside, then walked in on that other map: the way switches to the entrance", g.ROUTE.pin == 99, g.ROUTE.pin)
L.execute("MSS_PLAYER_MAP = 85; ROUTE.pin = nil; ROUTE.waypoint = nil")
row.MockClick(row)
L.execute("MSS_PLAYER_MAP = 75")
g.RunTimers()
check("…arrived by portal with no zone event: the timer switches the way to the entrance", g.ROUTE.pin == 99, g.ROUTE.pin)
g.RunTimers()
L.execute("MSS_PLAYER_MAP = 75")
row.elem.instance = 4242
row.elem.placeName = "Душа  Дракона!"
L.execute("ROUTE.pin = nil")
row.MockClick(row)
check("…a different number in the journal: found by name", g.ROUTE.pin == 99, g.ROUTE.pin)
# a world boss has no entrance: a pin where the game shows the boss
L.execute("""
function C_EncounterJournal.GetEncountersOnMap() return { { encounterID = 555, mapX = 0.3, mapY = 0.7 } } end
ROUTE.waypoint = nil""")
def kraulok(r):
    old = r.elem.encounter
    r.elem.encounter = 2210
    L.execute("ROUTE.waypoint = nil")
    r.MockClick(r)
    check("…a world boss with no map in the game's journal (Kraulok): a pin at the known point", g.ROUTE.waypoint is not None and g.ROUTE.waypoint.map == 864 and abs(g.ROUTE.waypoint.x - 0.44) < 1e-9, g.ROUTE.waypoint)
    r.elem.encounter = old
    rare_route(r)
def rare_route(r):
    # 3.0.5: a rare's row (kind rare) has its point in ns.RARE_SPOTS by mount ID — a pin, or its zone's map
    L.execute("""
    MOCK_WORLDMAP = nil
    WorldMapFrame = WorldMapFrame or CreateFrame("Frame", "WorldMapFrame")
    function OpenWorldMap(map) MOCK_WORLDMAP = map; WorldMapFrame:Show() end""")
    world, spot = r.elem.world, r.elem.spot
    spots = g.MSS_NS.RARE_SPOTS
    check("3.0.5: Entrances.lua gives every rare of the catalog a point (Ishak at Uldum)", spots is not None and spots[1314] is not None and spots[1314].map == 1527, spots and spots[1314])
    r.elem.world, r.elem.spot = None, spots[1314]
    L.execute("ROUTE.waypoint = nil")
    r.MockClick(r)
    check("3.0.5: Ctrl + left click on a rare with one spawn point: a pin there", g.ROUTE.waypoint is not None and g.ROUTE.waypoint.map == 1527
          and abs(g.ROUTE.waypoint.x - 0.7396) < 1e-9, g.ROUTE.waypoint)
    r.elem.spot = spots[2827]
    L.execute("ROUTE.waypoint = nil")
    r.MockClick(r)
    check("3.0.5: …a rare with several spawn points (any rare of Voidstorm): the zone's map opens, no pin", g.MOCK_WORLDMAP == 2405
          and g.ROUTE.waypoint is None and "открыта карта его зоны" in chat_all(), (g.MOCK_WORLDMAP, chat_all()[-200:]))
    w = g.MountSheetSyncFrame
    hidden = w is not None and not w._shown
    L.execute("WorldMapFrame:Hide()")
    check("3.0.5: …the window steps aside while the map is open and comes back when it closes", hidden and w._shown, hidden)
    r.elem.world, r.elem.spot = world, spot
world_row = [f for f in pool(ROW) if f.elem.world]
if world_row:
    world_row[0].MockClick(world_row[0])
    check("3.0.4: Ctrl + left click on a world boss: a pin where the game shows it", g.ROUTE.waypoint is not None and g.ROUTE.waypoint.x == 0.3 and "Поставлена метка" in chat_all(), g.ROUTE.waypoint)
    kraulok(world_row[0])
else:
    click_all(); g.RunTimers()
    world_row = [f for f in pool(ROW) if f.elem.world]
    world_row[0].MockClick(world_row[0])
    check("3.0.4: Ctrl + left click on a world boss: a pin where the game shows it", g.ROUTE.waypoint is not None and g.ROUTE.waypoint.x == 0.3 and "Поставлена метка" in chat_all(), g.ROUTE.waypoint)
    kraulok(world_row[0])
    eira_back = pool(CHAR)[1]
    eira_back.MockClick(eira_back); g.RunTimers()
g.MOCK_CTRL = False
L.execute("""
function EJ_GetEncounterInfo(id) if id == 691 then return "Ша", "d", 691, 1, "link", 322 end end
MOCK_ITEM_INSTANCE = MSS_NS.ItemInstance({ je = 691 })
EJ_GetEncounterInfo = nil""")
check("3.0.4: a world boss the addon's journal doesn't list: its raid comes from the game", g.MOCK_ITEM_INSTANCE == 322, g.MOCK_ITEM_INSTANCE)
L.execute("""
C_Map, C_EncounterJournal, C_SuperTrack, Enum, UiMapPoint = SAVED_MAP, SAVED_EJ, SAVED_ST, SAVED_ENUM, SAVED_POINT
MountSheetSyncDB.journal = SAVED_JOURNAL
EncounterJournal:Hide(); EncounterJournal = nil; EncounterJournal_OpenJournal = nil; MountJournal_SelectByMountID = nil
for _, c in ipairs(MountSheetSyncSheet.chars) do
  for _, i in ipairs(c.items) do i.je = nil end
end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
MSS_NS.OnChange()""")
g.RunTimers()

kill("Кто-то совсем другой", "Святилище Господства", "raid", 16)
check("odd boss name does not tick anything new", remaining().left == 23, remaining().left)
kill("Сильвана Ветрокрылая", "Святилище Господства", "raid", 16)
check("new kill refreshes the open tab and its title", tabs[0]._text == "Осталось (22)" and any("Сильвана" in t and "убит" in t for t in shown_rows()), tabs[0]._text)

# ---- broker tooltip, slash command
g.GameTooltip.lines = L.table()
obj.OnTooltipShow(g.GameTooltip)
tt = [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
check("tooltip: what is left this week", "Осталось на этой неделе: 22 из 35" in tt, tt)
g.SlashCmdList["MOUNTSHEETSYNC"]("left")
lines = chat_all().split("\n")
start = max(i for i, t in enumerate(lines) if "Осталось на этой неделе (Эйра): 22 из 35" in t)
printed = [t for t in lines[start + 1:] if t.startswith("   ")]
check("/mss left prints the summary and the 21 rows left, Девятка among them (ticked ones skipped)",
      len(printed) == 21 and not any("Тюремщик" in t or "Сильвана" in t for t in printed), (len(printed), printed[:3]))
g.SlashCmdList["MOUNTSHEETSYNC"]("help")
check("/mss help lists /mss left", "/mss left" in chat_all())

# ---- another character: only his rows and his kills
g.MOCK.name = "Элтара"; g.MOCK.guid = "Player-1602-0E1715"
r = remaining()
check("Элтара: 5 raid + 7 world left (+4 «Да»), Эйра' kills do not count", r.state == "ok" and r.name == "Элтара" and r.total == 18 and r.left == 14, (r.state, r.total, r.left))
g.MOCK.name = "Каэлия"; g.MOCK.guid = "Player-1602-0C0FFEE"
r = remaining()
check("«Каэлия» finds «Каэлия (Лок)»", r.state == "ok" and r.name == "Каэлия")
g.MOCK.name = "Тралл"; g.MOCK.guid = "Player-1602-0ABC"
r = remaining()
check("character without sheets: nochar", r.state == "nochar" and r.name == "Тралл")
win.Hide(win); win.Show(win)
empty = [x for x in regions("FontString") if x._font == "MSSFontDim" and under_window(x)][0]
check("window explains a missing character", empty._shown and "Персонажа «Тралл» нет в таблице" in str(empty._text) and tabs[0]._text == "Осталось", str(empty._text))

# ---- «Сброс недели»: known from the sheet (resetAt) or from the journal
g.MOCK.name = "Эйра"; g.MOCK.guid = "Player-1602-0ABCDEF1"
week_start = NOW + UNTIL_RESET - 7 * 86400
saved_generated = g.MountSheetSyncSheet.generated
g.MountSheetSyncSheet.resetAt = week_start + 600
win.Hide(win); win.Show(win)
r = remaining()
check("sheet says it was reset this week: no reminder", not r.notReset and not r.afterReset
      and not any("Сброс недели" in t for t in shown_rows()), [t for t in shown_rows() if "Сброс" in t])
g.MountSheetSyncSheet.resetAt = week_start - 2 * 86400
check("sheet was last reset before this week: reminder", remaining().notReset is True)
g.MountSheetSyncSheet.generated = NOW - 8 * 86400
check("list from last week, no reset: reminder (not «after reset»)", remaining().notReset is True and not remaining().afterReset)
g.MountSheetSyncSheet.generated = saved_generated
g.MountSheetSyncSheet.resetAt = None

before = remaining()
kill("Ультраксион", "Душа Дракона", "raid", 14)
check("kill of a row that is already «Да» in the sheet: not listed, nothing changes",
      remaining().left == before.left and "Ультраксион" not in done_bosses(), done_bosses())
L.execute("Advance(60)")
ns.ResetWeek()
r = remaining()
check("after «Сброс недели»: «Да» rows are back in the list at once", r.afterReset is True and not r.notReset and r.total == 35
      and len(r["items"]) == 36 and r.left == before.left + 4, (r.afterReset, r.total, len(r["items"]), r.left, before.left))
check("…a kill of this week before the reset stays ticked (the program re-marks it)", "Ультраксион" in done_bosses()
      and "Тюремщик" in done_bosses(), done_bosses())
win.Hide(win); win.Show(win)
rows = shown_rows()
check("…the window says the week was reset", rows[1] == "|cff8cff8cНеделя сброшена — в списке снова все строки, убитые отмечены галочкой.|r"
      and rows[0].startswith("|cff8c8c8cОсталось %d из 35" % (before.left + 4)), rows[:2])
check("…and the tab title counts them", tabs[0]._text == "Осталось (%d)" % (before.left + 4), tabs[0]._text)
other = L.table_from({"id": "R-other", "kind": "reset", "char": "Элтара", "charKey": "Player-1602-0E1715", "boss": "Сброс недели",
                      "time": NOW - 30 * 86400, "weekEnd": NOW - 23 * 86400})
L.globals().MountSheetSyncDB.kills[len(L.globals().MountSheetSyncDB.kills) + 1] = other
check("a reset from an older week in the journal changes nothing", remaining().afterReset is True)
_resets = [g.MountSheetSyncDB.kills[i].time for i in range(1, len(g.MountSheetSyncDB.kills) + 1) if g.MountSheetSyncDB.kills[i].kind == "reset"]
g.MountSheetSyncSheet.generated = max(_resets) + 30   # the program brought the list made after the reset
r = remaining()
check("new list from the sheet after the reset: «Да» rows count as done again", not r.afterReset and not r.notReset and len(r["items"]) == 31, (r.afterReset, len(r["items"])))
g.MountSheetSyncSheet.generated = saved_generated
for i in range(len(g.MountSheetSyncDB.kills), 0, -1):
    if g.MountSheetSyncDB.kills[i].kind == "reset":
        L.eval("table.remove")(g.MountSheetSyncDB.kills, i)
check("journal without resets: back to the reminder", remaining().notReset is True)

# ---- no list at all
sheet_table = g.MountSheetSyncSheet
g.MountSheetSyncSheet = None
win.Hide(win); win.Show(win)
check("no list yet: explained", remaining().state == "nodata" and "Списка пока нет" in str(empty._text) and empty._shown)
g.SlashCmdList["MOUNTSHEETSYNC"]("left")
check("/mss left without a list: explained, with the address of the program's site",
      "Списка «Осталось» пока нет" in chat_all().split("\n")[-2]
      and "Программы ещё нет? Она бесплатная: https://zlodyaga.github.io/" in chat_all().split("\n")[-1], chat_all()[-300:])
urls = [r for r in regions("EditBox") if r._text == "https://zlodyaga.github.io/"]
check("no list yet: the site address in a box to copy, under the text", len(urls) == 1 and urls[0]._shown
      and "Программы ещё нет" in str(empty._text), [(r._text, r._shown) for r in urls])
urls[0]._text = "что-то другое"
urls[0]._scripts.OnTextChanged(urls[0], True)
check("…the address cannot be changed", urls[0]._text == "https://zlodyaga.github.io/")
g.MountSheetSyncSheet = sheet_table
win.Hide(win); win.Show(win)
check("with a list: no address box", not [r for r in regions("EditBox") if r._text == "https://zlodyaga.github.io/" and r._shown])

# ---- text from the sheet is shown literally
item = None
r = remaining()
for i in range(1, len(r["items"]) + 1):
    if str(r["items"][i].item.boss) == "Девятка":
        item = r["items"][i].item
item.mount = "Конь|cffff0000красный"
check("«|» in a cell cannot inject colour codes", "Конь||cffff0000красный" in ns.FormatRemaining(L.table_from({"item": item, "done": False})))

# ---- new mount -> record for «Собрано?»
n = len(g.MountSheetSyncDB.kills)
week_count = ns.CountThisWeek()
left_before_mount = remaining().left
g.Fire("NEW_MOUNT_ADDED", 363)
k = dict(g.MountSheetSyncDB.kills[n + 1].items())
check("NEW_MOUNT_ADDED -> mount record", k["kind"] == "mount" and k["boss"] == "Синий протодракон" and k["mount"] == "Синий протодракон"
      and k["mountID"] == 363 and k["id"] == "C-Player-1602-0ABCDEF1-363" and k["char"] == "Эйра", k)
check("mount record: source text without colour codes", k["from"] == "Добыча: Скади Безжалостный / Подземелье: Вершина Утгард / Сложность: Героический", k.get("from"))
check("mount record has no weekEnd and does not count as a kill", "weekEnd" not in k and ns.CountThisWeek() == week_count)
check("chat says what will happen", "Новый маунт: Синий протодракон — «Собрано?»" in chat_all().split("\n")[-1])
g.Fire("NEW_MOUNT_ADDED", 363)
check("same mount twice -> one record", len(g.MountSheetSyncDB.kills) == n + 1)
g.Fire("NEW_MOUNT_ADDED", 99999)
g.Fire("NEW_MOUNT_ADDED", g.SECRET)
check("unknown or secret mount id: nothing, no error", len(g.MountSheetSyncDB.kills) == n + 1 and "ошибка" not in chat_all())
tabs[3].MockClick(tabs[3]); g.RunTimers()
check("journal shows the mount in purple", any(t.startswith("|cff8c8c8c") and "|cffc77dffНовый маунт: Синий протодракон|r" in t for t in shown_rows()))
check("mount record does not tick list rows", remaining().left == left_before_mount, (remaining().left, left_before_mount))
g.MountSheetSyncDB.quiet = True
g.Fire("NEW_MOUNT_ADDED", 1587)
check("quiet: recorded without a chat line", g.MountSheetSyncDB.kills[n + 2].kind == "mount" and "Смотритель Зерета" not in chat_all().split("\n")[-1])
g.MountSheetSyncDB.quiet = None
saved_journal = g.C_MountJournal
g.C_MountJournal = None
g.Fire("NEW_MOUNT_ADDED", 363)
check("no mount journal API: ignored quietly", "ошибка" not in chat_all())
g.C_MountJournal = saved_journal

# «не фармлю» from the «Осталось» tab: test_addon_plan_menu.py; speed: test_addon_speed.py (moved 16.11.2026)

check("no Lua errors reported in chat", "ошибка" not in chat_all())
failed = [nm for nm, ok in checks if not ok]
print("\n%d/%d checks passed" % (len(checks) - len(failed), len(checks)))
sys.exit(1 if failed else 0)
