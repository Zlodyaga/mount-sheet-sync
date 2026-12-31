"""Mount Sheet Sync 3.3.0: the mark of a condition stands before the name, and the line «Убито» of «Осталось» (31.12.2026).

    python3 test_addon_killed_line.py
"""
from addon_env import start

HELP = r"""
ns, db, UI, S = MSS_NS, MountSheetSyncDB, MSS_NS.UI, MSS_NS.UI.state
P = UI.private
function Plain(t) return (tostring(t or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
function Shown()   -- the rows on the screen, top to bottom
  local out = {}
  for _, b in ipairs(S.listBox._pool or {}) do if b._shown and rawget(b, "elem") then out[#out + 1] = b end end
  return out
end
function Find(text)   -- the button of the row that shows this boss, mount or line
  for _, b in ipairs(Shown()) do
    local v = b.elem.values or {}
    for _, key in ipairs({ "boss", "mount", "place" }) do if Plain(v[key]) == text then return b end end
  end
end
function Mark(b)   -- "orange", "grey" or "-": what stands between the icon and the name
  local f = b and rawget(b, "rule")
  if not f or not f._shown then return "-" end
  return f._text == "|cffff9a4d!|r" and "orange" or f._text == "|cff8c8c8c!|r" and "grey" or tostring(f._text)
end
function Open(char) if not (S.frame and S.frame:IsShown()) then UI.Toggle() end UI.SelectChar(char) UI.SelectTab(1) RunTimers() end
function Lines()   -- the grey lines of the sections: "Рейды - Убито: 2"; what cannot be had now has a test of its own (test_addon_closed.py)
  local out, kind = {}, nil
  for _, e in ipairs(P.RemainingView(ns.GetRemaining(), true).list) do
    if e.group then kind = Plain(e.text) elseif e.fold and not Plain(e.text):find("^Сейчас не добыть") then out[#out + 1] = kind .. " - " .. Plain(e.text) end
  end
  return table.concat(out, "; ")
end
"""

env = start()
check, parts = env.check, [env]
L = env.L
L.execute(HELP)


def fresh(**kw):
    e = start(**kw)
    parts.append(e)
    e.L.execute(HELP)
    return e.L


# ------------------------------------------------------------ the mark: in its own place, not at the end of the name
A = fresh(with_sheet=False)
A.execute("""
ns.BuildStandalone() ns.rev = ns.rev + 1
Open()
local cols = P.RemainingView(ns.GetRemaining(), true).cols
ROOM = cols.rule > 3 + 20 and cols.rule < cols[2].x and cols[2].key == "boss" and cols[2].x - (cols[1].x + cols[1].w) == 12
YOGG, ONY, ANZU = Mark(Find("Йогг-Сарон")), Mark(Find("Ониксия")), Mark(Find("Анзу"))
TEXT = Find("Йогг-Сарон").elem.values.boss
UI.SelectTab(3) RunTimers()
TRIES = Mark(Find("Голова Мимирона")) .. " " .. Mark(Find("Дракон Ониксии"))
UI.SelectTab(1) UI.SelectChar(P.ALL_CHARS) RunTimers()
GRID = Mark(Find("Йогг-Сарон")) .. " " .. Mark(Find("Ониксия"))
GRIDICON = Find("Ониксия").icon._texcoord
""")
check("«!» stands between the icon and the name, in a gap of its own", A.eval("ROOM") and A.eval("YOGG") == "orange", (A.eval("ROOM"), A.eval("YOGG")))
check("...the name itself has no mark any more: a long one is cut without losing it", "!" not in A.eval("TEXT"), A.eval("TEXT"))
check("...a boss without a condition has none", A.eval("ONY") == "-" and A.eval("ANZU") == "-", (A.eval("ONY"), A.eval("ANZU")))
check("...the same on «Попытки»", A.eval("TRIES") == "orange -", A.eval("TRIES"))
check("...and in «Все персонажи»", A.eval("GRID") == "orange -", A.eval("GRID"))
A.execute("""
Open()
local item for _, e in ipairs(ns.GetRemaining().items) do if e.item.id == 304 then item = e.item end end
ns.AddPlan(item, "row") RunTimers()
local fold for _, e in ipairs(P.RemainingView(ns.GetRemaining(), true).list) do if e.fold and Plain(e.text):find("^Не фармлю") then fold = fold or e end end
S.folds = { off_raid = true } S.foldRev = (S.foldRev or 0) + 1 UI.Refresh() RunTimers()
FOLDED = Mark(Find("Йогг-Сарон")) .. " " .. Mark(Find("Не фармлю: 1"))
STALE = 0
for _, b in ipairs(Shown()) do if Mark(b) ~= "-" and not b.elem.ruleTip then STALE = STALE + 1 end end
UI.SelectTab(6) for i = 1, 200 do RunTimers() end
PLAN, BAD = 0, 0
for _, b in ipairs(Shown()) do
  if b.elem.plan and b.elem.ruleTip then PLAN = PLAN + 1 end
  if (Mark(b) ~= "-") ~= (b.elem.plan == true and b.elem.ruleTip ~= nil) then BAD = BAD + 1 end
end
""")
check("a row nobody farms: the mark is grey, the line «Не фармлю» has none", A.eval("FOLDED") == "grey -", A.eval("FOLDED"))
check("a row of the list used again for another boss does not keep the mark", A.eval("STALE") == 0, A.eval("STALE"))
check("«План»: every stop with a condition has the mark, the others do not", A.eval("PLAN") > 0 and A.eval("BAD") == 0, (A.eval("PLAN"), A.eval("BAD")))

