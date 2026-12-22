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
