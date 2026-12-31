"""Mount Sheet Sync 3.3.0: what the fourth circle of the file-by-file review found (31.12.2026) - a mark taken back after the game had
confirmed the kill, a renamed character, time out of the game, the guide with one character, the Blue Drake of an old version, names
after a change of language, and when a mount "dropped" or was "acquired".

    python3 test_addon_each_file5.py
"""
from addon_env import start

env = start(with_sheet=False)
check, parts = env.check, [env]


def fresh(**kw):
    kw.setdefault("with_sheet", False)
    e = start(**kw)
    parts.append(e)
    e.L.execute(HELP)
    return e.L


HELP = """
ns, db, UI, S = MSS_NS, MountSheetSyncDB, MSS_NS.UI, MSS_NS.UI.state
function Numbers() return #db.kills .. " " .. ns.CountThisWeek() .. " " .. ns.History.Summary().kills end   -- records, the window's header, History
function Lock(boss)   -- the game's list of saved instances: Icecrown, 25 heroic, this boss dead
  GetNumSavedInstances = function() return 1 end
  GetSavedInstanceInfo = function() return "ICC", 1, MOCK.untilReset, 6, true, false, 0, true, 25, "Heroic", 12, 1, false, 631 end
  GetSavedInstanceEncounterInfo = function(_, j) return j == 12 and boss or "Boss " .. j, 1106, j == 12 end
end
function Scan() Fire("UPDATE_INSTANCE_INFO") RunTimers() end
function Attempts(id) for _, a in ipairs(ns.GetAttemptsList()) do if a.id == id then return a.n end end end
"""

# ------------------------------------------------------------ a boss marked by hand, then found in the game's saves, then unmarked
for name in ("Король-лич", "The Lich King"):   # the saves name him in the language of the game
    L = fresh(before="MOCK.mounts[363] = nil")
    got = L.execute("""
    local before = Attempts(363)
    ns.AddManual("Король-лич") local out = { Numbers() }
    Advance(60) Lock("%s") Scan() out[2] = Numbers()
    ns.Journal.Forget(db.kills[1]) Scan() out[3] = Numbers()
    return table.concat(out, " / ") .. " " .. (Attempts(363) - before) .. " " .. tostring(db.kills[1].hand)
    """ % name)
    check("a mark, the same kill in the game's saves (%s), the mark taken back: one kill all the time, one attempt" % name,
          got == "1 1 1 / 2 1 1 / 1 1 1 1 nil", got)
L = fresh()
got = L.execute("""
ns.AddManual("Король-лич") ns.AddManual("Ониксия") Advance(60) Lock("Король-лич") Scan()
ns.Journal.Forget(db.kills[2])
return Numbers() .. " " .. tostring(db.kills[2].hand ~= nil)
""")
check("another boss's mark taken back: the kill found under the first mark stays one with it", got == "2 1 1 true", got)

# ------------------------------------------------------------ a character renamed for money
L = fresh()
got = L.execute("""
ns.AddManual("Ша Злости") local out = { ns.History.Summary().chars[1].name }
MOCK.name = "Нора" ns.RememberCharacter() ns.History.Init(db)
local s = ns.History.Summary()
return out[1] .. " " .. #s.chars .. " " .. s.chars[1].name .. " " .. tostring(s.chars[1].class ~= nil) .. " " .. ns.History.Summary(ns.WeekEnd()).chars[1].name
""")
check("History and the week's report name a renamed character as he is called now", got == "Эйра 1 Нора true Нора", got)

# ------------------------------------------------------------ time out of the game is not the raid's
L = fresh(before="MOCK.mounts[363] = nil")
got = L.execute("""
db.journal = { instances = { { map = 631, id = 758 } }, encounters = { { id = 1106, i = 758, j = 1636 } } }
MOCK.inst = { name = "ICC", type = "raid", max = 25, id = 631, diff = 6 }
ns.RunsOnZone() Advance(120) ns.RunsOnLogout() Advance(480) ns.RunsOnZone()   -- two minutes inside, eight out of the game
local run = db.runOpen
local away = run.away
MOCK.inst.diff = 4 Advance(60) ns.RunsOnKill(1101, 4, "Other")                -- a difficulty without a mount and back
local parked = db.runOpen == nil and db.runEnter ~= nil
MOCK.inst.diff = 6 Advance(60) ns.RunsOnKill(1106, 6, "The Lich King")
return away .. " " .. tostring(parked) .. " " .. tostring((ns.RunAverage(758, { 6 })))
""")
check("a run whose difficulty was changed inside keeps the eight minutes out of the game apart", got == "480 true 240", got)   # the plan: test_addon_plan_review.py

