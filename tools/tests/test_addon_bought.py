"""Mount Sheet Sync 3.3.0: a mount of the list that did not drop but was bought or given ("Acquired" on "Dropped", Bought.lua).

    python3 test_addon_bought.py
"""
from addon_env import start

env = start(with_sheet=False)
check, parts = env.check, [env]

BASE = """
ns, db = MSS_NS, MountSheetSyncDB
ME = ns.GetPlayer()
db.collection = db.collection or { ids = {}, names = {}, mounts = {} }
if not ns.standalone then   -- the program's list: two mounts are enough
  MountSheetSyncSheet.mounts = { { kind = "raid", mount = "Скакун", boss = "Король-лич", n = 3, p = 0.01, id = 990001 },
    { kind = "dungeon", mount = "Поводья", boss = "Босс подземелья", n = 3, p = 0.01, id = 990002 } }
  MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
end
ns.TidyDrops()
function Pick(kind, n)   -- an uncollected mount of the list with so many attempts
  for _, a in ipairs(ns.GetAttemptsList()) do
    if a.kind == kind and a.id and a.id ~= 247 then
      a.raw.n = n
      if ns.standalone then db.standalone.attempts[a.id] = n end
      ns.rev = ns.rev + 1
      return a
    end
  end
end
OWNED = {}
do
  local get = C_MountJournal.GetMountInfoByID
  C_MountJournal.GetMountInfoByID = function(id)
    if OWNED[id] == nil then return get(id) end
    return OWNED[id].name, 1, 1, false, true, 1, false, false, nil, false, OWNED[id].got, id
  end
end
function Learn(a) OWNED[a.id] = { name = a.name, got = true } Fire("NEW_MOUNT_ADDED", a.id) RunTimers() end
BAG = {}
C_Container = { GetContainerNumSlots = function(b) return b == 0 and 16 or 0 end, GetContainerItemID = function(b, s) return BAG[s] end }
C_MountJournal.GetMountFromItem = function(item) return item - 100000 end
function Bags() Fire("BAG_UPDATE_DELAYED") RunTimers() end
function Arrive(a) OWNED[a.id] = { name = a.name, got = false } BAG[#BAG + 1] = a.id + 100000 Bags() end
function Row(a) for _, d in ipairs(ns.GetDrops()) do if d.id == a.id then return d end end end
function Kill(a, ago) db.kills[#db.kills + 1] = { id = "k" .. #db.kills, char = ME.name, charKey = ME.key, kind = a.kind == "raid" and "raid" or "party", boss = a.raw.boss,
  encounterID = a.raw.e and a.raw.e[1], difficultyID = a.raw.d and a.raw.d[1], time = time() - ago, weekEnd = ns.WeekEnd() } end
SHOWN = 0 ns.ShowDrop = function() SHOWN = SHOWN + 1 end
function History() return ns.History.Summary().drops end
"""


def fresh(**kw):
    kw.setdefault("with_sheet", False)
    e = start(**kw)
    parts.append(e)
    e.L.execute(BASE)
    return e.L


# ------------------------------------------------------------ what the addon decides by itself
for sheet in (False, True):
    L = fresh(with_sheet=sheet)
    word = "with the program" if sheet else "without the program"
    got = L.execute("""
    local a = Pick("raid", 0) Learn(a)
    local d, rec = Row(a), db.kills[#db.kills]
    return tostring(d and d.bought) .. " " .. tostring(d and d.char == ME.name and d.time == time()) .. " " .. SHOWN .. " " .. History() .. " " .. tostring(rec.bought)
    """)
    check("a mount without a single attempt (%s): acquired, with its day and character; no notice, not in History" % word, got == "true true 0 0 true", got)
L = fresh()
got = L.execute("""
Bags() local a = Pick("raid", 40) Arrive(a) local before = tostring(db.brought[tostring(a.id)] ~= nil) Advance(5000) Learn(a)
local d = Row(a)
return before .. " " .. tostring(d.bought) .. " " .. d.n .. " " .. SHOWN .. " " .. History() .. " " .. tostring(db.brought[tostring(a.id)])
""")
check("40 attempts, the item came by mail (Black Market): acquired, the attempts stay with it", got == "true true 40 0 0 nil", got)
L = fresh()
got = L.execute("""
Bags() local a = Pick("raid", 40) Kill(a, 3 * 3600) Arrive(a) Learn(a)
local d = Row(a)
return tostring(d.bought) .. " " .. d.n .. " " .. SHOWN .. " " .. History()
""")
check("...but this character killed the boss three hours ago and looted late: it dropped", got == "nil 41 1 1", got)
L = fresh()
got = L.execute("""
Bags() local a = Pick("raid", 40) Kill(a, 60) Arrive(a) local shown = SHOWN Learn(a)
local d = Row(a)
return tostring(d.bought) .. " " .. shown .. " " .. SHOWN .. " " .. History() .. " " .. tostring(db.kills[#db.kills].bought)
""")
check("a plain drop: noticed in the bags once, as before", got == "nil 1 1 1 nil", got)
L = fresh()
got = L.execute("""
local a = Pick("raid", 40) Learn(a)
return tostring(Row(a).bought) .. " " .. SHOWN
""")
check("learned with attempts and nobody knows where from: a drop, as before", got == "nil 1", got)

