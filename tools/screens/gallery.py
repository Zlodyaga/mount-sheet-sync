"""The pictures of the addon for CurseForge and the README (3.2.0): the real window without the Windows program, with the
addon's own catalog, six made-up characters and made-up progress.

    python3 tools/screens/gallery.py [en|ru]   -> docs/screens/en/addon-*.png and docs/screens/addon-*.png (no argument: both)

The layouts come from the addon itself in the WoW imitation (tools/tests), render.py draws them. Needs lupa and playwright.
"""
import csv
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "tests"), os.path.join(ROOT, "tools", "catalog")]
import entrances                         # noqa: E402
import icons                             # noqa: E402
import layout_dump                       # noqa: E402
import render                            # noqa: E402
from addon_env import lua_str, start     # noqa: E402
from window_helpers import Window        # noqa: E402

PICTURES = ["addon-all", "addon-plan", "addon-group", "addon-guild", "addon-remaining", "addon-history", "addon-attempts", "addon-settings",
            "addon-settings-display", "addon-settings-messages", "addon-settings-performance", "addon-settings-data"]
CHARS = {"en": ["Eira", "Eltara", "Mirna", "Ellin", "Kaelia", "Torvin"], "ru": ["Эйра", "Элтара", "Мирна", "Эллин", "Каэлия", "Торвин"]}
REALM = {"en": "Howling Fjord", "ru": "Ревущий фьорд"}
CURRENT = {"2913", "3004"}   # maps of the raids of the running expansion
MYTHIC = {"en": "Mythic", "ru": "эпохальный"}
LEADERS = {"en": ["Halvard", "Ysolde", "Corwen", "Maelis", "Tarrin"], "ru": ["Хальвард", "Изольда", "Корвен", "Маэлис", "Таррин"]}
GUILD = {"en": ["Bryn", "Orlan", "Sivra", "Dagna"], "ru": ["Брин", "Орлан", "Сивра", "Дагна"]}
TITLES = {"en": ["Achievement run, bring food", "Two achievements left", "Mount run, no rush", "Full clear, all welcome"],
          "ru": ["Все достижения, еда с собой", "Осталось два достижения", "За маунтом, без спешки", "Весь рейд, берём всех"]}

SETUP = r"""
LANG = { chars = {%(chars)s}, realm = %(realm)s, guild = {%(guild)s}, titles = {%(titles)s}, leaders = {%(leaders)s}, mythic = %(mythic)s }
GetLocale = function() return %(locale)s end
MOCK.name, MOCK.realm, MOCK.guid, MOCK.mounts = LANG.chars[1], LANG.realm, "g1", {}
CLASS = { "HUNTER", "MAGE", "PRIEST", "PALADIN", "DRUID", "WARLOCK" }
RAID_CLASS_COLORS = {}
for class, hex in pairs({ HUNTER = "ffaad372", MAGE = "ff3fc7eb", PRIEST = "ffffffff", PALADIN = "fff48cba", DRUID = "ffff7c0a", WARLOCK = "ff8788ee" }) do
  RAID_CLASS_COLORS[class] = { colorStr = hex, r = tonumber(hex:sub(3, 4), 16) / 255, g = tonumber(hex:sub(5, 6), 16) / 255, b = tonumber(hex:sub(7, 8), 16) / 255 }
end
MountSheetSyncDB = { version = 1, mode = "local", newcomer = false, kills = {}, chars = {}, runs = {}, drops = {} }
for i, name in ipairs(LANG.chars) do
  MountSheetSyncDB.chars[name .. "-" .. LANG.realm] = { name = name, realm = LANG.realm, classFile = CLASS[i], guid = "g" .. i, level = 90, faction = "Alliance" }
end
NO_ICON = { [3030] = true, [2751] = true, [3051] = true, [3021] = true }   -- the icon server does not have them
-- two thirds of the catalog are collected: what everybody still hunts for stays
local hunted = { [363] = 1, [304] = 1, [183] = 1, [349] = 1, [444] = 1, [442] = 1, [445] = 1, [185] = 1, [69] = 1, [168] = 1, [531] = 1, [478] = 1, [613] = 1, [633] = 1,
  [791] = 1, [899] = 1, [1040] = 1, [1217] = 1, [1500] = 1, [1587] = 1, [395] = 1, [397] = 1, [410] = 1, [411] = 1, [473] = 1, [542] = 1, [515] = 1 }
local ids = {}
for _, list in ipairs({ MSS_NS.CATALOG.items, MSS_NS.CATALOG.rewards }) do
  for _, m in ipairs(list) do
    if not hunted[m.id] and (m.id %% 3 ~= 0 or NO_ICON[m.id]) then ids[#ids + 1] = m.id end
  end
end
for _, id in ipairs({ 246, 425, 1219, 883, 264, 875 }) do ids[#ids + 1] = id end   -- the mounts of the history
MountSheetSyncDB.collection = { ids = ids, time = MOCK.now }
MOUNTS, COLLECTED = { %(mounts)s }, {}
for _, id in ipairs(ids) do COLLECTED[id] = true end
C_MountJournal = {
  GetMountInfoByID = function(id)
    if MOUNTS[id] then return MOUNTS[id], id, 132226, false, false, 0, false, false, nil, false, COLLECTED[id] or false, id, false end
  end,
  GetMountInfoExtraByID = function() end,
}
C_QuestLog = { IsQuestFlaggedCompleted = function() return true end, IsQuestFlaggedCompletedOnAccount = function() return true end }   -- the story is done
MountSheetSyncDB.plan = { min = 120, all = true }
MountSheetSyncDB.journal = { encounters = { %(encounters)s }, instances = { %(instances)s } }
"""

