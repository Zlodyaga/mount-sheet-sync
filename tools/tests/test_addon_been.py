"""Mount Sheet Sync 3.3.0: «План» goes behind a story only with a character that has already been there itself (31.12.2026, the player's
request: his plan sent a character to Operation: Mechagon, and the island was not open to it).

    python3 test_addon_been.py
"""
from addon_env import start

env = start(with_sheet=False)
L, ns, check, ev = env.L, env.ns, env.check, env.L.eval

L.execute("""
ns, db, UI, S = MSS_NS, MountSheetSyncDB, MSS_NS.UI, MSS_NS.UI.state
ME, ALT = "Эйра-Ревущий фьорд", "Элтара-Ревущий фьорд"
Enum = { UIMapType = { Continent = 2 } }
C_Map = { GetBestMapForUnit = function() return 85 end, GetPlayerMapPosition = function() end,
  GetMapInfo = function(id) return { mapID = id, mapType = 3, name = "Zone" .. id } end, GetMapChildrenInfo = function() return {} end }
local list = {}
for id, m in pairs({ [946] = { 1712, "Анторус" }, [1178] = { 2097, "Мехагон" }, [67] = { 725, "Каменные Недра" }, [759] = { 603, "Ульдуар" },
  [1182] = { 2286, "Смертельная тризна" }, [1193] = { 2450, "Святилище Господства" }, [1180] = { 2217, "Ни'алота" }, [362] = { 1098, "Престол Гроз" } }) do
  list[#list + 1] = { id = id, map = m[1], name = m[2] }
end
db.journal = { instances = list, encounters = {} }
for _, c in pairs(db.chars) do c.level = 90 end
UnitLevel = function() return 90 end
db.plan = { min = 0, out = true }
ns.rev = ns.rev + 1
UI.Toggle() UI.SelectTab(6)
function Plan(all)   -- the places in the plan and, after a line, the ones left out for want of a visit
  db.plan.all = all or nil
  for _, b in ipairs(S.planChips) do if b._text == (all and ns.L.plan_all or ns.L.plan_one) then b:GetScript("OnClick")(b) end end
  UI.StartPlan(true)
  for i = 1, 60 do RunTimers() end
  local got, out = {}, {}
  for _, e in ipairs(S.planView.list) do
    if e.plan and e.instance and (ns.ACCESS[e.instance] or e.instance == 759) then
      local to = e.closed and out or not e.out and got
      if to then to[e.instance] = true end
    end
  end
  local function text(t) local n = {} for id in pairs(t) do n[#n + 1] = id end table.sort(n) return table.concat(n, " ") end
  return text(got) .. " | " .. text(out)
end
function Row(inst) for _, e in ipairs(S.planView.list) do if e.closed and e.instance == inst then return e end end end
function Stats(t) GetStatistic = function(id) return t[id] and tostring(t[id]) or "--" end ns.ScanStatistics(ns.RememberCharacter()) end
function Forget() for _, c in pairs(db.chars) do c.been, c.stats = nil, nil end ns.rev = ns.rev + 1 end
function Enter(map, diff, kind, group)
  IsInGroup = function(what) return group and (what == nil or what == group) or false end
  LE_PARTY_CATEGORY_INSTANCE = 2
  MOCK.inst = { name = "x", type = kind, diff = diff, max = 5, id = map }
  ns.RunsOnZone()
end
""")
first = ev("Plan()")
check("nobody has been anywhere: Ulduar is in the plan, nothing behind a story is, and the plan says so",
      first == "759 | 67 362 946 1178 1180 1182 1193", first)
check("...the row explains itself and a click tells what opens the way",
      ev("Row(1178).tip[#Row(1178).tip] == ns.L.tip_plan_closed and Row(1178).route and Row(1178).instance == 1178"), ev("Row(1178).tip[1]"))
L.execute("C_QuestLog = { IsQuestFlaggedCompleted = function() return true end }")
check("the quests are done, but no kill and no visit: still not in the plan", ev("Plan()") == first, ev("Plan()"))
L.execute("C_QuestLog = { IsQuestFlaggedCompleted = function() return false end }")

