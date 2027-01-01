"""What a walk through the ordinary tabs found (3.2.3): namesakes, a second mark by hand, the end of the plan's time, the language."""
from addon_env import start
from window_helpers import Window

env = start(with_sheet=False)
L, g, check = env.L, env.g, env.check
L.execute(r"""
s, db = MSS_NS, MountSheetSyncDB
for i = 1, 20 do RunTimers() end
me = s.GetPlayer()
function attempts(boss) for _, m in ipairs(s.GetAttemptsList()) do if m.boss == boss then return m.n end end end
function said() return tostring(CHAT[#CHAT]) end
""")
ev = L.eval

# a second mark by hand
L.execute("""
BOSS = nil
for _, e in ipairs(s.GetRemaining().items) do if e.item.kind == "world" and not e.done then BOSS = e.item.boss break end end
N0, K0 = attempts(BOSS), #db.kills
s.AddManual(BOSS) N1, K1 = attempts(BOSS), #db.kills
SECOND = s.AddManual(BOSS) N2, K2, SAID = attempts(BOSS), #db.kills, said()
""")
check("a world boss marked by hand: one attempt", ev("N1 == N0 + 1 and K1 == K0 + 1"), (ev("N0"), ev("N1")))
check("marked again: said that it is marked, no second attempt", ev("N2 == N1 and K2 == K1 and not SECOND") and "уже отмечен" in ev("SAID"), ev("SAID"))
L.execute("s.AddManual('абвгд') SAID = said()")
check("a name that fits nothing: still said", "такого босса нет" in ev("SAID"), ev("SAID"))

# the same for a boss that is "not farmed": the list does not say "killed", the log does
L.execute("""
OFF = nil
local rows = {}
for _, e in ipairs(s.GetRemaining().items) do rows[e.item.boss] = (rows[e.item.boss] or 0) + 1 end
for _, e in ipairs(s.GetRemaining().items) do if e.item.kind == "raid" and not e.done and rows[e.item.boss] == 1 and not e.item.boss:find("Любой", 1, true) then OFF = e.item break end end
PLAN = s.AddPlan(OFF, "row", false) s.BuildStandalone()
local off = false for _, i in ipairs(s.GetRemaining().off or {}) do if i.boss == OFF.boss then off = true end end ISOFF = off
K0 = #db.kills FIRST = s.AddManual(OFF.boss) K1 = #db.kills SECOND = s.AddManual(OFF.boss) K2 = #db.kills
""")
check("a boss that is not farmed, marked twice: one attempt", ev("ISOFF and FIRST and K1 == K0 + 1 and K2 == K1 and not SECOND"), (ev("PLAN"), ev("ISOFF"), ev("K0"), ev("K1"), ev("K2")))

# namesakes: the short name in the sheet and the name with the realm
L.execute(r"""
local item = { kind = "world", boss = "Ша Злости", mount = "M", names = { s.Norm("Ша Злости") }, diff = "", d = {} }
local function ch(name, key) return { name = name, keys = { key }, items = { item }, off = {} } end
db.chars = { a = { name = "Мирна", realm = "Гордунни", guid = "G1", classFile = "MAGE" }, b = { name = "Мирна", realm = "Ревущий фьорд", guid = "G2", classFile = "DRUID" } }
db.chars.me = { name = me.name, realm = me.realm, guid = me.key, classFile = "ROGUE" }
db.kills = { { id = "x", kind = "world", boss = "Ша Злости", char = "Мирна", realm = "Ревущий фьорд", charKey = "G2", time = time() - 60, weekEnd = s.WeekEnd() } }
s.standalone = nil
function look(first)
  local mine = ch(me.name, s.Norm(me.name))
  local short, long = ch("Мирна", s.Norm("Мирна")), ch("Мирна-Ревущий фьорд", s.Norm("Мирна-Ревущий фьорд"))
  MountSheetSyncSheet = { version = 1, generated = time() - 3600, resetAt = time(), known = {}, mounts = {}, chars = first and { mine, short, long } or { long, short, mine } }
  s.rev = s.rev + 1
  local out = {}
  for _, c in ipairs(s.GetAllRemaining()) do if c.current then OWN = c.classFile end out[c.name] = c.who.key .. ":" .. tostring(c.r.left) .. ":" .. tostring(c.classFile) end
  return out["Мирна"] == "G1:1:MAGE" and out["Мирна-Ревущий фьорд"] == "G2:0:DRUID", tostring(out["Мирна"]) .. " / " .. tostring(out["Мирна-Ревущий фьорд"])
end
A, AT = look(true) B, BT = look(false)
""")
check("namesakes on two realms: each has its own kills, whoever comes first in the sheet", ev("A and B and OWN == 'ROGUE'"), (ev("AT"), ev("BT"), ev("OWN")))