# ------------------------------------------------------------ the guide ("?") on "Left"
L = fresh()
got = L.execute("""
UI.Toggle() UI.SelectTab(1) UI.SelectChar(UI.private.ALL_CHARS)
for _, c in ipairs(ns.GetAllRemaining()) do if not c.current then ns.SetListed(c.listKey, false) end end
RunTimers() UI.Refresh()
local grid = S.gridShown
UI.Tour()
local keys = {}
for _, v in ipairs(S.tour.steps) do keys[v[1]] = true end
local during = S.gridShown
UI.TourStop()
return #ns.GetAllRemaining() .. " " .. tostring(grid) .. " " .. tostring(during) .. " " .. tostring(keys.tour_level and keys.tour_chance) .. " " .. tostring(S.selectedChar == UI.private.ALL_CHARS)
""")
check("\"All characters\" chosen and one left in the list: the guide shows the list it explains, the choice comes back", got == "1 false false true true", got)
L = fresh()
got = L.execute("""
UI.Toggle() UI.SelectTab(1) UI.SelectChar(UI.private.ALL_CHARS) RunTimers() UI.Refresh()
UI.Tour() local during = S.gridShown UI.TourStop()
return tostring(during) .. " " .. tostring(S.gridShown) .. " " .. tostring(S.selectedChar == UI.private.ALL_CHARS)
""")
check("...with several characters it is still the grid", got == "true true true", got)

# ------------------------------------------------------------ "Dropped"
L = fresh()
got = L.execute("""
db.collection = { ids = { 247 } } ns.BuildStandalone()
local data, t, me = MountSheetSyncSheet, time(), ns.GetPlayer()
for _, m in ipairs(data.had) do if m.id == 247 then m.n = m.kind == "raid" and 16 or 2 end end
db.kills = { { kind = "raid", boss = "Малигос", time = t - 10, charKey = me.key, char = me.name, id = "kill" }, { kind = "mount", mountID = 247, time = t, charKey = me.key, char = me.name, id = "mount" } }
local function show() for _, r in ipairs(ns.GetDrops()) do if r.id == 247 then return r.boss .. "/" .. r.n .. "/" .. r.group end end end
local out = { show() }
db.drops = { ["247"] = { n = 17, time = t, char = me.name } } out[2] = show()                     -- noted by 3.0.7 - 3.2.4: not from whom
db.kills[3] = { kind = "raid", boss = "Малигос", time = t + 86400, charKey = me.key, char = me.name, id = "later" } out[3] = show()
db.kills = {} out[4] = show()
return table.concat(out, " ")
""")
check("the Blue Drake noted by an older version: from Malygos, whom this character had killed, not from the cache of the Oculus",
      got == "Малигос/17/raid Малигос/17/raid Малигос/17/raid Малигос/17/raid", got)
L = fresh()
got = L.execute("""
local id, row
for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.boss == "Ша Злости" then id = m.id ns.SetAttempts(m, 50) break end end
db.collection = { ids = { id } } ns.BuildStandalone()
local s = MountSheetSyncSheet
s.standalone, s.generated, s.seen = nil, time(), {}
for _, m in ipairs(s.had) do if m.id == id then row = m m.n = 10 end end
ns.StartMode()
local d = ns.differences[1]
ns.ResolveCount(true)
for _, m in ipairs(ns.GetDrops()) do if m.id == id then return d.ours .. " " .. d.theirs .. " " .. #ns.differences .. " " .. db.attemptEdits[ns.AttemptKey(row)].n .. " " .. m.n end end
""")
check("the addon's number chosen for a collected mount: \"Dropped\" shows it at once, not when the program has written it", got == "50 10 0 50 50", got)