# --- the game's own counters
L.execute("Stats({ [12118] = 9, [14056] = 3, [14402] = 5, [15144] = 2 })")
check("kills of the Raid Finder, of the finder's heroic wing and on normal difficulty prove nothing", ev("Plan()") == first, ev("Plan()"))
L.execute("Stats({ [13620] = 1 })")
check("King Mechagon killed on mythic long before the add-on: Mechagon is in the plan", ev("Plan()") == "759 1178 | 67 362 946 1180 1182 1193", ev("Plan()"))
check("...only for this character", ev("Plan(true)") == "759 1178 | 67 362 946 1178 1180 1182 1193" and "Элтара" in ev("Row(1178).tip[1]")
      and "Эйра" not in ev("Row(1178).tip[1]"), ev("Row(1178).tip[1]"))
check("...the row about both names both", ev("Row(67).tip[1]").endswith("Элтара, Эйра") or ev("Row(67).tip[1]").endswith("Эйра, Элтара"), ev("Row(67).tip[1]"))
L.execute("Forget() db.chars[ALT].stats = { [11957] = 2 }")
check("the counters another character's login left before 3.3.0 count at once", ev("Plan(true)") == "759 946 | 67 362 946 1178 1180 1182 1193", ev("Plan(true)"))

# --- a visit
L.execute("Forget() Enter(2286, 2, 'party', 2)")
check("The Necrotic Wake on heroic with a group of the finder: no proof", ev("Plan()") == first, ev("Plan()"))
L.execute("Enter(2286, 2, 'party')")
check("...on foot: it is", ev("Plan()") == "759 1182 | 67 362 946 1178 1180 1193", ev("Plan()"))
L.execute("Enter(1712, 17, 'raid', 2)")
check("Antorus in the Raid Finder: no proof", "946" in ev("Plan()").split("|")[1], ev("Plan()"))
L.execute("Enter(1712, 0, 'raid') MOCK.inst.diff = 14 Advance(3) RunTimers()")
check("...on normal, the game named the difficulty later: it is", ev("Plan()") == "759 946 1182 | 67 362 1178 1180 1193", ev("Plan()"))

# --- the log
L.execute("""
Forget()
MOCK.inst = { name = "", type = "none", diff = 0, max = 0, id = 1 }
ns.RunsOnZone()
local me, alt = ns.GetPlayer().key, db.chars[ALT].guid
function kill(who, place, diff, kind, id, finder) db.kills[#db.kills + 1] = { id = id, finder = finder, charKey = who, char = "x", kind = kind, boss = "x", instance = place, difficultyID = diff,
  time = time() - 864000, weekEnd = ns.WeekEnd() - 604800 } end
kill(me, "Каменные Недра", 1, "party", "K-1", true)
kill(me, "Каменные Недра", 2, "party", "L-2")
ns.RememberAccess()
FINDER = Plan()
kill(me, "Каменные Недра", 1, "party", "K-3")
kill(me, "Смертельная тризна", 24, "party", "K-4")
kill(alt, "Мехагон", 23, "party", "K-5")
kill("nobody", "Анторус", 16, "raid", "K-6")
ns.RememberAccess()
""")
check("the Stonecore done in a group of the finder, or known only from the game's saves: no proof", ev("FINDER") == first, ev("FINDER"))
check("kills of the log before 3.3.0: the Stonecore on normal is enough, Timewalking is not", ev("Plan()") == "67 759 | 362 946 1178 1180 1182 1193", ev("Plan()"))
# the Stonecore has no lockout: it is one stop, and Эйра can go there - nothing to say about Элтара
check("...each to its own character", ev("Plan(true)") == "67 759 1178 | 362 946 1178 1180 1182 1193", ev("Plan(true)"))

# a kill in a group of the finder is written down as one
L.execute("""
Forget()
local n = #db.kills
Enter(725, 1, "party", 2) Fire("ENCOUNTER_END", 1059, "Камнешкур", 1, 5, 1) RunTimers()
WITH = #db.kills == n + 1 and db.kills[n + 1].finder == true
Advance(900) Enter(725, 1, "party") Fire("ENCOUNTER_END", 1059, "Камнешкур", 1, 5, 1) RunTimers()
ALONE = #db.kills == n + 2 and db.kills[n + 2].finder == nil
MOCK.inst = { name = "", type = "none", diff = 0, max = 0, id = 1 } ns.RunsOnZone()
""")
check("a kill in a group of the finder is marked in the log, one's own is not", ev("WITH") and ev("ALONE"), (ev("WITH"), ev("ALONE")))

