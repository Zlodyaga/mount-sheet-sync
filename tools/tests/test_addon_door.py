"""Mount Sheet Sync 3.3.0: the window at the door of a raid or dungeon (Door.lua) - when it says that the chosen difficulty cannot give the mount,
what it offers, what its button asks the game for, and when it keeps silent.

    python3 test_addon_door.py
"""
from addon_env import start

GAME = """
CreateVector2D = function(x, y) return { x = x, y = y, GetXY = function(self) return self.x, self.y end } end
-- a map is 5000 by 3500 yards; 5 is a cave inside 118 on the same spot of the world
AT = { map = 118, x = 0.10, y = 0.10 }
ZONES = { [118] = { 3, 113 }, [680] = { 3, 619 }, [117] = { 3, 113 }, [115] = { 3, 113 }, [42] = { 3, 13 }, [5] = { 5, 118 }, [113] = { 2, 947 }, [619] = { 2, 947 }, [13] = { 2, 947 } }
PINS = { [118] = { { journalInstanceID = 758, name = "ЦЛК", position = CreateVector2D(0.50, 0.50) } } }
C_Map = C_Map or {}
C_Map.GetBestMapForUnit = function() return AT.map end
C_Map.GetPlayerMapPosition = function() return AT.x and CreateVector2D(AT.x, AT.y) or nil end
C_Map.GetMapInfo = function(map) local z = ZONES[map] return z and { mapID = map, name = "Карта " .. map, mapType = z[1], parentMapID = z[2] } or nil end
C_Map.GetWorldPosFromMapPos = function(map, at)
  local zone = map == 5 and 118 or map
  return 571, CreateVector2D(zone * 100000 - at.y * 3500, -at.x * 5000)
end
C_EncounterJournal = C_EncounterJournal or {}
C_EncounterJournal.GetDungeonEntrancesForMap = function(map) return PINS[map] or {} end
ASKED, CHOSEN, REFUSE = {}, { dungeon = 1, raid = 14, old = 3 }, false
GetDungeonDifficultyID = function() return CHOSEN.dungeon end
GetRaidDifficultyID = function() return CHOSEN.raid end
GetLegacyRaidDifficultyID = function() return CHOSEN.old end
local function set(what) return function(id) ASKED[#ASKED + 1] = what .. " " .. id if not REFUSE then CHOSEN[what] = id end end end
SetDungeonDifficultyID, SetRaidDifficultyID, SetLegacyRaidDifficultyID = set("dungeon"), set("raid"), set("old")
FIGHT, FLIES, TAXI, INSIDE, GROUP, LEADER, FINDER = false, false, false, "none", false, false, false
InCombatLockdown = function() return FIGHT end
IsFlying = function() return FLIES end
UnitOnTaxi = function() return TAXI end
IsInInstance = function() return INSIDE ~= "none", INSIDE end
LE_PARTY_CATEGORY_INSTANCE = 2
IsInGroup = function(kind) if kind == 2 then return FINDER end return GROUP end
UnitIsGroupLeader = function() return LEADER end
"""
BEFORE = """
MountSheetSyncDB = { mode = "local", journal = { tierChecked = true, instances = {
  { id = 758, name = "Цитадель Ледяной Короны", raid = true, map = 631 }, { id = 786, name = "Цитадель Ночи", raid = true, map = 1530 },
  { id = 286, name = "Вершина Утгард", map = 575 }, { id = 755, name = "Обсидиановое святилище", raid = true, map = 615 },
  { id = 745, name = "Каражан", raid = true, map = 532 }, { id = 860, name = "Возвращение в Каражан", map = 1651 } },
  encounters = { { id = 1106, j = 1636, name = "Король-лич", i = 758 }, { id = 1866, j = 1737, name = "Гул'дан", i = 786 },
                 { id = 2029, j = 643, name = "Скади Безжалостный", i = 286 }, { id = 1090, j = 1616, name = "Сартарион", i = 755 } } } }
"""
env = start(with_sheet=False, before=BEFORE, game=GAME)
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("""
MountSheetSyncDB.collection = MountSheetSyncDB.collection or {}
function Door() local f = MountSheetSyncDoorFrame return f and f:IsShown() and f or nil end
function Words() local f = Door() return f and f.titleText:GetText() .. "\\n" .. f.text:GetText() or nil end
-- the character stands so many yards to the east of a point; the next look comes
function Stand(map, x, y, yards) AT = { map = map, x = x + (yards or 0) / 5000, y = y } end
function Look(times) for _ = 1, times or 1 do Advance(1) RunTimers() end end
function Go(...) Stand(...) Look(2) end
function Button() local f = Door() return f and f.set:IsShown() and f.set:IsEnabled() and f.set or nil end
function Press() local b = Button() b:GetScript("OnClick")(b) end
function Cross() local f = Door() f:Hide() end
Fire("PLAYER_ENTERING_WORLD")
""")
words = lambda: g.Words()
asked = lambda: [g.ASKED[i] for i in range(1, len(g.ASKED) + 1)]