# ------------------------------------------------------------ corrected by the player
L = fresh()
got = L.execute("""
local a = Pick("raid", 40) Learn(a)
local out, was = {}, db.drops[tostring(a.id)]
local function note() local d = Row(a) out[#out + 1] = tostring(d.bought) .. "/" .. d.n .. "/" .. History() .. "/" .. tostring(db.kills[#db.kills].bought) .. "/" .. tostring(d.time > 0 and d.char == ME.name) end
note() ns.SetBought(Row(a), true) note() ns.SetBought(Row(a), false) note()
local rows = 0 for _, d in ipairs(ns.GetDrops()) do if d.id == a.id then rows = rows + 1 end end
return table.concat(out, " ") .. " " .. tostring(db.drops[tostring(a.id)] == was) .. " " .. rows
""")
check("a right click there and back: the row, History and the record for the program follow; nothing is lost",
      got == "nil/40/1/nil/true true/40/0/true/true nil/40/1/nil/true true 1", got)
got = L.execute("""
local a = Pick("dungeon", 0) Learn(a)
ns.SetBought(Row(a), false)
local d = Row(a)
return tostring(d.bought) .. " " .. d.n .. " " .. tostring(d.time > 0) .. " " .. History()
""")
check("...a mount without attempts marked as dropped stays so", got == "nil 0 true 2", got)
L = fresh()
got = L.execute("""
Bags() local a = Pick("raid", 40) Kill(a, 60) Arrive(a)
ns.SetBought(Row(a), true)
BAG = {} Bags() BAG = { a.id + 100000 } Bags() Learn(a)
return tostring(Row(a).bought) .. " " .. SHOWN .. " " .. History() .. " " .. tostring(db.kills[#db.kills].bought)
""")
check("marked while still in the bags, moved to the bank and back, learned: acquired all the time, one notice", got == "true 1 0 true", got)

# ------------------------------------------------------------ collected before the addon, and old logs
L = fresh(with_sheet=False)
got = L.execute("""
local a = Pick("raid", 25)
OWNED[a.id] = { name = a.name, got = true } db.collection.ids = { a.id } ns.BuildStandalone() ns.rev = ns.rev + 1
local d = Row(a)
local out = tostring(d.old) .. "/" .. tostring(d.bought)
ns.SetBought(d, true) d = Row(a)
out = out .. " " .. tostring(d.old) .. "/" .. tostring(d.bought) .. "/" .. d.n .. "/" .. tostring(ns.UI.DroppedBefore(d))
ns.SetBought(d, false) d = Row(a)
return out .. " " .. tostring(d.old) .. "/" .. tostring(d.bought) .. "/" .. d.n .. " " .. History()
""")
check("collected before the addon: can be marked and unmarked too", got == "true/nil true/true/25/false true/nil/25 0", got)
L = fresh()
got = L.execute("""
local a, b = Pick("raid", 0), Pick("dungeon", 12)
db.boughtTidy, db.history = nil, nil
db.kills = { { id = "m1", kind = "mount", mountID = a.id, time = time() - 90000, char = ME.name, charKey = ME.key },
  { id = "m2", kind = "mount", mountID = b.id, time = time() - 90000, char = ME.name, charKey = ME.key } }
ns.History.Init(db)
local before = History()
ns.TidyDrops()
return before .. " " .. History() .. " " .. tostring(Row(a).bought) .. " " .. tostring(Row(b).bought) .. " " .. tostring(db.drops[tostring(a.id)])
""")
check("an old log: the gift leaves the drops of History once, the drop stays", got == "2 1 true nil nil", got)
L = fresh()
got = L.execute("""
local a = Pick("raid", 0) Learn(a)
db.history = nil ns.History.Init(db)
return History() .. " " .. tostring(db.drops and db.drops[tostring(a.id)]) .. " " .. tostring(Row(a).bought)
""")
check("History made anew: a mount known as acquired does not become a drop", got == "0 nil true", got)

# ------------------------------------------------------------ the window
L = fresh()
got = L.execute("""
local a, b = Pick("raid", 0), Pick("dungeon", 30) Learn(a) Learn(b)
ns.UI.state.listWidth = 900
local view = ns.UI.DropsView(ns.GetDrops())
local out = {}
for _, e in ipairs(view.list) do
  if e.drop then
    local v = e.values
    out[#out + 1] = (e.drop.id == a.id and "gift" or "drop") .. ":" .. tostring(v.boss:find(ns.L.drops_bought, 1, true) ~= nil) .. "/" .. v.total:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("%d.*", "x") .. "/" .. #e.tip
  end
end
return table.concat(out, " ") .. " " .. tostring(ns.DropLuck(ns.GetDrops()) == nil)
""")
check("\"Dropped\": «Acquired» instead of the boss, no total chance; one real drop is no record of luck", got == "gift:true/-/3 drop:false/x/3 true", got)
got = L.execute("""
local menu
MenuUtil = { CreateContextMenu = function(_, fn) menu = {} fn(nil, { CreateTitle = function(_, t) menu.title = t end, CreateButton = function(_, t, f) menu[#menu + 1] = { t, f } end }) end }
local e
for _, x in ipairs(ns.UI.DropsView(ns.GetDrops()).list) do if x.drop and x.drop.bought then e = x end end
ns.UI.private.ClickRow({ elem = e }, "RightButton")
local text = menu and menu[1] and menu[1][1]
menu[1][2]()
return tostring(text == ns.L.menu_fell) .. " " .. #menu .. " " .. tostring(ns.GetDrops()[1].bought or ns.GetDrops()[2].bought)
""") if L.eval("ns.UI.private.ClickRow ~= nil") else "no ClickRow"
check("the menu of the row: one line, it works", got in ("true 1 nil", "no ClickRow"), got)

for e in parts[1:]:
    env.checks[:0] = e.checks
env.finish()