# --- the marks: a pin on such a place is no "nothing left here now"
L.execute("""
Forget()
local key
for _, c in ipairs(ns.GetAllRemaining()) do if c.current then key = c.who.key end end
for _, m in ipairs(ns.CATALOG.items) do if m.im == 2097 and not key:find("|") then db.plan.pin = { [key .. "|dungeon|1178|"] = true } end end
""")
ev("Plan()")
check("a pin on a place it has not been to: the row says why, not that everything is dead there",
      ev("Row(1178) ~= nil") and not any(ns.L.tip_plan_idle in str(t) for e in L.globals().S.planView.list.values() if e.tip for t in e.tip.values()))
L.execute("db.plan.pin = nil")

# --- the way there
L.execute("""
function Go(inst) local from = #CHAT UI.private.ShowRoute({ route = true, instance = inst, placeName = "Место" }) return table.concat(CHAT, "\\n", from + 1) end
Forget()
""")
check("the way to Mechagon: a note about the quests of the island", "Мехагоне" in ev("Go(1178)"), ev("Go(1178)"))
check("...to the Necrotic Wake: how to open the Shadowlands", "Могрейна" in ev("Go(1182)"), ev("Go(1182)"))
check("...to the Sanctum: that and the road", "Могрейна" in ev("Go(1193)") and "Десмотарон" in ev("Go(1193)"), ev("Go(1193)"))
check("...to Antorus: first what to do", "Рука судьбы" in ev("Go(946)"), ev("Go(946)"))
L.execute("ns.CharInfo(ns.GetPlayer().key).been = { [1178] = true, [1182] = true, [1193] = true, [946] = true }")
said = [ev("Go(%d)" % i) for i in (1178, 1182, 1193, 946)]
check("it has been there: no word about the quests, even when the game does not remember them", not any(w in s for s in said for w in ("Мехагоне", "Могрейна", "Рука судьбы")), said)
# --- the Isle of Thunder: a world of its own, one gets there by a portal from the faction's camp
L.execute("""
Forget()
PIN, HERE, SIDE = nil, 85, "Horde"
local zones = { [388] = "Танлунские степи", [504] = "Остров Грома", [85] = "Оргриммар" }
C_Map.GetBestMapForUnit = function() return HERE end
C_Map.GetMapInfo = function(id) return { mapID = id, mapType = 3, name = zones[id] or "Zone" .. id, parentMapID = id == 85 and 12 or 424 } end
C_Map.CanSetUserWaypointOnMap = function() return true end
C_Map.SetUserWaypoint = function(p) PIN = p end
C_Map.GetUserWaypoint = function() end
UiMapPoint = { CreateFromCoordinates = function(map, x, y) return { map = map, x = x, y = y } end }
C_SuperTrack = { SetSuperTrackedUserWaypoint = function() end, IsSuperTrackingAnything = function() return false end }
UnitFactionGroup = function() return SIDE, SIDE end
function At() return PIN and PIN.map .. " " .. PIN.x .. " " .. PIN.y or "-" end
FIRST = Go(362) CAMP = At() PIN = nil AGAIN = Go(362) SAME = At()
ns.CharInfo(ns.GetPlayer().key).been = { [362] = true }
PIN = nil WAY = Go(362) PORTAL = At()
SIDE = "Alliance" Go(362) OTHER = At()
HERE = 504 local from = #CHAT Fire("ZONE_CHANGED_NEW_AREA") Advance(5) RunTimers() INSIDE, ON = table.concat(CHAT, "\\n", from + 1), At()
PIN = nil Go(362) STRAIGHT = At()
Forget() Advance(100) PIN = nil NOQUEST = Go(362) .. At()          -- it stands there: the way is open, whatever the game says of the quest
HERE = 885 PIN = nil ARGUS = Go(946) .. At()
HERE = 1462 PIN = nil ISLAND = Go(1178) .. At()
HERE = 1527 PIN = nil NYALOTHA = Go(1180) .. At()     -- the zone is open to all, the door is not
HERE = 863 PIN = nil UNDERROT = Go(1022)
HERE = 85 PIN = nil
local boss = { route = true, world = true, bossName = "Налак", encounter = 814 }
C_EncounterJournal = { GetEncountersOnMap = function(map) return map == 504 and { { encounterID = 814, mapX = 0.6, mapY = 0.37 } } or {} end }
C_Map.GetMapChildrenInfo = function() return { { mapID = 504 } } end
from = #CHAT UI.private.ShowRoute(boss) NALAK, NPIN = table.concat(CHAT, "\\n", from + 1), At()
HERE = 504 from = #CHAT Fire("ZONE_CHANGED_NEW_AREA") Advance(5) RunTimers() NIN, NON = table.concat(CHAT, "\\n", from + 1), At()
HERE = 85 C_Map.GetMapChildrenInfo = function() return {} end
""")
check("the Throne of Thunder, never been there: what to do first and a pin at the camp of the faction; once more - the portal in the same camp",
      "Гарнизона Шадо-Пан" in ev("FIRST") and "Следующий шаг" in ev("FIRST") and ev("CAMP") == ev("SAME") == "388 0.506 0.734" and "Путь к порталу на Остров Грома (Танлунские степи)" in ev("AGAIN"),
      [ev(x) for x in ("FIRST", "CAMP", "AGAIN", "SAME")])
