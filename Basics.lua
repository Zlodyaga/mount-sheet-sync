--[[
Mount Sheet Sync - what every farmer knows and a newcomer does not (3.3.0, "a newcomer's first evening")

- ns.NeedsGroup(item): raids one still does not do alone; a section of their own on "Remaining";
- ns.IsSure(item), ns.DropRule(item): the mount that always drops, and what the drop depends on besides the kill;
- ns.DiffText(diff), ns.DiffNow(id): the difficulty in the language of the addon (the catalog writes it in English);
- ns.HowOften(item), ns.NextTry(item): how often a character can try and when again;
- ns.LevelNeed(item), ns.TooEarly(item, level): from which level one can go there, and whom it is too early for;
- ns.IsClosed(item, level): what nobody can get now, however high the level;
- ns.FirstTarget(): where to begin, for the window of the first start (UI.Tour.lua).
What is said at the entrance is in Runs.lua (ns.EnterNoteText, ns.EnterRules, ns.WrongDiffText).
]]
local _, ns = ...
local L = ns.L

---------------------------------------------------------------------------
-- Alone or with a group
---------------------------------------------------------------------------
-- Raids of the two latest expansions, by the map of the raid. To be looked through with every new expansion: the test
-- test_addon_basics.py wants every raid of the catalog either here or with an estimate for one player (GUESS in Runs.lua).
local GROUP_RAIDS = {
  [2657] = true, [2769] = true, [2810] = true,   -- Nerub-ar Palace, Liberation of Undermine, Manaforge Omega
  [2913] = true, [3004] = true, [3051] = true,   -- March on Quel'Danas, The Venomous Abyss, The Worldcore
}

-- A row of the player's own table may have no map and no difficulties: the same mount of the catalog has them. { [kind .. mount] = row }, also by
-- the boss in the Adventure Guide.
local known
local function Known(item)
  if not known then
    known = {}
    for _, m in ipairs(ns.CATALOG and ns.CATALOG.items or {}) do
      if m.im and m.src ~= "reward" then
        known[tostring(m.kind) .. tostring(m.id)] = m
        known[tostring(m.kind) .. "j" .. tostring(m.je)] = known[tostring(m.kind) .. "j" .. tostring(m.je)] or m
      end
    end
  end
  local kind = tostring(item.kind)
  return known[kind .. tostring(item.id)] or item.je and known[kind .. "j" .. tostring(item.je)] or nil
end

-- The words of the table; a row of the player's own table without them - those of the catalog.
local function DiffOf(item)
  local diff = tostring(item.diff or "")
  return diff ~= "" and diff or tostring((Known(item) or {}).diff or "")
end
ns.DiffWords = DiffOf

-- Rares and world bosses have none: programs before 2.11.0 gave the rares of the zone Zul'Aman the map of the old dungeon of that name.
local function MapOf(item)
  if item.kind == "rare" or item.kind == "world" then
    return nil
  end
  local same = not item.im and (item.kind == "raid" or item.kind == "dungeon") and Known(item)
  return tonumber(item.im or same and same.im)
end
ns.MapOf = MapOf

function ns.NeedsGroup(item)
  return item.kind == "raid" and GROUP_RAIDS[MapOf(item) or 0] == true
end

---------------------------------------------------------------------------
-- The keystone rotation of the season
---------------------------------------------------------------------------
-- Dungeons of the rotation are as high as the newest ones on heroic and mythic. The mythic of the newest dungeons is open only while they are in it
-- (since 12.1), and keystones are for them alone.
local needs = setmetatable({}, { __mode = "k" })   -- { [row] = need or false }

local function Number(v)
  if issecretvalue and issecretvalue(v) then
    return nil
  end
  return tonumber(v)
end

local function TopLevel()
  return GetMaxLevelForLatestExpansion and Number(GetMaxLevelForLatestExpansion()) or 90
end

-- The game names them, but not right after the login: until then - the list of Levels.lua. { [map] = true }
local season, seasonAsked
local function InSeason(map)
  local now = GetTime and GetTime() or 0
  if not season and C_ChallengeMode and C_ChallengeMode.GetMapTable and (not seasonAsked or now - seasonAsked > 60) then
    seasonAsked = now
    local found, whole = {}, true
    local ok, list = pcall(C_ChallengeMode.GetMapTable)
    for _, id in ipairs(ok and type(list) == "table" and list or {}) do
      local answered, _, _, _, _, _, place = pcall(C_ChallengeMode.GetMapUIInfo, id)
      place = answered and Number(place)
      if place then
        found[place] = true
      else
        whole = false   -- only a part of the answer: ask again
      end
    end
    if whole and next(found) then
      season, needs = found, setmetatable({}, { __mode = "k" })
      C_Timer.After(0, function()   -- the lists were made with the list of the addon
        ns.rev = ns.rev + 1
        if ns.OnChange then
          ns.OnChange()
        end
      end)
    end
  end
  return (season or ns.SEASON)[map] == true
