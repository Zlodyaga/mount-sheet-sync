"""Rares of the warfront zones (Warfronts.lua): the loot is once per warfront cycle, not once a day. The game's hidden quest decides for the
character played now, what was seen last time - for the others, until there is a sign of a new cycle; loot taken before is no attempt.

    python3 test_addon_fronts.py
"""
from addon_env import start

env = start()
L, g, ns, check = env.L, env.g, env.ns, env.check
L.execute("""
DAY, SIDE, MAP, FLAG = 86400, 2, 14, {}
C_QuestLog = { IsQuestFlaggedCompleted = function(id) return FLAG[id] == true end }
C_ContributionCollector = { GetState = function() return SIDE, 0, nil, 0 end }
C_Map = { GetBestMapForUnit = function() return MAP end }
C_DateAndTime.GetSecondsUntilDailyReset = function() return DAY - MOCK.now % DAY end
UnitClassification = function() return "rareelite" end
UnitIsDead = function() return DEAD == true end
local db, s = MountSheetSyncDB, MountSheetSyncSheet
local me, alt = db.chars["Эйра-Ревущий фьорд"], db.chars["Элтара-Ревущий фьорд"]
me.faction, alt.faction = "Horde", "Horde"
local function row(id, mount, boss, npc) return { kind = "rare", mount = mount, boss = boss, names = { MSS_NS.Norm(boss) }, id = id, npcs = { npc }, every = "daily", place = "Нагорье Арати" } end
KAMA, ALDRIN, HELGRIM = row(1180, "Стремительный ящер-альбинос", "Укротитель Кама", 142709), row(1173, "Объезженный нагорный мустанг", "Рыцарь-капитан Алдрин", 142739), row(1174, "Нагорный мустанг", "Всадник рока Хелгрим", 142741)
s.chars = { { name = "Эйра", keys = { "эйра" }, items = { KAMA, ALDRIN, HELGRIM } }, { name = "Элтара", keys = { "элтара" }, items = { KAMA, ALDRIN, HELGRIM } } }
s.mounts = {}
for _, r in ipairs(s.chars[1].items) do s.mounts[#s.mounts + 1] = { kind = "rare", mount = r.mount, boss = r.boss, names = r.names, id = r.id, npcs = r.npcs, p = 0.03, n = 0 } end
db.kills = {}
MSS_NS.rev = MSS_NS.rev + 1
function Of(name, id) for _, c in ipairs(MSS_NS.GetAllRemaining()) do if c.name == name then for _, e in ipairs(c.r.items) do if e.item.id == id then return e end end end end end
function Loot(npc, name) LOOT = (LOOT or 0) + 1 local guid = "Creature-0-1-1-1-" .. npc .. "-" .. LOOT
  local real = UnitGUID UnitGUID = function(u) return u == "target" and guid or MOCK.guid end local n = UnitName UnitName = function(u) return u == "target" and name or MOCK.name end
  DEAD = false Fire("PLAYER_TARGET_CHANGED") DEAD = true if AT_DEATH then AT_DEATH() end
  GetNumLootItems = function() return 1 end GetLootSourceInfo = function() return guid, 1 end Fire("LOOT_READY")
  UnitGUID, UnitName = real, n Advance(20) if AFTER then AFTER() end RunTimers() end
MSS_NS.ScanFronts()
""")
ru = ns.L
check("one side's rares are not in the other side's list", g.Of("Эйра", 1173) is not None and g.Of("Эйра", 1174) is None)
check("nothing taken: every rare is open", g.Of("Эйра", 1180).done is False and g.Of("Элтара", 1180).done is False)

L.execute("AFTER = function() FLAG[53504] = true end Loot(142709, 'Укротитель Кама') AFTER = nil")
kama = g.Of("Эйра", 1180)
check("the kill is an attempt, the row waits for the next cycle and names no time", len(g.MountSheetSyncDB.kills) == 1 and kama.done and kama.front and kama.againAt is None,
      (len(g.MountSheetSyncDB.kills), kama.done, kama.againAt))
check("...in words too", "цикл" in ns.DoneText(kama), ns.DoneText(kama))
L.execute("Advance(3 * DAY) MSS_NS.ScanFronts()")
check("three days later it is still taken: the loot is not daily", g.Of("Эйра", 1180).done is True)
L.execute("Loot(142709, 'Укротитель Кама')")
check("loot from it again in the same cycle is no attempt", len(g.MountSheetSyncDB.kills) == 1, len(g.MountSheetSyncDB.kills))

