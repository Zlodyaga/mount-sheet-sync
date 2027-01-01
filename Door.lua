--[[
Mount Sheet Sync - at the door of a raid or dungeon: the wrong difficulty (3.3.0)
================================================================================
Inside, the line in the chat (Runs.lua) already says that nothing can drop on this difficulty, and it is too late by then: out, change it, in
again. This window says so while the character still stands outside and changes the difficulty by a click, with the functions the game's own menu
of the portrait uses.

- Where: within NEAR yards of an entrance, on the ground or hovering. In the air only at the place the player has asked the way to (ns.goal,
  UI.Route.lua; forgotten on entering an instance): who merely flies past is left alone. The entrances are the game's pins on the map the
  character is on and on the maps around it, Entrances.lua where the game has none.
- When: another difficulty of the place (ns.DIFFS) gives this character more mounts of the list than the chosen one. Only what one does alone
  (ns.RunGuess), what the character is high enough for and has not killed before the reset. Two equal ones (10 or 25 players) - nothing to say.
- An old raid has one lockout for all its difficulties: change it before the first boss. With bosses dead on one of them the game may put the
  character back on it: that is said instead.
- Not in a fight, on a taxi, in a group of the finder. In a group only the leader can change it: the others see the window without its button.
- The cross: silent about this place until the character has been away from it for half an hour; the time inside is no time away. db.doorNote ==
  false - off (settings, page "Messages"); db.door - where the player has moved the window to.
]]

local _, ns = ...
local L, Skin = ns.L, ns.Skin

local WIDTH = 440
local NEAR, GOAL = 150, 350   -- yards
local FAST = 90               -- yards a second: nobody flies faster, so far from a door there is no need to look often
local HOVER = 5               -- slower than this in the air is hovering, if the last look was just now (beside a door it was: one a second)
local HUSH = 30 * 60
local ANSWER, DONE = 4, 3     -- seconds: how long the game may take to change it, how long "done" stays
local NAMES = 2
local ZONE = 3                -- Enum.UIMapType.Zone: the maps above it have no doors of their own
-- A place without the chosen difficulty is entered on the one below it (Difficulty.FallbackDifficultyID)
local BELOW = { [23] = 2, [2] = 1, [16] = 15, [15] = 14, [6] = 4, [5] = 3 }

local frame, offer, state, stateAt   -- state: nil - the offer, "wait", "failed", "ok"
local hushed = {}                    -- [journal instance] = when the character was last seen near it
local inside                         -- since when it has been in an instance
local Look

local function Open(value)   -- nil instead of a value the game keeps to itself
  if issecretvalue and issecretvalue(value) then
    return nil
  end
  return value
end

---------------------------------------------------------------------------
-- When to look
---------------------------------------------------------------------------
local due, turn = nil, 0
local function After(sec)
  local at = GetTime() + sec
  if due and due <= at then
    return
  end
  due, turn = at, turn + 1
  local mine = turn
  C_Timer.After(sec, function()
    if mine == turn then
      due = nil
      ns.SafeCall(Look)
    end
  end)
end

---------------------------------------------------------------------------
-- The doors
---------------------------------------------------------------------------
-- Raids and dungeons with more than one difficulty to choose: { [journal instance] = { map =, name = } }
local places, placesOf = {}, nil
local function Places()
  local journal = ns.GetDB().journal
  if placesOf ~= journal then
    places, placesOf = {}, journal
    for _, i in ipairs(type(journal) == "table" and type(journal.instances) == "table" and journal.instances or {}) do
      if ns.DIFFS[tonumber(i.map) or 0] then
        places[i.id] = { map = tonumber(i.map), name = i.name }
      end
    end
  end
  return places
end

-- The continent and the place on it in yards: points of different maps can be compared.
local function World(map, x, y)
  local continent, at = C_Map.GetWorldPosFromMapPos(map, CreateVector2D(x, y))
  continent, at = Open(continent), Open(at)
  if continent and at then
    local a, b = at:GetXY()
    return continent, a, b
  end
