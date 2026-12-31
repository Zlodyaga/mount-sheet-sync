"""3.3.0, what the review of every file found: marks are not kills, a hidden boss name does not eat the readable one, time
outside the game is not farming time, a run ends in town too, an open window follows the settings and the runs, dates in the
order of the language, a big guild's list is not read again for every message.

    python3 test_addon_review.py
"""
from addon_env import start

env = start()
L, g, ns, check = env.L, env.g, env.ns, env.check

L.execute(r"""
ns, UI, S = MSS_NS, MSS_NS.UI, MSS_NS.UI.state
-- the timers know the time: Later(sec) lets it pass
queue = {}
C_Timer.After = function(sec, fn) queue[#queue + 1] = { MOCK.gt + sec, fn } end
function Later(sec)
  Advance(sec)
  for _ = 1, 5 do
    local due = queue
    queue = {}
    for _, t in ipairs(due) do if t[1] <= MOCK.gt then t[2]() else queue[#queue + 1] = t end end
  end
end
db = ns.GetDB()
""")

# ---- a mark and a corrected number are not kills: a mount taken from the bank after them is not a drop
L.execute(r"""
MOCK.mounts[999041] = { "Маунт из банка", 999041, "Источник: босс" }
BAG = {}
C_MountJournal.GetMountFromItem = function(item) return item == 500041 and 999041 or nil end
C_Container = { GetContainerNumSlots = function(b) return b == 0 and 16 or 0 end, GetContainerItemID = function(b, s) return b == 0 and BAG[s] or nil end }
local realInfo = C_MountJournal.GetMountInfoByID
C_MountJournal.GetMountInfoByID = function(id)
  local r = { realInfo(id) }
  if id == 999041 then r[11] = false end
  return unpack(r, 1, 13)
end
local mounts = MountSheetSyncSheet.mounts
MountSheetSyncSheet.mounts = { { id = 999041, mount = "Маунт из банка", boss = "Босс", p = 0.01, n = 3, kind = "raid", names = { "босс" } } }
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
SHOWN = 0
local show = ns.ShowDrop
ns.ShowDrop = function() SHOWN = SHOWN + 1 end
function Bank(kind)
  db.kills, db.drops, BAG, SHOWN = {}, nil, {}, 0
  Fire("BAG_UPDATE_DELAYED")
  db.kills[1] = { id = "R", kind = kind, boss = "Босс", char = MOCK.name, charKey = ns.GetPlayer().key, time = MOCK.now - 5 }
  BAG[1] = 500041
  Fire("BAG_UPDATE_DELAYED")
  return SHOWN
end
DROPS = { plan = Bank("plan"), attempts = Bank("attempts"), reset = Bank("reset"), raid = Bank("raid"), manual = Bank("manual") }
ns.ShowDrop, MountSheetSyncSheet.mounts, db.kills, db.drops = show, mounts, {}, nil
""")
d = g.DROPS
check("a mount from the bank after a mark or a corrected number is not announced", (d.plan, d.attempts, d.reset) == (0, 0, 0), (d.plan, d.attempts, d.reset))
check("...after a kill or a manual mark it is", (d.raid, d.manual) == (1, 1), (d.raid, d.manual))

# ---- the first event hides the name, the second tells it
L.execute(r"""
function Pair(a, b)
  db.kills = {}
  Later(120)
  MOCK.inst = { name = "Подземелье", type = "party", diff = 1, max = 5, id = 3 }
  Fire("ENCOUNTER_END", 777, a, 1, 5, 1)
  Fire("BOSS_KILL", 777, b)
  return #db.kills, db.kills[1] and db.kills[1].boss
end
N1, B1 = Pair(SECRET, "Босс")
N2 = Pair("Босс", SECRET)
N3 = Pair("Босс", "Босс")
N4 = Pair(SECRET, SECRET)
""")
check("a hidden name does not eat the event that tells it", (g.N1, g.B1) == (1, "Босс"), (g.N1, g.B1))
check("...one fight is still one record", (g.N2, g.N3, g.N4) == (1, 1, 0), (g.N2, g.N3, g.N4))

