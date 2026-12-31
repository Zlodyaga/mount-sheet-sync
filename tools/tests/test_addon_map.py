"""Mount Sheet Sync 3.0.7: routes and spawn points of rares on the world map (Map.lua, Routes.lua) — the icon is there
only on a map with an uncollected mount that has data, nothing stays drawn on another map, what was switched on comes
back with the map, several mounts of one map are switched one by one.

    python3 test_addon_map.py
"""
from addon_env import start

env = start()
L, g, ns, check = env.L, env.g, env.ns, env.check
check("without the world map the layer waits (nothing breaks at login)", ns.InitMapRoutes() is False)
L.execute("""
WorldMapFrame = MockNewRegion("Frame", "WorldMapFrame", UIParent)
WorldMapFrame.ScrollContainer = MockNewRegion("Frame", nil, WorldMapFrame)
CANVAS = MockNewRegion("Frame", nil, WorldMapFrame.ScrollContainer)
CANVAS:SetSize(1000, 600)
MAPID = 120
function WorldMapFrame:GetCanvas() return CANVAS end
function WorldMapFrame:GetMapID() return MAPID end
function WorldMapFrame:AddDataProvider(p) PROVIDER = p end
function WorldMapFrame:GetPinFrameLevelsManager()
  return { GetValidFrameLevel = function(self, kind) LEVEL_ASKED = kind; return 2500 end }
end
MapCanvasDataProviderMixin = {}
function CreateFromMixins(m) local t = {} for k, v in pairs(m) do t[k] = v end return t end
function GoTo(id) MAPID = id; PROVIDER:OnMapChanged() end
function Drawn() local a, b, c, d, e = MSS_NS.MapRoutesDrawn(); return { lines = a, dots = b, map = c, button = d, seen = e } end
function Click() local b = MountSheetSyncMapButton; b:GetScript("OnClick")(b) end
""")
check("with the world map the layer is made", ns.InitMapRoutes() is True and g.PROVIDER is not None)
d = g.Drawn()
check("Storm Peaks, the proto-drake is not collected: the icon is there, nothing is drawn until it is clicked",
      d.button and d.lines == 0 and d.dots == 0, (d.button, d.lines, d.dots))
overlay = [r for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)] if r._type == "Frame" and r._parent is not None and r._parent._uid == g.CANVAS._uid][0]
check("the layer sits at a map pin level, above the textures of explored land (not just above the canvas)",
      overlay._level == 2500 and str(g.LEVEL_ASKED) == "PIN_FRAME_LEVEL_AREA_POI", (overlay._level, g.LEVEL_ASKED))
g.Click()
d = g.Drawn()
lines = [r for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)] if r._type == "Line" and r._shown]
check("one mount on the map: a click draws its four routes as lines and its four spawn points",
      d.lines > 40 and d.dots == 4 and d.map == 120 and g.MountSheetSyncDB.routes[120][265] is True, (d.lines, d.dots, d.map))
check("…a line starts at its spawn point, in the canvas's own units (52, 34 of a 1000 x 600 canvas)",
      abs(lines[0]._start[1] - 520) < 0.01 and abs(lines[0]._start[2] + 204) < 0.01, list(lines[0]._start.values()))
check("…four routes — four colours", len({tuple(round(c, 2) for c in list(l._color.values())[:3]) for l in lines}) == 4)
g.CANVAS._scale = 0.5
g.PROVIDER.OnCanvasScaleChanged(g.PROVIDER)
check("zoomed out to a half: the lines are twice as thick in canvas units, so they look the same", lines[0]._thickness == 6, lines[0]._thickness)
g.GoTo(947)
d = g.Drawn()
check("another map without such a mount: no icon and nothing left drawn", not d.button and d.lines == 0 and d.dots == 0, (d.button, d.lines, d.dots))
g.GoTo(120)
d2 = g.Drawn()
check("back on the map: the same routes are on again, without a click", d2.button and d2.lines > 40 and d2.dots == 4, (d2.lines, d2.dots))

# a flying rare without a route map (Huolon, Timeless Isle): its spot and a cloud of sightings instead of a line
g.GoTo(554)
g.Click()
d = g.Drawn()
check("Huolon: its spot and a cloud of 22 sightings, no line", d.dots == 1 and d.seen == 22 and d.lines == 0, (d.dots, d.seen, d.lines))
cloud = [r for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)] if r._type == "Texture" and r._shown
         and r._parent is not None and r._parent._uid == overlay._uid]
