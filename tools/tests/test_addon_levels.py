"""3.3.0: from which level a character can go to a raid (Levels.lua from the game's tables, the rule in Basics.lua): what it is too early for leaves its
list and its numbers, the grid shows the level instead of a cross, the plan leaves it out, a level-up brings it back."""
from addon_env import start
from window_helpers import plain

env = start(guard=False, with_sheet=False, before="MountSheetSyncDB = nil MountSheetSyncProgram = nil")
L, g, check = env.L, env.g, env.check
L.execute("""
n, ui, S, P = MSS_NS, MSS_NS.UI, MSS_NS.UI.state, MSS_NS.UI.private
n.UsesListWords = function() return true end
LEVEL = 45
C_QuestLog = C_QuestLog or {} C_QuestLog.IsQuestFlaggedCompleted = function() return false end
UnitLevel = function() return LEVEL end
GetMaxLevelForLatestExpansion = function() return 90 end
GetMaxLevelForPlayerExpansion = function() return 90 end
function settle() for _ = 1, 60 do RunTimers() end end
function fresh() n.RememberCharacter() n.rev = n.rev + 1 n.BuildStandalone() n.OnChange() settle() end
n.GetDB().collection = { ids = {}, time = time() }
fresh()
function item(id, kind) for _, m in ipairs(n.CATALOG.items) do if m.id == id and (not kind or m.kind == kind) then return m end end end
function need(id, kind) local x = n.LevelNeed(item(id, kind)) return x and x.door .. "/" .. x.from .. "/" .. tostring(x.easy) .. (x.group and " group" or "") or "none" end
function has(list, id) for _, e in ipairs(list or {}) do if (e.item or e).id == id then return true end end return false end
""")

# --- the facts and the rule
want = {425: "35/40/45", 363: "30/35/40", 253: "30/35/40", 971: "45/50/55", 1293: "50/55/60", 1471: "60/65/70", 1818: "70/75/80", 2223: "80/80/nil group", 3030: "90/90/nil group",
        185: "30/30/35", 875: "45/50/55", 473: "35/35/45", 265: "25/25/nil"}
got = {i: str(L.eval("need(%d)" % i)) for i in want}
check("the level of the place, from which one can go alone, from which it is easy", {k: v for k, v in got.items() if v != want[k]} == {}, got)
none = str(L.eval("""(function() local out, seen = {}, {} for _, m in ipairs(n.CATALOG.items) do if m.src ~= "reward" and not n.LevelNeed(m) and not seen[m.place] then seen[m.place] = true out[#out + 1] = m.place end end
return table.concat(out, ", ") end)()"""))
check("every raid, dungeon, world boss and rare of the catalog has a level; only what the game itself fits to the player has none", none in ("Any Timewalking Dungeon", ""), none)
check("an old raid done alone is not above the highest level", L.eval("(function() for _, m in ipairs(n.CATALOG.items) do local x = n.LevelNeed(m) if x and (x.from > 90 or x.easy and x.easy > 90) then return m.place end end end)()") is None)

# --- the user's example: 45 can farm Firelands, not Dragonflight
r = "n.GetRemaining()"
check("a character of 45: Firelands is in its list, Dragonflight is not", L.eval("has(%s.items, 425) and not has(%s.items, 1818) and has(%s.early, 1818)" % (r, r, r)))
check("...nor is a raid of its own level: nobody kills a boss there alone", L.eval("has(%s.early, 971) and not has(%s.items, 971)" % (r, r)))
numbers = "(function() local c = 0 for _, e in ipairs(n.GetRemaining().items) do if e.item.src ~= 'reward' and not e.repeatable and e.item.group ~= 'guaranteed' and e.item.group ~= 'mobs' then c = c + (e.partsLeft or 1) end end return c end)()"
check("...and the numbers count only what it can do", L.eval("%s.left" % r) == L.eval(numbers) == L.eval("%s.total" % r), (L.eval("%s.left" % r), L.eval(numbers)))
view = "P.RemainingView(n.GetRemaining(), true)"
def rows(v=view):
    out = []
    for e in L.eval(v + ".list").values():
        out.append(("group" if e.group else "fold" if e.fold else "row" if e["values"] else "line", plain(e.text or ""), {k: str(x) for k, x in e["values"].items()} if e["values"] else {}, [c.key for c in e.cols.values() if not isinstance(c, (int, float))] if e.cols else []))
    return out
