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
# the companion taken away and brought back (3.2.3)
L.execute("""
function sheet(off, seen, born)
  local set, items = {}, {}
  for _, m in ipairs(off) do set[m] = true end
  for _, m in ipairs({a1, a2, a3, a4}) do if not set[m] then items[#items+1] = m end end
  return {generated=time(), born=born, seen=seen or {}, mounts={}, chars={{name=me.name, keys={s.Norm(me.name)}, items=items, off=off}}}
end
function ids() local t = {} for _, r in ipairs(db.kills) do t[r.id] = true end return t end
function plans() local n = 0 for _, r in ipairs(db.kills) do if r.kind=="plan" then n = n + 1 end end return n end
function alone()
  db.kills, db.notFarmed, db.farmAgain, db.standalone, db.week = {}, nil, nil, nil, nil
  login(sheet({a1,a2,a4}))
  login(nil)
  s.AddPlan(a1,"row",true) s.AddPlan(a3,"row",false) s.rev=s.rev+1
  OWN = farm()
  Advance(600)
end
alone()
BACK = login(sheet({a1,a2,a4}))                   -- started while the game ran: it has not read the new marks yet
BACK2 = login(sheet({a1,a2,a4}))
Advance(60)
BACK3 = login(sheet({a2,a3,a4}, ids()))
Advance(60)
BACK4 = login(sheet({a2,a3,a4,a1}, ids()))        -- taken off in the table since: the table is right
""")
check("the companion comes back with a list older than the marks: the marks of the game are shown at once", L.eval("OWN=='0111' and BACK=='0111' and BACK2=='0111'"),
      (L.eval("OWN"), L.eval("BACK"), L.eval("BACK2")))
check("... and once it has taken them its list counts again", L.eval("BACK3=='0111' and BACK4=='1111' and plans()==2"), (L.eval("BACK3"), L.eval("BACK4"), L.eval("plans()")))
L.execute("""
alone()
local before = #CHAT
NEW = login(sheet({a3}, ids(), time()-60))        -- its data deleted, a new table: only the marks of the log are in there
LINES, SENT = #CHAT - before, plans()
NEW2 = login(sheet({a3}, ids(), time()-60))
Advance(60)
NEW3 = login(sheet({a2,a3,a4}, ids(), time()-120))
Advance(60)
CLEARED = login(sheet({}, ids(), time()-180))     -- everything ticked in the table by hand: not a new table
SENT2 = plans()
""")
check("a new table of the companion gets every mark from the addon, with one line in the chat", L.eval("NEW=='0111' and NEW2=='0111' and NEW3=='0111' and SENT==4 and LINES==1"),
      (L.eval("NEW"), L.eval("NEW2"), L.eval("NEW3"), L.eval("SENT"), L.eval("LINES")))
check("marks taken off in the same table by hand are not put back", L.eval("CLEARED=='0000' and SENT2==4"), (L.eval("CLEARED"), L.eval("SENT2")))
L.execute("""
alone()
local empty = sheet({a3}, ids(), time()-60)
empty.chars = {}                                  -- the character is not in the new table yet
login(empty)
Advance(60)
LATE = login(sheet({a3}, ids(), time()-120))
alone()
db.mode = "local"
ALONE = login(sheet({}, ids(), time()-60))        -- first seen while the addon goes on alone
db.mode = "auto"
THEN = login(sheet({}, ids(), time()-60))
""")
L.execute("""
alone()
empty = sheet({a3}, ids(), time()-60)
empty.chars = {}
login(empty)
Advance(60)
OTHER = login(sheet({}, ids(), time()-90*86400))  -- back to an older table before the character got into the new one
alone()
SHEET = login(sheet({a1,a4}))                     -- a2 ticked in the Google sheet meanwhile, a1 and a3 changed in the game
SHEET2 = plans()
""")
check("marks meant for a new table do not go to another one", L.eval("OTHER=='0000'"), L.eval("OTHER"))
check("a row changed only in the sheet stays as the sheet has it, only what was changed in the game goes there", L.eval("SHEET=='0011' and SHEET2==2"), (L.eval("SHEET"), L.eval("SHEET2")))
check("a character that gets into the new table later brings its marks then", L.eval("LATE=='0111'"), L.eval("LATE"))
check("a new table first seen in the mode without the companion does not empty the marks", L.eval("ALONE=='0111' and THEN=='0111'"), (L.eval("ALONE"), L.eval("THEN")))
env.finish()
