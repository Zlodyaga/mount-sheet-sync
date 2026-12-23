"""3.2.3: an update of the addon empties SheetData.lua, and "not farming" set in the companion's list was lost with it
(also in a new week when the window of differences had been put off). The marks are kept by the addon itself.

    python3 test_addon_notfarmed.py
"""
from addon_env import start

env = start(with_sheet=False)
L, check = env.L, env.check
L.execute("""
s, db = MSS_NS, MountSheetSyncDB
me = s.GetPlayer()
function find(rows, id)
  for _, row in ipairs(rows or {}) do if (row.item or row).id == id then return row end end
end
""")
L.execute("""
db.kills, db.notFarmed, db.farmAgain, db.week = {}, nil, nil, nil
db.standalone = nil
db.mode = "auto"
local rows = {}
for _, m in ipairs(s.CATALOG.items) do if m.kind=="raid" and m.id and not m.ach and #rows<4 then rows[#rows+1]=m end end
a1, a2, a3, a4 = rows[1], rows[2], rows[3], rows[4]
renamed = setmetatable({boss="Old name of the boss"}, {__index=a4})
mine = db.chars[me.name.."-"..me.realm]
mine.guid = mine.guid or me.key
list = {generated=time()-60, seen={}, mounts={}, chars={{name=me.name, keys={s.Norm(me.name)}, items={a3}, off={a1,a2,renamed}}}}
function farm() local r=s.GetRemaining() return (find(r.off,a1.id) and 1 or 0)..(find(r.off,a2.id) and 1 or 0)..(find(r.off,a3.id) and 1 or 0)..(find(r.off,a4.id) and 1 or 0) end
function login(sheet) MountSheetSyncSheet=sheet s.programSheet=nil s.StartMode() s.rev=s.rev+1 return farm() end
WITH = login(list)
GONE = login(nil)
""")
check("the companion's list, then an update wiped it: the marks are kept", L.eval("WITH=='1101' and GONE=='1101' and s.standalone"), (L.eval("WITH"), L.eval("GONE")))
L.execute("""
AGAIN = login(list)
s.AddPlan(a1,"row",true)
s.AddPlan(a3,"row",false)
s.rev=s.rev+1
PLAN = login(nil)
s.AddPlan(a3,"row",true)
OWN = farm()
SAME = login(nil)
db.standalone.active = true                       -- the window of differences put off
login(list)
list.generated = time()-9*86400
WEEK = login(list)
""")
check("a mark made in the game that the companion has not taken yet is on top of its list", L.eval("AGAIN=='1101' and PLAN=='0111'"), (L.eval("AGAIN"), L.eval("PLAN")))
check("without the companion a mark changes and stays after the next login", L.eval("OWN=='0101' and SAME=='0101'"), (L.eval("OWN"), L.eval("SAME")))
check("a new week with last week's list, the differences put off: nothing is lost", L.eval("WEEK=='0101' and s.standalone"), L.eval("WEEK"))
L.execute("""
db.standalone.off, db.standalone.offKept = {}, nil      -- lost by 3.2.2 already
db.kills = {}
db.notFarmed, db.farmAgain = nil, nil
HEALED = login(list)
""")
check("marks already lost come back from the companion's list, even an old one", L.eval("HEALED=='1101'"), L.eval("HEALED"))
L.execute("""
db.kills, db.notFarmed, db.farmAgain, db.standalone, db.week = {}, nil, nil, nil, nil
login(nil)                                        -- never had the companion
s.AddPlan(a3,"row",false)
db.kills = {}                                     -- "Clear log" ten days later
db.notFarmed = nil
list.generated = time()-60
FIRST = login(list)
SENT = 0
for _, rec in ipairs(db.kills) do if rec.kind=="plan" and rec.farm==false then SENT = SENT + 1 end end
login(list)
TWICE = 0
for _, rec in ipairs(db.kills) do if rec.kind=="plan" then TWICE = TWICE + 1 end end
""")
check("the log cleared, the companion installed later: the mark is sent to it, once", L.eval("FIRST:sub(3,3)=='1' and SENT==1 and TWICE==1"),
      (L.eval("FIRST"), L.eval("SENT"), L.eval("TWICE")))
env.finish()
