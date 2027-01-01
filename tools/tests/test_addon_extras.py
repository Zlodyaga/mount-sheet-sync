"""Mount Sheet Sync 3.0.7, after the market review: boss skip through a saved lockout (row tooltip), a drop told to the
group / guild (two ticks, off by default), holiday mounts (login line, head of «Осталось»).

    python3 test_addon_extras.py
"""
from addon_env import start

env = start()
L, g, ns, check = env.L, env.g, env.ns, env.check

# ---------------------------------------------------------------- boss skip through a saved lockout
check("ICC: its own steps", "героическим на 25" in str(ns.AnchorTip(758)))
check("Ulduar, Nighthold, Dazar'alor, Tazavesh: the general line", all("Пропуск через сохранение" in str(ns.AnchorTip(i)) for i in (759, 786, 1176, 1194)))
check("Dragon Soul (does not work there) and unknown: nothing", ns.AnchorTip(187) is None and ns.AnchorTip(None) is None)
g.MountSheetSyncDB.tips = False
check("tips turned off in the settings: nothing", ns.AnchorTip(758) is None)
g.MountSheetSyncDB.tips = None

# ---------------------------------------------------------------- the drop told to the group / guild
L.execute("""
SENT = {}
C_ChatInfo = C_ChatInfo or {}
C_ChatInfo.SendChatMessage = function(text, channel) SENT[#SENT + 1] = channel .. ": " .. text end
IN_GROUP, IN_RAID, IN_GUILD, IN_INSTANCE = true, false, true, false
LE_PARTY_CATEGORY_HOME, LE_PARTY_CATEGORY_INSTANCE = 1, 2
function IsInGroup(cat) if cat == 2 then return IN_INSTANCE end if cat == 1 then return IN_GROUP and not IN_INSTANCE end return IN_GROUP end
function IsInRaid() return IN_RAID end
function IsInGuild() return IN_GUILD end
function Sent() return table.concat(SENT, "\\n") end
""")
check("off by default: nothing is sent", ns.TellDrop("Пепел Ал'ара", 120) == 0 and g.Sent() == "")
g.MountSheetSyncDB.tellGroup = True
check("group tick: the party gets one line with the attempt", ns.TellDrop("Пепел Ал'ара", 120) == 1 and g.Sent() == "PARTY: [Mount Sheet Sync] Выпал маунт: Пепел Ал'ара - с 120-й попытки!", g.Sent())
L.execute("SENT = {}; IN_RAID = true")
ns.TellDrop("Пепел Ал'ара", 0)
check("…in a raid — raid chat; no attempt count — a shorter line", g.Sent() == "RAID: [Mount Sheet Sync] Выпал маунт: Пепел Ал'ара!", g.Sent())
L.execute("SENT = {}; IN_RAID = false; IN_INSTANCE = true")
ns.TellDrop("X", 3)
check("…a finder group — instance chat", g.Sent().startswith("INSTANCE_CHAT: "), g.Sent())
L.execute("SENT = {}; IN_INSTANCE = false")
g.MountSheetSyncDB.tellGuild = True
check("both ticks: group and guild", ns.TellDrop("X", 3) == 2 and "GUILD: " in g.Sent(), g.Sent())
L.execute("SENT = {}; IN_GROUP = false; IN_GUILD = false")
check("not in a group or guild: nothing", ns.TellDrop("X", 3) == 0 and g.Sent() == "")
g.MountSheetSyncDB.tellGroup = None
g.MountSheetSyncDB.tellGuild = None
L.execute("SENT = {}")
ns.TestDrop()
check("/mss drop (the test) never sends anything", g.Sent() == "")