# ------------------------------------------------------------ «Убито»: off at first - everything as it was
L.execute("""
Open()
local function kill(boss, kind, diff)
  db.kills[#db.kills + 1] = { id = "x" .. #db.kills, char = "Эйра", charKey = ns.GetPlayer().key, kind = kind, boss = boss, difficultyID = diff, time = time() - 60, weekEnd = ns.WeekEnd() }
end
local n = {}
for _, e in ipairs(ns.GetRemaining().items) do
  local k = ns.GroupOf(e.item)
  if (k == "raid" or k == "world") and not e.item.sep and (n[k] or 0) < 1 then n[k] = (n[k] or 0) + 1 kill(e.item.boss, k == "raid" and "raid" or "world", k == "raid" and 16 or nil) _G["BOSS_" .. k] = Plain(ns.Shown(e.item, "boss")) end
end
ns.rev = ns.rev + 1 ns.OnChange() RunTimers()
LEFT, TOTAL, MARKED = ns.GetRemaining().left, ns.GetRemaining().total, #ns.GetRemaining().marked
OFF = Lines()
local last for _, b in ipairs(Shown()) do if Plain((b.elem.values or {}).boss) == BOSS_raid then last = b end end
ASWAS = last.elem.done == true and last.elem.icon == P.DONE_TEXTURE and Plain(last.elem.values.status) == "убит, ждёт таблицы"
""")
check("the setting is off at first: no line «Убито», a killed row stays at the end of its section", L.eval("OFF") == "" and L.eval("ASWAS") and L.eval("MARKED") == 5,
      (L.eval("OFF"), L.eval("ASWAS"), L.eval("MARKED")))
L.execute("""
db.showKilled = true UI.Refresh() RunTimers()
ON, LEFT2, TOTAL2 = Lines(), ns.GetRemaining().left, ns.GetRemaining().total
CLOSED = Find(BOSS_raid) == nil and Find("Алисразор") == nil
local line = Find("Убито: 6")
FOLDICON = line and line.elem.icon == P.Skin.ARROW_RIGHT
line:GetScript("OnClick")(line, "LeftButton") RunTimers()
local rows, status = {}, {}
for _, b in ipairs(Shown()) do
  local v = b.elem.values
  if v and v.status then rows[#rows + 1] = Plain(v.boss) status[Plain(v.boss)] = Plain(v.status) end
end
ROWS = table.concat(rows, ", ")
FRESH, KNOWN = status[BOSS_raid], status["Алисразор"]
local b = Find("Алисразор")
ICON = b.elem.icon ~= P.DONE_TEXTURE and b.elem.icon == ns.MountIcon(b.elem.mountID) and b.elem.dim == true
TIP = table.concat(b.elem.tip, " / ")
""")
check("on: one closed grey line in each section with someone killed - those the table has already marked too", L.eval("ON") == "Рейды - Убито: 6; Мировые боссы - Убито: 1", L.eval("ON"))
check("...the count of the week is the same", L.eval("LEFT") == L.eval("LEFT2") and L.eval("TOTAL") == L.eval("TOTAL2"), (L.eval("LEFT2"), L.eval("TOTAL2")))
check("...closed at first, an arrow like «Не фармлю»", L.eval("CLOSED") and L.eval("FOLDICON"), (L.eval("CLOSED"), L.eval("FOLDICON")))
check("...a click shows them: the fresh kill first, then the marked ones", L.eval("ROWS").startswith(L.eval("BOSS_raid")) and L.eval("ROWS").count(",") == 5 and "Н'Зот" in L.eval("ROWS"), L.eval("ROWS"))
check("...«убит, ждёт таблицы» only for what the table does not know yet", L.eval("FRESH") == "убит, ждёт таблицы" and L.eval("KNOWN") == "убит", (L.eval("FRESH"), L.eval("KNOWN")))
check("...pale, with the icon of the mount", L.eval("ICON"))
check("...the tooltip says when again", "снова" in L.eval("TIP"), L.eval("TIP"))
L.execute("""
db.hideKinds = { raid = true } ns.OnChange() RunTimers()
HIDDEN = Lines() db.hideKinds = nil
ns.OnChange() RunTimers()
UI.ToggleSettings()
local tick for _, r in ipairs(ALL_REGIONS) do if r._type == "CheckButton" and r.Text and r.Text._text == ns.L.set_show_killed then tick = r end end
TICK = tick and tick:GetChecked()
tick:MockClick(tick) RunTimers()
AFTER = Lines() .. "|" .. tostring(db.showKilled)
BACK = Find(BOSS_raid) ~= nil
UI.ToggleSettings()
""")
check("a hidden kind stays hidden with its killed ones", L.eval("HIDDEN") == "Мировые боссы - Убито: 1", L.eval("HIDDEN"))
check("the tick in the settings: ticked, off again - the window changes at once, nothing is kept", L.eval("TICK") and L.eval("AFTER") == "|nil" and L.eval("BACK"), (L.eval("TICK"), L.eval("AFTER"), L.eval("BACK")))

