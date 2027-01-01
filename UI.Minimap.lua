--[[
Mount Sheet Sync — кнопка у миникарты
Значок LibDataBroker, меню аддонов у миникарты и своя кнопка.
]]

local _, ns = ...
local UI = ns.UI
local S, P = UI.state, UI.private
local ADDON_NAME, ICON, L, FillBrokerTooltip = P.ADDON_NAME, P.ICON, P.L, P.FillBrokerTooltip

---------------------------------------------------------------------------
-- Иконка для HidingBar и других панелей LibDataBroker
---------------------------------------------------------------------------
-- Щелчок по значку у миникарты, на панели (LDB) и в меню аддонов — один и тот же.
local function IconClick(_, button)
  if button == "RightButton" then
    UI.ToggleSettings()
  else
    UI.Toggle()
  end
end

local LDB = LibStub and LibStub("LibDataBroker-1.1", true)
if LDB then
  LDB:NewDataObject(ADDON_NAME, {
    type = "launcher",
    label = "Mount Sheet Sync",
    icon = ICON,
    OnClick = IconClick,
    OnTooltipShow = function(tooltip)
      FillBrokerTooltip(tooltip)
    end,
  })
end

---------------------------------------------------------------------------
-- Меню аддонов у миникарты (строки AddonCompartmentFunc в .toc)
---------------------------------------------------------------------------
MountSheetSync_OnAddonCompartmentClick = IconClick

function MountSheetSync_OnAddonCompartmentEnter(_, button)
  GameTooltip:SetOwner(button, "ANCHOR_LEFT")
  FillBrokerTooltip(GameTooltip)
  GameTooltip:Show()
end

function MountSheetSync_OnAddonCompartmentLeave()
  GameTooltip:Hide()
end

---------------------------------------------------------------------------
-- Кнопка у миникарты. HidingBar по умолчанию собирает именно кнопки миникарты
-- (иконки DataBroker — только с отдельной галочкой), поэтому кнопка нужна своя.
-- Создаётся при загрузке файла, чтобы HidingBar увидел её при своём запуске.
-- Без таких панелей она стоит на краю миникарты; её можно перетащить мышью.
---------------------------------------------------------------------------
local DEFAULT_ANGLE = 200
local minimapButton, dragging

local function MinimapSettings()
  local db = ns.GetDB()
  if not db then
    return nil
  end
  if type(db.minimap) ~= "table" then
    db.minimap = {}
  end
  return db.minimap
end

local function PlaceMinimapButton()
  if not minimapButton then
    return
  end
  local settings = MinimapSettings()
  local angle = math.rad(settings and tonumber(settings.angle) or DEFAULT_ANGLE)
  local x, y = math.cos(angle), math.sin(angle)
  local shape = GetMinimapShape and GetMinimapShape() or "ROUND"
  if shape == "SQUARE" then
    -- на квадратной миникарте — по краю квадрата, а не круга, на том же луче: иначе кнопка уходит из-под курсора
    local far = math.max(math.abs(x), math.abs(y))
    x, y = x / far, y / far
  end
  minimapButton:ClearAllPoints()
  minimapButton:SetPoint("CENTER", Minimap, "CENTER", x * (Minimap:GetWidth() / 2 + 5), y * (Minimap:GetHeight() / 2 + 5))
end

local function DragMinimapButton()
  local settings = MinimapSettings()
  local mx, my = Minimap:GetCenter()
  if not settings or not mx then
    return
  end
  local scale = Minimap:GetEffectiveScale()
  local cx, cy = GetCursorPosition()
  settings.angle = math.floor(math.deg(math.atan2(cy / scale - my, cx / scale - mx)) % 360 + 0.5)
  PlaceMinimapButton()
end