# ---------------------------------------------------------------- holiday mounts
L.execute("""
OPEN = {}
DONE = {}
function IsLFGDungeonJoinable(id) return OPEN[id] == true end
function GetLFGDungeonInfo(id) return ({ [285] = "Всадник без головы", [287] = "Корен Худовар", [288] = "Химическая компания" })[id] end
function GetLFGDungeonRewards(id) return DONE[id] == true end
local get0 = C_MountJournal.GetMountInfoByID
local HOLI = { [219] = "Скакун Всадника без головы", [2623] = "Упырский скакун Всадника" }
C_MountJournal.GetMountInfoByID = function(id) if HOLI[id] then return HOLI[id], 1, 1, false, true, 0, false, false, nil, false, false end return get0(id) end
""")
check("no holiday: nothing", len(ns.HolidayNow()) == 0 and ns.HolidayHead() == "")
L.execute("OPEN[285] = true")
h = ns.HolidayNow()
check("Hallow's End open: the Horseman with his mounts", len(h) == 1 and str(h[1].name) == "Всадник без головы" and len(h[1].mounts) == 2 and not h[1].done,
      [(str(x.name), len(x.mounts), x.done) for x in h.values()])
check("…the head of «Осталось» names it", "праздник: Всадник без головы" in str(ns.HolidayHead()), ns.HolidayHead())
n0 = len(env.chat())
ns.HolidayNote()
check("…the login line: open today, the mounts", "открыт «Всадник без головы»" in env.chat()[n0:] and "Упырский скакун" in env.chat()[n0:], env.chat()[n0:])
L.execute("DONE[285] = true")
check("done today: not in the head", ns.HolidayHead() == "")
n0 = len(env.chat())
ns.HolidayNote()
check("…the login line says it is done", "уже пройден" in env.chat()[n0:])
g.MountSheetSyncDB.loginNote = False
n0 = len(env.chat())
ns.HolidayNote()
check("login line turned off: silent", env.chat()[n0:].strip() == "")
g.MountSheetSyncDB.loginNote = None
got = L.execute("""
local ns, get = MSS_NS, C_MountJournal.GetMountInfoByID
local function with(name, collected)
  C_MountJournal.GetMountInfoByID = function(id) if id == 219 then return name, 1, 1, false, true, 0, false, false, nil, false, collected end return get(id) end
  local h = ns.HolidayNow()
  ns.HolidayNote()
  return #h .. ":" .. (h[1] and table.concat(h[1].mounts, ",") or "-")
end
local out = with(SECRET, false) .. " " .. with("M", SECRET)
C_MountJournal.GetMountInfoByID = get
return out
""")
check("...a name or a tick the game keeps secret is left out, no error", got == "1:Упырский скакун Всадника 1:Упырский скакун Всадника", got)
L.execute("""
local get = C_MountJournal.GetMountInfoByID
C_MountJournal.GetMountInfoByID = function(id) if id == 219 or id == 2623 then return "M", 1, 1, false, true, 0, false, false, nil, false, true end return get(id) end
""")
check("all its mounts collected: the holiday is not shown", len(ns.HolidayNow()) == 0)
# 3.3.0: holidays without a dungeon - the game's calendar says they are on, a daily quest gives the mount
L.execute("""
OPEN = {}
local get = C_MountJournal.GetMountInfoByID
local GIFT = { [3172] = "Леденцовая махина", [2023] = "Благородный ковёр" }
C_MountJournal.GetMountInfoByID = function(id) if GIFT[id] then return GIFT[id], 1, 1, false, true, 0, false, false, nil, false, GOT == id end return get(id) end
DAY, SHOWN, EVENTS, QUEST, FACTION, LEVEL, CLOCK, ASKED = { year = 2027, month = 1, monthDay = 1, hour = 9, minute = 30 }, { year = 2027, month = 1 }, {}, {}, "Horde", 80, 0, 0
local real, side, lvl = GetTime, UnitFactionGroup, UnitLevel
function BACK() GetTime, UnitFactionGroup, UnitLevel, C_MountJournal.GetMountInfoByID, C_QuestLog = real, side, lvl, get, nil end
GetTime = function() return real() + CLOCK end
C_DateAndTime = C_DateAndTime or {}
C_DateAndTime.GetCurrentCalendarTime = function() return DAY end
C_Calendar = {
  OpenCalendar = function() ASKED = ASKED + 1 end,
  GetMonthInfo = function() return SHOWN end,
  GetNumDayEvents = function(off, day) MONTH = off return off == 12 * (DAY.year - SHOWN.year) + DAY.month - SHOWN.month and day == DAY.monthDay and #EVENTS or 0 end,
  GetDayEvent = function(off, day, i) return EVENTS[i] end }
C_QuestLog = C_QuestLog or {}
C_QuestLog.IsQuestFlaggedCompleted = function(id) return QUEST[id] == true end
C_QuestLog.GetTitleForQuestID = function(id) return ({ [7043] = "Альянс", [6983] = "Прохладное чувство юмора", [79558] = "Пернатая бестия" })[id] end
C_QuestLog.RequestLoadQuestByID = function() end
UnitFactionGroup = function() return FACTION end
UnitLevel = function() return LEVEL end
function at(h, m) CLOCK = CLOCK + 61 DAY.hour, DAY.minute = h, m local n = MSS_NS.HolidayNow() return n[1] and n[1].name .. "|" .. tostring(n[1].quest) .. "|" .. tostring(n[1].done) or "-" end
local function event(id, title, seq) return { eventID = id, title = title, calendarType = "HOLIDAY", sequenceType = seq, startTime = { hour = 10, minute = 0 }, endTime = { hour = 10, minute = 0 } } end
MAKE = event
""")
check("a holiday that is not in the calendar: nothing", str(L.eval("at(9,30)")) == "-")
L.execute("EVENTS={MAKE(479,'Ярмарка Новолуния','ONGOING'),MAKE(141,'Зимний Покров','ONGOING')} ns=MSS_NS ns.HolidayAsk()")
check("Winter Veil is on: the quest of this faction", str(L.eval("at(9,30)")) == "Зимний Покров|Прохладное чувство юмора|false" and L.eval("ASKED") == 1, L.eval("at(9,30)"))
n0 = len(env.chat())
ns.HolidayNote()
check("...the login line names the holiday, the quest and the mount", "«Зимний Покров»" in env.chat()[n0:] and "«Прохладное чувство юмора»" in env.chat()[n0:] and "Леденцовая махина" in env.chat()[n0:], env.chat()[n0:])
check("...and so does the head of «Осталось»", "праздник: Зимний Покров" in str(ns.HolidayHead()), ns.HolidayHead())
L.execute("SHOWN={year=2026,month=11}")
check("the player looks at another month of the calendar: still today's holidays", str(L.eval("at(9,30)")).startswith("Зимний") and L.eval("MONTH") == 2, L.eval("MONTH"))
L.execute("QUEST[6983]=true")
n0 = len(env.chat())
ns.HolidayNote()
check("the quest is done: said so, not in the head", "уже сделано" in env.chat()[n0:] and ns.HolidayHead() == "", env.chat()[n0:])
L.execute("QUEST={} EVENTS[2].sequenceType='END'")
check("the last day ends at its hour", str(L.eval("at(9,59)")).startswith("Зимний") and str(L.eval("at(10,0)")) == "-", (L.eval("at(9,59)"), L.eval("at(10,0)")))
L.execute("EVENTS[2].sequenceType='START'")
check("the first day begins at its hour", str(L.eval("at(9,59)")) == "-" and str(L.eval("at(10,0)")).startswith("Зимний"))
# Codex's review: the hour counts at every look, not once a minute, and an empty day is an answer too
L.execute("""
EVENTS[2].sequenceType = "END"
function soon(h, m) CLOCK = CLOCK - 60 return at(h, m) end   -- a second after the last look
LAST = { at(9, 59), soon(10, 0) }
EVENTS = {}
LAST[3] = at(10, 1)
READ, C_Calendar.GetNumDayEvents = C_Calendar.GetNumDayEvents, function() error("hidden") end
LAST[4] = at(10, 3)
FAULT = MSS_NS.SelfCheck()
C_Calendar.GetNumDayEvents = READ
EVENTS = { MAKE(479, "Ярмарка Новолуния", "ONGOING"), MAKE(141, "Зимний Покров", "ONGOING") }
""")
check("the end of a holiday is noticed at once, and it does not come back when the calendar cannot be read",
      str(L.eval("LAST[1]")).startswith("Зимний") and all(L.eval("LAST[%d]" % i) == "-" for i in (2, 3, 4)), [L.eval("LAST[%d]" % i) for i in (1, 2, 3, 4)])
