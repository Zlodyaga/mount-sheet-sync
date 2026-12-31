"""Mount Sheet Sync 3.3.0: what cannot be had now («Сейчас не добыть»), the keystone rotation of the season, saves that open every day or have
no end, keystones without a save, and Raid Finder, where another boss may have the mount (31.12.2026).

    python3 test_addon_closed.py
"""
from addon_env import start
from window_helpers import plain

HELP = r"""
n, ui, S, P = MSS_NS, MSS_NS.UI, MSS_NS.UI.state, MSS_NS.UI.private
n.UsesListWords = function() return true end
LEVEL, DAILY = 90, 5 * 3600
UnitLevel = function() return LEVEL end
GetMaxLevelForPlayerExpansion = function() return 90 end
C_DateAndTime = C_DateAndTime or {}
C_DateAndTime.GetSecondsUntilDailyReset = function() return DAILY end
function settle() for _ = 1, 60 do RunTimers() end end
local j, seen = { encounters = {}, instances = {} }, {}
for _, m in ipairs(n.CATALOG.items) do
  if m.im and not seen[m.im] then seen[m.im] = true j.instances[#j.instances + 1] = { id = m.im, name = n.Shown(m, "place"), map = m.im } end
  if m.je and m.im then j.encounters[#j.encounters + 1] = { j = m.je, i = m.im, id = m.e and m.e[1] } end
end
n.GetDB().journal = j
function fresh() n.rev = n.rev + 1 n.BuildStandalone() n.OnChange() settle() end
function row(id, kind) for _, m in ipairs(n.CATALOG.items) do if m.id == id and (not kind or m.kind == kind) then return m end end end
function where(id, kind)   -- in which list of this character the row is now
  local r = n.GetRemaining()
  for _, name in ipairs({ "items", "closed", "early", "marked", "off", "skipped" }) do
    for _, e in ipairs(r[name] or {}) do
      local m = e.item or e
      if m.id == id and (not kind or m.kind == kind) then return name .. (e.done and " done" or "") end
    end
  end
  return "nowhere"
end
function Kill(map, enc, name, diff, kind)
  Advance(100)
  MOCK.inst = { name = "x", type = kind or "party", diff = diff, max = 5, id = map }
  Fire("ENCOUNTER_END", enc, name, diff, 5, 1) settle()
  local k = n.GetDB().kills
  return k[#k]
end
function tries(id) for _, m in ipairs(n.GetAttemptsList()) do if m.id == id and m.kind ~= "world" then return m.n end end end
function Enter(map, diff, kind)
  for i = #CHAT, 1, -1 do CHAT[i] = nil end
  MOCK.inst = { name = "x", type = kind or "party", diff = diff, max = 5, id = map } Fire("PLAYER_ENTERING_WORLD") settle()
  local out = {} for i, x in ipairs(CHAT) do out[i] = tostring(x) end
  MOCK.inst = { name = "Даларан", type = "none", diff = 0, max = 0, id = 1 } Fire("ZONE_CHANGED_NEW_AREA") Advance(700)
  return table.concat(out, "\n")
end
function folds()
  local out = {}
  for _, e in ipairs(P.RemainingView(n.GetRemaining(), true).list) do if e.fold then out[#out + 1] = tostring(e.text) end end
  return table.concat(out, "; ")
end
fresh()
"""

env = start(guard=False, with_sheet=False, before="MountSheetSyncDB = nil MountSheetSyncProgram = nil")
L, check = env.L, env.check
L.execute(HELP)
where = lambda *a: L.eval("where")(*a)

# ------------------------------------------------------------ out of the list and out of the count
check("both hawkstriders of the dungeons that have left the season and the Oculus are not in the list of a character of level 90",
      [where(2817), where(2805), where(247, "dungeon")] == ["closed"] * 3, [where(2817), where(2805), where(247, "dungeon")])
check("...Malygos, who has the same Blue Drake, is", where(247, "raid") == "items")
check("...the dungeons of the season are too", [where(3058), where(1040)] == ["items"] * 2, [where(3058), where(1040)])
total = L.eval("n.GetRemaining().total")
L.execute("LEVEL = 30 fresh()")
check("a character of level 30 gets into the random heroics of Lich King: the Oculus is in its list", where(247, "dungeon") == "items" and where(2817) in ("closed", "early"), (where(247, "dungeon"), where(2817)))
L.execute("LEVEL = 31 fresh()")
check("...of level 31 no more", where(247, "dungeon") == "closed", where(247, "dungeon"))
L.execute("LEVEL = 90 fresh()")