check("...been there: straight to the portal of one's own faction", "сначала нужно" not in ev("WAY") and ev("PORTAL") == "388 0.506 0.734" and ev("OTHER") == "388 0.497 0.687",
      [ev(x) for x in ("WAY", "PORTAL", "OTHER")])
check("...on the island the way goes on to the entrance by itself; standing there it begins with it", "Остров Грома: теперь путь ко входу" in ev("INSIDE") and ev("ON").startswith("504 0.6383")
      and ev("STRAIGHT").startswith("504 0.6383"), [ev(x) for x in ("INSIDE", "ON", "STRAIGHT")])
check("standing in the zone itself: no word about the quests, straight to the entrance", ev("NOQUEST").endswith("504 0.6383 0.3204") and "нужно" not in ev("NOQUEST") and "нужно" not in ev("ARGUS")
      and " 0." in ev("ARGUS") and "учти" not in ev("ISLAND") and " 0." in ev("ISLAND"), [ev(x) for x in ("NOQUEST", "ARGUS", "ISLAND")])
check("...but where the door itself is closed, the zone proves nothing", "сначала нужно" in ev("NYALOTHA") and "Назмир" in ev("UNDERROT"), [ev("NYALOTHA"), ev("UNDERROT")])
check("Nalak lives there too: the portal first, then the boss, and not a word about an entrance", "к порталу" in ev("NALAK") and ev("NPIN") == "388 0.497 0.687" and ev("NON") == "504 0.6 0.37"
      and "вход" not in ev("NIN"), [ev(x) for x in ("NALAK", "NPIN", "NIN", "NON")])
L.execute("Forget() Stats({ [8150] = 1 })")
check("Horridon killed on normal long ago: the raid is in the plan", ev("Plan()") == "362 759 | 67 946 1178 1180 1182 1193", ev("Plan()"))
L.execute("Forget() Stats({ [8148] = 4 }) Enter(1098, 7, 'raid', 2)")
check("...in the Raid Finder: no proof", ev("Plan()") == first, ev("Plan()"))

# --- a row about another character: this one has been there, that one has not
L.execute("""
Forget() Stats({ [13620] = 1 }) Plan(true)
PIN = nil
local from = #CHAT UI.private.ShowRoute(Row(1178)) HOW, NOPIN = table.concat(CHAT, "\\n", from + 1), PIN == nil
Forget() Plan(true)
from = #CHAT UI.private.ShowRoute(Row(1178)) MINE = table.concat(CHAT, "\\n", from + 1)
""")
check("a click on the row of another character says how that one gets in, though this one has been there", "Элтара. Что нужно: на остров Мехагон" in ev("HOW") and ev("NOPIN"), ev("HOW"))
check("...on a row with one's own name everything is as it was", "учти - на остров Мехагон" in ev("MINE"), ev("MINE"))
check("no error in the chat", "rror" not in env.chat(), env.chat()[-300:])
env.finish()