all_rows = rows()
folds = [x[1] for x in all_rows if x[0] == "fold"]
check("«Remaining»: what is too early is folded at the end of its section", any(x.startswith("Рано по уровню: ") for x in folds), folds)
level = {plain(x[2]["mount"]): x[2]["level"] for x in all_rows if x[0] == "row"}
check("...the column says from which level; what is hard yet is yellow", level["Чистокровный огнеястреб"] == "|cff8c8c8cот 40|r" and level["Непобедимый"] == "|cff8c8c8cот 35|r", (level["Чистокровный огнеястреб"], level["Непобедимый"]))
L.execute("LEVEL = 42 fresh()")
check("...42 in Firelands", {plain(x[2]["mount"]): x[2]["level"] for x in rows() if x[0] == "row"}["Чистокровный огнеястреб"] == "|cffffd24aот 40|r")
L.execute("LEVEL = 45 fresh() S.folds = { early_raid = true } S.foldRev = 1")
opened = rows(); i = next(k for k, x in enumerate(opened) if x[0] == "fold" and x[1].startswith("Рано"))
inside = []
for x in opened[i + 1:]:
    if x[0] != "row":
        break
    inside.append(x[2]["level"])
nums = [int(plain(x).split()[-1]) for x in inside]
check("...opened: the nearest first, the level in orange, the rest pale", nums == sorted(nums) and nums and nums[0] > 45 and all(x.startswith("|cffff9a4d") for x in inside), inside)
L.execute("S.folds = nil")
tip = [plain(x) for x in L.eval("(function() for _, e in ipairs(%s.list) do if e.values and e.mountID == 425 or e.values and tostring(e.values.mount):find('Алисразор', 1, true) then return e.tip end end end)()" % view).values()]
check("...the tooltip: the door, alone, easy", "Уровень: вход с 35-го, одному - от 40-го, спокойно - примерно с 45-го." in tip, tip)

# --- the highest level, an unknown one, a kill
L.execute("LEVEL = 90 fresh()")
top = rows()
check("the highest level: nothing is folded and there is no column of levels", not any(x[1].startswith("Рано") for x in top) and not any("level" in x[3] for x in top), [x[1] for x in top if x[0] == "fold"])
check("...raids of a group stay where they were", L.eval("has(%s.items, 2223) and has(%s.items, 3030)" % (r, r)))
L.execute("LEVEL = nil UnitLevel = function() return nil end for _, c in pairs(n.GetDB().chars) do c.level = nil end n.rev = n.rev + 1")
check("an unknown level hides nothing", L.eval("#%s.early == 0 and has(%s.items, 1818)" % (r, r)))
L.execute("UnitLevel = function() return LEVEL end LEVEL = 45 fresh() n.GetDB().kills[1] = { id = 'k1', kind = 'raid', boss = 'Аргус', encounterID = item(954) and item(954).e and item(954).e[1] or 0, instance = 'Анторус', difficultyID = 16, char = n.GetPlayer().name, charKey = n.GetPlayer().key, time = time(), weekEnd = n.WeekEnd() } n.rev = n.rev + 1")
argus = L.eval("(function() for _, m in ipairs(n.CATALOG.items) do if m.im == 1712 and tostring(m.diff) == 'Mythic' then return m.id end end end)()")
L.execute("n.GetDB().kills[1].encounterID = item(%d).e[1] n.GetDB().kills[1].boss = item(%d).boss n.rev = n.rev + 1" % (argus, argus))
check("a boss it has killed this week is within its power", L.eval("has(%s.items, %d) and not has(%s.early, %d)" % (r, argus, r, argus)))
L.execute("local k = n.GetDB().kills[1] k.time, k.weekEnd = k.time - 30 * 86400, k.weekEnd - 28 * 86400 n.rev = n.rev + 1")
check("...and so is one it has killed a month ago", L.eval("has(%s.items, %d)" % (r, argus)))
L.execute("n.GetDB().kills[1].charKey, n.GetDB().kills[1].char = 'Player-9-9', 'Другой' n.rev = n.rev + 1")
check("...but not one somebody else has killed", L.eval("has(%s.early, %d)" % (r, argus)))
L.execute("n.GetDB().kills = {} fresh()")

# --- the words: which level, and only when it is really too early
L.execute("LEVEL = 12 for _, c in pairs(n.GetDB().chars) do c.level = 12 end fresh()")
check("the level that is promised is the one of the first raid, not of a dungeon, and the first window says the same", L.eval("(n.FirstLevel(%s.early))" % r) == 35 and L.eval("select(2, n.TooLow())") == 35, (L.eval("(n.FirstLevel(%s.early))" % r), L.eval("select(2, n.TooLow())")))
L.execute("LEVEL = 45 for _, c in pairs(n.GetDB().chars) do c.level = 45 end fresh() local old = n.GetRemaining DONE = function() local x = old() local t = {} for k, v in pairs(x) do t[k] = v end t.items = {} for i, e in ipairs(x.items) do t.items[i] = setmetatable({ done = true }, { __index = e }) end return t end n.GetRemaining = DONE low = n.TooLow() n.GetRemaining = old")
check("...everything within its reach done this week: it is not too low", L.eval("low == nil"))

