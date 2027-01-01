--[[
Mount Sheet Sync - what is special about some rares of the Shadowlands.

Four mounts of Korthia drop only to characters of one covenant (the game's own Mount table says so). The covenant of a character is kept in
db.chars[...].covenant (Collection.lua). A mount of another covenant is left out of its lists, like one of the other faction (ns.OtherSide), and its
loot is no attempt. While the covenant is not known the row stays, with the condition beside it (Basics.lua).

Two rares have no corpse to open: the Escaped Wilderling is ridden, not killed, and Rhuv's corpse opens only when there is something in it. The game
notes the loot of the day in a hidden quest for both (the numbers are from HandyNotes: Shadowlands). While the character is in that zone, the quest is
asked every few seconds: it has just become done - that was an attempt.

The four of Korthia do not drop the mount itself: it is an egg that hatches after three days, or an item that starts a quest with the mount for its
reward. That item in the bags is the lucky moment (OnMountItem in MountSheetSync.lua); what comes later is no news, and nothing that was bought.
]]
local _, ns = ...
local Read = ns.Read

-- Mount > the covenant, by the numbers of C_Covenants: Kyrian, Venthyr, Night Fae, Necrolord.
ns.COVENANT_MOUNTS = { [1493] = 1, [803] = 2, [1487] = 3, [1449] = 4 }

-- Item that drops > the mount that comes of it: the egg of Fleshwing, the items for the quests 64528, 64529 and 64530.
local EGG = 187181
ns.MOUNT_ITEMS = { [EGG] = 1449, [187281] = 1487, [187282] = 1493, [187283] = 803 }

-- Map > the creature, its mount and its hidden quest.
local WATCH = { [1961] = { npc = 180014, mount = 1487, quest = 64320 }, [1970] = { npc = 182120, mount = 1584, quest = 65706 } }
local EVERY = 5   -- seconds between two looks

--- The covenant of the character played now, 1-4; nil - none, or the game does not say.
function ns.Covenant()
  local id = tonumber(Read(C_Covenants and C_Covenants.GetActiveCovenantID))
  return id and id >= 1 and id <= 4 and id or nil
end

--- The mount cannot drop to this character: it is in another covenant. Not known which - false.
function ns.OtherCovenant(mount, key)
  local need = ns.COVENANT_MOUNTS[tonumber(mount) or 0]
  local c = need and key and ns.CharInfo(key)
  return c and c.covenant ~= nil and c.covenant ~= need or false
end

--- The character is known to be in the covenant of this mount: nothing to warn it about.
function ns.OwnCovenant(mount, key)
  local need = ns.COVENANT_MOUNTS[tonumber(mount) or 0]
  local c = need and key and ns.CharInfo(key)
  return c and c.covenant == need or false
end

local function Done(w)   -- true or false; nil - the game is silent
  return Read(C_QuestLog and C_QuestLog.IsQuestFlaggedCompleted, w.quest)
end

local watched, before, waiting
local After

local function Map()   -- nil: the game does not know it at the moment
  return tonumber(Read(C_Map and C_Map.GetBestMapForUnit, "player"))
end

-- The hidden quest of the zone. It has just become done: an attempt.
local function Ask()
  local done = Done(watched)
  if done ~= nil then
    if done and before == false then
      ns.RareTaken(watched.npc)
    end
    before = done
  end
end

local function Look()
  waiting = false
  local id = ns.Covenant()
  local c = id and ns.CharInfo(ns.GetPlayer().key)
  if c and c.covenant ~= id then
    ns.RememberCharacter()
  end
  if watched then
    Ask()   -- before the map: the character may have left right after the event
  end
  local map = Map()
  local lost = not map and not IsInInstance()   -- outdoors there is always one: wait for it, this is not another zone
  if not lost and WATCH[map or 0] ~= watched then
    watched, before = WATCH[map or 0], nil
    if watched then
      Ask()   -- the first look in the zone only learns how things stand
    end
  end
  if watched or lost then
    After(EVERY)
  end
end

After = function(seconds)
  if not waiting then
    waiting = true
    C_Timer.After(seconds, function()
      if not pcall(Look) then
        waiting = false
      end
    end)
  end
end

local frame = CreateFrame("Frame")
ns.Listen(frame, "PLAYER_ENTERING_WORLD", "ZONE_CHANGED_NEW_AREA", "COVENANT_CHOSEN")
frame:SetScript("OnEvent", function()
  After(EVERY)
end)

--- An item of this mount has come into the bags in the zone of its rare: that is the loot of the day, even if the hidden quest says so a moment later.
function ns.RareLoot(mount)
  local w = watched or WATCH[Map() or 0]
  if w and w.mount == mount then
    ns.RareTaken(w.npc)
  end
end

--- What has dropped is not the mount yet: say what comes next. bags - the items of mounts in the bags.
function ns.MountLater(mount, name, bags)
  for item, of in pairs(ns.MOUNT_ITEMS) do
    if of == mount and bags[item] and not ns.GetDB().quiet then
      ns.Print(string.format(item == EGG and ns.L.drop_egg or ns.L.drop_quest, name))
    end
  end
end

--- For /mss check: the covenant and the two hidden quests.
function ns.ShadowlandsInfo()
  local id, parts = ns.Covenant(), {}
  parts[1] = "covenant " .. (id and ns.L["covenant_" .. id] or "none")
  for _, map in ipairs({ 1961, 1970 }) do
    local done = Done(WATCH[map])
    parts[#parts + 1] = string.format("quest %d %s", WATCH[map].quest, done and "done today" or done == false and "not done today" or "no answer")
  end
  return table.concat(parts, "; ") .. (watched and "; watching" or "")
end