g.Look(2)
check("far from every door: nothing on the screen", words() is None)
g.Go(118, .5, .5, 60)
check("60 yards from Icecrown with 10 players on normal: the window says what is wrong and what it takes",
      words() and "Цитадель Ледяной Короны" in words() and "обычная, 10 игроков" in words() and "маунт так не выпадет" in words()
      and "героическая, 25 игроков" in words() and "Непобедимый" in words(), words())
check("the button names the difficulty", g.Button() and "героическая, 25 игроков" in g.Button().GetText(g.Button()))
g.Press()
check("a click asks the game for heroic and for 25 heroic players, in the order of its own menu", asked() == ["raid 15", "old 6"], asked())
check("until the game answers the button is off", g.Button() is None and words() and "маунт так не выпадет" in words(), words())
g.Look()
check("the game has changed it: done, without a button", words() and "Готово: героическая, 25 игроков" in words() and g.Button() is None
      and "Не та сложность" not in words(), words())
g.Look(4)
check("and the window goes", words() is None)

L.execute('CHOSEN = { dungeon = 1, raid = 16, old = 4 } ASKED = {} REFUSE = true')
g.Look(2)
check("the player has chosen another one again: the window is back", words() and "обычная, 25 игроков" in words(), words())
g.Press()
g.Look(6)
check("the game did not answer: the window says how to do it by hand, the button can be tried again",
      words() and "правой кнопкой" in words() and g.Button() is not None, words())
L.execute('REFUSE = false ASKED = {}')
g.Press()
g.Look()
check("the second try works", asked() == ["raid 15", "old 6"] and "Готово" in (words() or ""), (asked(), words()))
g.Look(4)

L.execute('CHOSEN = { dungeon = 1, raid = 14, old = 3 }')
g.Go(118, .5, .5, 400)
check("400 yards away: too far", words() is None)
L.execute('FLIES = true')
g.Stand(118, .5, .5, 100)
L.execute('for i = 1, 4 do AT.x = AT.x - 40 / 5000 Look() SEEN = SEEN or Door() end')
check("flying past at 40 yards a second: nothing", g.SEEN is None, words())
g.Look(2)
check("hovering at the door: the window comes", words() is not None)
g.Go(118, .5, .5, 1000)
L.execute('MountSheetSyncNS = MountSheetSyncNS or MSS_NS MSS_NS.goal = 758')
L.execute('Stand(118, .5, .5, 380) Look(2) Stand(118, .5, .5, 300) Look()')
check("the place the player has asked the way to: 300 yards before it and still in the air", words() is not None)
L.execute('MSS_NS.goal = nil FLIES = false')

for name, on, off in (("in a fight", "FIGHT = true", "FIGHT = false"), ("on a taxi", "TAXI = true", "TAXI = false"),
                      ("in a group of the finder", "GROUP = true FINDER = true", "GROUP = false FINDER = false"),
                      ("inside an instance", 'INSIDE = "raid"', 'INSIDE = "none"')):
    g.Go(118, .5, .5, 10)
    L.execute(on)
    L.execute('Advance(4) RunTimers()')
    gone = words() is None
    L.execute(off)
    L.execute('Fire("PLAYER_ENTERING_WORLD") Look(4)')
    check(name + ": the window goes, and comes back after it", gone and words() is not None, (gone, words()))