# ---- runs: time outside the game, staying in town
L.execute(r"""
db.journal = { instances = { { id = 758, name = "Цитадель Ледяной Короны", raid = true, map = 631 } },
               encounters = { { id = 1101, j = 1624, name = "Лорд Ребрад", i = 758 }, { id = 1106, j = 1636, name = "Король-лич", i = 758 } } }
MountSheetSyncSheet.mounts = {
  { kind = "raid", mount = "Непобедимый", boss = "Король-лич", names = { "король-лич" }, n = 10, p = 0.01, id = 9001, je = 1636 },
  { kind = "raid", mount = "Другой", boss = "Лорд Ребрад", names = { "лорд ребрад" }, n = 10, p = 0.01, id = 9002, je = 1624 },
}
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
db.runs, db.runOpen, db.kills = nil, nil, {}
function Enter() MOCK.inst = { name = "x", type = "raid", diff = 6, max = 25, id = 631 } Fire("PLAYER_ENTERING_WORLD") end
function Town() MOCK.inst = { name = "Даларан", type = "none", diff = 0, max = 0, id = 1 } Fire("ZONE_CHANGED_NEW_AREA") end
function Boss(id, name) Fire("ENCOUNTER_END", id, name, 6, 25, 1) end
function Kept() local r = ns.Runs(758) return r and #r or 0, r and r[#r] and r[#r].secs or 0 end
Enter() Later(300) Boss(1101, "Лорд Ребрад") Later(60)
Fire("PLAYER_LOGOUT") Later(3600) Enter()
HOUR = { Kept() }
OPEN = db.runOpen and MOCK.now - db.runOpen.start
Later(120) Fire("PLAYER_LOGOUT") Later(5) Enter()   -- /reload
RELOAD = db.runOpen and MOCK.now - db.runOpen.start
Later(300) Boss(1101, "Лорд Ребрад")
Town() Later(300)
SOON = Kept()
Later(400)                                          -- still in town, no other event
TOWN = { Kept() }
CLOSED = db.runOpen == nil
Enter() Later(100) Town() Later(100) Enter() Later(700)
BACK = db.runOpen ~= nil
""")
check("an hour outside the game is not in the run", tuple(g.HOUR.values()) == (1, 300) and g.OPEN == 0, (tuple(g.HOUR.values()), g.OPEN))
check("...after /reload the run goes on", g.RELOAD == 125, g.RELOAD)
check("a run left half done ends in town by itself", g.SOON == 1 and tuple(g.TOWN.values())[0] == 2 and g.CLOSED, (g.SOON, tuple(g.TOWN.values()), g.CLOSED))
check("...one that was come back to does not", g.BACK is True)

# ---- an open window follows
L.execute(r"""
function Rows(tab)
  UI.SelectTab(tab)
  return S.listBox._provider and S.listBox._provider._list or nil
end
function Elem(test)
  local found
  S.listBox:ForEachFrame(function(b) if b.elem and test(b.elem) then found = found or b.elem end end)
  return found
end
UI.Toggle()
UI.SelectTab(3)
local function lich() return Elem(function(e) return e.attempt and e.attempt.name == "Непобедимый" end) end
MIN1 = lich() and lich().values.min
while (Kept()) > 0 do ns.DeleteRun(758, 1) end
UI.Refresh()
MIN2 = lich() and lich().values.min
""")
check("a deleted run leaves the column of minutes at once", str(g.MIN1).startswith("~") and "-" in str(g.MIN2) and "~" not in str(g.MIN2), (g.MIN1, g.MIN2))

L.execute(r"""
UI.SelectTab(1)
local tip
for _, id in ipairs({ 363, 9001 }) do ns.FARM_TIPS.ru[id] = ns.FARM_TIPS.ru[id] or "совет" end
S.shownList = nil UI.Refresh()
local function tips() return Elem(function(e) return e.farmTip end) ~= nil end
TIP1 = tips()
UI.ToggleSettings()
local box
for _, r in ipairs(ALL_REGIONS) do
  local text = rawget(r, "Text")
  if text and text:GetText() == ns.L.settings_tips then box = r end
end
box:SetChecked(false) box:GetScript("OnClick")(box)
TIP2 = tips()
box:SetChecked(true) box:GetScript("OnClick")(box)
TIP3 = tips()
""")
check("the tips go from an open window with the setting, and come back", (g.TIP1, g.TIP2, g.TIP3) == (True, False, True), (g.TIP1, g.TIP2, g.TIP3))

