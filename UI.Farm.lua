--[[
Mount Sheet Sync - the window: "Farm the same as..." (FarmCopy.lua)
A card between the buttons and the list of "Left": for a new character by itself, for any other after a right click on the left.
]]

local _, ns = ...
local UI = ns.UI
local S, P = UI.state, UI.private
local L, Skin = P.L, P.Skin
local HEIGHT = 66

local open, done = {}, {}   -- by listKey: the card asked for by a right click { source = listKey }; the answer given
local card, shown           -- the frame; what it shows: { c, mode, sources, source, rows }

local function Named(c) return P.ClassColored(c.name, c.classFile) end

local function Text(parent, font)
  local t = parent:CreateFontString(nil, "OVERLAY", font)
  t:SetJustifyH("LEFT")
  t:SetWordWrap(false)
  return t
end

local function Fit(button, text, minimum, room)
  button:SetText(text)
  button:SetWidth(math.max(minimum, button:GetFontString():GetStringWidth() + (room or 24)))
end

local function Redraw()
  S.shownList = nil
  UI.Refresh()
end

-- "Off: 15, on: 2"
local function Counts(rows)
  local on = 0
  for _, row in ipairs(rows) do if row.farm then on = on + 1 end end
  local parts = {}
  if #rows > on then parts[1] = string.format(L.farm_off, #rows - on) end
  if on > 0 then parts[#parts + 1] = string.format(L.farm_on, on) end
  return #parts > 0 and table.concat(parts, ", ") or L.farm_same
end

local function PreviewTip(self)
  if not shown or shown.mode ~= "ask" then return end
  GameTooltip:SetOwner(self, "ANCHOR_BOTTOMLEFT")
  GameTooltip:SetText(Counts(shown.rows), 1, 0.82, 0)
  local ons = 0
  for _, row in ipairs(shown.rows) do if row.farm then ons = ons + 1 end end
  local offs = #shown.rows - ons   -- they come first: some room is kept for what is switched on
  local room = { [true] = math.min(ons, math.max(8, 25 - offs)) }
  room[false] = math.min(offs, 25 - room[true])
  local left = #shown.rows - room[true] - room[false]
  for _, row in ipairs(shown.rows) do
    local on = row.farm and true or false
    if room[on] > 0 then
      room[on] = room[on] - 1
      local diff = P.ShortDiff(row.item.diff)
      GameTooltip:AddDoubleLine((ns.Shown(row.item, "boss") or "?") .. (diff ~= "" and " (" .. diff .. ")" or "") .. " - " .. (ns.Shown(row.item, "mount") or "?"),
        on and L.farm_tip_on or L.farm_tip_off, 1, 1, 1, on and 0.55 or 1, on and 1 or 0.6, on and 0.55 or 0.3)
    end
  end
  if left > 0 then GameTooltip:AddLine("… +" .. left, 1, 1, 1) end
  GameTooltip:AddLine(L.farm_tip, 0.6, 0.6, 0.6, true)
  GameTooltip:Show()
end

local function Choose(self)
  if not shown then return end
  local now = shown
  MenuUtil.CreateContextMenu(self, function(_, root)
    if root.SetScrollMode and #now.sources > 20 then root:SetScrollMode(400) end
    for _, s in ipairs(now.sources) do
      root:CreateRadio(Named(s), function() return s == now.source end, function()
        open[now.c.listKey] = { source = s.listKey, manual = now.manual }
        Redraw()
      end)
    end
  end)
end

local State

local function Main()
  local c = shown and shown.c
  if not c then return end
  local was, all = shown, ns.GetAllRemaining()
  c = nil
  for _, v in ipairs(all) do if v.listKey == was.c.listKey then c = v end end
  shown = c and State(c, all)
  if not shown or shown.mode ~= was.mode or shown.mode == "ask" and (shown.source.listKey ~= was.source.listKey
      or not ns.SameFarmDiff(shown.rows, was.rows)) then
    return Redraw()   -- the marks have changed a moment ago: show that first
  end
  if shown.mode == "done" then
    ns.FarmUndo(c)
    done[c.listKey] = nil
  else
    if ns.FarmLike(c, shown.source) == 0 then
      done[c.listKey] = nil   -- the same already: there is nothing to undo
    else
      done[c.listKey] = true
    end
    open[c.listKey] = nil
  end
  Redraw()
end

local function Other()
  local c = shown and shown.c
  if not c then return end
  if shown.mode == "ask" and not shown.manual then ns.FarmKeep(c) end
  open[c.listKey], done[c.listKey] = nil, nil
  Redraw()
end

local function Create()
  card = CreateFrame("Frame", nil, S.toolbar:GetParent())
  card:SetPoint("TOPLEFT", 6, -P.TOOLBAR_HEIGHT - 2)
  Skin.Fill(card, "Round3", Skin.COLOR.goldLine, 0, 0)
  Skin.Fill(card, "Round3", Skin.COLOR.raised, 1, 1)
  card.other = Skin.Secondary(card, 110, 26)
  card.other:SetPoint("RIGHT", -10, 0)
  card.other:SetScript("OnClick", Other)
  card.main = Skin.Button(card, 110, 26)
  card.main:SetPoint("RIGHT", card.other, "LEFT", -8, 0)
  card.main:SetScript("OnClick", Main)
  card.title = Text(card, "MSSFontTitle")
  card.title:SetPoint("TOPLEFT", 10, -9)
  card.label = Text(card, "MSSFontBody")
  card.label:SetPoint("BOTTOMLEFT", 10, 12)
  card.pick = Skin.Secondary(card, 150, 22)
  card.pick:SetPoint("LEFT", card.label, "RIGHT", 8, 0)
  card.pick:SetScript("OnClick", Choose)
  local arrow = card.pick:CreateTexture(nil, "OVERLAY")
  arrow:SetTexture(Skin.ARROW)
  arrow:SetSize(10, 10)
  arrow:SetPoint("RIGHT", -8, 0)
  arrow:SetVertexColor(Skin.COLOR.gold[1], Skin.COLOR.gold[2], Skin.COLOR.gold[3])
  card.counts = CreateFrame("Frame", nil, card)
  card.counts:SetPoint("LEFT", card.pick, "RIGHT", 12, 0)
  card.counts:EnableMouse(true)
  card.counts:SetScript("OnEnter", PreviewTip)
  card.counts:SetScript("OnLeave", function() GameTooltip:Hide() end)
  card.counts.text = Text(card.counts, "MSSFontBody")
  card.counts.text:SetAllPoints()
  S.farmCard = card
end

-- What the card of this character says now; nil: no card.
function State(c, all)
  if not c or not ns.CanFarmLike(c) then return nil end
  if done[c.listKey] and ns.FarmChanged(c) then return { c = c, mode = "done" } end
  local known = ns.GetDB().chars[c.listKey]
  local asked = open[c.listKey]
  local manual = asked and asked.manual
  if not manual and not (known and known.askFarm) then return nil end
  local sources = ns.FarmSources(c, all, not manual)
  if #sources == 0 then
    local _, off = ns.FarmRows(c)
    if known and next(off) then known.askFarm = nil end   -- set up by hand, with nobody to be like
    return nil
  end
  local source
  for _, s in ipairs(sources) do
    if asked and s.listKey == asked.source then source = s end
  end
  if manual and not source then   -- the example has been removed from the list meanwhile
    open[c.listKey] = nil
    return nil
  end
  source = source or sources[1]
  return { c = c, mode = "ask", manual = manual, sources = sources, source = source, rows = ns.FarmDiff(c, source) }
end

--- Draw the card for the character of the list (nil: none) and return the height it takes.
function UI.FarmCard(c, all)
  shown = c and State(c, all) or nil
  if not shown then
    if card then card:Hide() end
    return 0
  end
  if not card then Create() end
  local ask = shown.mode == "ask"
  if ask then
    card.title:SetText(string.format(shown.manual and L.farm_title or L.farm_new, Named(c)))
    card.label:SetText(L.farm_like)
    Fit(card.pick, Named(shown.source), 150, 48)
    card.counts.text:SetText("|cffb8b0a0" .. Counts(shown.rows) .. "|r")
    Fit(card.main, L.farm_apply, 110)
    Fit(card.other, shown.manual and L.farm_cancel or L.farm_keep, 110)
  else
    local last = ns.FarmChanged(c)
    card.title:SetText(string.format(L.farm_done, Named(c), P.Safe(last.like)))
    card.label:SetText("|cffb8b0a0" .. string.format(L.farm_changed, last.n) .. "|r")
    Fit(card.main, L.farm_undo, 110)
    Fit(card.other, L.farm_close, 110)
  end
  local width = S.listWidth + 14   -- the window is narrower on a small screen
  local free = width - 40 - card.main:GetWidth() - card.other:GetWidth()
  card:SetSize(width, HEIGHT - 6)
  card.title:SetWidth(free)
  card.counts:SetSize(math.max(60, free - card.label:GetStringWidth() - card.pick:GetWidth() - 20), 22)
  card.pick:SetShown(ask)
  card.counts:SetShown(ask)
  card:Show()
  return HEIGHT
end

-- The right click on a character on the left (UI.Rows.lua): whom to farm like.
function UI.FarmMenu(root, elem)
  local all = ns.GetAllRemaining()
  local c
  for _, v in ipairs(all) do if v.listKey == elem.listKey then c = v end end
  if not c or not ns.CanFarmLike(c) then return end
  local last = ns.FarmChanged(c)
  if last then
    root:CreateButton(string.format(L.farm_undo_menu, P.Safe(last.like)), function()
      ns.FarmUndo(c)
      done[c.listKey] = nil
      Redraw()
    end)
  end
  local sources = ns.FarmSources(c, all)
  if #sources == 0 then return end
  local list = root:CreateButton(L.farm_menu)
  if list.SetScrollMode and #sources > 20 then list:SetScrollMode(400) end
  for _, s in ipairs(sources) do
    list:CreateButton(Named(s), function()
      open[c.listKey], done[c.listKey] = { source = s.listKey, manual = true }, nil
      UI.SelectChar(not c.current and c.name or nil)
    end)
  end
end
