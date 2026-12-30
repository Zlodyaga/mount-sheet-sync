-- What /mss test asks of a window besides the strict widgets of wow_mock.lua: children, visibility, edges on the screen.
local base = getmetatable(UIParent)
local lookup = base.__index
local more = {}
function more:GetChildren() local out = {} for _, c in ipairs(self._children) do if c._type ~= "FontString" and c._type ~= "Texture" and c._type ~= "Line" then out[#out + 1] = c end end return unpack(out) end
function more:GetRegions() local out = {} for _, c in ipairs(self._children) do if c._type == "FontString" or c._type == "Texture" then out[#out + 1] = c end end return unpack(out) end
function more:GetObjectType() return self._type end
function more:IsVisible() local r = self while r do if not r._shown then return false end r = r._parent end return true end
function more:IsTruncated() return false end
function more:GetLeft() return OFF_SCREEN and -50 or 100 end
function more:GetRight() return 500 end
function more:GetTop() return self._type == "FontString" and 380 or 220 end
function more:GetBottom() return self._type == "FontString" and 260 or 200 end
base.__index = function(self, key) return more[key] or lookup(self, key) end
-- 3.3.0: tooltips, menus, pictures, maps, the clock and the game's own count of an addon's time.
function GameTooltip:IsShown() return self.shown end
function GameTooltip:GetHeight() return TIP_HEIGHT or 20 + 14 * #self.lines end
function GameTooltip:GetEffectiveScale() return 1 end
function more:SetTexture(t) lookup(self, "SetTexture")(self, t) return not (LOST and tostring(t):find(LOST, 1, true)) end
local opened
local create = MenuUtil.CreateContextMenu
function MenuUtil.CreateContextMenu(...) opened = create(...) MENUS_OPENED = (MENUS_OPENED or 0) + 1 return opened end
Menu = { GetManager = function() return { GetOpenMenu = function() return opened end, CloseMenus = function() opened = nil end } end }
function debugprofilestop() return os.clock() * 1000 end
Enum = Enum or {}
Enum.UIMapType = Enum.UIMapType or { Continent = 2 }
Enum.AddOnProfilerMetric = { SessionAverageTime = 0, PeakTime = 4, CountTimeOver5Ms = 6, CountTimeOver10Ms = 7, CountTimeOver50Ms = 8 }
C_AddOnProfiler = { IsEnabled = function() return true end, GetAddOnMetric = function(name, m)
  assert(name == "MountSheetSync" and m)
  return ({ [0] = .0123, [4] = 41, [6] = 9, [7] = 3, [8] = 0 })[m]
end }
C_Map = C_Map or { GetBestMapForUnit = function() end, GetMapChildrenInfo = function() return {} end }
C_Map.GetMapInfo = function(id) return id ~= NO_MAP and { mapID = id, mapType = 3, name = "Zone" } or nil end
local mount = C_MountJournal and C_MountJournal.GetMountInfoByID or function() end
C_MountJournal = C_MountJournal or {}
C_MountJournal.GetMountInfoByID = function(id)
  if id == NO_MOUNT then return nil end
  if mount(id) then return mount(id) end
  return "Mount " .. id, id, 132226, false, true, 0, false, false, nil, false, false, id, false
end