local function CreateMinimapButton()
  if not Minimap or minimapButton then
    return
  end
  local b = CreateFrame("Button", "MountSheetSyncMinimapButton", Minimap)
  b:SetSize(31, 31)
  b:SetFrameStrata("MEDIUM")
  b:SetFrameLevel(8)
  b:RegisterForClicks("AnyUp")
  b:RegisterForDrag("LeftButton")
  b:SetHighlightTexture(136477)   -- Interface\Minimap\UI-Minimap-ZoomButton-Highlight
  local background = b:CreateTexture(nil, "BACKGROUND")
  background:SetSize(24, 24)
  background:SetTexture(136467)   -- Interface\Minimap\UI-Minimap-Background
  background:SetPoint("CENTER")
  local icon = b:CreateTexture(nil, "ARTWORK")
  icon:SetSize(18, 18)
  icon:SetTexture(ICON)
  icon:SetTexCoord(0.05, 0.95, 0.05, 0.95)
  icon:SetPoint("CENTER")
  b.icon = icon
  local border = b:CreateTexture(nil, "OVERLAY")
  border:SetSize(50, 50)
  border:SetTexture(136430)       -- Interface\Minimap\MiniMap-TrackingBorder
  border:SetPoint("TOPLEFT")
  b.border = border
  b:SetScript("OnClick", IconClick)
  b:SetScript("OnEnter", function(self)
    if dragging then
      return
    end
    GameTooltip:SetOwner(self, "ANCHOR_LEFT")
    FillBrokerTooltip(GameTooltip)
    GameTooltip:AddLine(L.tip_drag, 0.6, 0.6, 0.6)
    GameTooltip:Show()
  end)
  b:SetScript("OnLeave", function()
    GameTooltip:Hide()
  end)
  b:SetScript("OnDragStart", function(self)
    dragging = true
    GameTooltip:Hide()
    self:SetScript("OnUpdate", DragMinimapButton)
  end)
  b:SetScript("OnDragStop", function(self)
    dragging = false
    self:SetScript("OnUpdate", nil)
  end)
  minimapButton = b
  PlaceMinimapButton()
end

CreateMinimapButton()

-- «План» идёт — на кнопке минуты до конца (3.3.0): последние пять - оранжевые, вышли - красный 0, на паузе - серые. Отсчёта нет — нет и числа.
-- Будит себя сама, раз в минуту и только пока идёт отсчёт.
local LAST = 5 * 60
local wake = 0
function UI.PlanBadge()
  wake = wake + 1
  local b, box, mine = minimapButton, S.planBadge, wake
  if not b or not b:IsShown() then   -- спрятана - и будить некого: вернётся - SetupMinimapButton спросит снова
    return
  end
  local left, at, over = ns.PlanClock()
  if not left then
    if box then
      box:Hide()
    end
    return
  end
  if not box then
    box = CreateFrame("Frame", nil, b)
    box:SetFrameLevel(b:GetFrameLevel() + 2)
    box:SetHeight(15)
    box:SetPoint("BOTTOM", 0, -5)
    P.Skin.Fill(box, "Pill", P.Skin.COLOR.goldLine, 0, 0)
    P.Skin.Fill(box, "Pill", { 0.05, 0.045, 0.04 }, 1, 1)
    box.text = box:CreateFontString(nil, "OVERLAY", "MSSFontSmall")
    box.text:SetPoint("CENTER")
    S.planBadge = box
  end
  local color = not at and { 0.65, 0.65, 0.65 } or left == 0 and { 1, 0.35, 0.3 } or left <= LAST and { 1, 0.6, 0.3 } or { 1, 0.93, 0.78 }
  box.text:SetText(tostring(math.ceil(left / 60)))
  box.text:SetTextColor(color[1], color[2], color[3])
  box:SetWidth(math.max(18, box.text:GetStringWidth() + 10))
  box:Show()
  C_Timer.After(at and left > 0 and (left - 1) % 60 + 1 or math.max(1, over - time()), function()
    if mine == wake then
      UI.PlanBadge()
    end
  end)
end

-- После загрузки сохранений: место кнопки и «спрятана ли она» (/mss minimap).
function ns.SetupMinimapButton()
  if not minimapButton then
    return
  end
  local settings = MinimapSettings()
  minimapButton:SetShown(not (settings and settings.hide))
  PlaceMinimapButton()
  UI.PlanBadge()
end

-- /mss minimap: спрятать или вернуть кнопку у миникарты.
function ns.ToggleMinimapButton(want)   -- "on" / "off" — так и сделать, без слова — наоборот
  local settings = MinimapSettings()
  if not settings or not minimapButton then
    return nil
  end
  if want then
    settings.hide = want == "off" or nil
  else
    settings.hide = not settings.hide or nil
  end
  ns.SetupMinimapButton()
  return not settings.hide
end