check("…the cloud dots are see-through", len(cloud) == 22 and all(abs(r._vertex[4] - 0.6) < 0.01 for r in cloud), len(cloud))
g.Click()
check("…clicked off: the cloud is gone", g.Drawn().seen == 0)
g.GoTo(120)

# several mounts on one map (the three Zandalari Warbringers in the Jade Forest): a list, each one on its own
g.GoTo(371)
d = g.Drawn()
check("a map with three mounts: the icon, nothing drawn yet", d.button and d.dots == 0, (d.button, d.dots))
before = len(g.MENUS)
g.Click()
menu = g.MENUS[len(g.MENUS)]
boxes = [menu["items"][i] for i in range(1, len(menu["items"]) + 1) if menu["items"][i]["kind"] == "checkbox"]
check("a click opens a list of the three mounts and «show all» instead of drawing", len(g.MENUS) == before + 1 and len(boxes) == 4 and g.Drawn().dots == 0, len(boxes))
boxes[0]["cb"]()
check("the first one on: its spawn point", g.Drawn().dots == 1 and boxes[0]["on"]() and not boxes[1]["on"]())
boxes[1]["cb"]()
check("the second one on: the first stays", g.Drawn().dots == 2 and boxes[0]["on"]() and boxes[1]["on"]())
L.execute("""
local old,secret=C_MountJournal.GetMountInfoByID,issecretvalue
issecretvalue=function(v) return v=="hidden" or secret(v) end
C_MountJournal.GetMountInfoByID=function() return "hidden" end
Click()
C_MountJournal.GetMountInfoByID,issecretvalue=old,secret
""")
check("hidden mount names use numeric labels", L.eval('MENUS[#MENUS].items[2].text:sub(1,1)=="#"'))
boxes[0]["cb"]()
check("the first one off: only the second is left", g.Drawn().dots == 1 and not boxes[0]["on"]() and boxes[1]["on"]())
boxes[3]["cb"]()
check("…«show all»: every one of them", g.Drawn().dots >= 3 and all(boxes[i]["on"]() for i in range(4)), g.Drawn().dots)
L.execute("""
local by = {}
for _, r in ipairs(ALL_REGIONS) do if r._type == "Frame" and r._shown and r._mouseClick == false and rawget(r, "mount") then local k = r.x .. "|" .. r.y by[k] = by[k] or {} table.insert(by[k], r) end end
TOLD = ""
for _, list in pairs(by) do
  if #list == 3 then
    list[1]._scripts.OnEnter(list[1])
    local text = table.concat(GameTooltip.lines, "\\n")
    TOLD = "3"
    for _, r in ipairs(list) do if not text:find(C_MountJournal.GetMountInfoByID(r.mount) or "#" .. r.mount, 1, true) then TOLD = "missing " .. r.mount .. ": " .. text end end
    list[1]._scripts.OnLeave(list[1])
  end
end
""")
check("…three rares at one spot: the mark tells about all of them", g.TOLD == "3", g.TOLD)
boxes[3]["cb"]()
check("…again: none", g.Drawn().dots == 0 and not any(boxes[i]["on"]() for i in range(4)))
boxes[1]["cb"]()
g.GoTo(120)
check("Storm Peaks again: its own state, not the Jade Forest's", g.Drawn().dots == 4)
g.GoTo(371)
check("the Jade Forest again: the second mount is still on", g.Drawn().dots == 1)

# the continent map shows what its zones have: the Warbringers' spots, moved to where the zone lies on Pandaria
L.execute("""
C_Map = C_Map or {}
function C_Map.GetMapRectOnMap(child, parent)
  if parent == 424 and child == 371 then return 0.5, 0.9, 0.2, 0.6 end   -- the Jade Forest: the east of the continent
  if parent == 424 and child == 422 then return 0.1, 0.4, 0.6, 0.9 end
  return nil
end""")
g.GoTo(424)
d = g.Drawn()
entries = list(ns.RouteEntries(424).values())
check("Pandaria: the icon is there, and the list has the three mounts of its zones", d.button and len(entries) == 3, len(entries))
ns.SetRouteShown(424, 535, True)
moved = [e for e in entries if e.mount == 535][0]
check("…the slate direhorn: its spots of the two known zones, in the continent's coordinates (52.6, 18.8 of the Jade Forest > 71.04, 27.52)",
      g.Drawn().dots == 2 and abs(moved.spawns[1] - 71.04) < 0.01 and abs(moved.spawns[2] - 27.52) < 0.01, (g.Drawn().dots, moved.spawns[1], moved.spawns[2]))