L.execute('GROUP = true LEADER = false')
g.Look(2)
check("not the leader of the group: the window without a button", words() and "только лидер группы" in words() and g.Button() is None, words())
L.execute('LEADER = true')
g.Look(2)
check("the leader has it", g.Button() is not None and "только лидер" not in words(), words())
L.execute('GROUP = false')

g.Cross()
g.Look(5)
check("the cross: silent while the character is there", words() is None)
L.execute('Stand(118, .5, .5, 3000) Look(2) Advance(1500) RunTimers() Stand(118, .5, .5, 20) Look(3)')
check("and 25 minutes later", words() is None)
L.execute('Stand(118, .5, .5, 3000) Look(2) Advance(1900) RunTimers() Stand(118, .5, .5, 20) Look(3)')
check("half an hour after the character left it may speak again", words() is not None)

L.execute('MountSheetSyncDB.doorNote = false MSS_NS.DoorLook() RunTimers()')
check("turned off in the settings: gone", words() is None)
L.execute('Look(5)')
quiet = len([1 for _ in g.TIMERS.values()])
L.execute('MountSheetSyncDB.doorNote = nil MSS_NS.DoorLook() RunTimers()')
check("turned on again: at once", words() is not None)

L.execute('Stand(5, .5, .5, 20) Look(2)')
check("a cave inside the zone knows the doors of the zone", words() is not None)
g.Go(118, .9, .9, 0)

# Nighthold: Gul'dan gives one mount on any difficulty, another on mythic
g.Go(680, .4373, .5729, 30)
check("one of two can drop: the window names the other one", words() and "не все нужные маунты" in words() and "Нужна эпохальная" in words()
      and words().count("Гул'дан") == 1, words())
L.execute('ASKED = {}')
g.Press()
check("mythic: the sizes of the old raids are left alone, as in the game's menu", asked() == ["raid 16"], asked())
L.execute('Look(5)')
check("mythic gives both: nothing more to say", words() is None)
L.execute('CHOSEN = { dungeon = 1, raid = 16, old = 4 }')
L.execute('UNIT_LEVEL = 30 UnitLevel = function() return 46 end MSS_NS.rev = MSS_NS.rev + 1 CHOSEN.raid = 14 Look(3)')
check("a character that is not high enough for mythic alone is not sent there", words() is None, words())
L.execute('UnitLevel = function() return 90 end MSS_NS.rev = MSS_NS.rev + 1')

# a dungeon
g.Go(117, .5722, .4649, 30)
check("Utgarde Pinnacle on normal: heroic is needed", words() and "Вершина Утгард" in words() and "Нужна героическая" in words(), words())
L.execute('ASKED = {}')
g.Press()
check("a dungeon has a choice of its own", asked() == ["dungeon 2"], asked())
L.execute('Look(6)')
L.execute('CHOSEN.dungeon = 23 Look(3)')
check("mythic is chosen: the game takes heroic where there is no mythic, nothing to change", words() is None, words())

# the same number of mounts with 10 and with 25 players
L.execute('CHOSEN = { dungeon = 1, raid = 14, old = 3 }')
g.Go(115, .6002, .5702, 30)
check("Sartarion: one mount with 10 players, one with 25 - nothing to say", words() is None, words())
L.execute("""MOCK.inst = { name = "Обсидиановое святилище", type = "raid", diff = 3, max = 10, id = 615 } INSIDE = "raid"
Fire("PLAYER_ENTERING_WORLD") RunTimers() Fire("ENCOUNTER_END", 1090, "Сартарион", 3, 10, 1) Advance(60)
MOCK.inst = { name = "Драконий Погост", type = "none", diff = 0, max = 0, id = 571 } INSIDE = "none" Fire("PLAYER_ENTERING_WORLD") Look(3)""")
check("killed with 10: the lockout is one for 25 players too, he is dead there - nothing to offer", words() is None, words())