check("/mss check says that the calendar cannot be read", "holidays: the calendar cannot be read" in L.eval("FAULT"), [x for x in L.eval("FAULT").split("\n") if "holidays" in x])
L.execute("""
LAST = { at(9, 0) }
C_Calendar.GetNumDayEvents = function() error("hidden") end LAST[2] = at(9, 2) C_Calendar.GetNumDayEvents = READ
EVENTS[2].eventID = SECRET LAST[3], LAST[4] = at(9, 4), MSS_NS.SelfCheck() EVENTS[2].eventID = 141   -- the number alone is hidden
LAST[5] = at(9, 6)
DAY.month = DAY.month + 1 C_Calendar.GetNumDayEvents = function() error("hidden") end LAST[6] = at(9, 8)   -- the same day of another month
DAY.month = DAY.month - 1 EVENTS = {} READS = 0
C_Calendar.GetNumDayEvents = function(...) READS = READS + 1 return READ(...) end
at(9, 10) soon(9, 10) soon(9, 10) LAST[7] = READS
C_Calendar.GetNumDayEvents = READ
EVENTS = { MAKE(479, "Ярмарка Новолуния", "ONGOING"), MAKE(141, "Зимний Покров", "ONGOING") }
""")
last = [L.eval("LAST[%d]" % i) for i in range(1, 8)]
check("the calendar is hidden for a while (a fight): what is known of today still holds", str(last[0]).startswith("Зимний") and last[1] == last[2] == last[4] == last[0], last)
check("...also when only the number of the holiday is hidden, and /mss check says so", "holidays: the calendar cannot be read" in last[3], [x for x in last[3].split("\n") if "holidays" in x])
check("...but not what was known of the same day a month ago", last[5] == "-", last[5])
check("a day without holidays is not read again at every look", last[6] == 1, last[6])
L.execute("EVENTS[2].sequenceType='ONGOING' LEVEL=29")
check("a character too low for the quest: silent", str(L.eval("at(12,0)")) == "-")
L.execute("LEVEL=30 GOT=3172")
check("the mount is there: silent", str(L.eval("at(12,0)")) == "-")
L.execute("GOT=nil EVENTS={MAKE(181,'Сад чудес','ONGOING')}")
check("Noblegarden: its own quest", str(L.eval("at(12,0)")) == "Сад чудес|Пернатая бестия|false", L.eval("at(12,0)"))
L.execute("known=at(12,0) C_Calendar.GetDayEvent=function() return {eventID=SECRET,calendarType=SECRET,title=SECRET} end")
check("the game hides the calendar (a fight): no error", L.eval("pcall(at,12,0)"), L.eval("select(2,pcall(at,12,0))"))
L.execute("C_Calendar=nil")
check("no calendar at all: no error", L.eval("pcall(at,12,0)"), L.eval("select(2,pcall(at,12,0))"))
L.execute("BACK()")

# ---------------------------------------------------------------- «Скрыть» on «Осталось»: only what is shown
def kinds(r):
    return [str(e.item.kind) for e in r["items"].values()]
r0 = ns.GetRemaining()
check("the fixture character has dungeons and raids", "dungeon" in kinds(r0) and "raid" in kinds(r0), sorted(set(kinds(r0))))
off0 = len(r0.off) if r0.off else 0
ns.ToggleHidden("dungeon")
r1 = ns.GetRemaining()
check("dungeons hidden: none in the list, the count is smaller", "dungeon" not in kinds(r1) and r1.total < r0.total and r1.left <= r0.left, (r0.total, r1.total))
check("…the head says what is hidden", str(ns.HiddenText()) == "Подземелья")
check("…«Фармлю / Не фармлю» is untouched", (len(r1.off) if r1.off else 0) == off0 and g.MountSheetSyncDB.hideKinds.dungeon is True)
ns.ToggleHidden("dungeon")
r2 = ns.GetRemaining()
check("pressed again: everything is back, nothing saved", g.MountSheetSyncDB.hideKinds is None and r2.total == r0.total and ns.HiddenText() is None)

env.finish()
