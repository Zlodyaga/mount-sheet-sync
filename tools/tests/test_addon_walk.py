"""What a walk through the ordinary tabs found (3.2.3): namesakes, a second mark by hand, the end of the plan's time, the language."""
from addon_env import start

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
OVER = s.UI.state.planView ~= V1 and #s.UI.state.planView.list == 1
V2 = s.UI.state.planView
s.SetLanguage("enUS") for i = 1, 200 do RunTimers() end
LANGUAGE = s.UI.state.planView ~= V2
""")
ev = L.eval
check("the plan's last minute: «time is up» in the open window, not after it is opened again", ev("SAME and OVER"), (ev("SAME"), ev("OVER")))
check("another language: the open plan is made again in it", ev("LANGUAGE"))
env.finish()