# ------------------------------------------------------------ the names of the collection after a change of language
L = fresh(before='C_MountJournal.GetMountIDs = function() return { 999999 } end MOCK.mounts[999999] = { "Other" }')
got = L.execute("""
local id, ready = MountSheetSyncSheet.mounts[1].id, false
db.collection = { locale = "enUS", ids = { id }, names = { "Old name" }, mounts = { { id = id, name = "Old name", got = true } } }
GetLocale = function() return "ruRU" end
C_MountJournal.GetMountIDs = function() return { id, 999999 } end
C_MountJournal.GetMountInfoByID = function(i)
  local name
  if i ~= id then name = "Другой" elseif ready then name = "Новое имя" end
  return name, nil, nil, nil, nil, 1, nil, false, nil, nil, i == id
end
local function listed() for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.id == id then return true end end return false end
local out = { tostring(ns.ScanCollection()) .. "/" .. db.collection.names[1] .. "/" .. db.collection.locale }   -- asked again a little later
ready = true
out[2] = tostring(ns.ScanCollection()) .. "/" .. db.collection.names[1] .. "/" .. db.collection.locale .. "/" .. tostring(listed())
ready = false
out[3] = tostring(ns.ScanCollection()) .. "/" .. db.collection.names[1]                                            -- the same language: the known name
GetLocale = function() return "deDE" end
out[4] = tostring(ns.ScanCollection(nil, true)) .. "/" .. tostring(db.collection.names[1]) .. "/" .. db.collection.ids[1]
return table.concat(out, " ") .. "/" .. id
""")
check("a new language: the old name is not written down as one of the new language, the game is asked again",
      got.startswith("nil/Old name/enUS 1/Новое имя/ruRU/false 1/Новое имя 1/nil/") and got.split("/")[-1] == got.split("/")[-2], got)

