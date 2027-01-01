--[[
Mount Sheet Sync — окно: строки списков
Что рисует строку и что делает щелчок по ней: ячейки, сетка «Все персонажи», подсказки, левая панель персонажей.
]]

local _, ns = ...
local UI = ns.UI
local S, P = UI.state, UI.private
local ROW_HEIGHT, CHAR_HEIGHT, TOOLBAR_HEIGHT, SLIDER_ROOM, GRID_SCROLL, ALL_CHARS = P.ROW_HEIGHT, P.CHAR_HEIGHT, P.TOOLBAR_HEIGHT, P.SLIDER_ROOM, P.GRID_SCROLL, P.ALL_CHARS
local L, Skin, grid, FormatDuration, Safe, ShowAchievement = P.L, P.Skin, P.grid, P.FormatDuration, P.Safe, P.ShowAchievement
local ShowMountInJournal, ShowInGuide, ShowRoute = P.ShowMountInJournal, P.ShowInGuide, P.ShowRoute

-- Курсор над столбцом строки (key — ключ столбца)?
local function OverColumn(button, key)
  local left = button:GetLeft()
  if not left or not button.elem.cols then
    return false
  end
  local x = GetCursorPosition() / button:GetEffectiveScale() - left
  for _, col in ipairs(button.elem.cols) do
    if col.key == key then
      return x >= col.x and x <= col.x + col.w
    end
  end
  return false
end

-- Правый щелчок по строке «Попыток», когда у её подземелья есть замеренные заходы: поправить число или заходы
-- (учитывать в среднем / удалить). Без заходов — сразу окно правки числа, как раньше.
local function RunLabel(r)
  local when = ns.ShortDate(tonumber(r.start) or 0)
  local diff = r.diff and GetDifficultyInfo and GetDifficultyInfo(r.diff) or nil
  local text = string.format(L.runs_row, when, tostring(r.char or "?"), ns.RunMinutes(r.secs or 0)) .. (diff and (", " .. diff) or "")
  if r.long then
    text = text .. " (" .. L.runs_long .. ")"
  end
  return ns.RunCounted(r) and text or ("|cff8c8c8c" .. text .. "|r")
end