# ------------------------------------------------------------ without the program: the kills of the addon's own list
B = fresh(with_sheet=False)
B.execute("""
ns.BuildStandalone() ns.rev = ns.rev + 1 db.showKilled = true
local m for _, e in ipairs(ns.GetRemaining().items) do if ns.DungeonCycle(e.item) == "daily" then m = m or e.item end end
local ony for _, e in ipairs(ns.GetRemaining().items) do if e.item.id == 349 then ony = e.item end end
for i, x in ipairs({ m, ony }) do
  db.kills[#db.kills + 1] = { id = "d" .. i, char = "Эйра", charKey = ns.GetPlayer().key, kind = x == m and "party" or "raid", boss = x.boss, encounterID = x.e and x.e[1], journalEncounterID = x.je, difficultyID = x.d[1], instanceMapID = x.im, time = time() - 60, weekEnd = ns.WeekEnd() }
end
db.journal = { encounters = {}, instances = { { id = 760, map = ony.im, name = "Логово Ониксии" } } }
ns.rev = ns.rev + 1 Open()
ON = Lines()
S.folds = { killed_dungeon = true, killed_raid = true } S.foldRev = (S.foldRev or 0) + 1 UI.Refresh() RunTimers()
local lair = Find("Ониксия")
Enum = Enum or {} Enum.UIMapType = { Continent = 2 }
C_Map = { GetBestMapForUnit = function() return 85 end, GetPlayerMapPosition = function() end,
  GetMapInfo = function(id) return { mapID = id, mapType = 3, name = "Зона" .. id } end, GetMapChildrenInfo = function() return {} end }
IsControlKeyDown = function() return true end
local from = #CHAT
lair:GetScript("OnClick")(lair, "LeftButton") RunTimers()
IsControlKeyDown = function() return false end
WAY = tostring(lair.elem.route ~= nil) .. " " .. (#CHAT > from and Plain(CHAT[#CHAT]) or "-")
local b for _, x in ipairs(Shown()) do if x.elem.waiting then b = x end end
STATUS = b and Plain(b.elem.values.status)
Advance(3600) UI.Refresh() RunTimers()
b = nil for _, x in ipairs(Shown()) do if x.elem.waiting then b = x end end
LATER = b and Plain(b.elem.values.status)
""")
check("a dungeon of the day: in the same line, with the time left", B.eval("ON") == "Рейды - Убито: 1; Подземелья - Убито: 1" and B.eval("STATUS").startswith("снова через"), (B.eval("ON"), B.eval("STATUS")))
check("...the time goes on in the open line", str(B.eval("LATER")).startswith("снова через") and B.eval("LATER") != B.eval("STATUS"), (B.eval("STATUS"), B.eval("LATER")))
check("...Ctrl + click on a killed raid shows the way to its entrance: to help a friend", B.eval("WAY").startswith("true ") and "Ониксии" in B.eval("WAY"), B.eval("WAY"))

for e in parts:
    check("no errors", not e.L.guard.errors() and "ошибка:" not in e.chat(), (e.L.guard.errors(), e.chat()[-300:]))
env.finish()
