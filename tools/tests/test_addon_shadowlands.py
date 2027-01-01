"""Rares of the Shadowlands (Shadowlands.lua): four mounts of Korthia are for one covenant each, and two rares have no corpse to open - the hidden
quest of the day tells that the loot is taken. The list is the addon's own, without the program: the rows of the catalog as they are.

    python3 test_addon_shadowlands.py
"""
from addon_env import start

KYRIAN, VENTHYR, NIGHTFAE, NECROLORD = 1493, 803, 1487, 1449
FOUR, RHUV = (KYRIAN, VENTHYR, NIGHTFAE, NECROLORD), 1584
env = start(with_sheet=False)
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("""
DAY, MAP, FLAG = 86400, 1670, {}
ASKED = 0
C_QuestLog = { IsQuestFlaggedCompleted = function(id) if id == 64320 or id == 65706 then ASKED = ASKED + 1 end return FLAG[id] == true end }
C_Map = { GetBestMapForUnit = function() return MAP end }
C_DateAndTime.GetSecondsUntilDailyReset = function() return DAY - MOCK.now % DAY end
UnitLevel = function() return 80 end
local db = MountSheetSyncDB
ALT = "Элтара-Ревущий фьорд"
for _, c in pairs(db.chars) do c.level = 80 end
db.kills = {}
MSS_NS.rev = MSS_NS.rev + 1 MSS_NS.ListTouched()
-- the row of the mount in the list of this character: false - none
function Of(name, id)
  for _, c in ipairs(MSS_NS.GetAllRemaining()) do
    if c.name == name then
      for _, e in ipairs(c.r.items) do if e.item.id == id then return e end end
    end
  end
  return false
end
function Loot(npc) LOOT = (LOOT or 0) + 1 local guid = "Creature-0-1-1-1-" .. npc .. "-" .. LOOT
  GetNumLootItems = function() return 1 end GetLootSourceInfo = function() return guid, 1 end Fire("LOOT_READY") end
function Kills(boss) local n = 0 for _, k in ipairs(MountSheetSyncDB.kills) do if k.boss == boss then n = n + 1 end end return n end
-- a look of the watch: the game's five seconds later
function Wait() Advance(5) RunTimers() end
function Go(map) MAP = map Fire("ZONE_CHANGED_NEW_AREA") Wait() end
""")
ME, ALT = "Эйра", "Элтара"


def rows(name):
    return [i for i in FOUR if g.Of(name, i)]


# ---- the covenant
check("the covenant is not known: all four rows are there", rows(ME) == list(FOUR) and rows(ALT) == list(FOUR), (rows(ME), rows(ALT)))
rule = ns.DropRule(g.Of(ME, NECROLORD).item)
check("...each with its condition in words", "«Некролорды»" in rule, rule)
L.execute("COVENANT = 2 Fire('COVENANT_CHOSEN', 2) Wait()")
check("a Venthyr sees only the mount of the Venthyr", rows(ME) == [VENTHYR], rows(ME))
check("...and the rare anyone can loot", g.Of(ME, RHUV) is not False)
L.execute("""
MSS_NS.UI.Toggle() for _ = 1, 10 do RunTimers() end
-- the orange condition of the mount's row, for the character of the game and for the other one: false - the row has none
function Rule(who, mount)
  MSS_NS.UI.SelectChar(who) for _ = 1, 20 do RunTimers() end
  for _, e in ipairs(MSS_NS.UI.state.listBox._data) do if e.tip and e.tip[1] == mount then return e.ruleTip or false end end
  return "no row"
end
""")
check("the condition is met for this character: no warning in its row; the other one's row keeps it",
      g.Rule(None, "Танатокрыл искусной работы") is False and "Некролорды" in str(g.Rule(ALT, "Повелитель трупных мух")),
      (g.Rule(None, "Танатокрыл искусной работы"), g.Rule(ALT, "Повелитель трупных мух")))
L.execute("MSS_NS.UI.Toggle() for _ = 1, 10 do RunTimers() end")
check("the other character has not been asked: nothing is hidden from it", rows(ALT) == list(FOUR), rows(ALT))
L.execute("local c = MountSheetSyncDB.chars['Элтара-Ревущий фьорд'] c.covenant = 4 MSS_NS.rev = MSS_NS.rev + 1 MSS_NS.ListTouched()")
check("it is a Necrolord, as the game told last time: one row", rows(ALT) == [NECROLORD], rows(ALT))
grid = {}
summary = ns.GetSummary()
for i in range(1, len(summary) + 1):
    if summary[i].id in FOUR or (summary[i].item and summary[i].item.id in FOUR):
        grid[summary[i].id or summary[i].item.id] = sorted(dict(summary[i].names or {}).values())