ns.SetRouteShown(424, 535, False)
g.GoTo(371)
check("…and the Jade Forest keeps its own state", g.Drawn().dots == 1)
L.execute("""
RECT = C_Map.GetMapRectOnMap
C_Map.GetMapRectOnMap = function(child, parent) if parent == 424 then CALLS = (CALLS or 0) + 1 return 0.1 * (child % 5), 0.1 * (child % 5) + 0.2, 0.2, 0.6 end return RECT(child, parent) end
local function points() for _, e in ipairs(MSS_NS.RouteEntries(424)) do if e.mount == 535 then return #e.spawns / 2 end end end
PART = points() ASKED = CALLS
WHOLE = points() AGAIN = CALLS - ASKED
C_Map.GetMapRectOnMap = RECT
STAYS = points()
""")
check("…every zone's place is known: the whole continent, put together once and kept", (g.PART, g.WHOLE, g.STAYS) == (5, 5, 5) and g.ASKED == 5 and g.AGAIN == 0,
      (g.PART, g.WHOLE, g.STAYS, g.ASKED, g.AGAIN))

# a spawn point says whose it is
dot = [r for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)] if r._type == "Frame" and r._shown and r._mouseClick is False][0]
dot._scripts.OnEnter(dot)
tt = [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
check("hover over a spawn point: the mount and the coordinates; clicks go through to the map",
      len(tt) == 2 and "52.6, 18.8" in tt[1], tt)
g.GoTo(1961)
ns.SetRouteShown(1961, 1514, True)
dot = [r for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)] if r._type == "Frame" and r._shown and r._mouseClick is False and r.x == 53.0][0]
dot._scripts.OnEnter(dot)
tt = [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
check("…a spot next to a named place: its name from the game's table, in the addon's language (Konthrogz: «Святилище наставлений»)",
      len(tt) == 3 and tt[1] == "Святилище наставлений" and "53.0, 22.3" in tt[2], tt)
ns.SetRouteShown(1961, 1514, False)
g.GoTo(371)

# a rare in this character's list: the spawn point says if it can be killed now or when again
L.execute("""
local s = MountSheetSyncSheet
for _, c in ipairs(s.chars) do
  if c.name == "Эйра" then
    c.items[#c.items + 1] = { kind = "rare", mount = "Огромный сероклык", boss = "Горок", names = { "горок" }, id = 627, every = 86400, sheet = "Редкие монстры", row = 501 }
  end
end
s.mounts = s.mounts or {}
s.mounts[#s.mounts + 1] = { kind = "rare", mount = "Огромный сероклык", boss = "Горок", names = { "горок" }, n = 0, p = 1, id = 627 }
s.generated = s.generated + 1
""")
g.GoTo(525)
ns.SetRouteShown(525, 627, True)
def gorok_tip():
    d = [r for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)] if r._type == "Frame" and r._shown and r._mouseClick is False and r.mount == 627][0]
    d._scripts.OnEnter(d)
    return [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
tt = gorok_tip()
check("a rare of this character's list, not killed: its loot can still be had, said at its spawn point", "Добычу с него этот персонаж ещё может получить" in tt, tt)
L.execute("""
local t = MountSheetSyncDB.kills
t[#t + 1] = { id = "D-x-50992-1", boss = "Горок", kind = "world", difficultyID = 0, char = MOCK.name, realm = MOCK.realm, charKey = MOCK.guid,
              time = MOCK.now - 3600, weekEnd = MSS_NS.WeekEnd() }
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
""")
tt = gorok_tip()
check("…killed an hour ago with a day's cooldown: «killed, again in 23 h …»", any(t.startswith("Убит этим персонажем - снова через 23 ч") for t in tt), tt)
ns.SetRouteShown(525, 627, False)

# Darkshore: a rare of one faction is shown to that faction only (the Alliance and the Horde each have their own)
L.execute('function UnitFactionGroup() return MOCK_FACTION end')
g.MOCK_FACTION = "Horde"
moxo = [e for e in ns.RouteEntries(62).values() if e.mount == 1203]
g.MOCK_FACTION = "Alliance"
moxo_a = [e for e in ns.RouteEntries(62).values() if e.mount == 1203]
g.MOCK_FACTION = None
moxo_n = [e for e in ns.RouteEntries(62).values() if e.mount == 1203]
check("Darkshore: the Horde sees Athil Dewfire's spot, the Alliance Moxo's; an unknown faction gets the mount once in the list",
      len(moxo) == 1 and abs(moxo[0].spawns[2] - 75.0) < 0.01 and len(moxo_a) == 1 and abs(moxo_a[0].spawns[2] - 19.6) < 0.01 and len(moxo_n) == 1,
      (len(moxo), len(moxo_a), len(moxo_n)))

# 3.2.3: rares with one known point (ns.RARE_SPOTS) are on the map too; the Vale of N'Zoth had none, its serpent neither
g.GoTo(1530)
vale = {e.mount: e for e in ns.RouteEntries(1530).values()}
check("the Vale: the serpent, Anh-De, and the patrols of Ha-Li and Ren", set(vale) == {1297, 1311, 1327, 1328} and g.Drawn().button
      and abs(vale[1311].spawns[1] - 27) < 0.01 and len(vale[1297].lines) == 1, sorted(vale))
L.execute("""C_MapExplorationInfo = { GetExploredMapTextures = function() return { { fileDataIDs = { 3155841 } } } end }
C_QuestLog = C_QuestLog or {} C_QuestLog.GetTitleForQuestID = function(q) return "Q" .. q end""")
ns.SetRouteShown(1530, 1311, True)
dot = [r for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)] if r._type == "Frame" and r._shown and r._mouseClick is False and r.mount == 1311][0]
dot._scripts.OnEnter(dot)
tt = " / ".join(str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1))
check("…its point: which assault is on, how to catch it, not «can kill it»", "Q56064" in tt and "лассо" in tt and "убить" not in tt, tt)
ns.SetRouteShown(1530, 1311, False)
L.execute('UnitFactionGroup = function() return MOCK_FACTION end')
def arathi(side):
    g.MOCK_FACTION = side
    return {e.mount for e in ns.RouteEntries(14).values()}