# the quest may turn done at the kill, before the corpse is opened: another rare's nameplate asks the game in between
L.execute("AT_DEATH = function() FLAG[53088] = true MSS_NS.ScanFronts() AT_DEATH = nil end Loot(142739, 'Рыцарь-капитан Алдрин')")
check("a kill noticed before its loot still counts", len(g.MountSheetSyncDB.kills) == 2 and g.Of("Эйра", 1173).front, len(g.MountSheetSyncDB.kills))

# the other character: what was seen on it last time, until a sign of a new cycle
L.execute("""
MountSheetSyncDB.chars["Элтара-Ревущий фьорд"].front = { [1180] = MOCK.now - 5 * DAY }
MSS_NS.rev = MSS_NS.rev + 1
""")
check("another character that had taken it waits too", g.Of("Элтара", 1180).done is True)
L.execute("FLAG[53504] = nil Advance(DAY) MSS_NS.ScanFronts()")
check("the loot is free for one - so it is for everybody of the side", g.Of("Эйра", 1180).done is False and g.Of("Элтара", 1180).done is False)
L.execute("""
MountSheetSyncDB.chars["Элтара-Ревущий фьорд"].front = { [1180] = MOCK.now }
MSS_NS.rev = MSS_NS.rev + 1 HELD = Of("Элтара", 1180).done
Advance(60) MSS_NS.ScanFronts() Advance(7 * DAY) SIDE = 3 MSS_NS.ScanFronts() AWAY = Of("Элтара", 1180).done
""")
check("the Horde takes the zone: its characters can loot again", g.HELD is True and g.AWAY is False, (g.HELD, g.AWAY))
L.execute("""
MountSheetSyncDB.chars["Элтара-Ревущий фьорд"].front = { [1180] = MOCK.now + 1 }
MSS_NS.rev = MSS_NS.rev + 1 ONE = Of("Элтара", 1180).done Advance(15 * DAY) MSS_NS.rev = MSS_NS.rev + 1 TWO = Of("Элтара", 1180).done
""")
check("two weeks without a sign: the row is open again", g.ONE is True and g.TWO is False, (g.ONE, g.TWO))
L.execute("""
local db = MountSheetSyncDB
db.chars["Элтара-Ревущий фьорд"].front, db.chars["Элтара-Ревущий фьорд"].frontAt = nil, nil
db.kills[#db.kills + 1] = { id = "D-old", char = "Элтара", charKey = "Player-1602-0E1715", boss = "Укротитель Кама", kind = "world", time = MOCK.now - 4 * DAY }
MSS_NS.rev = MSS_NS.rev + 1
""")
check("a character not played since: its kill of four days ago holds", g.Of("Элтара", 1180).done is True)
L.execute("""
local c = MountSheetSyncDB.chars["Элтара-Ревущий фьорд"]
c.front, c.frontAt = {}, MOCK.now - 4 * DAY - 5 MSS_NS.rev = MSS_NS.rev + 1 LEFT = Of("Элтара", 1180).done
c.frontAt = MOCK.now - 3 * DAY MSS_NS.rev = MSS_NS.rev + 1 ASKED = Of("Элтара", 1180).done
c.front, c.frontAt = nil, nil MSS_NS.rev = MSS_NS.rev + 1
""")
check("...also when it left the game right after the loot; asked later, the game's word counts", g.LEFT is True and g.ASKED is False, (g.LEFT, g.ASKED))

# attempts, the map and the mark by hand
L.execute("FLAG[53504] = true Advance(60) MSS_NS.ScanFronts()")
rows = {r.name: r.left for r in ns.GetAttemptsList().values()}
check("Attempts: nobody is left for the taken one", rows["Стремительный ящер-альбинос"] == 0, rows)
before = len(g.MountSheetSyncDB.kills)
check("taken while the addon was off: the kill can be marked by hand, once",
      ns.AddManual("Укротитель Кама") is True and ns.AddManual("Укротитель Кама") is False and len(g.MountSheetSyncDB.kills) == before + 1, len(g.MountSheetSyncDB.kills) - before)

