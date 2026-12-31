"""Mount Sheet Sync 3.3.0: what the last pass over each file found - a raid boss killed again in the same week, the mammoth of the other
faction, a mount journal and an Adventure Guide the game gave only a part of, an entrance whose difficulty stays unknown, a run in Raid
Finder for a mount another boss has there (31.12.2026).

    python3 test_addon_each_file6.py
"""
from addon_env import start
from window_helpers import plain

HELP = r"""
n, db = MSS_NS, MountSheetSyncDB
function settle() for _ = 1, 60 do RunTimers() end end
local j, seen = { encounters = {}, instances = {}, tierChecked = true }, {}
for _, m in ipairs(n.CATALOG.items) do
  if m.im and not seen[m.im] then seen[m.im] = true j.instances[#j.instances + 1] = { id = m.im, name = n.Shown(m, "place"), map = m.im } end
  if m.je and m.im then j.encounters[#j.encounters + 1] = { j = m.je, i = m.im, id = m.e and m.e[1] } end
end
function book() n.GetDB().journal = j end
book()
function row(id) for _, m in ipairs(n.CATALOG.items) do if m.id == id then return m end end end
function tries(id) for _, m in ipairs(n.GetAttemptsList()) do if m.id == id then return m.n end end end
function kill(m, diff, enc, name)   -- one kill of the row's boss, a quarter of an hour after the one before
  Advance(900)
  MOCK.inst = { name = "x", type = m.kind == "raid" and "raid" or "party", diff = diff, max = 5, id = m.im }
  local from = #CHAT
  Fire("ENCOUNTER_END", enc or m.e[1], name or m.boss, diff, 5, 1) settle()
  return #CHAT - from
end
function away() MOCK.inst = { name = "Даларан", type = "none", diff = 0, max = 0, id = 1 } Fire("ZONE_CHANGED_NEW_AREA") Advance(700) settle() end
function enter(map, diff, kind)
  MOCK.inst = { name = "x", type = kind or "raid", diff = diff, max = 5, id = map }
  local from, out = #CHAT, {}
  Fire("PLAYER_ENTERING_WORLD")
  for _ = 1, 8 do Advance(5) settle() end
  for i = from + 1, #CHAT do out[#out + 1] = tostring(CHAT[i]) end
  return table.concat(out, "\n")
end
"""


def solo(**kw):
    e = start(guard=False, with_sheet=False, **kw)
    e.L.execute(HELP)
    e.L.execute("n.BuildStandalone() settle()")
    return e


env = solo(before="MountSheetSyncDB = nil MountSheetSyncProgram = nil MOCK.mounts = {}")   # nothing is collected yet
L, ev, check, parts = env.L, env.L.eval, env.check, [env]

# ------------------------------------------------------------ a raid boss gives its loot once a week
L.execute("""
KING = row(363)   -- Invincible: the Lich King, 25 heroic
n0 = tries(363) SAID = kill(KING, 6) N1 = tries(363) - n0
AGAIN = kill(KING, 6) N2 = tries(363) - n0 LOG = #n.GetDB().kills
OTHER = kill(KING, 5) LOG2 = #n.GetDB().kills
local name, guid = MOCK.name, MOCK.guid
MOCK.name, MOCK.guid = "Элтара", "Player-1602-0E1715" kill(KING, 6) N3 = tries(363) - n0
MOCK.name, MOCK.guid = name, guid kill(KING, 6) N4 = tries(363) - n0
""")
check("the Lich King again in the same week, for a friend: no attempt, no second record, not a word", (ev("N1"), ev("N2"), ev("LOG"), ev("AGAIN")) == (1, 1, 1, 0) and ev("SAID") > 0,
      [ev(x) for x in ("N1", "N2", "LOG", "AGAIN", "SAID")])