end

-- Nobody gets in on mythic now: a dungeon of the newest expansion that has left the rotation. With the next expansion it opens again.
local function OutOfSeason(item)
  local map = item.kind == "dungeon" and item.src ~= "reward" and MapOf(item)
  local level = map and ns.SEASON[map] ~= nil and ns.LEVELS[map]
  return type(level) == "number" and level >= TopLevel() and DiffOf(item):find("^Mythic") ~= nil and not InSeason(map)
end

-- The row's boss can be done with a keystone too: as often as one likes, such a run has no save.
local function WithKeys(item)
  local diff = item.kind == "dungeon" and item.src ~= "reward" and DiffOf(item) or ""
  return (diff:find("+", 1, true) or diff:find("Challenge", 1, true)) and InSeason(MapOf(item)) or false
end

---------------------------------------------------------------------------
-- What the drop depends on besides the kill
---------------------------------------------------------------------------
-- By the mount: { the text, sure = always drops then, instead = says what the farming tip says, size = drops only in a raid of that size,
-- only = for characters of that very level }.
local RULES = {
  [304] = { "cond_keepers", instead = true },                 -- Mimiron's Head, Yogg-Saron
  [250] = { "cond_drakes", sure = true, instead = true, size = 25 },   -- Twilight Drake, Sartharion 25
  [253] = { "cond_drakes", sure = true, instead = true, size = 10 },   -- Black Drake, Sartharion 10
  [883] = { "cond_timed" },                                   -- Smoldering Ember Wyrm, Nightbane
  [248] = { "cond_culling", sure = true, instead = true },    -- Bronze Drake, the Culling of Stratholme
  [419] = { "cond_amani", sure = true },                      -- Amani Battle Bear, Zul'Aman: one in the bag of the last captive
  [1227] = { "cond_hard", instead = true },                   -- Aerial Unit R-21/X, King Mechagon: no attempts - the usual fight looks the same
  [1445] = { "cond_alone", sure = true, instead = true },     -- Slime Serpent, Plaguefall: every boss, nobody else inside
}
-- The Blue Drake of the Oculus: in the bag of a random Lich King heroic, and the dungeon finder lets only level 30 into those. The same mount
-- drops from Malygos without any condition.
local OCULUS = { "cond_oculus", instead = true, only = 30 }

local function RuleOf(item)
  local id = tonumber(item.id)
  if id == 247 then
    return item.kind == "dungeon" and OCULUS or nil
  end
  return RULES[id or 0]
end

function ns.IsSure(item)
  local rule = RuleOf(item)
  return rule ~= nil and rule.sure == true
end

--- 10 or 25 where each size of the raid has a mount of its own (Sartharion). The lockout is one for both: this week the one or the other.
--- Not from the text of the difficulty: in the player's own table it may be anything.
function ns.RaidSize(item)
  local rule = RuleOf(item)
  return rule and rule.size or nil
end

--- Nobody can get it now: its dungeon is shut, or the character is past the only level it is for (below it - ns.TooEarly).
function ns.IsClosed(item, level)
  local rule = RuleOf(item)
  return OutOfSeason(item) or rule ~= nil and rule.only ~= nil and level ~= nil and level > rule.only
end

--- The condition in words; the second value - it says what the tip of the catalog says, the tip is not needed beside it.
function ns.DropRule(item)
  if OutOfSeason(item) then
    return L.cond_closed, true
  end
  local covenant = ns.COVENANT_MOUNTS[tonumber(item.id) or 0]
  if covenant then
    return string.format(L.cond_covenant, L["covenant_" .. covenant])   -- Shadowlands.lua
  end
  local rule = RuleOf(item)
  if not rule then
    return nil
  end
  local text = L[rule[1]]
  if text:find("%s", 1, true) then
    text = string.format(text, tostring(ns.Shown(item, "boss") or "?"))
  end
  return text, rule.instead
end