# ---- dates
L.execute(r"""
DATES = {}
local day = 1798459200   -- 28.12.2026 12:00 UTC
for _, code in ipairs({ "ruRU", "deDE", "enUS", "frFR", "esES", "ptBR" }) do
  ns.SetLanguage(code)
  DATES[code] = ns.ShortDate(day) .. " " .. ns.FullDate(day) .. " " .. ns.ShortDate(day, false, true)
end
ns.SetLanguage("enUS")
LOCALE_enGB = true
DATES.enGB = ns.ShortDate(day)
LOCALE_enGB = nil
CLOCK = ns.ShortDate(day, true) == ns.ShortDate(day) .. date(" %H:%M", day) and ns.FullDate(day, true) == ns.FullDate(day) .. date(" %H:%M", day)
ns.SetLanguage("auto")
""")
want = {"ruRU": "28.12 28.12.2026 28.12", "deDE": "28.12 28.12.2026 28.12", "enUS": "12/28 12/28/2026 12/28",
        "frFR": "28/12 28/12/2026 28/12", "esES": "28/12 28/12/2026 28/12", "ptBR": "28/12 28/12/2026 28/12", "enGB": "28/12"}
got = {k: g.DATES[k] for k in want}
check("day and month in the order of the language, English in Europe with the day first", got == want, got)
check("...the time after the date", g.CLOCK is True)

# ---- "History": the same numbers twice
L.execute(r"""
db.kills, db.drops = {}, {}
for i = 1, 12 do db.drops[tostring(700 + i)] = { time = MOCK.now - i * 86400, n = 5 } end
local s = ns.History.Summary()
TIES = { s.best, s.day == ns.FullDate(MOCK.now - 86400), s.fast.name, s.long.name }
db.drops = nil
""")
check("two best days or records are equal: the later day, the first by name", tuple(g.TIES.values()) == (1, True, "#701", "#701"), tuple(g.TIES.values()))

# ---- guild
L.execute(r"""
G = ns.Guild
READ, SIZE = 0, 300
UnitGUID = function() return "ME" end
GetNormalizedRealmName = function() return "R" end
GetGuildInfo = function() return "Test", nil, nil, "R" end
IsInGuild = function() return true end
GetNumGuildMembers = function() return SIZE end
GetGuildRosterInfo = function(i) READ = READ + 1 return "P" .. i .. "-R", nil, nil, nil, nil, nil, nil, nil, i ~= 7, nil, "MAGE" end
C_GuildInfo = { GuildRoster = function() end }
C_ChatInfo = { RegisterAddonMessagePrefix = function() end, SendAddonMessage = function() return 0 end }
db.guild = { OTHER = { tag = "Test-R", on = true, auto = true, peers = {}, goals = {}, reset = time() + 9e5, search = { [363] = 1 }, ends = { [363] = time() + 900 }, true, true, true, true, true } }
db.guildChoice = { ["Test-R"] = { true, true, true, true, true, all = true } }
G.Sync()
G.Save({ true, true, true, true, true, all = true })
Fire("GUILD_ROSTER_UPDATE", false)
READ = 0
for i = 1, 60 do Fire("CHAT_MSG_ADDON", "MSSGroup1", "1:S:363:0:0:0:0:", "GUILD", "P" .. i .. "-R") end
MSGS = READ
local peers, online = G.People()
SEEN = { peers["P7-R"] ~= nil, online["P7-R"], online["P250-R"], online["P301-R"] }
SIZE = 301
Fire("GUILD_ROSTER_UPDATE", false)
SEEN[5] = select(2, G.People())["P301-R"]
G.Save({ true, true, true, true, true, all = false })
OTHER = db.guild.OTHER
""")
check("sixty messages in a guild of 300 read its list once", g.MSGS <= 300, g.MSGS)
check("...whoever writes is online, a new member is seen after the event", tuple(g.SEEN[i] for i in range(1, 6)) == (True, True, True, None, True), tuple(g.SEEN[i] for i in range(1, 6)))
check("sharing taken off for the other characters: their search does not come back later", (g.OTHER.on, g.OTHER.pendingDelete, g.OTHER.search, g.OTHER.ends) == (False, True, None, None))

# ---- the list of activities changes while "Group" is closed
L.execute(r"""
MAPS = { 123 }
C_LFGList = { GetAvailableCategories = function() return { 4 } end, GetAvailableActivities = function() return MAPS end,
  GetActivityInfoTable = function(id) return { mapID = id, difficultyID = 16, maxNumPlayers = 20 } end, Search = function() end }
UI.SelectTab(7)
A1, A2 = ns.Activities({ map = 123, d = { 16 } }) ~= nil, ns.Activities({ map = 124, d = { 16 } }) ~= nil
UI.SelectTab(1)
MAPS = { 123, 124 }
Fire("LFG_LIST_AVAILABILITY_UPDATE")
A3 = ns.Activities({ map = 124, d = { 16 } }) ~= nil
""")
check("a raid opened in the finder meanwhile is known", (g.A1, g.A2, g.A3) == (True, False, True), (g.A1, g.A2, g.A3))
env.finish()