check("Arathi: the captain for the Horde, Helgrim for the Alliance, the others for both",
      {1173, 1183} <= arathi("Horde") and 1174 not in arathi("Horde") and {1174, 1183} <= arathi("Alliance") and 1173 not in arathi("Alliance"))
g.MOCK_FACTION = None
check("Tanaan: the four rares' three mounts, each with their points", {e.mount: len(e.spawns) for e in ns.RouteEntries(534).values()} == {611: 6, 622: 6, 643: 6})
L.execute("RECT = C_Map.GetMapRectOnMap C_Map.GetMapRectOnMap = function(c, p) if p == 203 then return 0, 0.5, 0, 0.5 end return RECT(c, p) end")
check("Vashj'ir as a whole shows Poseidus from the maps of its parts", [e.mount for e in ns.RouteEntries(203).values()] == [420])
L.execute("C_Map.GetMapRectOnMap = RECT")

# entrances of what is left for this character (raids and dungeons of «Осталось»), behind their own tick in the menu
L.execute("""
SAVED_ITEM_INSTANCE = MSS_NS.ItemInstance
MSS_NS.ItemInstance = function(item) if item.kind == "raid" then return 187 end end   -- every raid row: Dragon Soul (map 75)
local rect = C_Map.GetMapRectOnMap
function C_Map.GetMapRectOnMap(child, parent)
  if child == 75 and parent == 12 then return 0.5, 0.7, 0.6, 0.9 end   -- Tanaris on Kalimdor
  return rect(child, parent)
end
MountSheetSyncSheet.generated = MountSheetSyncSheet.generated + 1
""")
RAWGET = L.eval("rawget")
def gates_shown():
    return [r for r in [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)] if r._type == "Frame" and r._shown and RAWGET(r, "pin") is not None]
g.GoTo(75)
d = g.Drawn()
pins = list(ns.EntrancePins(75).values())
check("a map with an entrance of «Осталось»: the icon is there, nothing drawn until it is ticked",
      d.button and len(pins) == 1 and pins[0].raid and not gates_shown(), (d.button, len(pins)))