---------------------------------------------------------------------------
-- The words of the difficulties
---------------------------------------------------------------------------
-- The catalog's text: "/" between what will do, a space before the size of the raid. A condition in it is ns.DropRule's.
local WORDS = {
  ["Normal"] = "n", ["Heroic"] = "h", ["Mythic"] = "m", ["Normal/Heroic"] = "n/h", ["Normal/Heroic/Mythic"] = "n/h/m", ["Heroic/Mythic"] = "h/m",
  ["Mythic / Mythic+"] = "m/k", ["Mythic / Challenge cache"] = "m/k", ["Mythic, hard mode"] = "m", ["Обычный рейд"] = "n", ["Heroic 10"] = "h 10",
  ["Heroic 25"] = "h 25", ["10 игроков"] = "10", ["Normal 10, 3 drakes up"] = "10", ["Normal 25, 3 drakes up"] = "25",
  ["25-player loot table / no Keepers"] = "n", ["Heroic timed run"] = "h", ["Heroic random dungeon only"] = "h", ["Timewalking"] = "tw",
}
-- DifficultyID of the game; the others (Raid Finder, Timewalking, keystones, story mode) cannot be changed at the portrait.
local NOW = { [1] = "n", [2] = "h", [23] = "m", [3] = "n 10", [4] = "n 25", [5] = "h 10", [6] = "h 25", [14] = "n", [15] = "h", [16] = "m" }