check("...another difficulty is written down, another character has an attempt of its own", ev("LOG2") == 2 and (ev("N3"), ev("N4")) == (2, 2), [ev(x) for x in ("LOG2", "N3", "N4")])
L.execute("""
MOCK.untilReset = MOCK.untilReset + 604800 Advance(MOCK.untilReset - 604800 + 600) n.BuildStandalone() settle()
kill(KING, 6) NEXT = tries(363) - n0
""")
check("...the next week it is one again", ev("NEXT") == 3, ev("NEXT"))
L.execute("""
local k = n.GetDB().kills
k[#k].again = true                                   -- this one was dead before the character came: no loot taken yet
n.rev = n.rev + 1 BASE = tries(363) kill(KING, 6) FIRST = tries(363) - BASE
k = n.GetDB().kills
k[#k].encounterID, k[#k].id = nil, "L-scan"          -- a kill the game's saves told of: a name, no number
kill(KING, 6) BYNAME = tries(363) - BASE
""")
L.execute("""
local k = n.GetDB().kills
k[#k].boss = "The Lich King"                         -- ...and the game spoke English then
kill(KING, 6) LANG = tries(363) - BASE
""")
check("...also when the language of the game was changed since", ev("LANG") == 1, ev("LANG"))
check("a boss killed before the character came does not close it; a kill known from the saves does", (ev("FIRST"), ev("BYNAME")) == (1, 1), (ev("FIRST"), ev("BYNAME")))
L.execute("""
ALE = row(202) or row(69)
for _, m in ipairs(n.CATALOG.items) do if m.kind == "dungeon" and m.e and n.DungeonCycle(m) == "repeat" and #(m.e) == 1 then ALE = m break end end
a0 = tries(ALE.id) kill(ALE, 1) kill(ALE, 1) TWICE = tries(ALE.id) - a0
""")
check("a dungeon without a save counts every time, as before", ev("TWICE") == 2, (ev("TWICE"), ev("ALE.id")))

# ------------------------------------------------------------ the difficulty of a place stays unknown
L.execute("""
n.GetDB().kills = {} n.rev = n.rev + 1 n.BuildStandalone() settle()   -- everybody is alive again
away() HEROIC = enter(631, 0)
away() for _, m in ipairs(n.CATALOG.items) do if m.im and (not m.d or #m.d == 0) and tries(m.id) and m.kind ~= "world" and m.kind ~= "rare" then ANY = m break end end
UNKNOWN = ANY and enter(ANY.im, 0, ANY.kind == "raid" and "raid" or "party") or ""
away() KNOWN = enter(631, 6)
""")
check("the game never names the difficulty: a mount of one difficulty is not promised at the entrance; it names it - it is",
      "Непобедимый" not in plain(ev("HEROIC")) and "Непобедимый" in plain(ev("KNOWN")), (ev("HEROIC"), ev("KNOWN")))
check("...the one that drops on any of them is", ev("ANY") is not None and str(ev("n.Shown(ANY, 'mount')")) in plain(ev("UNKNOWN")), (ev("ANY and ANY.id"), ev("UNKNOWN")))

# ------------------------------------------------------------ Raid Finder: the mount is with another boss
L.execute("""
GMOD = row(1217)
away() enter(GMOD.im, 17) OPEN = n.GetDB().runOpen ~= nil
Advance(600) Fire("ENCOUNTER_END", GMOD.e[1], GMOD.boss, 17, 25, 1) settle() HIM = n.Runs(n.ItemInstance(GMOD)) == nil and n.GetDB().runOpen ~= nil
Advance(600) Fire("ENCOUNTER_END", 2281, "Леди Джайна Праудмур", 17, 25, 1) settle()
local r = n.Runs(n.ItemInstance(GMOD)) HER = r and #r == 1 and r[1].diff == 17 and n.GetDB().runOpen == nil
""")
L.execute("""
n.UI.Toggle() n.UI.SelectTab(3) settle()
MIN = nil
for _, m in ipairs(n.GetAttemptsList()) do if m.id == 1217 then MIN = m.runAvg end end
PLAN = n.RunAverage(n.ItemInstance(GMOD), GMOD.d)
n.UI.Toggle()
""")
check("...«Min.» of the row counts it, the time of a run for the plan does not", ev("MIN") and 1100 < ev("MIN") < 1500 and ev("PLAN") is None, (ev("MIN"), ev("PLAN")))
check("the G.M.O.D. in Raid Finder: the run is measured up to Jaina, Mekkatorque does not end it", ev("OPEN") and ev("HIM") and ev("HER"),
      (ev("OPEN"), ev("HIM"), ev("HER")))