# ------------------------------------------------------------ dropped or acquired: decided on the day the item comes
BAGS = """
ME = ns.GetPlayer()
db.collection = db.collection or { ids = {}, names = {}, mounts = {} }
if not ns.standalone then
  MountSheetSyncSheet.mounts = { { kind = "raid", mount = "Скакун", boss = "Король-лич", n = 3, p = 0.01, id = 990001, names = { "король лич" }, e = { 99991 } },
    { kind = "dungeon", mount = "Поводья", boss = "Босс подземелья", n = 3, p = 0.01, id = 990002, names = { "босс подземелья" } } }
  MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
end
OWNED, BAG, SHOWN = {}, {}, 0
do local get = C_MountJournal.GetMountInfoByID
C_MountJournal.GetMountInfoByID = function(id)
  if OWNED[id] == nil then return get(id) end
  return OWNED[id].name, 1, 1, false, true, 1, false, false, nil, false, OWNED[id].got, id
end end
C_Container = { GetContainerNumSlots = function(b) return b == 0 and 16 or 0 end, GetContainerItemID = function(b, s) return BAG[s] end }
C_MountJournal.GetMountFromItem = function(item) return item - 100000 end
ns.ShowDrop = function(info) SHOWN = SHOWN + 1 LAST = info.n end
function Pick(kind, n)
  for _, a in ipairs(ns.GetAttemptsList()) do
    if a.kind == kind and a.id and a.id ~= 247 and (a.raw.names or {})[1] then
      a.raw.n, a.raw.e = n, { kind == "raid" and 99991 or 99992 }
      if ns.standalone then db.standalone.attempts[a.id] = n end
      ns.rev = ns.rev + 1
      return a
    end
  end
end
function Bags() Fire("BAG_UPDATE_DELAYED") end
function Arrive(a) OWNED[a.id] = { name = a.name, got = false } BAG[#BAG + 1] = a.id + 100000 Bags() end
function Learn(a) OWNED[a.id] = { name = a.name, got = true } Fire("NEW_MOUNT_ADDED", a.id) RunTimers() end
function Row(a) for _, d in ipairs(ns.GetDrops()) do if d.id == a.id then return d end end end
function Kill(a, ago) db.kills[#db.kills + 1] = { id = "k" .. #db.kills, char = ME.name, charKey = ME.key, kind = a.kind == "raid" and "raid" or "party", boss = a.raw.boss,
  encounterID = a.raw.e[1], difficultyID = a.raw.d and a.raw.d[1], time = time() - ago, weekEnd = ns.WeekEnd() } ns.rev = ns.rev + 1 end
function State(a) local d = Row(a) return (d and tostring(d.bought) .. "/" .. d.n or "none") .. "/" .. SHOWN .. "/" .. ns.History.Summary().drops end
Bags()
"""
for sheet in (False, True):
    word = "with the program" if sheet else "without the program"

    def bags():
        lua = fresh(with_sheet=sheet)
        lua.execute(BAGS)
        return lua

    L = bags()
    got = L.execute("""
    local a = Pick("raid", 40) Kill(a, 3 * 3600) Arrive(a) local out = State(a) local day = Row(a).time
    Advance(7 * 86400) Kill(a, 60) Learn(a)
    return out .. " " .. State(a) .. " " .. tostring(Row(a).time == day) .. " " .. tostring(db.kills[#db.kills].bought)
    """)
    check("loot taken three hours after the kill, learned a week later: a drop of that day and that attempt (%s)" % word, got == "nil/41/1/1 nil/41/1/1 true nil", got)
    L = bags()
    got = L.execute("""local a = Pick("raid", 40) Kill(Pick("dungeon", 3), 60) Arrive(a) local out = State(a) Learn(a) return out .. " " .. State(a)""")
    check("bought soon after somebody else's death: acquired, no notice, not in History (%s)" % word, got == "none/0/0 true/40/0/0", got)
    L = bags()
    got = L.execute("""local a = Pick("raid", 40) Arrive(a) Advance(6 * 86400) Kill(a, 60) Learn(a) return State(a)""")
    check("a gift kept in the bags, the boss killed before it is learned: still a gift (%s)" % word, got in ("true/41/0/0", "true/40/0/0"), got)
    for learn in ("at once", "later"):
        L = bags()
        got = L.execute("""
        local a = Pick("raid", ...)      -- the kill comes without a name; the scan of the saves tells whose it was some seconds later
        Fire("ENCOUNTER_END", 77777, nil, 16, 25, 1)
        OWNED[a.id] = { got = false } BAG[1] = a.id + 100000 Bags()      -- nor has the game told the name of the mount yet
        local function use() OWNED[a.id] = { name = a.name, got = true } Fire("NEW_MOUNT_ADDED", a.id) end
        if LEARN == "at once" then use() end
        Kill(a, 0) RunTimers()
        if LEARN == "later" then use() end
        return State(a) .. " " .. tostring(LAST) .. " " .. tostring((db.drops[tostring(a.id)] or {}).bag)
        """.replace("LEARN", '"%s"' % learn), 0)
        check("the first kill of a boss, hidden by the game and found in the saves; the mount is learned %s: a drop of attempt 1, told once (%s)" % (learn, word),
              got == "nil/1/1/1 1 nil", got)
    L = bags()
    got = L.execute("""
    local a = Pick("raid", 40)
    Fire("ENCOUNTER_END", 77777, nil, 16, 25, 1)
    Arrive(a) Learn(a)
    return State(a)
    """)
    check("out of the mail right after the death of somebody else, learned at once: acquired (%s)" % word, got == "true/40/0/0", got)
    # the scan of the saves answers some seconds after the kill: no need to wait for half a minute, a /reload would lose the answer
    L = bags()
    got = L.execute("""
    db.kills = {}
    local a = Pick("raid", 40)
    Fire("ENCOUNTER_END", 77777, nil, 16, 25, 1)
    Arrive(a) OWNED[a.id].got = true Fire("NEW_MOUNT_ADDED", a.id)
    local before = State(a)
    Advance(6)
    GetNumSavedInstances = function() return 1 end
    GetSavedInstanceInfo = function() return "x", 1, 3 * 86400, a.raw.d and a.raw.d[1] or 16, true, false, 0, true, 20, "x", 1, 1, false, 1 end
    GetSavedInstanceEncounterInfo = function() return a.raw.boss, 1, true end
    Fire("UPDATE_INSTANCE_INFO")
    table.remove(TIMERS)()      -- only the scan, a second later
    return before .. " " .. State(a)
    """)
    check("learned at once: the scan has found the boss, it is a drop there and then (%s)" % word, got == "nil/40/0/0 nil/41/1/1", got)
    for wait, want in ((2, "nil/40/0/0 nil"), (9, "true/40/0/0 true")):
        L = bags()
        got = L.execute("""
        local a = Pick("raid", 40)
        Fire("ENCOUNTER_END", 77777, nil, 16, 25, 1)
        Arrive(a) OWNED[a.id].got = true Fire("NEW_MOUNT_ADDED", a.id)
        Advance(...) Fire("PLAYER_LOGOUT")
        return State(a) .. " " .. tostring(db.kills[#db.kills].bought)
        """, wait)
        check("...a /reload %d s after somebody else's death: %s (%s)" % (wait, "acquired, the scan has been" if wait > 7 else "too early to know, left as it was", word), got == want, got)
    L = bags()
    got = L.execute("""
    local a = Pick("raid", 40)
    Fire("ENCOUNTER_END", 77777, nil, 16, 25, 1)
    Arrive(a) OWNED[a.id].got = true Fire("NEW_MOUNT_ADDED", a.id)
    Advance(15) Fire("ENCOUNTER_END", a.raw.e[1], a.raw.boss, 16, 25, 1) RunTimers()
    return State(a)
    """)
    check("a gift learned, its boss killed a quarter of a minute later: the gift stays a gift (%s)" % word, got == "true/40/0/0", got)
    L = bags()
    got = L.execute("""
    local a = Pick("raid", 40)
    Fire("ENCOUNTER_END", 77777, nil, 16, 25, 1)
    Arrive(a)
    Advance(10) Fire("ENCOUNTER_END", a.raw.e[1], a.raw.boss, 16, 25, 1)
    Advance(5) OWNED[a.id].got = true Fire("NEW_MOUNT_ADDED", a.id)
    RunTimers()
    return State(a)
    """)
    check("...out of the mail before the kill of its boss, learned after it: acquired (%s)" % word, got == "true/41/0/0", got)
    L = bags()
    got = L.execute("""
    local a = Pick("raid", 0)
    Fire("ENCOUNTER_END", 77777, nil, 16, 25, 1)
    Arrive(a) OWNED[a.id].got = true Fire("NEW_MOUNT_ADDED", a.id)
    db.boughtTidy = nil ns.TidyDrops()
    local early = db.boughtTidy
    Kill(a, 0) RunTimers() ns.TidyDrops()
    return State(a) .. " " .. tostring(early) .. " " .. tostring(db.boughtTidy)
    """)
    check("the sorting of the old acquisitions waits for an open question (%s)" % word, got == "nil/1/1/1 nil 2", got)
    L = bags()
    if sheet:
        L.execute("MountSheetSyncSheet.mounts[1].id = 287 MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1")
    got = L.execute("""
    local a for _, m in ipairs(ns.GetAttemptsList()) do if m.id == 287 then a = m end end
    if ns.standalone then db.standalone.attempts[287] = 0 end a.raw.n, a.raw.e = 0, { 99991 } ns.rev = ns.rev + 1
    Kill(a, 0)
    local twin = { id = 286, name = a.name }
    Arrive(twin) local bag = State(twin)
    Learn(twin)
    return bag .. " " .. State(twin) .. " " .. State(a)
    """)
    check("the mammoth of the other faction is on «Dropped» too, once (%s)" % word, got == "nil/1/1/1 nil/1/1/1 none/1/1", got)
    L = bags()
    got = L.execute("""
    local a = Pick("raid", 40)
    OWNED[a.id] = { got = false } BAG[1] = a.id + 100000 Bags()
    OWNED[a.id].name = a.name Advance(6 * 86400) Learn(a)
    return State(a)
    """)
    check("bought while the game had not told the mount's name yet: acquired (%s)" % word, got == "true/40/0/0", got)
    L = bags()
    got = L.execute("""
    local a = Pick("raid", 0)
    db.kills = { { id = "m1", kind = "mount", mountID = a.id, time = time() - 900000, char = ME.name, charKey = ME.key } }
    db.boughtTidy = nil ns.TidyDrops()
    local d, flag = Row(a), db.kills[1].bought
    local out = tostring(d.bought) .. " " .. tostring(flag)
    MountSheetSyncSheet.seen = { m1 = true } ns.ClearLog()
    d = Row(a)
    return out .. " " .. #db.kills .. " " .. tostring(d and d.bought) .. " " .. tostring(d and d.char == ME.name and d.time == time() - 900000)
    """)
    check("acquired before 3.3.0: its day and character outlive the log (%s)" % word, got == "true true 0 true true", got)