# --- growing up
L.execute("for i = #CHAT, 1, -1 do CHAT[i] = nil end before = #%s.early Fire('PLAYER_LEVEL_UP', 50) settle() after = #%s.early" % (r, r))
check("a level-up: the raids it has grown up to are back at once, while the game still tells the old level", L.eval("after < before and has(%s.items, 971) and n.GetRemaining().level == 50" % r), (L.eval("before"), L.eval("after")))
check("...and the chat says so", "Уровень 50: теперь по силам ещё боссов с маунтами:" in env.chat(), env.chat()[-200:])
L.execute("for i = #CHAT, 1, -1 do CHAT[i] = nil end Fire('PLAYER_LEVEL_UP', 51) settle()")
check("...a level that opens nothing: silence", "по силам" not in env.chat(), env.chat())
L.execute("for _, c in pairs(n.GetDB().chars) do c.level = 45 end LEVEL = 45 fresh()")

# --- /mss add, the entrance
L.execute("for i = #CHAT, 1, -1 do CHAT[i] = nil end done = n.AddManual('Фиракк')")
check("a mark by hand: the boss is known although it is too early", L.eval("done") and "нет в списке" not in env.chat() and "не наш" not in env.chat(), env.chat())
L.execute("n.GetDB().kills = {} fresh()")

# --- the keystone rotation
kings = "(function() for _, m in ipairs(n.CATALOG.items) do if m.im == 1762 then return n.LevelNeed(m) end end end)()"
check("a dungeon of the rotation is as high as the newest ones on mythic", L.eval(kings + ".door") == 90 and L.eval(kings + ".group") and L.eval("(function() for _, m in ipairs(n.CATALOG.items) do if m.im == 1762 then return n.RunGuess(m) end end end)()") is None)
L.execute("C_ChallengeMode = { GetMapTable = function() return {} end } Advance(100) LEVEL = 60 for _, c in pairs(n.GetDB().chars) do c.level = 60 end fresh()")
check("...right after the login the game does not know yet: the list of the addon", L.eval(kings + ".door") == 90)
L.execute("C_ChallengeMode = { GetMapTable = function() return { 11, 12 } end, GetMapUIInfo = function(id) return 'x', id, 1, 1, 1, id == 11 and 1841 or 725 end } Advance(100)")
under = "(function() for _, m in ipairs(n.CATALOG.items) do if m.im == %d then return n.LevelNeed(m) end end end)()"
L.execute("%s.x = 1 settle()" % kings)
check("...the lists follow at once", L.eval("(function() for _, e in ipairs(%s.items) do if e.item.im == 1762 then return true end end end)() and (function() for _, e in ipairs(%s.early) do if e.item.im == 1841 then return true end end end)()" % (r, r)))
L.execute("LEVEL = 45 for _, c in pairs(n.GetDB().chars) do c.level = 45 end fresh()")
check("...which ones the game says itself: another season, another list", L.eval(kings + ".door") == 50 and L.eval((under % 1841) + ".raised") and L.eval((under % 725) + ".from") == 35, (L.eval(kings + ".door"), L.eval((under % 1841) + ".door"), L.eval((under % 725) + ".from")))

own = "{ kind = 'dungeon', id = item(%s).id, diff = 'Mythic / Mythic+' }"
under_id = L.eval("(function() for _, m in ipairs(n.CATALOG.items) do if m.im == 1841 then return m.id end end end)()")
check("a row of the player's own table without the map and the difficulties: the catalog has them", L.eval("n.LevelNeed({ kind = 'dungeon', id = %d, diff = 'Mythic / Mythic+' }).door" % under_id) == 90
      and L.eval("n.LevelNeed({ kind = 'raid', id = 2223, diff = 'Mythic' }).group") and L.eval("n.LevelNeed({ kind = 'raid', id = 987654, diff = 'Mythic' })") is None)