SCENE = r"""
n, db, ui = MSS_NS, MountSheetSyncDB, MSS_NS.UI
sheet = MountSheetSyncSheet
KILLED = { [363] = { 2, 3 }, [304] = { 1, 4 }, [183] = { 1, 2, 5 }, [445] = { 3 }, [442] = { 3 }, [1500] = { 2, 6 }, [791] = { 4, 5 }, [478] = { 1, 6 }, [473] = { 2 } }
for _, item in ipairs(n.CATALOG.items) do
  for _, i in ipairs(KILLED[item.id] or {}) do
    n.Journal.Add({ id = item.id .. ":" .. i .. ":" .. tostring(item.diff), kind = item.kind == "dungeon" and "party" or item.kind, char = LANG.chars[i], charKey = "g" .. i,
      time = time() - 5000 * i, weekEnd = n.WeekEnd(), boss = item.boss, instance = item.place, difficultyID = item.d and item.d[1] or 0, encounterID = item.e and item.e[1] })
  end
end
for id, count in pairs({ [363] = 214, [304] = 187, [183] = 163, [349] = 121, [444] = 96, [442] = 92, [445] = 88, [185] = 74, [69] = 65, [168] = 52, [531] = 44, [478] = 41,
    [613] = 38, [633] = 29, [791] = 26, [899] = 21, [1040] = 17, [1217] = 14, [473] = 33, [542] = 27, [395] = 58, [397] = 49, [410] = 23, [411] = 22 }) do
  db.standalone.attempts[id] = count
end
-- the alts farm less than the main character
for i = 2, #LANG.chars do
  local off = {}
  for k, item in ipairs(n.CATALOG.items) do
    if item.kind == "rare" or item.kind == "dungeon" and (k + i) %% 3 ~= 0 or item.kind == "raid" and (k * 5 + i * i) %% 7 < 3 then off[n.AttemptKey(item)] = true end
  end
  db.standalone.off["g" .. i] = off
end
-- every character has been checked at the doors
db.personalAccess = {}
for i = 1, #LANG.chars do
  local known = {}
  for id in pairs(n.ACCESS) do known[id] = true end
  db.personalAccess["g" .. i] = known
end
n.BuildStandalone()
n.UsesListWords = function() return true end   -- no Google sheet
local seconds = { 260, 540, 410, 330, 620, 480, 295, 700, 385 }
local k = 0
for _, item in ipairs(n.CATALOG.items) do
  local inst = n.ItemInstance(item) and tostring(n.ItemInstance(item))
  if inst and not db.runs[inst] and (item.kind == "raid" or item.kind == "dungeon") and n.RunGuess(item) and k < 40 then
    k = k + 1
    db.runs[inst] = {}
    for i = 1, 3 do
      local c = LANG.chars[(k + i) %% 6 + 1]
      db.runs[inst][i] = { start = time() - (i * 6 + k %% 5) * 86400, char = c, secs = seconds[k %% 9 + 1] + i * 11, diff = item.d and item.d[1] }
    end
  end
end
"""


HISTORY = r"""
db.drops = {}
for i, d in ipairs({ { 246, 41, 2 }, { 425, 128, 6 }, { 183, 0, 0 }, { 1219, 64, 12 }, { 883, 9, 12 }, { 264, 77, 26 }, { 875, 153, 33 } }) do
  if d[2] > 0 then db.drops[tostring(d[1])] = { n = d[2], time = time() - d[3] * 86400, char = LANG.chars[(i * 2) %% 6 + 1], owner = "g" .. (i * 2) %% 6 + 1 } end
end
for week = 1, 5 do
  for i, name in ipairs(LANG.chars) do
    for j = 1, 13 - i + week %% 3 do
      table.insert(db.kills, { kind = "raid", time = time() - week * 7 * 86400 + j * 3000, char = name, charKey = "g" .. i })
    end
  end
end
db.history = nil
n.History.Init(db)
db.history.secs, db.history.drops = 5 * 11000, 5
n.BuildStandalone()
n.OnChange()
"""

