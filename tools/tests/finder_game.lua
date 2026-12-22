-- The game side of the Premade Groups window for test_addon_finder.py: a few sections, and calls that are written down.
bit = bit or {
  band = function(a, b) local r, p = 0, 1 while a > 0 and b > 0 do if a % 2 == 1 and b % 2 == 1 then r = r + p end a, b, p = math.floor(a / 2), math.floor(b / 2), p * 2 end return r end,
}
bit.bor = bit.bor or function(a, b, ...) local r = a + b - bit.band(a, b) if ... then return bit.bor(r, ...) end return r end
bit.bnot = bit.bnot or function(a) return 4294967295 - a end
local function enum(...)
  local t = {}
  for i, k in ipairs({ ... }) do t[k] = i - 1 end
  return t
end
Enum = {
  LFGListFilter = { Recommended = 1, NotRecommended = 2, PvE = 4, PvP = 8, Timerunning = 16, CurrentExpansion = 32, CurrentSeason = 64, NotCurrentSeason = 128 },
  LFGEntryPlaystyle = enum("None", "Standard", "Casual", "Hardcore"),
  LFGEntryGeneralPlaystyle = enum("None", "Learning", "FunRelaxed", "FunSerious", "Expert"),
  LFGEntryVoiceMode = enum("None", "Party", "Raid"),
}
setmetatable(Enum, { __index = function(t, k) t[k] = setmetatable({}, { __index = function() return 0 end }) return t[k] end })
CATEGORIES = { [2] = "Dungeons", [3] = "Raids", [6] = "Custom" }
ACTIVITIES = {
  [16] = { cat = 6, name = "Custom PvE", max = 0, filters = 4 },
  [333] = { cat = 3, name = "Dragon Soul (Normal)", map = 967, diff = 3, max = 10, filters = 6, group = 51 },
  [334] = { cat = 3, name = "Dragon Soul (Heroic)", map = 967, diff = 5, max = 10, filters = 6, group = 51 },
  [500] = { cat = 2, name = "Some dungeon", map = 5, diff = 23, max = 5, filters = 6, group = 60 },
}
SEARCHES, LISTED, AUTHENTICATED = {}, {}, true
LFGLIST_NAME, LFG_LIST_LEGACY, LFG_LIST_CATEGORY_FORMAT = "Premade Groups", "Legacy", "%s - %s%s%s"
for i = 0, 12 do _G["EXPANSION_NAME" .. i] = "Expansion " .. i end
C_LFGList = {
  GetAvailableCategories = function() return { 2, 3, 6 } end,
  GetLfgCategoryInfo = function(id)
    return CATEGORIES[id] and { name = CATEGORIES[id], searchPromptOverride = nil, separateRecommended = id == 3, autoChooseActivity = id == 6,
      preferCurrentArea = false, showPlaystyleDropdown = false, allowCrossFaction = true }
  end,
  GetAvailableActivities = function(cat)
    local out = {}
    for id, a in pairs(ACTIVITIES) do if a.cat == cat then out[#out + 1] = id end end
    table.sort(out)
    return out
  end,
  GetAvailableActivityGroups = function() return {} end,
  GetActivityGroupInfo = function(id) if id and id > 0 then return "Dragon Soul", 1 end end,
  GetActivityInfoTable = function(id)
    local a = ACTIVITIES[id]
    if not a then return end
    return { fullName = a.name, shortName = a.name, categoryID = a.cat, groupFinderActivityGroupID = a.group or 0, ilvlSuggestion = 0, filters = a.filters,
      minLevel = 10, maxNumPlayers = a.max, displayType = 0, orderIndex = 0, useHonorLevel = false, showQuickJoinToast = false, isMythicPlusActivity = false,
      isRatedPvpActivity = false, isCurrentRaidActivity = false, isPvpActivity = false, isMythicActivity = false, allowCrossFaction = true,
      useDungeonRoleExpectations = false, difficultyID = a.diff or 0, mapID = a.map or 0 }
  end,
  Search = function(...) SEARCHES[#SEARCHES + 1] = { ... } end,
  GetFilteredSearchResults = function() return #(RESULTS or {}), RESULTS or {} end,
  GetSearchResults = function() return #(RESULTS or {}), RESULTS or {} end,
  GetSearchResultInfo = function(id)
    return { searchResultID = id, activityIDs = { 16 }, name = "|Kq" .. id .. "|k", comment = "", voiceChat = "", leaderName = "Кто-то-Fjord", numMembers = 2,
      numBNetFriends = 0, numCharFriends = 0, numGuildMates = 0, age = 60, isDelisted = false, autoAccept = false, requiredItemLevel = 0,
      crossFactionListing = true, leaderFactionGroup = 0, generalPlaystyle = 1 }
  end,
  GetApplications = function() return {} end,
  GetNumApplications = function() return 0, 0 end,
  GetNumApplicants = function() return 0, 0 end,
  GetApplicationInfo = function(id) return id, "none" end,
  HasActiveEntryInfo = function() return false end,
  GetActiveEntryInfo = function() end,
  GetApplicants = function() return {} end,
  GetAvailableLanguageSearchFilter = function() return { "ruRU" } end,
  GetDefaultLanguageSearchFilter = function() return {} end,
  GetLanguageSearchFilter = function() return {} end,
  GetAdvancedFilter = function() return {} end,
  IsPlayerAuthenticatedForLFG = function() return AUTHENTICATED end,
  ListingUsesEndgameEditRestrictions = function() return false end,
  IsPlayerValidForEndgameFieldEdits = function() return true end,
  IsCensoredActiveEntryUnresolved = function() return false end,
  CreateListing = function(data) LISTED[#LISTED + 1] = data return true end,
  -- Closed to addons (HasRestrictions): works only in a click of the player's own, in a window an addon has not opened.
  SetEntryTitle = function(id)
    if PLAYER and not TOUCHED then TITLED = id
    else BLOCKED = (BLOCKED or 0) + 1 Fire("ADDON_ACTION_BLOCKED", "MountSheetSync", "UNKNOWN()SetEntryTitle()") end
  end,
}
setmetatable(C_LFGList, { __index = function() return function() end end })

-- the rest of the interface, as much as the window needs to open
CLASS_SORT_ORDER = { "WARRIOR", "PALADIN", "HUNTER", "MAGE" }
LE_PARTY_CATEGORY_HOME, LE_PARTY_CATEGORY_INSTANCE = 1, 2
NORMAL_FONT_COLOR, HIGHLIGHT_FONT_COLOR, DISABLED_FONT_COLOR, RED_FONT_COLOR, GRAY_FONT_COLOR = {}, {}, {}, {}, {}
for _, c in ipairs({ NORMAL_FONT_COLOR, HIGHLIGHT_FONT_COLOR, DISABLED_FONT_COLOR, RED_FONT_COLOR, GRAY_FONT_COLOR }) do
  c.r, c.g, c.b = 1, 1, 1
  function c:GetRGB() return 1, 1, 1 end
  function c:WrapTextInColorCode(t) return t end
end
SOUNDKIT = setmetatable({}, { __index = function() return 1 end })
function GetMicroIconForRole(r) return r end
function GetIconForRole(r) return r end
function GetNumGroupMembers() return 0 end
function GetExpansionForLevel() return 11 end
function GetAverageItemLevel() return 700, 700, 700 end
function UnitFactionGroup() return "Horde", "Орда" end
function UnitLevel() return 90 end
function GetMaxLevelForPlayerExpansion() return 90 end
function IsInGroup() return false end
function IsInRaid() return false end
function GetGeneralPlaystyleString(p) return "playstyle " .. p end
function tInvert(t) local r = {} for k, v in pairs(t) do r[v] = k end return r end
function tContains(t, x) for _, v in pairs(t) do if v == x then return true end end return false end
function TableIsEmpty(t) return next(t) == nil end
function ShowUIPanel(f) f:Show() end
function HideUIPanel(f) f:Hide() end
strcmputf8i = function(a, b) return a == b and 0 or a < b and -1 or 1 end
local function soft() return setmetatable({}, { __index = function() return function() end end }) end
TextureKitConstants, Kiosk, HelpTip = { UseAtlasSize = true }, soft(), setmetatable({ ButtonStyle = {}, Point = {} }, { __index = function() return function() end end })
function PanelTemplates_SetNumTabs(f, n) f.numTabs = n end
function PanelTemplates_SetTab(f, id) f.selectedTab = id end
function GetMaxBattlefieldID() return 0 end
function GetNumBattlefields() return 0 end
function GetLFGMode() end
MAX_PARTY_MEMBERS, MAX_LFG_LIST_APPLICATIONS, GROUP_FINDER_CATEGORY_ID_DUNGEONS = 4, 5, 2
NUM_LE_LFG_CATEGORYS, MAX_WORLD_PVP_QUEUES = 0, 0
LFDParentFrame, RaidFinderFrame = SOFT("Frame", "LFDParentFrame", UIParent), SOFT("Frame", "RaidFinderFrame", UIParent)
LFDParentFrame._shown, RaidFinderFrame._shown = false, false
C_LFGInfo = setmetatable({ CanPlayerUseGroupFinder = function() return true end, CanPlayerUsePremadeGroup = function() return true end,
  CanPlayerUseLFD = function() return true end, CanPlayerUseLFR = function() return true end }, { __index = function() return function() end end })