# ------------------------------------------------------------ the mammoth of the other faction, with the program
two = start(before="""
MountSheetSyncSheet.mounts = { { id = 287, mount = "Большой черный боевой мамонт", boss = "Аркавон Страж Камня", place = "Склеп Аркавона", kind = "raid", p = 0.01, n = 5, d = { 3, 4 } } }
""")
parts.append(two)
two.L.execute("""
n = MSS_NS
function listed() n.rev = n.rev + 1 for _, m in ipairs(n.GetAttemptsList()) do if m.id == 287 then return true end end return false end
local info, have = C_MountJournal.GetMountInfoByID, nil
function C_MountJournal.GetMountInfoByID(id)
  if id == 286 or id == 287 then return "Мамонт", 1, 1, false, true, 0, false, true, 0, false, id == have, id, false end
  return info(id)
end
BEFORE = listed() have = 286 TWIN = listed() have = 287 OWN = listed()
""")
check("the Alliance mammoth is learned: the row of the Horde one leaves «Attempts» too", two.L.eval("BEFORE") and not two.L.eval("TWIN") and not two.L.eval("OWN"),
      [two.L.eval(x) for x in ("BEFORE", "TWIN", "OWN")])

# ------------------------------------------------------------ the mount journal comes in parts
for how, answer in (("a hidden answer", "'Alt', nil, nil, nil, nil, 1, nil, false, nil, nil, SECRET"), ("no answer", "nil"), ("no name yet", "nil, nil, nil, nil, nil, 1, nil, false, nil, nil, false"),
                    ("not in the list", None)):
    ids = "{ 247, 265 }" if answer else "{ 265 }"
    part = start(with_sheet=False, before="""
MountSheetSyncDB.collection = { ids = { 247 }, names = { "Old" }, mounts = { { id = 247, name = "Old", got = true } }, collected = 1 }
C_MountJournal.GetMountIDs = function() return %s end
C_MountJournal.GetMountInfoByID = function(i) if i == 265 then return "Other" end return %s end
""" % (ids, answer or "nil"))
    parts.append(part)
    part.L.execute("""
for _ = 1, 4 do Advance(20) RunTimers() end
local c = MountSheetSyncDB.collection
KEPT = #c.ids == 1 and c.ids[1] == 247 and c.collected == 1 and c.updated ~= nil
local rows = 0 for _, m in ipairs(c.mounts) do if m.id == 247 then rows = rows + (m.got and 1 or 100) end end
ROWS = rows
FARMED = false for _, m in ipairs(MSS_NS.GetAttemptsList()) do if m.id == 247 then FARMED = true end end
""")
    p = part.L.eval
    check("a collected mount and %s, three times in a row: it stays collected, once" % how, p("KEPT") and p("ROWS") in (0, 1) and not p("FARMED"), (p("KEPT"), p("ROWS"), p("FARMED")))
gone = start(with_sheet=False, before="""
MountSheetSyncDB.collection = { ids = { 247 }, names = { "Old" }, mounts = { { id = 247, name = "Old", got = true } }, collected = 1 }
C_MountJournal.GetMountIDs = function() return { 247, 265 } end
C_MountJournal.GetMountInfoByID = function(i) return i == 265 and "Other" or "Old", nil, nil, nil, nil, 1, nil, false, nil, nil, i == 265 end
""")
parts.append(gone)
gone.L.execute("for _ = 1, 4 do Advance(20) RunTimers() end")
check("...the game says «not collected» in so many words: then it is not", gone.L.eval("#MountSheetSyncDB.collection.ids == 1 and MountSheetSyncDB.collection.ids[1] == 265"), gone.L.eval("#MountSheetSyncDB.collection.ids"))