check("'All characters': each mount only with the character that can get it", grid.get(VENTHYR) == [ME] and grid.get(NECROLORD) == [ALT] and KYRIAN not in grid, grid)
left = {m.id: m.left for m in [ns.GetAttemptsList()[i] for i in range(1, len(ns.GetAttemptsList()) + 1)] if m.id in FOUR}
check("'Attempts': all four are there, whoever can get them", sorted(left) == sorted(FOUR), left)

L.execute("Loot(180042)")
check("a Venthyr opens the corpse of the Necrolords' rare: no attempt", g.Kills("Мясокрыл") == 0)
L.execute("Loot(179985)")
check("its own one is an attempt", g.Kills("Стигийский крушитель камня") == 1)
check("...and the row waits for the next day", g.Of(ME, VENTHYR).done is True)
L.execute("COVENANT = 0 Fire('COVENANT_CHOSEN', 0) Wait()")
check("the game says nothing: what was known stays", rows(ME) == [VENTHYR], rows(ME))
L.execute("COVENANT = 3 Fire('COVENANT_CHOSEN', 3) Wait()")
check("another covenant chosen: its row instead", rows(ME) == [NIGHTFAE], rows(ME))

# ---- the Wilderling: no corpse, the hidden quest
WILD, RIDER = "Сбежавший чащобник", "Рхув Гибельный Проглот"
L.execute("ASKED = 0 for _ = 1, 10 do Wait() end")
check("outside the two zones nothing is watched", g.ASKED == 0, g.ASKED)
L.execute("Go(1961) Wait()")
check("in Korthia, nothing done: no attempt", g.Kills(WILD) == 0 and g.ASKED == 2, (g.Kills(WILD), g.ASKED))
L.execute("CHAT = {} FLAG[64320] = true Wait() Wait() Wait()")
check("the quest has become done: one attempt, said in the chat", g.Kills(WILD) == 1 and "Чащобник" in env.chat().title(), (g.Kills(WILD), env.chat()))
check("...the row is done for today", g.Of(ME, NIGHTFAE).done is True)
L.execute("Go(1670) Go(1961) Wait()")
check("back in the zone with the quest done: nothing new", g.Kills(WILD) == 1)
L.execute("FLAG[64320] = false Wait() FLAG[64320] = true Wait()")
check("the game mixes up within the day: still one", g.Kills(WILD) == 1, g.Kills(WILD))
L.execute("Advance(DAY) FLAG[64320] = nil Wait() FLAG[64320] = true Wait()")
check("the next day it counts again", g.Kills(WILD) == 2, g.Kills(WILD))
L.execute("Go(1670) Advance(DAY) FLAG[64320] = true Go(1961) Wait()")
check("done before the first look (the addon was off): no guess", g.Kills(WILD) == 2, g.Kills(WILD))
L.execute("FLAG[64320] = nil COVENANT = 1 Fire('COVENANT_CHOSEN', 1) Wait() FLAG[64320] = true Wait()")
check("a Kyrian helps in the ride: no attempt, the mount is not for it", g.Kills(WILD) == 2, g.Kills(WILD))

# ---- Rhuv: a corpse only when there is something in it
L.execute("Go(1970) FLAG[65706] = true Wait()")
check("Rhuv killed, no corpse to open: an attempt", g.Kills(RIDER) == 1, g.Kills(RIDER))
L.execute("Loot(182120)")
check("...and the corpse opened after that is the same one", g.Kills(RIDER) == 1, g.Kills(RIDER))
L.execute("Advance(DAY) FLAG[65706] = nil Wait() Loot(182120) Advance(1200) FLAG[65706] = true Wait()")
check("the corpse first, the quest later: one attempt too", g.Kills(RIDER) == 2, g.Kills(RIDER))
L.execute("Advance(DAY) FLAG[65706] = nil Wait() C_QuestLog.IsQuestFlaggedCompleted = function() return nil end Wait() C_QuestLog.IsQuestFlaggedCompleted = function(id) return FLAG[id] == true end")
L.execute("FLAG[65706] = true Wait()")
check("the game was silent for a moment: the attempt is not lost", g.Kills(RIDER) == 3, g.Kills(RIDER))
info = ns.ShadowlandsInfo()
check("/mss check names the covenant and both quests", "Кирии" in info and "65706 done today" in info and "64320 done today" in info and "watching" in info, info)