# --- the grid and the plan, with a second character of the highest level
L.execute("""
local db = n.GetDB()
db.chars["Player-1-2"] = { name = "Каэлия", realm = "Ревущий фьорд", classFile = "DRUID", class = "Друид", guid = "Player-1-2", level = 90, seen = time(), since = time() }
db.standalone.skipped = {} fresh()
if not S.frame then ui.Toggle() end settle()
""")
grid = "(function() for _, e in ipairs(P.GridView(n.GetSummary(), n.GetAllRemaining()).list) do if e.values and tostring(e.values.mount):find('Ану', 1, true) then return e end end end)()"
names = [str(c.name) for c in L.eval("n.GetAllRemaining()").values()]
me = str(L.eval("n.GetPlayer().name"))
check("the grid: the needed level in the cell of who is too low, a circle for who can go", names and L.eval(grid + ".early['%s']" % me) == 75 and L.eval(grid + ".names['Каэлия']") is True and not L.eval(grid + ".off"), (names, me))
gtip = [plain(x) for x in L.eval(grid + ".tip").values()]
check("...and in the tooltip", any(x == "Рано по уровню: %s (от 75)" % me for x in gtip), gtip)
L.execute("BTN = CreateFrame('Button', nil, S.listBox) ui.SelectChar(P.ALL_CHARS) settle() E = %s P.InitRow(BTN, E) MARKS = {} for i, m in pairs(BTN.marks) do MARKS[#MARKS + 1] = tostring(m:GetText()) end" % grid)
check("...the number is drawn", any("75" in str(x) for x in L.eval("MARKS").values()), list(L.eval("MARKS").values()))
L.execute("""
WHO = {} MenuUtil = { CreateContextMenu = function(_, make) local root = {} root.CreateTitle = function() end root.CreateDivider = root.CreateTitle root.CreateButton = function() return setmetatable({}, { __index = function() return function() end end }) end
root.CreateCheckbox = function(_, text) WHO[#WHO + 1] = tostring(text) return setmetatable({}, { __index = function() return function() end end }) end make(BTN, setmetatable(root, { __index = function() return function() return setmetatable({}, { __index = function() return function() end end }) end end })) end }
BTN:GetScript("OnClick")(BTN, "RightButton")
""")
check("...its menu has the character too: the tick can be taken off", any(me in plain(x) for x in L.eval("WHO").values()), [plain(x) for x in L.eval("WHO").values()])
can = "(function() for _, m in ipairs(n.GetAttemptsList()) do if m.id == %d then return m.left end end end)()"
check("«who can still go» counts only who is not too low", L.eval(can % 1818) == 1 and L.eval(can % 349) == 2, (L.eval(can % 1818), L.eval(can % 349)))
check("the names on the left: the level beside who is not of the highest one", L.eval("n.LowLevel(45)") == 45 and L.eval("n.LowLevel(90)") is None)
L.execute("ui.SelectChar(nil) n.GetDB().plan = { min = 0, all = false } ui.SelectTab(6) settle() settle()")
plan = [(plain(e.text or ""), plain(e["values"].place) if e["values"] and e["values"].place else "") for e in L.eval("S.planView.list").values()]
check("the plan leaves out what is too early and says how many", any(x[0].startswith("Рано по уровню: %s - " % me) for x in plan) and not any("Амирдрассил" in x[1] or "Анторус" in x[1] for x in plan) and any(x[1] for x in plan), [x for x in plan if "Рано" in x[0]] + plan[:6])
L.execute("LEVEL = 12 for _, c in pairs(n.GetDB().chars) do if c.guid == n.GetPlayer().key or c.name == n.GetPlayer().name then c.level = 12 end end fresh() ui.StartPlan() settle() settle()")
empty = plain(L.eval("S.planView.list[1].text"))
check("...a character of 12: from which level, not «everything is done»", "Пока рано: первый рейд в одиночку - с " in empty, empty)
line = [x[1] for x in rows() if x[0] == "line"]
check("...the same on «Remaining»", any(x.startswith("Пока рано") for x in line) or L.eval("n.GetRemaining().total") > 0, line)

# rares and world bosses live in the open world: "Zul'Aman" of Midnight is a zone, the dungeon of the same name another place
open_world = """(function() local out = {}
  for _, m in ipairs(n.CATALOG.items) do if (m.kind == "rare" or m.kind == "world") and (m.im or n.ItemInstance(m)) then out[#out + 1] = m.id end end
  for _, m in ipairs(n.CATALOG.mounts) do if (m.kind == "rare" or m.kind == "world") and (m.im or n.ItemInstance(m)) then out[#out + 1] = m.id end end
  return table.concat(out, " ") end)()"""
check("no rare and no world boss of the catalog stands in a dungeon", L.eval(open_world) == "", L.eval(open_world))
check("...nor does one from a list of an older companion app, with the number of the dungeon", L.eval("n.ItemInstance({ kind = 'rare', im = 568, place = \"Zul'Aman\" }) == nil"))
check("a rare of the zone Zul'Aman: its level is the zone's (83), not the old dungeon's", L.eval("n.LevelNeed(item(2760)).door") == 83, L.eval("n.LevelNeed(item(2760)).door"))

bad = {}
for lang in ("ruRU", "enUS", "deDE", "frFR", "esES", "ptBR"):
    L.execute("n.SetLanguage('%s') settle()" % lang)
    said = [str(L.eval("n.LevelText(item(%d))" % i)) for i in (425, 2223, 473, 265)]
    if any("%" in x or "nil" in x for x in said) or len(set(said)) != 4:
        bad[lang] = said
check("the levels in words, in six languages", not bad, bad)
check("no errors on the way", L.eval("n.lastError == nil"), L.eval("n.lastError and n.lastError.text"))
env.finish()