L = fresh()
L.execute(BAGS)
got = L.execute("""
local a = Pick("raid", 0)
db.kills = { { id = "M1", kind = "manual", boss = a.raw.boss, char = ME.name, charKey = ME.key, time = time() - 60, weekEnd = ns.WeekEnd() } }
Arrive(a) Learn(a)
return State(a)
""")
check("the boss marked by hand (the addon had missed it), then its loot: a drop, though there is no attempt in the count", got == "nil/0/1/1", got)
L = fresh()
L.execute(BAGS)
got = L.execute("""
local a = Pick("raid", 40)
db.bought = { [tostring(a.id)] = { n = 40, time = time() - 900, char = ME.name, owner = ME.key, was = { n = 40, time = time() - 900 } } }
db.boughtTidy = nil ns.TidyDrops()
local b = db.bought[tostring(a.id)]
return tostring(b.owner == ME.key) .. " " .. tostring(b.was ~= nil) .. " " .. db.boughtTidy
""")
check("what is noted as acquired already is not written anew by the tidying: the owner and the old note stay", got == "true true 2", got)
L = fresh()
L.execute(BAGS)
got = L.execute("""
local a = Pick("raid", 40)
Fire("ENCOUNTER_END", 99991, nil, 16, 25, 1)                    -- the game hides the name: the kill is found in the saves a little later
Arrive(a) local out = State(a) .. "/" .. tostring((db.brought or {})[tostring(a.id)])
Kill(a, 0) RunTimers()
return out .. " " .. State(a)
""")
check("the item comes before the kill is known: asked again after the saves are read, then announced", got == "none/0/0/nil nil/41/1/1", got)
L = fresh(with_sheet=True)
L.execute(BAGS)
got = L.execute("""
local a, b = Pick("raid", 0), Pick("dungeon", 40)
b.raw.id, b.raw.mount = a.id, a.raw.mount ns.rev = ns.rev + 1
MountSheetSyncSheet.generated = time() - 20000
Kill(b, 20 * 3600) Kill(a, 3 * 3600) Arrive(a)
return LAST .. " " .. Row(a).n .. " " .. Row(a).boss
""")
check("a mount of two bosses looted late: the attempt number of the one killed last that day", got == "1 1 Король-лич", got)
L = fresh()
L.execute(BAGS)
got = L.execute("""
local a = Pick("raid", 0)
db.boughtTidy, db.history = nil, nil
db.kills = { { id = "m1", kind = "mount", mountID = a.id, time = time() - 900000, char = ME.name, charKey = ME.key } }
ns.History.Init(db) ns.TidyDrops()
local out = State(a)
ns.SetBought(Row(a), false)
return out .. " " .. State(a) .. " " .. tostring(db.kills[1].bought)
""")
check("an old gift corrected to \"dropped\" stays so", got == "true/0/0/0 nil/0/0/1 nil", got)