# bosses dead on another difficulty of the one lockout
L.execute('''SAVES = {} GetNumSavedInstances = function() return #SAVES end
GetSavedInstanceInfo = function(i) local s = SAVES[i] return s.name or "x", i, s.left or 86400, s.diff, s.locked ~= false, s.extended, 0, true, 25, "", 12, s.dead or 5, false, s.map or 631 end
CHOSEN = { dungeon = 1, raid = 15, old = 5 } Stand(118, .5, .5, 30) Look(2)''')
first = "Смени до первого босса: сохранение здесь одно на неделю."
check("Icecrown with 10 on heroic, nobody killed yet: 25 are needed, and it has to be changed before the first boss", "Нужна героическая, 25 игроков" in (words() or "") and first in words() and "уже есть" not in words(), words())
L.execute('ASKED = {}')
g.Press()
check("only the size is asked for", asked() == ["old 6"], asked())
def saved(lua, chosen="raid = 14, old = 4"):
    L.execute("SAVES = { %s } CHOSEN = { dungeon = 1, %s } Look(40)" % (lua, chosen))
    return words() or ""
L.execute('Look(6)')
was = saved("{ diff = 4 }")
check("bosses dead on normal: the change is offered, and that the game may put the character back", "Нужна героическая, 25 игроков" in was and "Здесь уже есть сохранение: обычная, 25 игроков." in was and first not in was, was)
check("...the same with a lockout that was prolonged", "уже есть сохранение" in saved("{ diff = 4, locked = false, extended = true }"), words())
for what, lua in (("the list is still that of last week, a second after the reset", "{ diff = 4, left = 1 }"), ("the lockout is the heroic one already", "{ diff = 6 }"), ("it has run out", "{ diff = 4, locked = false }"), ("nobody is dead in it", "{ diff = 4, dead = 0 }"),
                  ("it is of another raid", "{ diff = 4, map = 967 }"), ("there is none", "")):
    check("...not when " + what, "Нужна героическая" in saved(lua) and "уже есть" not in words() and (first in words()) == ("diff = 6" not in lua), words())
L.execute('SAVES = {} CHOSEN = { dungeon = 1, raid = 14, old = 3 } Look(3)')

# a raid without a choice next to a dungeon with one
g.Go(42, .4637, .7066, 20)
check("Karazhan: the old raid has nothing to choose, the dungeon beside it has", words() and "Возвращение в Каражан" in words()
      and "Нужна эпохальная" in words(), words())
check("more than two mounts: two names and how many more, or all of them", words().count("(") >= 1, words())

text, ok = ns.DoorInfo()
check("/mss check tells what is chosen, which door is near and what would be better", ok and "dungeon 1" in text and "(860), 20 yards" in text
      and "better there: 23" in text, text)
# ---------------------------------------------------------------- found by the review of 01.01.2027
L.execute('CHOSEN = { dungeon = 1, raid = 14, old = 3 } ASKED = {}')
g.Go(118, .5, .5, 30)
g.Press()
g.Look()
done = words() or ""
L.execute('CHOSEN = { dungeon = 1, raid = 14, old = 3 } Look()')
check("«done» is on the screen and the old one is chosen again: the window offers to change it, the button is back",
      "Готово" in done and "Нужна героическая" in (words() or "") and g.Button() is not None, (done, words()))
L.execute('Look(4)')
check("…and does not fall back to «done»", "Готово" not in (words() or "Готово") and g.Button() is not None, words())

L.execute('GROUP = true LEADER = true Look(2) LEADER = false ASKED = {}')
held = g.Button() is not None
g.Press()
g.Look()
check("another leader since the last look: a click asks for nothing, the button goes", held and asked() == [] and g.Button() is None and "только лидер" in words(), (held, asked(), words()))
L.execute('GROUP = false LEADER = false Look(2)')