# the plan: the end of its time and the language
second = start(with_sheet=False)
L, g = second.L, second.g
L.execute(r"""
s = MSS_NS
s.UI.Toggle() s.UI.SelectTab(6)
for i = 1, 200 do RunTimers() end
function texts() local t = {} for _, l in ipairs(s.UI.state.planView and s.UI.state.planView.list or {}) do t[#t + 1] = tostring(l.text or l[1] or "") end return table.concat(t, "|") end
s.GetDB().plan = { min = 30, finish = time() + 600 }
s.UI.StartPlan() for i = 1, 200 do RunTimers() end
V1, S1 = s.UI.state.planView, s.UI.state.planStamp
s.UI.PlanCheck() SAME = s.UI.state.planView == V1
MOCK.now = MOCK.now + 567
s.UI.PlanCheck() for i = 1, 200 do RunTimers() end
LAST = s.UI.state.planView.list[1].text
MOCK.now = MOCK.now + 33
s.UI.PlanCheck() for i = 1, 200 do RunTimers() end
OVER = s.UI.state.planView ~= V1 and #s.UI.state.planView.list == 2 and s.UI.state.planView.list[2].more == 10
V2 = s.UI.state.planView
s.SetLanguage("enUS") for i = 1, 200 do RunTimers() end
LANGUAGE = s.UI.state.planView ~= V2
""")
ev = L.eval
check("the end of the plan's time: «time is up» in the open window, not after it is opened again and not half a minute before",
      ev("SAME and OVER") and "Время вышло" not in ev("LAST"), (ev("SAME"), ev("OVER"), ev("LAST")))
check("another language: the open plan is made again in it", ev("LANGUAGE"))

# "the numbers differ" is open and the player goes on: a kill the sheet does not know, numbers set by hand
third = start(with_sheet=False)
L, g = third.L, third.g
ev = L.eval
L.execute(r"""
s, db = MSS_NS, MountSheetSyncDB
for i = 1, 20 do RunTimers() end
me = s.GetPlayer()
local world = {}
for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.kind == "world" and m.id then world[#world + 1] = m end end
A, B, C = world[1], world[2], world[3]
function row(m, n) local t = {} for k, v in pairs(m) do t[k] = v end t.n = n return t end
function kill(m, i) s.Journal.Add({ id = "w" .. i, kind = "world", char = me.name, charKey = me.key, time = time(), weekEnd = s.WeekEnd(), boss = m.boss, difficultyID = 0 }) end
db.standalone.attempts[A.id], db.standalone.attempts[B.id], db.standalone.attempts[C.id] = 1, 2, 5
sheet = { generated = time(), chars = {}, mounts = { row(A, 10), row(B, 20) }, seen = {}, known = s.CATALOG.known }
MountSheetSyncSheet = sheet
s.StartMode()
ASKED = not s.standalone and #s.differences
kill(C, 1)
s.SetAttempts(sheet.mounts[1], 25)
LEFT, WHO = #s.differences, s.differences[1] and s.differences[1].row.id == B.id
s.ResolveAll(false)
db.mode = "local" s.StartMode()
NC, NA, NB = db.standalone.attempts[C.id], db.standalone.attempts[A.id], db.standalone.attempts[B.id]
""")
check("two numbers differ: asked", ev("ASKED") == 2, ev("ASKED"))
check("a kill of a boss the sheet does not have is not lost on the way back", ev("NC") == 6, ev("NC"))
check("a number set meanwhile is the answer for its mount, the other question stays", ev("LEFT == 1 and WHO and NA == 25 and NB == 20"),
      (ev("LEFT"), ev("NA"), ev("NB")))

# a character forgotten while the window is open; the key held before the mouse came; an invitation the game refuses
fourth = start(with_sheet=False)
L, g = fourth.L, fourth.g
ev = L.eval
w = Window(fourth)
n = len(w.char_rows())
L.execute("SlashCmdList.MOUNTSHEETSYNC('forget Элтара') for i = 1, 5 do RunTimers() end")
check("/mss forget: gone from the open window at once", len(w.char_rows()) < n and not any("Элтара" in r[0] for r in w.char_rows()), (n, w.char_rows()))
L.execute("DOWN = true IsAltKeyDown = function() return DOWN end GameTooltip.AddLine = function(_, t) LINES = LINES + 1 end LINES = 0")


def lines(run):
    L.execute("LINES = 0")
    run()
    return ev("LINES")


for row in [f for f in w.pool(22) if f.elem.tip is not None and f.elem.entry is not None]:   # a row with more to tell
    row.IsMouseOver = lambda *_: True
    L.execute("DOWN = false")
    short = lines(lambda: row._scripts.OnEnter(row))
    row._scripts.OnLeave(row)
    row._scripts.OnEvent = None
    L.execute("DOWN = true")
    full = lines(lambda: row._scripts.OnEnter(row))
    if full > short:
        break
L.execute("DOWN = false")
handler = row._scripts.OnEvent
folded = lines(lambda: handler(row, "MODIFIER_STATE_CHANGED")) if handler is not None else None
check("Alt held before the mouse came, then released: the tooltip folds", full > short == folded, (full, short, folded))
env.finish()