# ------------------------------------------------------------ a folded line, the condition says why
L.execute("""
ui.Toggle() ui.SelectChar(n.GetRemaining().name) ui.SelectTab(1) settle()
FOLD = nil
for _, e in ipairs(P.RemainingView(n.GetRemaining(), true).list) do if e.fold and tostring(e.text):find("^Сейчас не добыть") then FOLD = FOLD or e end end
""")
check("«Осталось»: one folded line, no number of it in the week's count", "Сейчас не добыть: 3" in plain(L.eval("folds()")) and L.eval("n.GetRemaining().total") == total, (plain(L.eval("folds()")), total))
L.execute("""
local b S.listBox:ForEachFrame(function(f) b = b or f end)
local keep = b.elem b.elem = FOLD b:GetScript("OnClick")(b, "LeftButton") b.elem = keep settle()
ROWS, RULE, REPEATED = {}, {}, 0
for _, e in ipairs(P.RemainingView(n.GetRemaining(), true).list) do
  local place = e.values and e.dim and e.instance
  if place == 2811 or place == 2805 or place == 578 then ROWS[#ROWS + 1] = place RULE[place] = e.ruleTip end
end
""")
check("...open: the three rows, each says why", sorted(L.eval("ROWS").values()) == [578, 2805, 2811] and "эпохальный режим этого подземелья закрыт" in str(L.eval("RULE[2811]")) and "30-го уровня" in str(L.eval("RULE[578]")),
      (list(L.eval("ROWS").values()), L.eval("RULE[2811]"), L.eval("RULE[578]")))
check("the tip of the catalog is not said beside it", L.eval("select(2, n.DropRule(row(2817)))") is True and L.eval("n.DropRule(row(3058))") is None)

# ------------------------------------------------------------ «Попытки», the grid, the plan, a mark by hand
check("«Попытки»: nobody can do it this week - «-», not «0/1»", L.eval("(function() for _, m in ipairs(n.GetAttemptsList()) do if m.id == 2817 then return m.nobody end end end)()") is True)
L.execute("""
SUM = n.GetSummary() INGRID = {}
for _, r in ipairs(SUM.rows or {}) do local it = r.item if it and (it.id == 2817 or it.id == 2805) then INGRID[#INGRID + 1] = it.id end end
n.GetDB().plan = { min = 240 } ui.SelectTab(6) settle() settle() PLANNED = {}
for _, e in ipairs(S.planView.list) do if e.instance == 2811 or e.instance == 2805 or e.instance == 578 then PLANNED[#PLANNED + 1] = e.instance end end
""")
check("...no row in the grid of all characters, no stop in the plan", len(L.eval("INGRID")) == 0 and len(L.eval("PLANNED")) == 0, (list(L.eval("INGRID").values()), list(L.eval("PLANNED").values())))

# ------------------------------------------------------------ at the entrance
oculus = plain(L.eval("Enter(578, 2)"))
check("the Oculus at level 90: the mount is not promised, the reason is said", "Здесь маунт" not in oculus and "30-го уровня" in oculus, oculus)
normal = plain(L.eval("Enter(578, 1)"))
check("...another difficulty would not help and is not advised", "Не та сложность" not in normal, normal)
L.execute("LEVEL = 30 fresh()")
low = plain(L.eval("Enter(578, 2)"))
check("...at level 30 it is promised", "Здесь маунт: Синий дракон" in low and "Важно: " in low, low)
L.execute("LEVEL = 90 fresh()")

# ------------------------------------------------------------ the game itself names the season
L.execute("""
C_ChallengeMode = { GetMapTable = function() return { 1, 2 } end,
  GetMapUIInfo = function(id) return "x", id, 1800, 1, 1, id == 1 and 2811 or 2805 end }
Advance(100) fresh() settle() fresh()
""")
check("a season with these dungeons: the rows are back, those that have left it are closed", [where(2817), where(2805), where(3058)] == ["items", "items", "closed"], [where(2817), where(2805), where(3058)])
check("...an old dungeon never closes: Kings' Rest is only without keystones", where(1040) == "items" and "ключами" not in str(L.eval("n.HowOften(row(1040))")) and "ключами" in str(L.eval("n.HowOften(row(2817))")),
      (where(1040), L.eval("n.HowOften(row(1040))"), L.eval("n.HowOften(row(2817))")))