# ---- found by the review of 01.01.2027: what hid an attempt or made one up
L.execute("IsInInstance = function() return false, 'none' end")
L.execute("C_QuestLog.IsQuestFlaggedCompleted = function(id) if id == 64320 or id == 65706 then ASKED = ASKED + 1 end return FLAG[id] == true end")
L.execute("Advance(DAY) FLAG = {} COVENANT = 3 Fire('COVENANT_CHOSEN', 3) Go(1961) Wait() was = Kills(WILD_) " .replace("WILD_", "'%s'" % WILD))
L.execute("""local p = MSS_NS.GetPlayer()
for _, kind in ipairs({ "attempts", "plan" }) do
  table.insert(MountSheetSyncDB.kills, { id = "E-" .. kind, kind = kind, boss = "%s", char = p.name, charKey = p.key, time = time(), n = 12 })
end
MSS_NS.rev = MSS_NS.rev + 1 FLAG[64320] = true Wait()
function Real(boss) local n = 0 for _, k in ipairs(MountSheetSyncDB.kills) do if k.boss == boss and k.kind == "world" then n = n + 1 end end return n end""" % WILD)
check("the number of attempts corrected by hand on the same day: the real attempt still counts", g.Real(WILD) == 3, g.Real(WILD))

L.execute("Advance(DAY) FLAG[64320] = nil Wait() MAP = nil Wait() lost = ASKED Wait() still = ASKED MAP = 1961 Wait() FLAG[64320] = true Wait()")
check("the game does not know the map for a moment: the watch goes on", g.Real(WILD) == 4 and g.still > g.lost, (g.Real(WILD), g.lost, g.still))
L.execute("IN = IsInInstance IsInInstance = function() return true, 'party' end MAP = nil Fire('PLAYER_ENTERING_WORLD') Wait() lost = ASKED Wait() Wait() still = ASKED IsInInstance = IN")
check("...an instance without a map ends it", g.still == g.lost, (g.lost, g.still))
L.execute("Advance(DAY) FLAG[64320] = nil Go(1961) Wait() FLAG[64320] = true MAP = 1670 Fire('ZONE_CHANGED_NEW_AREA') Wait()")
check("a portal right after the event: the attempt is not lost", g.Real(WILD) == 5, g.Real(WILD))

NOT_MINE = "Мясокрыл"
L.execute("n = #MountSheetSyncDB.kills CHAT = {} first = MSS_NS.AddManual('%s') m = #MountSheetSyncDB.kills" % NOT_MINE)
check("a mark by hand for the rare of another covenant is refused, with the reason", g.first is False and g.n == g.m and "другого ковенанта" in env.chat(), (g.first, env.chat()))
L.execute("""local me = MSS_NS.GetPlayer().key
for _, c in pairs(MountSheetSyncDB.chars) do c.faction = "Horde" end
MSS_NS.rev = MSS_NS.rev + 1 MSS_NS.ListTouched()
for _, i in ipairs(MSS_NS.CATALOG.items) do if i.src ~= "reward" and not MSS_NS.COVENANT_MOUNTS[i.id] and MSS_NS.OtherSide(i, me) then OTHER = i break end end
n = #MountSheetSyncDB.kills CHAT = {} first = MSS_NS.AddManual(OTHER.boss) m = #MountSheetSyncDB.kills""")
check("...and of the other faction", g.OTHER is not None and g.first is False and g.n == g.m and "другой фракции" in env.chat(), (g.OTHER and g.OTHER.boss, g.first, env.chat()))
L.execute("Advance(DAY) n = #MountSheetSyncDB.kills CHAT = {} first = MSS_NS.AddManual('Реликвик Непокорный') or MSS_NS.AddManual('Малбог') unknown = MSS_NS.AddManual('Кто-то ещё') m = #MountSheetSyncDB.kills")
check("...its own ones and bosses the addon does not know are marked as before", g.first is True and g.unknown is True and g.m == g.n + 2, (g.first, g.unknown, env.chat()))