end

-- The doors on the map the character is on and on the maps it lies in (a city or a cave lies in a zone).
local doors, doorsMap, doorsOf
local function Doors(map)
  local known = Places()
  if doorsMap == map and doorsOf == known then
    return doors
  end
  doors, doorsMap, doorsOf = {}, map, known
  local taken = {}
  local function add(inst, at, x, y)
    if known[inst] and not taken[inst] then
      local continent, a, b = World(at, x, y)
      if continent then
        taken[inst] = true
        doors[#doors + 1] = { inst = inst, continent = continent, x = a, y = b }
      end
    end
  end
  for _ = 1, 3 do
    local info = map and C_Map.GetMapInfo(map)
    if not info or info.mapType < ZONE then
      break
    end
    for _, e in ipairs(C_EncounterJournal.GetDungeonEntrancesForMap(map) or {}) do
      add(e.journalInstanceID, map, e.position.x, e.position.y)
    end
    for inst, e in pairs(ns.ENTRANCES) do
      if e.map == map then
        add(inst, map, e.x, e.y)
      end
    end
    map = info.parentMapID
  end
  return doors
end

---------------------------------------------------------------------------
-- The difficulty
---------------------------------------------------------------------------
--- What is chosen at the portrait for a place of this kind: a dungeon, an old raid with its 10 or 25 players, a raid. list - ns.DIFFS.
local function Chosen(list)
  local ask = list[1] <= 2 and GetDungeonDifficultyID or list[1] <= 6 and GetLegacyRaidDifficultyID or GetRaidDifficultyID
  return tonumber(Open(ask()))
end

local function Given(list, id)
  local has = {}
  for _, d in ipairs(list) do
    has[d] = true
  end
  while id and not has[id] do
    id = BELOW[id]
  end
  return id
end

-- What can drop there for this character alone
local function Rows(inst, diff, early)
  local out = {}
  for _, w in ipairs(diff and ns.EntryRows(inst, diff) or {}) do
    if w.fits and not w.closed and not early[ns.AttemptKey(w.item)] and ns.RunGuess(w.item) and not ns.NeedsGroup(w.item) then
      out[#out + 1] = w
    end
  end
  return out
end

-- Old raids: 3 and 5 are for 10 players, 4 and 6 for 25. Of two equal ones the size the player has chosen stays.
local function SameSize(list, a, b)
  return list[1] >= 3 and list[1] <= 6 and a % 2 == b % 2
end

local function CanChange()
  return not IsInGroup() or UnitIsGroupLeader("player") and true or false
end

--- What to offer at the door of the place; nil - the chosen difficulty is as good as any.
local function Find(inst)
  local place = Places()[inst]
  local list = ns.DIFFS[place.map]
  local id, early = Chosen(list), {}
  if not id then
    return nil
  end
  for _, e in ipairs(ns.GetRemaining().early or {}) do
    early[ns.AttemptKey(e.item)] = true
  end
  local given = Given(list, id)
  local have = Rows(inst, given, early)
  local to, best = nil, have
  for _, d in ipairs(list) do
    local rows = d == given and have or Rows(inst, d, early)
    if #rows > #best or to and #rows == #best and SameSize(list, d, id) and not SameSize(list, to, id) then
      to, best = d, rows
    end
  end
  if not to then
    return nil
  end
  local old, names, more = {}, {}, 0
  for _, w in ipairs(have) do
    old[ns.AttemptKey(w.item)] = true
  end
  for _, w in ipairs(best) do
    if old[ns.AttemptKey(w.item)] then
      -- it drops on the chosen one too
    elseif #names < NAMES then
      names[#names + 1] = string.format("%s (%s)", w.name, w.boss)
    else
      more = more + 1
    end
  end
  local list_ = table.concat(names, "; ") .. (more > 0 and " " .. string.format(L.enter_more, more) or "")
  local once = to >= 3 and to <= 6
  local saved = once and ns.SavedOn(place.map)
  return { inst = inst, name = tostring(place.name), from = id, to = to, some = #have > 0, list = list_, once = once and not saved,
           saved = saved ~= to and saved or nil }
end

-- The lists behind it are only asked again when something has changed (or half a minute has passed: a reset). Two doors may be near at once.
local found = {}
local function Offer(inst)
  local id, can = Chosen(ns.DIFFS[Places()[inst].map]), CanChange()
  local stamp = table.concat({ tostring(id), ns.rev, ns.listRev, tostring(can), ns.CurrentLanguage(), math.floor(GetTime() / 30) }, "|")
  local known = found[inst]
  if not known or known.stamp ~= stamp then
    known = { stamp = stamp, offer = Find(inst) }
    found[inst] = known
    if known.offer then
      known.offer.can = can
    end
  end
  return known.offer
end

--- As the game's own menu does it (SetRaidDifficulties): normal or heroic of the old raids goes along with that of the new ones, the size stays.
local function Change(to)
  if to <= 2 or to == 23 then
    SetDungeonDifficultyID(to)
    return
  end
  local old = to <= 6
  local raid = old and (to <= 4 and 14 or 15) or to
  if Open(GetRaidDifficultyID()) ~= raid then
    SetRaidDifficultyID(raid)
  end
  local now = tonumber(Open(GetLegacyRaidDifficultyID()))
  if old then
    SetLegacyRaidDifficultyID(to)
  elseif raid ~= 16 and now then
    SetLegacyRaidDifficultyID((raid == 14 and 3 or 5) + (now % 2 == 0 and 1 or 0))
  end
end

---------------------------------------------------------------------------
-- The window
---------------------------------------------------------------------------
local Draw, closing

local function Create()
  local f = Skin.Window("MountSheetSyncDoorFrame", WIDTH, 130, "HIGH", nil, true)
  local db = ns.GetDB()
  local at = type(db.door) == "table" and db.door.point and db.door or { point = "TOP", relativePoint = "TOP", x = 0, y = -150 }
  f:SetPoint(at.point, UIParent, at.relativePoint, at.x, at.y)
  f:SetScript("OnDragStop", function(self)
    self:StopMovingOrSizing()
    local point, _, relativePoint, x, y = self:GetPoint()
    ns.GetDB().door = { point = point, relativePoint = relativePoint, x = x, y = y }
  end)
  f.text = f:CreateFontString(nil, "OVERLAY", "MSSFontBody")
  f.text:SetPoint("TOPLEFT", 16, -42)
  f.text:SetJustifyH("LEFT")
  f.text:SetWordWrap(true)
  f.text:SetSpacing(3)
  f.set = Skin.Button(f, 200, 26)
  f.set:SetPoint("BOTTOM", 0, 12)
  f.set:SetScript("OnClick", function()
    if offer and not InCombatLockdown() and CanChange() then
      state, stateAt = pcall(Change, offer.to) and "wait" or "failed", GetTime()
      Draw()
    end
    After(0.3)   -- a fight or another leader since the last look: this one takes the button away
  end)
  f:Hide()   -- before OnHide: a new frame is shown, and this is not the cross
  f:SetScript("OnHide", function(self)
    if closing or self:IsShown() or not offer then   -- hidden by us, or the whole interface is
      return
    end
    hushed[offer.inst], offer, state = GetTime(), nil, nil
  end)
  return f
end

Draw = function()
  frame = frame or Create()
  local f, o, lines = frame, offer, {}
  f.titleText:SetText(state == "ok" and o.name or string.format(L.door_head, o.name))
  if state == "ok" then
    lines[1] = "|cff7fdc7f" .. string.format(L.door_ok, ns.DiffNow(o.to)) .. "|r"
  else
    lines[1] = string.format(o.some and L.door_some or L.door_none, ns.DiffNow(o.from) or "?")
    lines[2] = string.format(L.door_need, ns.DiffNow(o.to), "|cffffd24a" .. o.list .. "|r")
    lines[3] = not o.can and L.door_leader or state == "failed" and "|cffff9a4d" .. L.door_failed .. "|r"
      or o.saved and "|cff8c8c8c" .. string.format(L.lock_other, ns.DiffNow(o.saved)) .. "|r" or o.once and L.lock_first or nil
  end
  local width = math.max(WIDTH, math.ceil(f.titleText:GetStringWidth()) + 80)
  f:SetWidth(width)
  f.text:SetWidth(width - 32)   -- before the text: its height is asked for below
  f.text:SetText(table.concat(lines, "\n"))
  local button = o.can and state ~= "ok"
  f.set:SetShown(button)
  f.set:SetEnabled(state ~= "wait")
  f.set:SetAlpha(state == "wait" and 0.5 or 1)
  f.set:SetText(string.format(L.door_set, ns.DiffNow(o.to)))
  f.set:SetWidth(math.max(200, math.ceil(f.set:GetFontString():GetStringWidth()) + 32))
  f:SetHeight(42 + math.ceil(f.text:GetStringHeight()) + (button and 50 or 16))
end

local function Put(new)
  if not new then
    offer, state = nil, nil
    if frame and frame:IsShown() then
      closing = true
      frame:Hide()
      closing = nil
    end
  elseif offer ~= new then
    local same = offer and offer.inst == new.inst and offer.to == new.to
    offer, state = new, same and state or nil
    Draw()
    frame:Show()
  end
end

---------------------------------------------------------------------------
-- Looking
---------------------------------------------------------------------------
-- Where the character is: map, continent, yards
local function Here()
  local map = Open(C_Map.GetBestMapForUnit("player"))
  local pos = map and Open(C_Map.GetPlayerMapPosition(map, "player"))
  if pos then
    local x, y = pos:GetXY()
    x, y = Open(x), Open(y)
    if x and y then
      return map, World(map, x, y)
    end
  end
end

local function Outside()
  local _, kind = IsInInstance()
  return kind == "none"
end

-- The answer to a click; true - still being waited for or shown.
local function Answer()
  if not state or state == "failed" or not (frame and frame:IsShown()) then
    return false
  end
  local now, right = GetTime(), Chosen(ns.DIFFS[Places()[offer.inst].map]) == offer.to
  if state == "wait" and right then
    state, stateAt = "ok", now
    Draw()
  elseif state == "wait" and now - stateAt > ANSWER then
    state = "failed"
    Draw()
    return false
  elseif state == "ok" and not (right and now - stateAt < DONE) then
    offer, state = nil, nil   -- shown long enough, or another one is chosen again: whatever there is to say now is said anew
    return false
  end
  After(0.5)
  return true
end

local last
Look = function()
  local db, now = ns.GetDB(), GetTime()
  if not Outside() then
    if not inside then   -- the character has arrived; what is asked for in there is the next place
      inside, ns.goal = now, nil
    end
  elseif inside then
    for inst, at in pairs(hushed) do
      hushed[inst] = at + now - inside
    end
    inside = nil
  end
  if not db or db.doorNote == false or inside then
    Put(nil)   -- the setting and the way out of the instance start it again
    return
  end
  if InCombatLockdown() or ns.InFinder() or UnitOnTaxi("player") then
    Put(nil)
    After(3)
    return
  end
  if Answer() then
    return
  end
  local map, continent, x, y = Here()
  if not continent then
    Put(nil)
    After(5)
    return
  end
  local hovers = last and last.continent == continent and now - last.at < 3 and (x - last.x) ^ 2 + (y - last.y) ^ 2 < (HOVER * (now - last.at)) ^ 2
  last = { continent = continent, x = x, y = y, at = now }
  local ground = hovers or not IsFlying("player")
  local near, far = {}, nil
  for _, d in ipairs(Doors(map)) do
    if d.continent == continent then
      local yards, goal = math.sqrt((x - d.x) ^ 2 + (y - d.y) ^ 2), d.inst == ns.goal
      far = math.min(far or yards, yards)
      if yards > (goal and GOAL or NEAR) then
        -- another place
      elseif hushed[d.inst] and now - hushed[d.inst] < HUSH then
        hushed[d.inst] = now   -- in the air too: the character has not left
      elseif goal or ground then
        near[#near + 1] = { inst = d.inst, yards = yards }
      end
    end
  end
  table.sort(near, function(a, b) return a.yards < b.yards end)
  local new
  for _, d in ipairs(near) do
    new = new or Offer(d.inst)
  end
  Put(new)
  After(far and math.max(1, math.min(10, (far - GOAL) / FAST)) or 10)
end

local KNOWN = C_Map and C_Map.GetWorldPosFromMapPos and C_Map.GetPlayerMapPosition and C_EncounterJournal
  and C_EncounterJournal.GetDungeonEntrancesForMap and SetDungeonDifficultyID and SetRaidDifficultyID and SetLegacyRaidDifficultyID and true

--- The setting has been changed.
function ns.DoorLook()
  if KNOWN then
    After(0)
  end
end

if KNOWN then
  local events = CreateFrame("Frame")
  ns.Listen(events, "PLAYER_ENTERING_WORLD", "ZONE_CHANGED_NEW_AREA", "ZONE_CHANGED", "ZONE_CHANGED_INDOORS", "PLAYER_DIFFICULTY_CHANGED")
  events:SetScript("OnEvent", function(_, event)
    After(event == "PLAYER_DIFFICULTY_CHANGED" and 0 or 1)
  end)
end

---------------------------------------------------------------------------
-- /mss check, /mss test
---------------------------------------------------------------------------
--- What is chosen, the nearest door and what would be offered there, in one line; the second value - is all of it there.
function ns.DoorInfo()
  if not KNOWN then
    return "the game does not have the functions for it", false
  end
  local parts = { string.format("chosen: dungeon %s, raid %s, old raid %s", tostring(Open(GetDungeonDifficultyID())),
    tostring(Open(GetRaidDifficultyID())), tostring(Open(GetLegacyRaidDifficultyID()))) }
  if not Outside() then
    return parts[1] .. "; inside an instance"
  end
  local map, continent, x, y = Here()
  local best, far
  for _, d in ipairs(continent and Doors(map) or {}) do
    local yards = d.continent == continent and math.sqrt((x - d.x) ^ 2 + (y - d.y) ^ 2)
    if yards and (not far or yards < far) then
      best, far = d.inst, yards
    end
  end
  parts[#parts + 1] = not continent and "the character's place is not known" or not best and string.format("no door on map %s", tostring(map))
    or string.format("nearest door %s (%s), %d yards", tostring(Places()[best].name), tostring(best), far)
  local o = best and Offer(best)
  parts[#parts + 1] = best and (o and string.format("better there: %s", tostring(o.to)) or "nothing better there") or nil
  return table.concat(parts, "; "), true
end

--- The window with the longest texts there are, for a moment.
function ns.DoorDemo()
  local function longest(list, field)
    local out = ""
    for _, v in pairs(list) do
      local text = tostring(v[field] or "")
      out = #text > #out and text or out
    end
    return out
  end
  local mounts = ns.GetAttemptsList()
  local one = string.format("%s (%s)", longest(mounts, "name"), longest(mounts, "boss"))
  offer, state = { inst = 0, name = longest(Places(), "name"), from = 3, to = 6, some = true, can = true, list = one .. "; " .. one }, "failed"
  Draw()
  frame:Show()
end