local function ShowAttemptsMenu(button)
  local elem = button.elem
  local inst = elem.instance
  local runs = ns.Runs and ns.Runs(inst)
  if not runs or not MenuUtil or not MenuUtil.CreateContextMenu then
    UI.EditAttempts(elem.attempt)   -- UI.Edit.lua
    return
  end
  MenuUtil.CreateContextMenu(button, function(owner, root)
    root:CreateTitle(Safe(elem.attempt.name))
    root:CreateButton(L.runs_edit_attempts, function()
      UI.EditAttempts(elem.attempt)
    end)
    local list = root:CreateButton(string.format(L.runs_menu, #runs))
    for i = #runs, 1, -1 do
      local r = runs[i]
      local one = list:CreateButton(RunLabel(r))
      one:CreateCheckbox(L.runs_counted, function()
        return ns.RunCounted(r)
      end, function()
        ns.SetRunCounted(inst, i, not ns.RunCounted(r))
        UI.Refresh()
      end)
      one:CreateButton(L.runs_delete, function()
        ns.DeleteRun(inst, i)
        UI.Refresh()
      end)
    end
  end)
end

-- Правый щелчок в «Плане»: закрепить остановку или пропустить её до ежедневного сброса (отметки — UI.Plan.lua).
local function ShowPlanMenu(button)
  local elem = button.elem
  local t = elem.stop
  if not t or S.demo or not MenuUtil or not MenuUtil.CreateContextMenu then
    return
  end
  MenuUtil.CreateContextMenu(button, function(owner, root)
    root:CreateTitle((t.current or elem.out) and elem.tip[1] or t.name .. ": " .. elem.tip[1])
    if t.skip and not t.pin then
      root:CreateButton(L.plan_pin_back, function()
        UI.PlanMark("pin", t.key, true)
        UI.PlanMark("skip", t.key, false)
      end)
    else
      root:CreateButton(t.pin and L.plan_unpin or L.plan_pin, function()
        UI.PlanMark("pin", t.key, not t.pin)
      end)
    end
    if not t.idle then
      root:CreateButton(t.skip and L.plan_unskip or L.plan_skip, function()
        UI.PlanMark("skip", t.key, not t.skip)
      end)
    end
  end)
end

-- Правый щелчок на строке «Осталось» (только у текущего персонажа): не фармить строку или весь рейд / подземелье.
local function ShowRowMenu(button)
  local rec = button.elem and button.elem.forget
  if rec and MenuUtil and MenuUtil.CreateContextMenu then
    MenuUtil.CreateContextMenu(button, function(owner, root)
      root:CreateTitle(Safe(rec.boss))
      root:CreateButton(L.log_forget, function()
        ns.Journal.Forget(rec)
      end)
    end)
    return
  end
  local d = button.elem and button.elem.drop
  if d and not S.demo and MenuUtil and MenuUtil.CreateContextMenu then
    MenuUtil.CreateContextMenu(button, function(owner, root)
      root:CreateTitle(Safe(d.name))
      root:CreateButton(d.bought and L.menu_fell or L.menu_bought, function()
        ns.SetBought(d, not d.bought)
      end)
    end)
    return
  end
  local again = button.elem and button.elem.again
  if again and MenuUtil and MenuUtil.CreateContextMenu then
    MenuUtil.CreateContextMenu(button, function(owner, root)
      root:CreateTitle(ns.Shown(again, "boss") or "?")
      root:CreateButton(L.menu_again, function()
        ns.AddPlan(again, "row", true)
      end)
    end)
    return
  end
  local entry = button.elem and button.elem.entry
  if not entry or entry.done or not MenuUtil or not MenuUtil.CreateContextMenu then
    return
  end
  local item = entry.item
  MenuUtil.CreateContextMenu(button, function(owner, root)
    root:CreateTitle(ns.Shown(item, "boss") or "?")
    root:CreateButton(L.menu_not_row, function()
      ns.AddPlan(item, "row")
    end)
    if ns.Shown(item, "place") and ns.Shown(item, "place") ~= "" then
      root:CreateButton(string.format(L.menu_not_place, ns.Shown(item, "place")), function()
        ns.AddPlan(item, "place")
      end)
    end
  end)
end

-- Меню по правому щелчку на строке сетки «Все персонажи»: галочка «фармит» у каждого персонажа, у кого эта строка
-- есть (рейды и подземелья). Меняет ns.AddPlan — программа поставит или снимет «Фармлю» на листе персонажа.
local function ShowGridMenu(button)
  local elem = button.elem
  local item = elem and elem.gridItem
  if not item or (item.kind ~= "raid" and item.kind ~= "dungeon") or not MenuUtil or not MenuUtil.CreateContextMenu then
    return
  end
  local state, order = {}, {}
  for _, c in ipairs(grid.chars) do
    local who = elem.who and elem.who[c.name]
    -- «рано по уровню» (elem.early) и «сейчас не добыть» (elem.closed) — тоже фармят, только потом: галочку можно снять и им
    local farms = (elem.names or elem.farm)[c.name] or (elem.done and elem.done[c.name]) or (elem.early and elem.early[c.name])
      or (elem.closed and elem.closed[c.name]) or false
    local off = elem.off and elem.off[c.name] or false
    if who and who.key and who.key ~= "?" and (farms or off) then
      state[c.name] = farms and true or false
      order[#order + 1] = { c = c, who = who }
    end
  end
  if #order == 0 then
    return
  end
  MenuUtil.CreateContextMenu(button, function(owner, root)
    root:CreateTitle(ns.Shown(item, "boss") or "?")
    root:CreateTitle(L.menu_farm_title)
    if root.SetScrollMode and #order > 20 then root:SetScrollMode(400) end
    for _, o in ipairs(order) do
      local name = o.c.name
      root:CreateCheckbox(o.c.colored, function()
        return state[name]
      end, function()
        if ns.AddPlan(item, "row", not state[name], o.who) then
          state[name] = not state[name]
        end
      end)
    end
  end)
end

local function HideTooltip()
  GameTooltip:Hide()
end

-- Сетка: какой столбец под курсором — подсветить его и назвать персонажа (при узких столбцах имени не видно).
local function FocusColumn(index)
  local c = index and grid.chars[index]
  local slot = c and index - grid.offset
  -- the characters on the left are there on every tab, the columns only under the grid
  if not S.gridShown or not c or slot < 1 or slot > grid.shown then
    S.columnGlow:Hide()
    S.focusText:SetText("")
    if S.gridShown then
      S.summaryText:Show()
    end
    return
  end
  S.columnGlow:ClearAllPoints()
  S.columnGlow:SetPoint("TOPLEFT", 6 + grid.x + (slot - 1) * grid.cell, -TOOLBAR_HEIGHT)
  S.columnGlow:SetPoint("BOTTOMLEFT", 6 + grid.x + (slot - 1) * grid.cell, grid.overflow and SLIDER_ROOM + 6 or 6)
  S.columnGlow:SetWidth(grid.cell)
  S.columnGlow:Show()
  S.focusText:SetText(string.format(L.all_focus, c.colored))
  S.summaryText:Hide()   -- на его месте: справа кнопки «Показать»
end

local function GridHover(button)
  local left = button:GetLeft()
  if not left then
    return
  end
  local x = GetCursorPosition() / button:GetEffectiveScale() - left - grid.x
  local slot = math.floor(x / grid.cell) + 1
  FocusColumn(slot >= 1 and slot <= grid.shown and slot + grid.offset or nil)
end

local function ClickRow(button, mouse)
  if mouse == "RightButton" then
    if button.elem and button.elem.attempt then
      ShowAttemptsMenu(button)   -- правка числа (UI.Edit.lua) и заходы (Runs.lua)
    elseif button.elem and button.elem.gridItem then
      ShowGridMenu(button)
    elseif button.elem and button.elem.plan then
      ShowPlanMenu(button)
    else
      ShowRowMenu(button)
    end
    return
  end
  local elem = button.elem
  if not elem then
    return
  end
  if elem.showHidden then
    ns.ShowHidden()
    UI.StartPlan()   -- только если открыт «План»
    UI.Refresh()
  elseif elem.settings then
    UI.ShowSettings(elem.settings)
  elseif elem.fold and not (elem.achievement and OverColumn(button, "boss")) then
    elem.fold()   -- «Не фармлю» в конце «Осталось», «Вне плана»; у седла щелчок по названию — достижение, как у соседних строк
  elseif elem.plan or IsControlKeyDown() then
    if elem.route then
      ShowRoute(elem)
      if elem.plan and not elem.out then
        UI.PlanGo()   -- поехали: время вечера пошло
        if elem.stop and not elem.stop.current then ns.Print(string.format(L.plan_first_other, elem.stop.name)) end   -- путь есть, а ехать не этому
      end
    end
  elseif elem.route and OverColumn(button, "place") then
    ShowRoute(elem)
  elseif elem.achievement and OverColumn(button, "boss") then
    ShowAchievement(elem.achievement)
  elseif elem.instance and OverColumn(button, "boss") then
    ShowInGuide(elem.instance, elem.encounter)
  elseif elem.mountID then
    ShowMountInJournal(elem.mountID)
  end
end

-- Подробности подсказки (щелчки, полный список имён): пока зажата клавиша из настроек (db.detailsKey; нет поля — Alt)
-- или всегда ("always" — как было до 3.0.7). Отдаёт: показывать ли сейчас, и название клавиши для строки-напоминания.
local function DetailsNow()
  local db = ns.GetDB()
  local key = db and db.detailsKey or "alt"
  if key == "always" then
    return true
  elseif key == "shift" then
    return IsShiftKeyDown and IsShiftKeyDown() or false, "Shift"
  elseif key == "ctrl" then
    return IsControlKeyDown and IsControlKeyDown() or false, "Ctrl"
  end
  return IsAltKeyDown and IsAltKeyDown() or false, "Alt"   -- по умолчанию Alt: Shift + Ctrl переключает раскладку Windows
end

-- Под мышью место светится: щелчок по нему показывает путь (в «Плане» — вся строка).
local function LightPlace(button, on)
  local elem, used = button.elem, 0
  if not elem or not elem.cols or not elem.route or elem.plan or not elem.values or not elem.values.place then
    return
  end
  for _, col in ipairs(elem.cols) do
    if col.key ~= "bar" and col.key ~= "grid" and col.key ~= "icon" then
      used = used + 1
      if col.key == "place" and button.cells[used] then
        local text = elem.values.place
        button.cells[used]:SetText(on and "|cffffd24a" .. text:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "") .. "|r" or text)
        return
      end
    end
  end
end

local function HasColumn(elem, key)
  for _, col in ipairs(elem.cols or {}) do
    if col.key == key then
      return true
    end
  end
  return false
end

local function ShowRowTooltip(button, event)
  if event == "MODIFIER_STATE_CHANGED" and not button:IsMouseOver() then
    button:UnregisterAllEvents()   -- строку переиспользовали, а мышь уже не на ней
    return
  end
  local elem = button.elem
  if not elem or not (elem.tip or elem.entry) then
    return
  end
  LightPlace(button, true)
  local shift, keyName = DetailsNow()
  -- слева от таблицы: так подсказка не закрывает строки
  GameTooltip:SetOwner(button, "ANCHOR_NONE")
  GameTooltip:SetPoint("RIGHT", button, "LEFT", -8, 0)
  if elem.tip then
    GameTooltip:SetText(elem.tip[1], 1, 0.82, 0)
    for i = 2, #elem.tip do
      GameTooltip:AddLine(shift and elem.tipLong and elem.tipLong[i] or elem.tip[i], 1, 1, 1, true)
    end
    if elem.ruleTip then
      GameTooltip:AddLine(elem.ruleTip, 1, 0.6, 0.3, true)   -- без этого маунт не выпадет (Basics.lua)
    end
    if elem.farmTip then
      GameTooltip:AddLine(elem.farmTip, 0.72, 0.85, 0.72, true)   -- совет по фарму из каталога (Tips.lua)
    end
    local zone, right = nil, nil
    if elem.zoneFor then
      zone, right = ns.ZoneNote(elem.zoneFor)   -- какое нападение Н'Зота идёт или чья зона фронта: то или не то (Access.lua)
    end
    if zone then
      GameTooltip:AddLine(zone, right and 0.35 or 1, right and 0.9 or 0.45, right and 0.45 or 0.35, true)
    end
    if elem.anchorTip then
      GameTooltip:AddLine(elem.anchorTip, 0.62, 0.76, 0.9, true)   -- пропуск через чужое сохранение (ns.ANCHOR_RAIDS)
    end
    if elem.runTip then
      GameTooltip:AddLine(elem.runTip, 0.8, 0.8, 0.8, true)   -- средний заход игрока (Runs.lua)
    end
    -- что делают щелчки: одинаково на каждой строке, поэтому под Alt (одна строка — показываем сразу)
    local help = {}
    if elem.plan then   -- в «Плане» щелчок по любому месту строки ведёт к входу
      help[#help + 1] = elem.route and (elem.out and L.tip_plan_way or L.tip_plan_route) or nil
      help[#help + 1] = elem.stop and (elem.stop.idle and L.tip_plan_unpin or L.tip_plan_menu) or nil
    else
      if elem.instance then
        help[#help + 1] = L.tip_row_guide
      end
      if elem.achievement then
        help[#help + 1] = L.tip_row_ach
      end
      if elem.mountID then
        help[#help + 1] = L.tip_row_open
      end
      if elem.route then
        help[#help + 1] = HasColumn(elem, "place") and L.tip_row_where or L.tip_row_route
      end
    end
    if elem.entry then
      help[#help + 1] = L.tip_row_menu
    elseif elem.again then
      help[#help + 1] = L.tip_row_again
    end
    if elem.drop then
      help[#help + 1] = elem.drop.bought and L.tip_drop_fell or L.tip_drop_bought
    end
    if elem.attempt then
      help[#help + 1] = L.tip_attempts_edit
    end
    if elem.gridItem and (elem.gridItem.kind == "raid" or elem.gridItem.kind == "dungeon") then
      help[#help + 1] = L.tip_grid_menu
    end
    if shift or elem.plan or (#help <= 1 and not elem.tipLong) then
      for _, line in ipairs(help) do
        GameTooltip:AddLine(line, 0.6, 0.6, 0.6, true)
      end
      if shift and keyName then   -- клавишу зажали ещё до наведения: отпустят - свернуть
        button:SetScript("OnEvent", ShowRowTooltip)
        ns.Listen(button, "MODIFIER_STATE_CHANGED")
      end
    else
      GameTooltip:AddLine(string.format(L.tip_details, keyName), 0.6, 0.6, 0.6, true)
      button:SetScript("OnEvent", ShowRowTooltip)
      ns.Listen(button, "MODIFIER_STATE_CHANGED")
    end
  else
    GameTooltip:SetText(L.tip_row_menu, 1, 1, 1)
  end
  GameTooltip:Show()
  if elem.names then
    button:SetScript("OnUpdate", GridHover)
  end
end

local function LeaveRow(button)
  button:SetScript("OnUpdate", nil)
  button:UnregisterAllEvents()
  LightPlace(button, false)
  HideTooltip()
  if button.elem and button.elem.names then
    FocusColumn(nil)
  end
end

-- Кадры строк, которые уже собраны (ScrollBox отдаёт и новые, и переиспользованные).
local built = setmetatable({}, { __mode = "k" })

local DOT_TEXTURE = Skin.DOT   -- белый круг: красим в цвет класса
local NONE_COLOR = { 0.54, 0.51, 0.45 }      -- крестик и чёрточка: тише кружков, но видны и на чёрном
local NONE_TEXTURE = "Interface\\AddOns\\MountSheetSync\\Media\\Close"   -- тот же крестик, что у кнопки закрытия, только тусклый

-- «N H M»: что ещё можно — цветом color, убитое — тёмным.
local function PartsText(killed, color)
  local out = {}
  for i, p in ipairs(ns.PARTS) do
    out[i] = "|c" .. (killed[p] and "ff5f5a4e" or color) .. p .. "|r"
  end
  return table.concat(out, " ")
end

-- Что значат значки сетки - в строке над ней: новичку иначе не догадаться.
function P.GridLegend()
  return string.format(L.grid_legend, P.MediaIcon("Dot", "216:201:143", 10), "|cff8a8273—|r", P.MediaIcon("Close", "138:130:115", 8))
end

-- Ячейки сетки у строки: кружок цвета класса — надо убить, чёрточка — убит на этой неделе, крестик — строки у
-- персонажа нет (не фармит или нет такой группы); у строки с раздельными сохранениями — буквы сложностей
-- (в узких столбцах — сколько осталось).
local function DrawGrid(button, elem)
  for slot = 1, grid.shown do
    local c = grid.chars[grid.offset + slot]
    local dot = button.dots[slot]
    if not dot then
      dot = button:CreateTexture(nil, "ARTWORK")
      button.dots[slot] = dot
    end
    dot:ClearAllPoints()
    dot:SetPoint("CENTER", button, "LEFT", grid.x + (slot - 0.5) * grid.cell, 0)
    local mark = button.marks[slot]
    if mark then
      mark:SetText("")
    end
    local killed = c and elem.killed and elem.killed[c.name]
    local early = c and not killed and not elem.names[c.name] and elem.early and elem.early[c.name]
    if killed or early then   -- буквы частей или уровень вместо кружка
      if not mark then
        mark = button:CreateFontString(nil, "OVERLAY", "MSSFontHead")
        button.marks[slot] = mark
      end
      mark:ClearAllPoints()
      mark:SetPoint("CENTER", button, "LEFT", grid.x + (slot - 0.5) * grid.cell, 0)
      dot:SetSize(1, 1)
      dot:SetColorTexture(0, 0, 0, 0)
      dot:SetVertexColor(1, 1, 1)
    end
    if killed then
      if grid.cell >= GRID_SCROLL.cell then
        mark:SetText(PartsText(killed, c.hex))
      else
        local left = 0
        for _, p in ipairs(ns.PARTS) do
          left = left + (killed[p] and 0 or 1)
        end
        mark:SetText("|c" .. c.hex .. left .. "|r")
      end
    elseif c and elem.names[c.name] then
      dot:SetSize(10, 10)
      dot:SetTexture(DOT_TEXTURE)
      dot:SetVertexColor(c.r, c.g, c.b)
    elseif early then   -- рано по уровню: вместо крестика — с какого уровня
      mark:SetText("|cff8c8c8c" .. early .. "|r")
    elseif c and not (elem.done and elem.done[c.name]) then
      dot:SetSize(8, 8)
      dot:SetTexture(NONE_TEXTURE)
      dot:SetVertexColor(unpack(NONE_COLOR))
    else
      dot:SetSize(8, 2)
      dot:SetColorTexture(unpack(NONE_COLOR))
      dot:SetVertexColor(1, 1, 1)
    end
    dot:Show()
  end
  for slot = grid.shown + 1, #button.dots do
    button.dots[slot]:Hide()
    if button.marks[slot] then
      button.marks[slot]:SetText("")
    end
  end
end

local function HideDots(button)
  for _, dot in ipairs(button.dots) do
    dot:Hide()
  end
  for _, mark in pairs(button.marks) do
    mark:SetText("")
  end
end

-- Галочка «Следить» на «Достижениях»: за достижением следит сама игра, в списке заданий (UI.Views.lua). Своя кнопка в строке: у щелчка по
-- ней и у подсказки другой смысл, чем у остальной строки.
local function DrawTrack(button, elem, col)
  local id, box = col and elem.track, button.track
  if id and not box then
    box = Skin.Check(button)
    box:SetHitRectInsets(-8, -8, -3, -3)
    box:SetScript("OnClick", function(self)
      local now = self:GetParent().elem.track
      self:SetChecked(P.Track(now, self:GetChecked()))
    end)
    box:SetScript("OnEnter", function(self)
      GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
      GameTooltip:SetText(L.col_track, 1, 0.82, 0)
      GameTooltip:AddLine(L.tip_track, 1, 1, 1, true)
      GameTooltip:Show()
    end)
    box:SetScript("OnLeave", HideTooltip)
    button.track = box
  end
  if id then
    box:ClearAllPoints()
    box:SetPoint("LEFT", button, "LEFT", col.x + 2, 0)
    box:SetChecked(P.IsTracked(id))
  end
  if box then
    box:SetShown(id and true or false)
  end
end

-- Строка таблицы: значок, ячейки по столбцам elem.cols, полоска шанса. Столбцы ставятся, только если сменились.
local function DrawCells(button, elem)
  local cols = elem.cols
  local used, track = 0, nil
  for _, col in ipairs(cols) do
    if col.key == "track" then
      track = col
    elseif col.key == "bar" then
      button.barBack:ClearAllPoints()
      button.barBack:SetPoint("LEFT", col.x, 0)
      button.barBack:SetWidth(col.w)
      button.barFill:ClearAllPoints()
      button.barFill:SetPoint("LEFT", col.x, 0)
      button.barFill:SetWidth(math.max(1, col.w * (elem.bar or 0)))
    elseif col.key ~= "grid" and col.key ~= "icon" then
      used = used + 1
      local cell = button.cells[used]
      if not cell then
        cell = button:CreateFontString(nil, "OVERLAY", "MSSFontBody")
        cell:SetWordWrap(false)
        button.cells[used] = cell
      end
      if button.laidOut ~= cols then
        cell:ClearAllPoints()
        cell:SetPoint("LEFT", col.x, 0)
        cell:SetWidth(col.w)
        cell:SetJustifyH(col.right and "RIGHT" or "LEFT")
        cell:SetFontObject(col.bold and MSSFontBold or MSSFontBody)
      end
      cell:SetText(elem.values[col.key] or "")
      cell:Show()
    end
  end
  for i = used + 1, #button.cells do
    button.cells[i]:Hide()
  end
  button.laidOut = cols
  DrawTrack(button, elem, track)
  -- Условие добычи (elem.ruleTip, текст — в подсказке): «!» перед именем, на своём месте — в конце имени его съедало многоточие.
  local rule = cols.rule and elem.ruleTip and not elem.fold
  if rule then
    if not button.rule then
      button.rule = button:CreateFontString(nil, "OVERLAY", "MSSFontStrong")
    end
    button.rule:ClearAllPoints()
    button.rule:SetPoint("CENTER", button, "LEFT", cols.rule, 0)
    button.rule:SetText((elem.dim or elem.quiet) and "|cff8c8c8c!|r" or "|cffff9a4d!|r")
  end
  if button.rule then
    button.rule:SetShown(rule and true or false)
  end
  local at = 3 + (elem.inner or 0)
  if button.iconAt ~= at then   -- вложенная строка (маунты за седло) сдвинута вправо вместе со значком
    button.iconAt = at
    button.iconBack:ClearAllPoints()
    button.iconBack:SetPoint("LEFT", at, 0)
  end
  button.iconBack:SetShown(cols[1].key == "icon" and not elem.fold)
  button.icon:SetShown(elem.icon ~= nil)   -- ID маунта неизвестен — пустая рамка
  if elem.icon then
    button.icon:SetTexture(elem.icon)
    if elem.done == true or elem.fold then   -- в сетке done — таблица: кто убил
      button.icon:SetTexCoord(0, 1, 0, 1)
    else
      button.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    end
    -- стрелка свёрнутого — маленькая и серая; у выключенной строки значок без цвета, как и её текст
    local size, tone = elem.fold and 12 or 18, elem.fold and 0.66 or 1
    button.icon:SetSize(size, size)
    button.icon:SetVertexColor(tone, tone, tone)
    button.icon:SetDesaturated(elem.dim and true or false)
    button.icon:SetAlpha(elem.dim and 0.5 or 1)
  end
  local hasBar = elem.bar ~= nil
  button.barBack:SetShown(hasBar)
  button.barFill:SetShown(hasBar)
  if hasBar then
    button.barFill:SetColorTexture(elem.barColor[1], elem.barColor[2], elem.barColor[3])
  end
end

-- Строка списка. ScrollBox переиспользует кадры: всё, что зависит от строки, ставится при каждом показе.
local function InitRow(button, elem)
  if not built[button] then
    built[button] = true
    button:SetHeight(ROW_HEIGHT)
    button.cells, button.dots, button.marks, button.laidOut, button.rule, button.track = {}, {}, {}, false, false, false
    button.stripe = button:CreateTexture(nil, "BACKGROUND")
    button.stripe:SetAllPoints()
    button.stripe:SetColorTexture(1, 1, 1, 0.03)
    button.text = button:CreateFontString(nil, "OVERLAY", "MSSFontBody")
    button.text:SetPoint("LEFT", 4, 0)
    button.text:SetPoint("RIGHT", -4, 0)
    button.text:SetJustifyH("LEFT")
    button.text:SetWordWrap(false)
    button.iconBack = button:CreateTexture(nil, "BORDER")
    button.iconBack:SetSize(20, 20)
    button.iconBack:SetPoint("LEFT", 3, 0)
    button.iconAt = 3
    button.iconBack:SetColorTexture(Skin.COLOR.line[1], Skin.COLOR.line[2], Skin.COLOR.line[3])
    button.icon = button:CreateTexture(nil, "ARTWORK")
    button.icon:SetSize(18, 18)
    button.icon:SetPoint("CENTER", button.iconBack)
    button.barBack = button:CreateTexture(nil, "ARTWORK")
    button.barBack:SetHeight(6)
    button.barBack:SetColorTexture(1, 1, 1, 0.08)
    button.barFill = button:CreateTexture(nil, "OVERLAY")
    button.barFill:SetHeight(6)
    button.hl = button:CreateTexture(nil, "HIGHLIGHT")
    button.hl:SetAllPoints()
    button.hl:SetColorTexture(1, 1, 1, 0.08)
    button:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    button:SetScript("OnClick", ClickRow)
    button:SetScript("OnEnter", ShowRowTooltip)
    button:SetScript("OnLeave", LeaveRow)
  end
  button.elem = elem
  button.stripe:SetShown(elem.stripe and true or false)
  button.hl:SetShown(elem.entry ~= nil or elem.tip ~= nil or elem.showHidden == true or elem.settings ~= nil)
  if elem.cols then
    button.text:SetFontObject(elem.fold and MSSFontBody or MSSFontStrong)   -- заголовок со своими ячейками: персонаж в «Плане» и дорога к нему
    button.text:SetText(elem.head and elem.text or "")
    button.text:SetShown(elem.head or false)
    DrawCells(button, elem)
    if elem.names then
      DrawGrid(button, elem)
    else
      HideDots(button)
    end
  else
    button.text:SetFontObject(elem.group and MSSFontTitle or MSSFontBody)
    button.text:SetText(elem.text)
    button.text:Show()
    button.iconBack:Hide()
    button.icon:Hide()
    button.barBack:Hide()
    button.barFill:Hide()
    if button.rule then
      button.rule:Hide()
    end
    DrawTrack(button, elem)
    for _, cell in ipairs(button.cells) do
      cell:Hide()
    end
    HideDots(button)
  end
end

local DONE_MARK = "|TInterface\\RaidFrame\\ReadyCheck-Ready:12:12|t"
local DONE_TEXTURE = "Interface\\RaidFrame\\ReadyCheck-Ready"

local function ClassColored(name, classFile)
  local color = classFile and RAID_CLASS_COLORS and RAID_CLASS_COLORS[classFile]
  if color and color.colorStr then
    return "|c" .. color.colorStr .. Safe(name) .. "|r"
  end
  return Safe(name)
end

P.ClassColored = ClassColored

-- Строка слева: «Все персонажи» или персонаж в цвете класса; справа — сколько осталось (или галочка).
local function InitCharRow(button, elem)
  if not built[button] then
    built[button] = true
    button:SetHeight(CHAR_HEIGHT)
    button.sel = button:CreateTexture(nil, "BACKGROUND")
    button.sel:SetAllPoints()
    button.sel:SetColorTexture(0.141, 0.122, 0.071)   -- спокойнее вкладки над списком: главная из двух - она
    button.mark = button:CreateTexture(nil, "ARTWORK")
    button.mark:SetPoint("TOPLEFT")
    button.mark:SetPoint("BOTTOMLEFT")
    button.mark:SetWidth(3)
    button.mark:SetColorTexture(Skin.COLOR.goldLine[1], Skin.COLOR.goldLine[2], Skin.COLOR.goldLine[3])
    button.split = button:CreateTexture(nil, "ARTWORK")   -- «Все персонажи» отдельно от имён
    button.split:SetPoint("BOTTOMLEFT", 4, 0)
    button.split:SetPoint("BOTTOMRIGHT", -4, 0)
    button.split:SetHeight(1)
    button.split:SetColorTexture(Skin.COLOR.line[1], Skin.COLOR.line[2], Skin.COLOR.line[3])
    button.hl = button:CreateTexture(nil, "HIGHLIGHT")
    button.hl:SetAllPoints()
    button.hl:SetColorTexture(1, 1, 1, 0.08)
    button.name = button:CreateFontString(nil, "OVERLAY", "MSSFontName")
    button.name:SetPoint("LEFT", 9, 0)
    button.name:SetPoint("RIGHT", -30, 0)
    button.name:SetJustifyH("LEFT")
    button.name:SetWordWrap(false)
    button.count = button:CreateFontString(nil, "OVERLAY", "MSSFontGold")
    button.count:SetPoint("RIGHT", -6, 0)
    button:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    button:SetScript("OnClick", function(self, mouse)
      if mouse == "RightButton" then
        local e = self.elem
        if not e.all then
          MenuUtil.CreateContextMenu(self, function(_, root)
            root:CreateTitle(Safe(e.name))
            UI.FarmMenu(root, e)
            root:CreateButton(L.roster_remove, function()
              if S.selectedChar == e.name or not S.selectedChar and e.current then
                S.selectedChar = e.current and ALL_CHARS or nil   -- своего списка больше нет: к остальным
              end
              ns.SetListed(e.listKey, false)
              ns.Print(string.format(L.roster_removed, Safe(e.name)))
            end)
          end)
        end
      elseif self.elem.all then
        UI.SelectChar(ALL_CHARS)
      else
        UI.SelectChar(not self.elem.current and self.elem.name or nil)   -- свой персонаж — снова «текущий»
      end
    end)
    button:SetScript("OnEnter", function(self)
      local e = self.elem
      GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
      if e.all then
        GameTooltip:SetText(L.side_all, 1, 0.82, 0)
        GameTooltip:AddLine(string.format(L.tip_side_all, e.total), 1, 1, 1, true)
      else
        GameTooltip:SetText(Safe(e.name), 1, 1, 1)
        if e.r.state == "ok" then
          GameTooltip:AddLine(string.format(L.tip_char, e.r.left, e.r.total), 1, 0.82, 0)
        end
        GameTooltip:AddLine(e.can and L.tip_char_menu or L.tip_char_remove, 0.6, 0.6, 0.6, true)
        if S.selectedChar == ALL_CHARS then
          FocusColumn(e.index)
        end
      end
      GameTooltip:Show()
    end)
    button:SetScript("OnLeave", function()
      HideTooltip()
      if S.selectedChar == ALL_CHARS then
        FocusColumn(nil)
      end
    end)
  end
  button.elem = elem
  button.sel:SetShown(elem.selected)
  button.mark:SetShown(elem.selected)
  button.split:SetShown(elem.all and not elem.selected)
  if elem.all then
    button.name:SetText("|cffffd200" .. L.side_all .. "|r")
    button.count:SetText(elem.total > 0 and tostring(elem.total) or DONE_MARK)
    return
  end
  button.name:SetText(ClassColored(elem.name, elem.classFile) .. (elem.low and " |cff8c8c8c" .. elem.low .. "|r" or ""))
  local r = elem.r
  if r.state ~= "ok" then
    button.count:SetText("")
  elseif r.left > 0 then
    button.count:SetText(tostring(r.left))
  else
    button.count:SetText(DONE_MARK)
  end
end

function UI.RefreshHeader()
  local player = ns.GetPlayer()
  S.header1:SetText(string.format(L.header_playing, string.format("%s — %s", player.name or "?", player.realm or "?")))
  local untilReset = ns.SecondsUntilReset()
  S.header2:SetText(string.format(L.header_week, ns.CountThisWeek(), untilReset and FormatDuration(untilReset) or "?"))
  UI.SyncLook()
end

-- Нижняя кнопка красная, когда есть что отправить — и на странице нет своей красной: двух сразу не бывает, действие страницы важнее.
function UI.SyncLook()
  local key = P.TAB_KEYS[S.frame.selectedTab]
  local own = key == "group" or key == "plan" and (S.planGo:IsShown() and not S.planGo.quiet or S.planHold:IsShown() and not S.planHold.quiet) or key == "log" and not S.addButton.quiet
  Skin.Quiet(S.syncButton, own or not ns.Journal.Unsent())
end

local function Line(text, entry, tip)
  return { text = text, entry = entry, tip = tip }
end

-- Скрытые виды строк: одна строка вверху списка, сетки и «Плана» — ищут пропавшее именно там. Щелчок возвращает всё.
local function AddHiddenLine(list)
  local text = ns.HiddenText()
  if text then
    table.insert(list, 1, { text = "|cffff9a4d" .. string.format(L.hidden_line, text) .. "|r", showHidden = true })
  end
end

-- Галочки «Какие маунты собираю»: серая строка в самом конце — для того, кто про них забыл. n — сколько строк они убрали.
local function AddMovesLine(list, n)
  local text = (n or 0) > 0 and ns.MovesText()
  if text then
    list[#list + 1] = { text = "|cff8c8c8c" .. string.format(L.moves_line, n, text) .. "|r", settings = 1 }
  end
end

local function GroupLine(kind)
  return { text = "|cffffd200" .. ns.KindTitle(kind) .. "|r", group = true }
end

-- нужны следующим файлам окна
P.HideTooltip, P.FocusColumn, P.PartsText, P.DrawGrid, P.InitRow, P.DONE_TEXTURE = HideTooltip, FocusColumn, PartsText, DrawGrid, InitRow, DONE_TEXTURE
P.ClassColored, P.InitCharRow, P.Line, P.GroupLine, P.AddHiddenLine = ClassColored, InitCharRow, Line, GroupLine, AddHiddenLine
P.AddMovesLine = AddMovesLine
P.DrawCells = DrawCells
P.ShowGridMenu = ShowGridMenu   -- для проверок (test_addon_farm.py)