# ---- what drops is an egg or an item that starts a quest: that is the lucky moment, the mount itself comes later
L.execute("""
ns, BAG, SHOWN, OWNED = MSS_NS, {}, {}, {}
C_Container = { GetContainerNumSlots = function(b) return b == 0 and 16 or 0 end, GetContainerItemID = function(b, s) return BAG[s] end }
C_MountJournal.GetMountFromItem = function(item) return ({ [186489] = 1449, [186492] = 1487, [186479] = 803, [186483] = 1493 })[item] end
local get = C_MountJournal.GetMountInfoByID
C_MountJournal.GetMountInfoByID = function(id) if not ns.COVENANT_MOUNTS[id] then return get(id) end
  return "Маунт " .. id, 1, 1, false, true, 1, false, false, nil, false, OWNED[id] == true, id end
ns.ShowDrop = function(d) SHOWN[#SHOWN + 1] = tostring(d.row) .. " " .. tostring(d.n) return true end
function Put(...) BAG = { ... } Fire("BAG_UPDATE_DELAYED") end
function Learn(id) OWNED[id] = true Fire("NEW_MOUNT_ADDED", id) RunTimers() end
function Tries(id) for _, a in ipairs(ns.GetAttemptsList()) do if a.id == id then return a.n end end end
function Dropped(id) for _, d in ipairs(ns.GetDrops()) do if d.id == id then return d.bought and "bought" or "dropped " .. tostring(d.n) end end return "no" end
Put(1) FLAG = {} COVENANT = 3 Fire("COVENANT_CHOSEN", 3) Go(1961) Wait() tries = Tries(1487)
CHAT = {} Put(1, 187281) early = #SHOWN said = table.concat(CHAT, "\\n") kills = Real("Сбежавший чащобник") FLAG[64320] = true Wait() Wait()
""")
check("the saddle comes a moment before the game notes the loot of the day: the notice at once, with this attempt counted",
      g.early == 1 and g.SHOWN[1].endswith(" %d" % (g.tries + 1)) and g.Dropped(1487) == "dropped %d" % (g.tries + 1), (g.early, g.tries, list(g.SHOWN.values()), g.Dropped(1487)))
check("...and the hidden quest after it adds no second one", len(g.SHOWN) == 1 and g.Real(WILD) == g.kills and g.Tries(1487) == g.tries + 1, (list(g.SHOWN.values()), g.Real(WILD), g.kills))
check("...and what to do with it", "начинается задание" in g.said, g.said)
L.execute("""MountSheetSyncDB.drops["1487"] = nil Put(1) tries = Tries(1487)
Advance(DAY - 3600) C_DateAndTime.GetSecondsUntilDailyReset = function() return DAY / 2 end FLAG[64320] = nil Wait() Put(1, 187281) FLAG[64320] = true Wait()""")
check("yesterday's attempt is less than a day old: today's is counted in the notice all the same", len(g.SHOWN) == 2 and g.SHOWN[2].endswith(" %d" % (g.tries + 1)) and g.Tries(1487) == g.tries + 1,
      (g.tries, list(g.SHOWN.values()), g.Tries(1487)))
L.execute("table.remove(SHOWN) C_DateAndTime.GetSecondsUntilDailyReset = function() return DAY - MOCK.now % DAY end")
L.execute("CHAT = {} Put(1, 186492) RunTimers() Learn(1487)")
check("the mount itself, for the quest: no second notice, not bought", len(g.SHOWN) == 1 and g.Dropped(1487).startswith("dropped"), (list(g.SHOWN.values()), g.Dropped(1487)))

L.execute("COVENANT = 4 Fire('COVENANT_CHOSEN', 4) Wait() Loot(180042) tries = Tries(1449) CHAT = {} Put(1, 187181)")
check("the egg of Fleshwing: at once", len(g.SHOWN) == 2 and g.Dropped(1449) == "dropped %d" % g.tries and "вылупится" in env.chat(), (list(g.SHOWN.values()), g.Dropped(1449), env.chat()))
L.execute("Advance(3 * DAY + 60) Put(1, 187182) Put(1, 186489) RunTimers() Learn(1449)")
check("...three days later the mount hatches: no news, and it is not bought", len(g.SHOWN) == 2 and g.Dropped(1449) == "dropped %d" % g.tries, (list(g.SHOWN.values()), g.Dropped(1449)))

L.execute("COVENANT = 2 Fire('COVENANT_CHOSEN', 2) Wait() Advance(5 * DAY) Put(1) Put(1, 186479) RunTimers()")
check("the crystal came while the addon was off: the mount days later is a drop all the same", len(g.SHOWN) == 3 and g.Dropped(803).startswith("dropped"), (list(g.SHOWN.values()), g.Dropped(803)))
L.execute("COVENANT = 1 Fire('COVENANT_CHOSEN', 1) Wait() Put(1) Learn(1493)")
check("...learned before the addon saw it, without a single attempt: not bought either", g.Dropped(1493).startswith("dropped"), g.Dropped(1493))
env.finish()