local function Say(spec)
  local out = {}
  for part in spec:gmatch("[^/]+") do
    local word, size = part:match("^(%a*) ?(%d*)$")
    local text = word ~= "" and L["dw_" .. word] or nil
    if size ~= "" then
      size = string.format(L.dw_size, size)
      text = text and text .. ", " .. size or size
    end
    out[#out + 1] = text
  end
  return table.concat(out, " / ")
end

--- "Heroic 25" > "heroic, 25 players" in the language of the addon; a text the catalog does not have (the player's own) stays as it is.
function ns.DiffText(diff)
  diff = tostring(diff or "")
  if diff == "10/25" then
    return L.dw_sizes
  end
  local layer = diff:match("^Layers (%d+%+?)$")
  return WORDS[diff] and Say(WORDS[diff]) or layer and string.format(L.dw_layer, layer) or diff
end

--- The difficulty a row needs, in words: a size, the text of the row or, where there is none, its numbers of the game; nil - not known.
function ns.DiffOf(item)
  local size = ns.RaidSize(item)
  if size then
    return string.format(L.dw_size, size)
  end
  local text = ns.DiffText(item.diff)
  if text ~= "" then
    return text
  end
  local has, out = {}, {}
  for _, id in ipairs(type(item.d) == "table" and item.d or {}) do
    has[(NOW[tonumber(id) or 0] or ""):sub(1, 1)] = true
  end
  for _, word in ipairs({ "n", "h", "m" }) do
    if has[word] then
      out[#out + 1] = L["dw_" .. word]
    end
  end
  return #out > 0 and table.concat(out, " / ") or nil
end

--- The difficulty the player is in; nil - one that is not chosen at the portrait.
function ns.DiffNow(id)
  local spec = NOW[tonumber(id) or 0]
  return spec and Say(spec) or nil
end

---------------------------------------------------------------------------
-- How often
---------------------------------------------------------------------------
-- "week", "day" or nil: as often as you like, or it depends (Timewalking, rares without a known pause).
local function Cycle(item)
  if item.src == "reward" then
    return nil
  elseif item.kind == "raid" or item.kind == "world" then
    return "week"
  elseif item.kind == "rare" then
    if ns.FRONT_RARES[tonumber(item.id) or 0] then
      return nil   -- once per warfront cycle (the farming tip says it), and nobody knows when it ends
    end
    return item.every == "daily" and "day" or item.every == "weekly" and "week" or nil
  end
  local cycle = ns.DungeonCycle(item)
  if cycle then
    return cycle == "daily" and "day" or nil
  end
  return DiffOf(item):find("^Mythic") and "week" or nil
end

function ns.HowOften(item)
  local cycle = Cycle(item)
  local text = cycle and (item.sep and L.freq_sep or L["freq_" .. cycle]) or nil
  return text and WithKeys(item) and text .. " " .. L.freq_keys or text
end

--- For a row that can be done again and again: how, and on which difficulty.
function ns.RepeatText(item)
  local _, id = ns.DungeonCycle(item)
  return string.format(L.tip_repeat, ns.DiffNow(id) or "?")
end

--- Seconds until this character can try the row again; nil - not known or at once.
function ns.NextTry(item)
  local cycle = Cycle(item)
  if cycle == "week" then
    local reset = ns.WeekEnd()
    return reset and math.max(0, reset - time()) or nil
  end
  return cycle == "day" and ns.UntilDaily() or nil
end

--- The same right after a kill, for a row of the counter; nil also where each difficulty has a save of its own (row.sep is only in the lists of
--- the characters): another one is open at once; and where this kill leaves the row open (timewalking has a save of its own).
function ns.NextTryAfter(row, rec)
  local M, key, r = ns.Match, ns.AttemptKey(row), ns.GetRemaining()
  local found, closed
  for _, list in ipairs({ r.items or {}, r.skipped or {}, r.early or {}, r.closed or {}, r.marked or {}, r.off or {} }) do   -- also what is hidden or not farmed
    for _, e in ipairs(list) do
      local item = e.item or e
      if ns.AttemptKey(item) == key then
        if item.sep then
          return nil
        end
        found, closed = true, closed or not rec or M.Closes(item, rec, M.RecordName(rec), M.KnownIds(MountSheetSyncSheet))
      end
    end
  end
  if found and not closed then
    return nil
  end
  return ns.NextTry(row)
end

--- "Chance: 1% per try. Once a week per character." for the tooltip of a row; nil - the chance is not known. p - from ns.ItemAttempts.
function ns.OddsText(item, p)
  if ns.IsSure(item) then
    return L.tip_sure
  end
  local chance = ns.FormatDropChance(p)
  if not chance then
    return nil
  end
  local often = ns.HowOften(item)
  return string.format(L.tip_try, chance) .. (often and " " .. often or "")
end

---------------------------------------------------------------------------
-- From which level
---------------------------------------------------------------------------
-- Levels.lua holds facts: the level of the monsters, for an old raid also of its door. How much higher a character has to be is a judgement
-- (decisions.md): { from, easy }. Below "from" the row leaves the character's list; "easy" is only said. Nobody kills a raid boss of the own level
-- alone, five levels above it players do, ten levels above it is a walk. A dungeon is easier, at a world boss there are others, a rare is as high
-- as the player from the lowest level of its zone on; so is a Timewalking dungeon, and the group finder gives the others.
local ALONE = { raid = { 5, 10 }, mythic = { 5, 10 }, dungeon = { 0, 5 }, world = { 0, 10 }, rare = { 0 }, Timewalking = { 0 } }
-- The level on the easiest difficulty the mount drops on; the second value - raised by the rotation.
local function MonsterLevel(item)
  local map = MapOf(item)
  local by = map and ns.LEVELS[map]
  if not by then
    return ns.MOUNT_LEVELS[tonumber(item.id) or 0]
  end
  local fits, some = {}, false
  local d = type(item.d) == "table" and item.d or (Known(item) or {}).d
  for _, id in ipairs(type(d) == "table" and d or {}) do
    fits[tonumber(id) or 0], some = true, true
  end
  local level = type(by) == "number" and by or nil
  for diff, n in pairs(level and {} or by) do
    if not some or fits[diff] then
      level = math.min(level or n, n)
    end
  end
  return level, item.kind == "dungeon" and some and not fits[1] and level < TopLevel() and InSeason(map)
end

--- { door, from, easy, group, raised }: the level of the place, from which level one can go there, from which it is easy (nil - not said);
--- group - not alone, raised - by the keystone rotation. nil - not known: such a row is never too early.
function ns.LevelNeed(item)
  local need = needs[item]
  if need == nil then
    need = false
    local level, raised
    if item.src ~= "reward" then
      level, raised = MonsterLevel(item)
    end
    if level then
      local top = TopLevel()
      local mythic = item.kind == "dungeon" and DiffOf(item):find("^Mythic")
      local more = ALONE[mythic and "mythic" or DiffOf(item)] or ALONE[item.kind] or { 0 }
      level = raised and top or level
      if raised or ns.NeedsGroup(item) or level + more[1] > top then
        need = { door = level, from = level, group = true, raised = raised or nil }
      else
        need = { door = level, from = level + more[1], easy = more[2] and math.min(top, level + more[2]) or nil }
      end
    end
    if season or item.kind ~= "dungeon" then   -- the rotation is not known yet: ask again next time
      needs[item] = need
    end
  end
  return need or nil
end

--- The level of a character by the key of the lists; nil - it has not logged in with the addon.
local levels, levelsFor = {}, nil
function ns.CharLevel(key)
  local stamp = tostring(ns.rev) .. "|" .. tostring(UnitLevel and Number(UnitLevel("player")))
  if levelsFor ~= stamp then
    levels, levelsFor = {}, stamp
  end
  if levels[key] ~= nil then
    return levels[key] or nil
  end
  local db, level = ns.GetDB(), nil
  for name, c in pairs(db and type(db.chars) == "table" and db.chars or {}) do
    if type(c) == "table" and (c.guid == key or name == key) then
      level = Number(c.level)
      break
    end
  end
  if UnitLevel and key == ns.GetPlayer().key then
    level = math.max(level or 0, Number(UnitLevel("player")) or 0)   -- right after a level-up the game still tells the old one
  end
  levels[key] = level and level > 0 and level or false
  return levels[key] or nil
end

--- The level to show beside a name; nil - the highest one there is, or not known.
function ns.LowLevel(level)
  return level and level < TopLevel() and level or nil
end

function ns.TooEarly(item, level)
  local need = level and ns.LevelNeed(item)
  return need ~= nil and need ~= false and level < need.from
end

--- "Level: the door opens at 35, alone from 40, easy from about 45." for the tooltip of a row; nil - not known.
function ns.LevelText(item)
  local need = ns.LevelNeed(item)
  if not need or (RuleOf(item) or {}).only then   -- the condition names the level itself
    return nil
  elseif need.group then
    return string.format(L.level_group, need.door)
  elseif need.from > need.door then
    return string.format(L.level_alone, need.door, need.from, need.easy)
  elseif need.easy and need.easy > need.from then
    return string.format(L.level_door, need.from, need.easy)
  end
  return string.format(L.level_only, need.from)
end

--- Of rows it is too early for (r.early): from which level the first raid is that one does alone; the second value - how many bosses of raids and dungeons.
function ns.FirstLevel(early)
  local from, count, seen = nil, 0, {}
  for _, e in ipairs(early or {}) do
    if e.item.kind == "raid" or e.item.kind == "dungeon" then
      local boss = tostring(e.item.im or e.item.place) .. "|" .. tostring(e.item.je or e.item.boss)   -- two mounts of one boss
      count, seen[boss] = count + (seen[boss] and 0 or 1), true
      local need = e.item.kind == "raid" and ns.LevelNeed(e.item)
      if need and not need.group then
        from = math.min(from or need.from, need.from)
      end
    end
  end
  return from, count
end

--- PLAYER_LEVEL_UP: the rows the character has grown up to come back by themselves; the chat says how many.
function ns.OnLevelUp(level)
  level = Number(level)
  local db, player = ns.GetDB(), ns.GetPlayer()
  if not level or not db then
    return
  end
  local _, before = ns.FirstLevel(ns.GetRemaining().early)
  ns.RememberCharacter()
  for name, c in pairs(type(db.chars) == "table" and db.chars or {}) do
    if type(c) == "table" and (c.guid == player.key or name == player.key) then
      c.level = level
    end
  end
  ns.rev = ns.rev + 1
  local _, after = ns.FirstLevel(ns.GetRemaining().early)
  if before > after and not db.quiet then
    ns.Print(string.format(L.level_opened, level, before - after))
  end
  if ns.OnChange then
    ns.OnChange()
  end
end

---------------------------------------------------------------------------
-- Where to begin
---------------------------------------------------------------------------
-- Short old raids any difficulty of which will do, by the boss in the Adventure Guide. Sartharion first: his mount always drops.
local FIRST = { 1616, 1651, 1617, 1553, 155, 194, 819, 1987 }   -- Onyxia, Malygos, Attumen, Al'Akir, Alysrazor, Horridon, the Hounds of Sargeras

--- The level of a character whom it is too early for all old raids alone, and the level the first one is from; nil - there is where to go.
function ns.TooLow()
  local r = ns.GetRemaining()
  for _, list in ipairs({ r.items or {}, r.skipped or {}, r.marked or {} }) do   -- done this week as well: it could
    for _, e in ipairs(list) do
      local item = e.item or e
      if item.kind == "raid" and item.src ~= "reward" and not ns.NeedsGroup(item) then
        return nil
      end
    end
  end
  local from = ns.FirstLevel(r.early)
  if from then
    return r.level, from
  end
end

--- The rows of the first boss of the list this character can still do this week and whose mount is missing: one or two (Malygos). Of the two
--- sizes of Sartharion the first: only one of them can be done in a week.
function ns.FirstTarget()
  local r = ns.GetRemaining()
  if r.state ~= "ok" then
    return nil
  end
  local open = {}
  for _, e in ipairs(r.items) do
    local je = tonumber(e.item.je)
    if je and not e.done and e.item.kind == "raid" and e.item.src ~= "reward" then
      open[je] = open[je] or {}
      table.insert(open[je], e.item)
    end
  end
  for _, je in ipairs(FIRST) do
    local rows = open[je]
    local gate = rows and ns.AccessCheck(ns.ItemInstance(rows[1]))
    if rows and not (gate and gate.open == false) then
      return ns.RaidSize(rows[1]) and { rows[1] } or rows
    end
  end
end