# a second corpse of the rare minutes after the first, with the daily reset in between
L.execute("""
FLAG[53504] = nil Advance(DAY) MSS_NS.ScanFronts()
Advance(DAY - MOCK.now % DAY - 50)
WAS = #MountSheetSyncDB.kills
AFTER = function() FLAG[53504] = true end Loot(142709, 'Укротитель Кама') AFTER = nil
ONE = #MountSheetSyncDB.kills - WAS
Advance(100) Loot(142709, 'Укротитель Кама')
""")
check("killed again minutes later, after the daily reset: one attempt in a cycle", g.ONE == 1 and L.eval("#MountSheetSyncDB.kills - WAS") == 1,
      (g.ONE, L.eval("#MountSheetSyncDB.kills - WAS")))
# the next cycle comes sooner than in two weeks; its loot is taken with the addon off
L.execute("Advance(7 * DAY) FLAG[53504] = nil MSS_NS.ScanFronts() Advance(60) FLAG[53504] = true MSS_NS.ScanFronts() WAS = #MountSheetSyncDB.kills")
check("a new cycle has begun: the kill missed by the addon can be marked, once",
      ns.AddManual("Укротитель Кама") is True and ns.AddManual("Укротитель Кама") is False and L.eval("#MountSheetSyncDB.kills - WAS") == 1, L.eval("#MountSheetSyncDB.kills - WAS"))
L.execute("""
HELD = Of("Элтара", 1180).done
local real = C_QuestLog.IsQuestFlaggedCompleted
C_QuestLog.IsQuestFlaggedCompleted = function() error("not now") end
CHANGED = MSS_NS.ScanFronts()
TAKEN = Of("Эйра", 1180).done
C_QuestLog.IsQuestFlaggedCompleted = real
""")
check("the game does not answer for a moment: what was known stays", g.CHANGED is False and g.TAKEN is True and g.Of("Элтара", 1180).done == g.HELD, (g.CHANGED, g.TAKEN))

L.execute("""
local c, real = MountSheetSyncDB.chars["Эйра-Ревущий фьорд"], C_QuestLog.IsQuestFlaggedCompleted
local at = c.frontTold[1180]
Advance(60) C_QuestLog.IsQuestFlaggedCompleted = function() error("not now") end
MSS_NS.ScanFronts() SILENT = c.frontTold[1180] == at
C_QuestLog.IsQuestFlaggedCompleted = real MSS_NS.ScanFronts() ASKED = c.frontTold[1180] == MOCK.now
""")
check("...and it does not count as asked: a kill the game has said nothing of is still a kill", g.SILENT is True and g.ASKED is True, (g.SILENT, g.ASKED))

note, right = ns.ZoneNote(1173)
check("who holds the zone: the Horde, the rare is there", "Орда" in note and right is True, note)
L.execute("SIDE = 1")
note, right = ns.ZoneNote(1173)
check("...the Alliance: the rare is away", "Альянс" in note and "Орда" in note and right is False, note)
note, right = ns.ZoneNote(1180)
check("a rare that is always there: only whose zone it is", "Альянс" in note and "Орда" not in note and right is True, note)
check("N'Zoth's assaults are asked as before, other rares have no note", ns.ZoneNote(1311) is None and ns.ZoneNote(5) is None)
L.execute("C_ContributionCollector = nil C_QuestLog = nil")
check("a game without these answers: no note and no error", ns.ZoneNote(1173) is None and ns.ScanFronts() is False)

often = [str(x) for x in L.eval("(function() local out = {} for _, m in ipairs(MSS_NS.CATALOG.items) do if MSS_NS.FRONT_RARES[m.id] then out[#out + 1] = tostring(MSS_NS.HowOften(m)) end end return out end)()").values()]
check("how often: nothing is promised for the ten rares of the fronts, no «once a day»", often == ["nil"] * 10, often)

# the loot was taken with the addon off, then the login: what the game says first is the past, not a kill of this evening
second = start(before="""
FLAG = { [53504] = true }
C_QuestLog = { IsQuestFlaggedCompleted = function(id) return FLAG[id] == true end }
C_ContributionCollector = { GetState = function() return 2, 0, nil, 0 end }
MountSheetSyncDB = { chars = { ["Эйра-Ревущий фьорд"] = { name = "Эйра", realm = "Ревущий фьорд", guid = MOCK.guid, faction = "Horde", front = {}, frontAt = MOCK.now - 86400 } } }
""")
second.L.execute("MSS_NS.ScanFronts() SPENT = MSS_NS.FrontLoot(1180)")
check("taken with the addon off, looted again after the login: no attempt", second.g.SPENT is True, second.g.SPENT)
env.finish()