# ------------------------------------------------------------ how often the save opens
two = start(guard=False, with_sheet=False, before="MountSheetSyncDB = nil MountSheetSyncProgram = nil")
T = two.L
T.execute(HELP)
cycles = {i: T.eval("(n.DungeonCycle(row(%d)))" % i) for i in (1481, 1445, 3058, 1040, 2119, 1053, 185, 883)}
check("resets by the game's tables: heroic of Tazavesh and Plaguefall at once, mythic of the rotation every day, other mythic once a week, old heroic every day",
      cycles == {1481: "repeat", 1445: "repeat", 3058: "daily", 1040: "daily", 2119: "daily", 1053: None, 185: "daily", 883: None}, cycles)
check("«again and again» names the difficulty it is true for", "сложность - героическая" in str(T.eval("n.RepeatText(row(1481))")) and "сложность - обычная" in str(T.eval("n.RepeatText(row(69))")),
      (T.eval("n.RepeatText(row(1481))"), T.eval("n.RepeatText(row(69))")))
T.execute("""
DAZAR = row(1040) before = tries(1040)
KEY = Kill(1762, DAZAR.e[1], DAZAR.boss, 8)
AFTERKEY, NKEY = where(1040), tries(1040)
SAVE = Kill(1762, DAZAR.e[1], DAZAR.boss, 23)
AFTERSAVE, NSAVE = where(1040), tries(1040)
DAY = SAVE.daily
Advance(DAILY + 60) DAILY = 86400 - 60 fresh()
NEXTDAY = where(1040)
AGAIN = Kill(1762, DAZAR.e[1], DAZAR.boss, 23) NAGAIN = tries(1040)
""")
check("a keystone run is an attempt, but the row stays open: there is no save", T.eval("AFTERKEY") == "items" and T.eval("NKEY - before") == 1, (T.eval("AFTERKEY"), T.eval("NKEY - before")))
check("...the mythic run closes it till tomorrow and is written down as such", T.eval("AFTERSAVE") == "items done" and T.eval("NSAVE - before") == 2 and T.eval("DAY") is True, (T.eval("AFTERSAVE"), T.eval("DAY")))
check("...the next day the row is open and the kill counts again", T.eval("NEXTDAY") == "items" and T.eval("NAGAIN - before") == 3, (T.eval("NEXTDAY"), T.eval("NAGAIN - before")))
T.execute("""
SOLEA = row(1481) s0 = tries(1481)
Kill(2441, SOLEA.e[1], SOLEA.boss, 2) Kill(2441, SOLEA.e[1], SOLEA.boss, 2) S2 = tries(1481) - s0 OPEN = where(1481)
UNDER = row(1053) u0 = tries(1053) UREC = Kill(1841, UNDER.e[1], UNDER.boss, 23) UOPEN = where(1053)
""")
check("Tazavesh on heroic twice in a row: two attempts, the row is never done", T.eval("S2") == 2 and T.eval("OPEN") == "items", (T.eval("S2"), T.eval("OPEN")))
check("a dungeon outside the rotation: done for the week, no mark of a daily save", T.eval("UOPEN") == "items done" and T.eval("UREC.daily") is None, (T.eval("UOPEN"), T.eval("UREC.daily")))

# ------------------------------------------------------------ Raid Finder
T.execute("""
MEKKA, JAINA, SASS = row(1217), row(1219), row(899)
function raid(enc, name, diff) return Kill(MEKKA.im, enc, name, diff, "raid") end
g0 = tries(1217) raid(2276, MEKKA.boss, 17) M17 = tries(1217) - g0
raid(2281, JAINA.boss, 17) J17 = tries(1217) - g0
raid(2281, JAINA.boss, 14) J14 = tries(1217) - g0
FREE = where(1217)
raid(2276, MEKKA.boss, 14) M14 = tries(1217) - g0
s0 = tries(899) Kill(1676, SASS.e[1], SASS.boss, 17, "raid") S17 = tries(899) - s0 SOPEN = where(899)
Kill(1676, SASS.e[1], SASS.boss, 15, "raid") S15 = tries(899) - s0
""")
check("the G.M.O.D.: in Raid Finder Mekkatorque does not have it, Jaina does; on normal it is he, not she",
      (T.eval("M17"), T.eval("J17"), T.eval("J14"), T.eval("M14")) == (0, 1, 1, 2), (T.eval("M17"), T.eval("J17"), T.eval("J14"), T.eval("M14")))
