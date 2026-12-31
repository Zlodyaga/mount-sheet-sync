"""Mount Sheet Sync 3.3.0: what the third circle has found - every function read once more, and the lines no check has run (31.12.2026).

    python3 test_addon_each_file3.py
"""
import os

from addon_env import start

env = start(with_sheet=False)
check, parts = env.check, [env]
HERE = os.path.dirname(os.path.abspath(__file__))


def fresh(**kw):
    kw.setdefault("with_sheet", False)
    e = start(**kw)
    parts.append(e)
    return e.L


SAID = """
FROM = 0
function Said(key)   -- how many lines of the chat begin with these words
  local n = 0
  for i = FROM + 1, #CHAT do if tostring(CHAT[i]):find(MSS_NS.L[key]:match("^[^%%]+"), 1, true) then n = n + 1 end end
  return n
end
"""

# Runs.lua: the line at the entrance
L = fresh(before="MOCK.mounts[363] = nil")
L.execute(SAID + """
ns, db = MSS_NS, MountSheetSyncDB
db.journal = { instances = { { map = 631, id = 758 } }, encounters = { { id = 1106, i = 758, j = 1636 } } }
function In() MOCK.inst = { name = "ICC", type = "raid", max = 25, id = 631, diff = 6 } ns.RunsOnZone() end
function Out() MOCK.inst = { name = "Dalaran", type = "none", max = 0, id = 571, diff = 0 } ns.RunsOnZone() end
In() FIRST = Said("enter_note")
Advance(1500) In() ZONE = Said("enter_note")
Advance(1500) ns.RunsOnLogout() Advance(10) In() RELOAD = Said("enter_note")
Advance(1500) Out() Advance(500) In() BACK = Said("enter_note")
Advance(1500) Out() Advance(700) In() AGAIN = Said("enter_note")
""")
got = [L.eval(k) for k in ("FIRST", "ZONE", "RELOAD", "BACK", "AGAIN")]
check("the mounts are named at the door", got[0] == 1, got)
check("...not again at a border of zones or after a /reload, however long the player is inside", got[1:3] == [1, 1], got)
check("...nor when back within ten minutes; later - again", got[3:] == [1, 2], got)
got = L.execute("""
FROM = #CHAT db.enterSeen = { who = ns.GetPlayer().key, map = 631, diff = 6, t = time() - 60 } In()
local a = Said("enter_note")
db.enterSeen = { who = ns.GetPlayer().key, map = 631, diff = 6, t = time() - 6000 } In()
return a .. " " .. Said("enter_note")
""")
check("...what an older version has saved: its own time counts", got == "0 1", got)

# UI.lua: the last minute of a wait
got = L.execute("return ns.FormatDuration(30) .. '|' .. ns.FormatDuration(90) .. '|' .. ns.FormatDuration(0)")
check("less than a minute is one minute, not «0 min»", got == "1 мин|1 мин|0 мин", got)

# MountSheetSync.lua: a mark by hand while the character is not in the list
ALONE = SAID + """
ns, db = MSS_NS, MountSheetSyncDB
for _, c in ipairs(ns.RosterList()) do if c.name == MOCK.name then ns.SetListed(c.key, false) end end
"""
L = fresh()
L.execute(ALONE)
got = L.execute("""
local state = ns.GetRemaining().state
local a = ns.AddManual("Король-лич") local ok = Said("manual_nomatch")
local b = ns.AddManual("Кароль-лич")
local c = ns.AddManual("Король-лич")
return table.concat({ state, tostring(a), ok, tostring(b), Said("manual_nomatch"), tostring(c) }, " ")
""")
check("the character is not in the list: a typo is named, a known boss is not, its second mark is not needed", got == "nochar true 0 true 1 false", got)
L = fresh(before='MountSheetSyncDB = { mode = "program" }')
L.execute(SAID + """
ns, db = MSS_NS, MountSheetSyncDB
ns.SetLanguage("deDE")
""")
got = L.execute("""
local state = ns.GetRemaining().state
ns.AddManual("Sha des Zorns")
return state .. " " .. Said("manual_nomatch") .. " " .. db.kills[#db.kills].boss
""")
check("the program's mode without its list, a German window: the boss is known all the same", got == "nodata 0 Ша Злости", got)

for e in parts[1:]:
    env.checks[:0] = e.checks
env.finish()