L.execute('''function Doorstep(second)   -- another door beside it, or none: with a new journal the doors are looked up again
  PINS[118][2] = second and { journalInstanceID = second, name = "рядом", position = CreateVector2D(0.505, 0.50) } or nil
  local j = MountSheetSyncDB.journal
  MountSheetSyncDB.journal = { tierChecked = true, instances = j.instances, encounters = j.encounters }
  Look(2)
end
CHOSEN = { dungeon = 1, raid = 16, old = 6 }   -- right for both: every look asks about both of them
Doorstep(786) ROWS, ENTRY = 0, MSS_NS.EntryRows MSS_NS.EntryRows = function(...) ROWS = ROWS + 1 return ENTRY(...) end Look(20) MSS_NS.EntryRows = ENTRY BOTH = Door() == nil Doorstep() CHOSEN = { dungeon = 1, raid = 14, old = 3 } Look(2)''')
check("two doors side by side: the lists are not read again on every look", g.BOTH and g.ROWS <= 12, (g.BOTH, g.ROWS))

L.execute('FLIES = true Stand(118, .5, .5, 130) Look() SEEN = nil for i = 1, 8 do AT.x = AT.x - 10 / 5000 Look() SEEN = SEEN or i > 1 and Door() end')
check("flying past slowly, ten yards a second: nothing either", g.SEEN is None, words())
L.execute('FLIES = false')

L.execute('MSS_NS.goal = 758 INSIDE = "raid" Fire("PLAYER_ENTERING_WORLD") Look(2) first = MSS_NS.goal MSS_NS.goal = 786 Fire("ZONE_CHANGED") Look(2) INSIDE = "none" Fire("PLAYER_ENTERING_WORLD") Look(2)')
check("the way is over when the character has gone in; the next place asked for in there stays", g.first is None and ns.goal == 786, (g.first, ns.goal))
L.execute('MSS_NS.goal = nil Stand(118, .5, .5, 30) Look(2)')

shown = words() is not None
g.Cross()
L.execute('FLIES = true for i = 1, 200 do AT.x = 0.5 + 0.02 * math.cos(i) AT.y = 0.5 + 0.028 * math.sin(i) Advance(10) RunTimers() end FLIES = false Stand(118, .5, .5, 30) Look(3)')
check("the cross, and half an hour in circles above the door: the character has not left, silent", shown and words() is None, (shown, words()))
L.execute('INSIDE = "raid" Fire("PLAYER_ENTERING_WORLD") Look(2) Advance(2700) INSIDE = "none" Fire("PLAYER_ENTERING_WORLD") Look(3)')
check("…three quarters of an hour in the raid are no time away either", words() is None, words())
L.execute('Stand(118, .5, .5, 3000) Look(2) Advance(1900) RunTimers() Stand(118, .5, .5, 20) Look(3)')
check("…and after half an hour elsewhere it speaks again", words() is not None)

L.execute('''Stand(118, .5, .5, 200) FLIES = true Look(2) FIGHT = true Look(5) Advance(60) RunTimers() FIGHT = false AT.x = 0.5 + 120 / 5000 SEEN = nil
Look() SEEN = Door() for i = 1, 3 do AT.x = AT.x - 40 / 5000 Look() SEEN = SEEN or Door() end FLIES = false''')
check("a minute of fighting on the way does not turn a flight past into hovering", g.SEEN is None, words())

L.execute('Stand(118, .5, .5, 30) Look(2) REFUSE = true')
g.Press()
L.execute('Look(6) failed = Words() GROUP = true LEADER = false Look(2)')
check("the game refused, then another one leads the group: no advice to change it oneself", "правой кнопкой" in g.failed and "правой кнопкой" not in words() and "только лидер" in words(), (g.failed, words()))
L.execute('REFUSE = false GROUP = false Look(2) MSS_NS.SetLanguage("enUS") Look() english = Words() MSS_NS.SetLanguage("ruRU") Look()')
check("another language: the open window follows at its next look", "Wrong difficulty" in g.english and "heroic, 25 players" in g.english and "Не та сложность" in words(), (g.english, words()))

L.execute('PINS = {} AT = { map = 999 } Look(3)')
check("no place on the map: no window, no error", words() is None and "not known" in ns.DoorInfo()[0], ns.DoorInfo())
env.finish()