L = fresh()
L.execute(BAGS)
got = L.execute("""
local a = Pick("raid", 40) Kill(a, 60) Arrive(a) Learn(a)
local row = ns.AttemptKey(a.raw)
return tostring(db.drops[tostring(a.id)].row == row) .. " " .. tostring(db.kills[#db.kills].row == row)
""")
check("the drop and its record in the log name the row: the companion app writes the right boss of two", got == "true true", got)
L = fresh()
L.execute(BAGS)
got = L.execute("""
local a, b, only   -- two mounts "any rare: Harandar"; a rare that has only the first of them
for _, x in ipairs(ns.GetAttemptsList()) do for _, y in ipairs(ns.GetAttemptsList()) do
  if x ~= y and x.kind == "rare" and x.raw.npcs and y.raw.npcs and x.raw.boss == y.raw.boss then
    for _, n in ipairs(x.raw.npcs) do if not ns.RowHasNpc(y.raw, n) then a, b, only = x, y, n end end
  end
end end
db.standalone.attempts[a.id], db.standalone.attempts[b.id] = 9, 9 a.raw.n, b.raw.n = 9, 9 ns.rev = ns.rev + 1
db.kills[1] = { id = "D-" .. ME.key .. "-" .. only .. "-" .. (time() - 60), kind = "world", boss = a.raw.boss, char = ME.name, charKey = ME.key, time = time() - 60, weekEnd = ns.WeekEnd() }
return tostring(ns.DropInfo(a.id).killed) .. " " .. tostring(ns.DropInfo(b.id).killed)
""")
check("two mounts of a zone's rares under one name: a rare killed is a kill only for the mount it carries", got == "true false", got)