GROUP = r"""
-- the achievements still open, and the finder of the game with a few groups of other players
OPEN = {}
for i, m in ipairs(n.CATALOG.rewards) do
  if m.ach and m.group == "raid" and m.place and not NO_ICON[m.id] then OPEN[#OPEN + 1] = m.ach end
end
local keep = { [OPEN[#OPEN]] = true, [OPEN[#OPEN - 2]] = true, [OPEN[3]] = true, [OPEN[8]] = true }
GetAchievementInfo = function(id) return id, "Achievement " .. id, 10, not keep[id] end
GetAchievementNumCriteria = function() return 0 end
IsInGuild = function() return true end
local maps, seen = {}, {}
for _, goal in ipairs(n.GroupGoals({ current = true, who = { key = "g1" }, r = n.GetRemaining() })) do
  if goal.map and goal.section < 3 and not seen[goal.map] then seen[goal.map] = true maps[#maps + 1] = goal end
end
MAPS = maps
C_LFGList = {
  GetAvailableCategories = function() return { 3 } end,
  GetAvailableActivities = function() local t = {} for i = 1, #MAPS do t[i] = i end return t end,
  GetActivityInfoTable = function(i)
    local goal = MAPS[i]
    local info
    for _, v in ipairs(db.journal.instances) do if v.map == goal.map then info = v end end
    return { mapID = goal.map, difficultyID = goal.d and goal.d[1] or 14, maxNumPlayers = goal.section == 2 and 20 or 25, fullName = (info and info.name or "?") .. (goal.section == 2 and " (" .. LANG.mythic .. ")" or "") }
  end,
  Search = function() end,
  GetFilteredSearchResults = function() local t = {} for i = 1, 7 do t[i] = i end return #t, t end,
  GetSearchResultInfo = function(i)
    return { name = LANG.titles[(i - 1) %% #LANG.titles + 1], leaderName = LANG.leaders[(i - 1) %% #LANG.leaders + 1], activityIDs = { (i - 1) %% #MAPS + 1 },
      numMembers = 19 - i, age = i * i * 60 + 90, isDelisted = false }
  end,
  GetApplicationInfo = function(i) return i, i == 1 and "applied" or "none" end,
}
Fire("LFG_LIST_AVAILABILITY_UPDATE")
ui.SelectTab(7)
RunTimers()
function press(label)
  for _, b in ipairs(ALL_REGIONS) do
    if b._type == "Button" and b:IsShown() and b:GetText() == label then b:GetScript("OnClick")(b) return true end
  end
  error("no button " .. label)
end
press(n.L.gr_refresh)
Fire("LFG_LIST_SEARCH_RESULTS_RECEIVED")
ui.Refresh()
"""

GUILD_PAGE = r"""
GetNormalizedRealmName = function() return "Fjord" end
GetGuildInfo = function() return "Aurora" end
C_ChatInfo = { RegisterAddonMessagePrefix = function() end, SendAddonMessage = function() end }
GetNumGuildMembers = function() return #LANG.guild end
GetGuildRosterInfo = function(i)
  return LANG.guild[i], nil, nil, nil, nil, nil, nil, nil, i ~= 3, nil, ({ "MAGE", "DRUID", "PALADIN", "HUNTER" })[i]
end
for _, b in ipairs(ALL_REGIONS) do
  if b._type == "Button" and b._parent == ui.state.group and b._points[1] and b._points[1].x == 121 then b:GetScript("OnClick")(b) break end
end
n.Guild.Save({ true, true, true, true, true })
local s = n.Guild.Current()
local ids, seen = {}, {}
for _, goal in ipairs(n.GroupGoals({ current = true, who = { key = "g1" }, r = n.GetRemaining() })) do
  if not seen[goal.m.id] then seen[goal.m.id] = true ids[#ids + 1] = goal.m.id end
end
local a, b, c = ids[1], ids[#ids], ids[math.ceil(#ids / 2)]
s.goals = { [a] = true, [b] = true, [c] = true }
s.search, s.ends = { [a] = 1, [b] = 2 }, { [a] = time() + 6600, [b] = time() + 3000 }
for i, name in ipairs(LANG.guild) do
  s.peers[name .. "-Fjord"] = { reset = time() + 86400, untilTime = time() + 2880 + i * 600, search = i == 1 and { [a] = 2, [c] = 1 } or i == 2 and { [b] = 1 } or nil,
    goals = i < 4 and { [a] = true, [ids[2]] = true } or {}, help = i == 4, drops = i == 4 and { [246] = { day = math.floor(time() / 86400) - 1, n = 42 } } or {} }
end
ui.Refresh()
"""