L.execute('MountSheetSyncMapButton:GetScript("OnEnter")(MountSheetSyncMapButton)')
hint, menus = str(L.eval("table.concat(GameTooltip.lines, ' / ')")), len(g.MENUS)
g.Click()
gs = gates_shown()
check("…a click shows them, as its tooltip says: one raid entrance, no list with a single tick", len(gs) == 1 and len(g.MENUS) == menus and "Сразу на всех картах" in hint, (len(gs), len(g.MENUS) - menus, hint))
g.Click()
check("…another click hides them", not gates_shown())
L.execute("REAL_ENTRIES = MSS_NS.RouteEntries MSS_NS.RouteEntries = function(m) return m == 75 and { { mount = 534 } } or REAL_ENTRIES(m) end")
g.Click()
L.execute("MSS_NS.RouteEntries = REAL_ENTRIES")
menu = g.MENUS[len(g.MENUS)]
boxes = [menu["items"][i] for i in range(1, len(menu["items"]) + 1) if menu["items"][i]["kind"] == "checkbox"]
check("…a rare on the same map: the list, «Входы: что осталось у этого персонажа» first", len(boxes) == 2 and str(boxes[0]["text"]) == "Входы: что осталось у этого персонажа", [str(b["text"]) for b in boxes])
boxes[0]["cb"]()
gs = gates_shown()
check("…ticked: one raid entrance on the map", len(gs) == 1, len(gs))
gs[0]._scripts.OnEnter(gs[0])
tt = [str(g.GameTooltip.lines[i]) for i in range(1, len(g.GameTooltip.lines) + 1)]
check("…its tooltip: the place, «Осталось здесь на этой неделе», boss - mount rows", len(tt) >= 3 and tt[1] == "Осталось здесь на этой неделе:" and " - " in tt[2], tt[:4])
L.execute("""
local under = MockNewRegion("Frame")
local pins = MSS_NS.EntrancePins
MSS_NS.EntrancePins = function(map) local out = {} for i, p in ipairs(pins(map)) do out[i] = p end
  if map == 75 then out[#out + 1] = { x = out[1].x, y = out[1].y, place = "Другой вход", rows = { "Босс - маунт" }, raid = false } end return out end
GoTo(12) GoTo(75)
local top, below
for _, r in ipairs(ALL_REGIONS) do local pin = r._type == "Frame" and r._shown and rawget(r, "pin") if pin then if pin.place == "Другой вход" then below = r else top = r end end end
below.IsMouseOver = function() return true end
top._scripts.OnEnter(top)
BOTH = table.concat(GameTooltip.lines, " / ")
below.IsMouseOver = nil
MSS_NS.EntrancePins = pins
GoTo(12) GoTo(75)
""")
check("…two entrances at one place (the Oculus over the Eye of Eternity): the tooltip tells both", "Другой вход / Босс - маунт" in g.BOTH, g.BOTH)
g.GoTo(12)
check("the continent: the same entrance, moved onto it; the tick is one for every map", len(gates_shown()) == 1 and g.Drawn().button)
g.GoTo(947)
check("a map without entrances or rares: no icon, nothing drawn", not g.Drawn().button and not gates_shown())
g.GoTo(75)
boxes[0]["cb"]()
check("ticked off: no entrances", not gates_shown() and g.MountSheetSyncDB.mapEntrances is None)
L.execute("MSS_NS.ItemInstance = SAVED_ITEM_INSTANCE")

# "Show all" draws the map once, not once for every mount
L.execute("""
local entries, pins = MSS_NS.RouteEntries, MSS_NS.EntrancePins
MSS_NS.RouteEntries = function() return { { mount = 1 }, { mount = 2 }, { mount = 3 } } end
DRAWN = 0
MSS_NS.EntrancePins = function(...) DRAWN = DRAWN + 1 return pins(...) end
for i = 1, 3 do MSS_NS.SetRouteShown(120, i, true, i < 3) end
SHOWN = MSS_NS.RouteShown(120, 1) and MSS_NS.RouteShown(120, 2) and MSS_NS.RouteShown(120, 3)
for i = 1, 3 do MSS_NS.SetRouteShown(120, i, false, i < 3) end
MSS_NS.RouteEntries, MSS_NS.EntrancePins = entries, pins
""")
check("three routes switched on together: the map is drawn once", g.DRAWN == 2 and g.SHOWN is True, (g.DRAWN, g.SHOWN))

# a collected mount has no route and no icon
L.execute('MOCK.mounts[265] = { "Затерянный во времени протодракон", 60002, "" }')
g.GoTo(120)
d = g.Drawn()
check("the proto-drake is collected: no icon on its map and nothing drawn, though the route was on",
      not d.button and d.lines == 0 and d.dots == 0, (d.button, d.lines, d.dots))
env.finish()