# ------------------------------------------------------------ the Adventure Guide hides a name
guide = start(with_sheet=False)
parts.append(guide)
G = guide.L
G.execute("""
n, db = MSS_NS, MountSheetSyncDB
db.journal = nil
EJ_GetNumTiers = function() return 1 end
EJ_GetCurrentTier = function() return 1 end
EJ_SelectTier = function() end
PLACES = { { 41, "First" }, { 42, "Raid" } }
BOSSES = { [41] = { "One", "Two", "Three" }, [42] = { "Four" } }
EJ_GetInstanceByIndex = function(i, raid) local p = raid and PLACES[i] if p then return p[1], p[2], nil, nil, nil, nil, nil, nil, nil, nil, 600 + i end end
EJ_GetEncounterInfoByIndex = function(i, inst) local b = BOSSES[inst][i] if b then return b, nil, HIDE ~= inst * 10 + i and inst * 10 + i or SECRET, nil, nil, nil, inst * 100 + i end end
function count() return db.journal and #db.journal.encounters .. "/" .. #db.journal.instances or "none" end
BOSSES[41][2] = SECRET n.ScanJournal() PART = count()
BOSSES[41][2] = "Two" n.ScanJournal() FULL = count()
local reads, read = 0, EJ_GetInstanceByIndex
EJ_GetInstanceByIndex = function(...) reads = reads + 1 return read(...) end
n.ScanJournal() SAVED = reads == 0
BOSSES[41][2] = SECRET n.ScanJournal(true) STAYS = count()
PLACES[3], BOSSES[43] = { 43, "New" }, { "Five", "Six" } n.ScanJournal(true) MORE = count()
local names = {} for _, e in ipairs(db.journal.encounters) do names[#names + 1] = e.name end table.sort(names)
NAMES, AGAIN = table.concat(names, " "), db.journal.tierChecked
PLACES[1][2], BOSSES[42][2] = SECRET, "Seven" n.ScanJournal(true) HIDDEN = tostring(db.journal.instances[1].name) .. " " .. count()   -- the place is there, its name is not
db.journal.instances[1].name = nil n.ScanJournal(true) LOST = tostring(db.journal.instances[1].name)
PLACES[1][2] = "First" n.ScanJournal(true) BACK = tostring(db.journal.instances[1].name)
db.journal = nil BOSSES[41][2] = "Two" PLACES[1][2] = SECRET n.ScanJournal() ONLY = tostring(db.journal.tierChecked)
PLACES[1][2], db.journal, HIDE = "First", nil, 411 n.ScanJournal() HALF = count()         -- a boss whose number is hidden is not read by halves
BOSSES[42][1], HIDE = SECRET, nil n.ScanJournal() HALF = HALF .. " " .. count()
BOSSES[42][1], BOSSES[41][2] = "Four", SECRET
PLACES[3], BOSSES[42][2] = nil, nil
PLACES[1][1] = SECRET db.journal = nil n.ScanJournal() NEXT = count()
EJ_GetInstanceByIndex = function() return SECRET end db.journal = nil n.ScanJournal() ALL = count()
""")
g = G.eval
check("a hidden boss name does not end the list of the place: the ones after it are read", g("PART") == "3/2", g("PART"))
check("...a guide read in part is read again next time, a whole one is not", g("FULL") == "4/2" and g("SAVED"), (g("FULL"), g("SAVED")))
check("...and a part never takes the place of the whole", g("STAYS") == "4/2", g("STAYS"))
check("...what is new in it is added to what was known, nothing gets lost, and it is read again next time", g("MORE") == "6/3" and g("NAMES") == "Five Four One Six Three Two" and g("AGAIN") is None,
      (g("MORE"), g("NAMES"), g("AGAIN")))
check("...a place whose name is hidden keeps the name it had; it had none - the name is taken as soon as the game gives it", g("HIDDEN") == "First 7/3" and g("LOST") == "nil" and g("BACK") == "First",
      (g("HIDDEN"), g("LOST"), g("BACK")))
check("...a guide with only that name hidden is not a whole one", g("ONLY") == "nil", g("ONLY"))
check("...a boss whose number was hidden comes later whole and once", g("HALF") == "6/3 7/3", g("HALF"))
check("a hidden place does not hide the next one; everything hidden ends too", g("NEXT") == "1/1" and g("ALL") == "none", (g("NEXT"), g("ALL")))

for e in parts[1:]:
    env.checks += e.checks
for e in parts:
    check("no errors in the chat", "ошибка:" not in e.chat(), e.chat()[-300:])
env.finish()