def quoted(items):
    return ", ".join(lua_str(x) for x in items)


def localized(name, locale, cache):
    path = os.path.join(cache, "%s-%s.csv" % (name, locale))
    if not os.path.exists(path):
        with open(path, "wb") as f:
            f.write(icons.get("https://wago.tools/db2/%s/csv?locale=%s" % (name, locale)))
    return list(csv.DictReader(open(path, encoding="utf-8", newline="")))


def scenes(lang, folder):
    cache = os.path.join(tempfile.gettempdir(), "mss-wago")
    os.makedirs(cache, exist_ok=True)
    catalog = open(os.path.join(ROOT, "Catalog.lua"), encoding="utf-8").read()
    bosses = set(re.findall(r"[{,]je=(\d+)", catalog))
    places = {r["ID"]: r for r in entrances.table("JournalInstance", cache) if r["Name_lang"]}
    local = {r["ID"]: r["Name_lang"] for r in localized("JournalInstance", {"en": "enUS", "ru": "ruRU"}[lang], cache)}
    mounts = json.load(open(os.path.join(ROOT, "program", "sheet-i18n.json"), encoding="utf-8"))["names"]["mounts"]
    encounters = ["{j=%s,i=%s}" % (r["ID"], r["JournalInstanceID"]) for r in entrances.table("JournalEncounter", cache) if r["ID"] in bosses]
    instances = ["{id=%s,map=%s,raid=true,currentRaid=%s,name=%s}" % (i, r["MapID"], "true" if r["MapID"] in CURRENT else "false",
                 lua_str(local.get(i) or r["Name_lang"])) for i, r in places.items()]
    env = start(with_sheet=False, guard=False, before=SETUP % dict(mounts=",".join("[%s]=%s" % (i, lua_str(n[lang])) for i, n in mounts.items() if n.get(lang)), encounters=",".join(encounters), instances=",".join(instances), mythic=lua_str(MYTHIC[lang]),
                leaders=quoted(LEADERS[lang]), chars=quoted(CHARS[lang]), realm=lua_str(REALM[lang]),
                guild=quoted(GUILD[lang]), titles=quoted(TITLES[lang]), locale=lua_str({"en": "enUS", "ru": "ruRU"}[lang])))
    L, g = env.L, env.g
    L.execute(SCENE.replace("%%", "%"))
    L.execute("n.OnChange()"); g.RunTimers()
    w = Window(env)

    def shot(name, frame=None):
        g.RunTimers()
        layout_dump.dump(L, g, frame or w.win, os.path.join(folder, name + ".json"))
    w.click_all()
    shot("addon-all")
    row = w.pool(24)[1]; row.MockClick(row)
    shot("addon-remaining")
    w.tab(2)
    shot("addon-attempts")
    L.execute("n.UI.SelectTab(6) for i = 1, 200 do RunTimers() end")
    shot("addon-plan")
    L.execute(GROUP.replace("%%", "%"))
    shot("addon-group")
    L.execute(GUILD_PAGE)
    shot("addon-guild")
    L.execute(HISTORY.replace("%%", "%"))
    w.tab(4)
    L.execute("n.UI.state.showHistory = true n.UI.Refresh(true)")
    shot("addon-history")
    g.SlashCmdList["MOUNTSHEETSYNC"]("settings")
    shot("addon-settings", g.MountSheetSyncSettingsFrame)
    for page, name in ((2, "display"), (3, "messages"), (4, "performance"), (5, "data")):
        g.MountSheetSyncSettingsFrame.ShowPage(page)
        if name == "performance":   # an ordinary computer, measured outside the game
            L.execute("MountSheetSyncDB.loadCost = {group=4, fight=9.6, tip=.4, at=time()} MSS_NS.ToggleSettings() MSS_NS.ToggleSettings()")
        shot("addon-settings-" + name, g.MountSheetSyncSettingsFrame)
    return env


def main(langs):
    for lang in langs:
        folder = os.path.join(tempfile.gettempdir(), "mss-gallery-" + lang)
        os.makedirs(folder, exist_ok=True)
        scenes(lang, folder)
        out = os.path.join(ROOT, "docs", "screens", "en") if lang == "en" else os.path.join(ROOT, "docs", "screens")
        render.main(folder, out, screens=[(name + ".png", name + ".json") for name in PICTURES])
        texts = "".join(open(os.path.join(folder, name + ".json"), encoding="utf-8").read() for name in PICTURES)
        if lang == "en":
            print("still Cyrillic:", sorted(set(re.findall(r'"text": "([^"]*[А-Яа-яЁё][^"]*)"', texts))))


if __name__ == "__main__":
    main(sys.argv[1:] or ["en", "ru"])