check("the Abyss Worm drops in Raid Finder too: an attempt, and the difficulties of the week stay open", T.eval("S17") == 1 and T.eval("SOPEN") == "items" and T.eval("S15") == 2, (T.eval("S17"), T.eval("SOPEN"), T.eval("S15")))
T.execute("n.GetDB().kills = {} Advance(8 * 86400) fresh() DOOR = Enter(MEKKA.im, 17, 'raid')")   # another week: Jaina is alive again
door = plain(T.eval("DOOR"))
check("at the entrance of Raid Finder the right boss is named", "ГМЖС (Леди Джайна Праудмур" in door and "Меггакрут" not in door, door)
T.execute("""
local function week() n.GetDB().kills = {} Advance(8 * 86400) fresh() end   -- a new week, an empty log
function hint(boss) local out = {} for _, l in ipairs(n.BossHintLines(boss)) do out[#out + 1] = l:gsub("|T.-|t ", ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "") end return table.concat(out, " / ") end
HINT_J, HINT_M = hint(JAINA.boss), hint(MEKKA.boss)
week() for _, d in ipairs({ 14, 15, 16 }) do raid(2276, MEKKA.boss, d) end NOTE_M = Enter(MEKKA.im, 17, "raid")
week() raid(2281, JAINA.boss, 17) NOTE_J, NOTE_N = Enter(MEKKA.im, 17, "raid"), Enter(MEKKA.im, 14, "raid")
week() for _, d in ipairs({ 14, 15, 16 }) do Kill(1676, SASS.e[1], SASS.boss, d, "raid") end NOTE_S = Enter(1676, 17, "raid")
Kill(1676, SASS.e[1], SASS.boss, 17, "raid") NOTE_S2 = Enter(1676, 17, "raid")
""")
check("entering Raid Finder: Mekkatorque killed on every other difficulty closes nothing there, Jaina killed in it does; on normal it is the other way round",
      "Джайна" in T.eval("NOTE_M") and "ГМЖС" not in T.eval("NOTE_J") and "Меггакрут" in T.eval("NOTE_N"), (T.eval("NOTE_M"), T.eval("NOTE_J"), T.eval("NOTE_N")))
check("...the same boss on both (the Abyss Worm): Raid Finder has a save of its own", "бездны" in T.eval("NOTE_S") and "бездны" not in T.eval("NOTE_S2"), (T.eval("NOTE_S"), T.eval("NOTE_S2")))
check("the Adventure Guide: the page of Jaina has the G.M.O.D. too, and both pages say when", "ГМЖС" in T.eval("HINT_J") and "(только в поиске рейда)" in T.eval("HINT_J")
      and "(кроме поиска рейда)" in T.eval("HINT_M") and "только" not in T.eval("HINT_M"), (T.eval("HINT_J"), T.eval("HINT_M")))

T.execute("""
n.GetDB().guildOld = true
function goals()
  local out = {}
  for _, c in ipairs(n.GetAllRemaining()) do
    if c.current then for _, v in ipairs(n.GroupGoals(c, true)) do if v.m.id == 2817 or v.m.id == 2805 or v.m.id == 247 and v.m.kind == "dungeon" then out[#out + 1] = v.m.id end end end
  end
  return #out
end
GOALS = goals() n.ToggleHidden("dungeon") fresh() HIDDEN = goals() n.ToggleHidden("dungeon") fresh()
""")
check("the guild's goals: what is not to be had now is not offered, with the dungeons hidden on «Remaining» either", (T.eval("GOALS"), T.eval("HIDDEN")) == (0, 0), (T.eval("GOALS"), T.eval("HIDDEN")))

# ------------------------------------------------------------ King Mechagon: the usual fight looks the same
T.execute("""
KING = row(1227) COUNTED = false for _, m in ipairs(n.GetAttemptsList()) do COUNTED = COUNTED or m.id == 1227 end
MECHA = Enter(2097, 23)
""")
mecha = plain(T.eval("MECHA"))
check("the mount of the hard mode is not counted: no false chance after usual kills", T.eval("COUNTED") is False and T.eval("KING.p") is None)
check("...at the entrance the boss, how the hard mode begins and the chance are said", "Важно: Король Мехагон даёт маунта только в усложнённом бою" in mecha and "20% на каждого игрока" in mecha and "%%" not in mecha, mecha)

for e in (two,):
    check("no errors", "ошибка:" not in e.chat(), e.chat()[-300:])
env.finish()