# ------------------------------------------------------------ «Who farms»: a character that has outgrown the Oculus
for sheet in (False, True):
    L = start(with_sheet=sheet, guard=False).L
    got = L.execute("""
    local n = MSS_NS
    local db, m = n.GetDB(), nil
    for _, x in ipairs(n.CATALOG.items) do if x.id == 247 and x.kind == "dungeon" then m = x end end
    local function renew() n.rev = n.rev + 1 if n.standalone then n.BuildStandalone() end n.OnChange() for i = 1, 4 do RunTimers() end end
    local mine, other
    for _, c in ipairs(n.GetAllRemaining()) do if c.current then mine = c elseif c.who.key ~= "?" then other = other or c end end
    for _, c in ipairs({ mine, other }) do if not n.FarmRows(c)[n.RowKey(m)] then table.insert(c.ch.items, m) end end
    for k, v in pairs(db.chars) do if (v.guid or k) == other.who.key then v.level = 30 end end
    db.showOff = true renew()
    local box
    local function menu()
      for _, e in ipairs(n.UI.private.GridView(n.GetSummary(), n.GetAllRemaining()).list) do
        if e.gridItem and e.gridItem.id == 247 and e.gridItem.kind == "dungeon" then
          n.UI.private.ShowGridMenu({ elem = e })
          local names = 0
          for _, v in ipairs(MENUS[#MENUS].items) do if v.kind == "checkbox" then names = names + 1 if v.text:find(mine.name, 1, true) then box = v end end end
          return names
        end
      end
    end
    n.AddPlan(m, "row", false, mine.who, true) renew()
    local off = menu()
    box.cb() renew()
    return off .. " " .. menu()
    """)
    check("«Who farms»: the character stays in the menu after its tick is put back, so it can be taken off again (%s)" % ("with the program" if sheet else "without"), got == "2 2", got)

# ------------------------------------------------------------ the settings stay true while they are open
L = fresh()
got = L.execute("""
ns.ToggleSettings() RunTimers()
local out = {}
local function ticks(key)   -- the tick with this text
  for _, r in ipairs(ALL_REGIONS) do local t = rawget(r, "Text") if t and r._shown and type(t) == "table" and t._text == ns.L[key] then return tostring(r:GetChecked() and true or false) end end
  return "no tick"
end
for _, line in ipairs({ "help", "quiet", "quiet", "minimap off", "minimap on" }) do
  SlashCmdList.MOUNTSHEETSYNC(line) RunTimers()
  out[#out + 1] = ticks("quiet") .. "/" .. ticks("settings_minimap")
end
return table.concat(out, " ")
""")
check("/mss quiet and /mss minimap with the settings open: the ticks follow", got == "false/true true/true false/true false/false false/true", got)

for e in parts:
    check("no errors", not e.L.guard.errors() and "ошибка:" not in e.chat(), (e.L.guard.errors(), e.chat()[-300:]))
env.finish()
