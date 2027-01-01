--[[
Mount Sheet Sync — окно: рамка, шапка таблицы, обновление
Создание окна и панелей, заголовки столбцов, UI.Refresh, выбор вкладки и персонажа, UI.Toggle.
]]

local _, ns = ...
local UI = ns.UI
local S, P = UI.state, UI.private
local WINDOW_NAME, WIDTH, HEIGHT, SIDE_WIDTH, ROW_HEIGHT, CHAR_HEIGHT = P.WINDOW_NAME, P.WIDTH, P.HEIGHT, P.SIDE_WIDTH, P.ROW_HEIGHT, P.CHAR_HEIGHT
local TOOLBAR_HEIGHT, HEAD_HEIGHT, SLIDER_ROOM, TAB_LEFT, TAB_ACH, TAB_ATTEMPTS = P.TOOLBAR_HEIGHT, P.HEAD_HEIGHT, P.SLIDER_ROOM, P.TAB_LEFT, P.TAB_ACH, P.TAB_ATTEMPTS
local TAB_DROPS = P.TAB_DROPS
local TAB_KEYS, TAB_LABELS, ALL_CHARS, FILTER_KINDS, L, Skin = P.TAB_KEYS, P.TAB_LABELS, P.ALL_CHARS, P.FILTER_KINDS, P.L, P.Skin
local relabel, tabs, filterButtons, headCells, grid, AttachTooltip = P.relabel, P.tabs, P.filterButtons, P.headCells, P.grid, P.AttachTooltip
local Label, MakeButton, SubmitManual, FirstLetters, HideTooltip, FocusColumn = P.Label, P.MakeButton, P.SubmitManual, P.FirstLetters, P.HideTooltip, P.FocusColumn
local DrawGrid, InitRow, ClassColored, InitCharRow, JournalView, RemainingView = P.DrawGrid, P.InitRow, P.ClassColored, P.InitCharRow, P.JournalView, P.RemainingView
local AchievementsView, GridView, AttemptsState, AttemptsView = P.AchievementsView, P.GridView, P.AttemptsState, P.AttemptsView

---------------------------------------------------------------------------
-- Заголовок таблицы
---------------------------------------------------------------------------
local function HeadCell(i)
  local cell = headCells[i]
  if not cell then
    cell = CreateFrame("Button", nil, S.headRow)
    cell:SetHeight(HEAD_HEIGHT)
    cell.text = cell:CreateFontString(nil, "OVERLAY", "MSSFontHead")
    cell.text:SetAllPoints()
    cell.text:SetWordWrap(false)
    cell.arrow = cell:CreateTexture(nil, "OVERLAY")
    cell.arrow:SetTexture(Skin.ARROW)
    cell.arrow:SetSize(10, 10)
    cell.arrow:SetVertexColor(Skin.COLOR.gold[1], Skin.COLOR.gold[2], Skin.COLOR.gold[3])
    cell:SetScript("OnClick", function(self)
      if self.sort then
        UI.SortAttempts(self.sort)
      end
    end)
    cell:SetScript("OnEnter", function(self)
      if self.charIndex then
        FocusColumn(self.charIndex)
      elseif self.tipKey then
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:SetText(L[self.labelKey], 1, 0.82, 0)
        GameTooltip:AddLine(L[self.tipKey], 1, 1, 1, true)
        GameTooltip:Show()
      end
    end)
    cell:SetScript("OnLeave", function(self)
      HideTooltip()
      if self.charIndex then
        FocusColumn(nil)
      end
    end)
    headCells[i] = cell
  end
  cell:Show()
  return cell
end

local function PlaceHead(cell, x, w, right)
  cell:ClearAllPoints()
  cell:SetPoint("LEFT", x, 0)
  cell:SetWidth(w)
  cell.text:SetJustifyH(right and "RIGHT" or "LEFT")
end

local function DrawHead(cols, sortState, isGrid)
  local used = 0
  for _, col in ipairs(cols) do
    if col.label then
      used = used + 1
      local cell = HeadCell(used)
      PlaceHead(cell, col.x, col.w + (col.span or 0), col.right and not col.span)
      cell.sort, cell.tipKey, cell.labelKey, cell.charIndex = col.sort or false, col.tip or false, col.label, false
      cell:EnableMouse(col.sort ~= nil or col.tip ~= nil)
      cell.text:SetText(L[col.label])
      local active = sortState and col.sort == sortState.sort
      if active then
        cell.text:SetTextColor(Skin.COLOR.gold[1], Skin.COLOR.gold[2], Skin.COLOR.gold[3])
      else
        cell.text:SetTextColor(0.659, 0.624, 0.545)
      end
      cell.arrow:SetShown(active and true or false)
      if active then
        cell.arrow:ClearAllPoints()
        if col.right and not col.span then
          cell.arrow:SetPoint("RIGHT", cell, "LEFT", 0, 0)
        else
          cell.arrow:SetPoint("LEFT", cell.text, "LEFT", cell.text:GetStringWidth() + 3, 0)
        end
        if sortState.desc then
          cell.arrow:SetTexCoord(0, 1, 0, 1)
        else
          cell.arrow:SetTexCoord(0, 1, 1, 0)
        end
      end
    end
  end
  if isGrid then
    for slot = 1, grid.shown do
      local index = grid.offset + slot
      local c = grid.chars[index]
      used = used + 1
      local cell = HeadCell(used)
      PlaceHead(cell, grid.x + (slot - 1) * grid.cell, grid.cell, false)
      cell.text:SetJustifyH("CENTER")
      cell.sort, cell.tipKey, cell.labelKey, cell.charIndex = false, false, false, index
      cell:EnableMouse(true)
      cell.arrow:Hide()
      cell.text:SetText(c and ClassColored(FirstLetters(c.name, grid.letters), c.classFile) or "")
    end
  end
  for i = used + 1, #headCells do
    headCells[i]:Hide()
  end
end

-- Сдвинули полосу под столбцами: перерисовать заголовок и видимые строки, данные не трогаем.
local function RedrawGrid()
  if S.shownHead then
    DrawHead(S.shownHead, nil, true)
  end
  S.listBox:ForEachFrame(function(button)
    if button.elem and button.elem.names then
      DrawGrid(button, button.elem)
    end
  end)
end

-- Части окна вокруг списка: что нужно этому виду.
local function ApplyChrome(view)
  -- над столбцами: «Фармить так же, как» у персонажа (UI.Farm.lua), итог у «Плана» (UI.Plan.lua)
  local card = UI.FarmCard(view.farm, view.all) + UI.PlanBand(view)
  local top = TOOLBAR_HEIGHT + card + (view.cols and HEAD_HEIGHT or 0)
  S.headRow:SetPoint("TOPLEFT", 6, -TOOLBAR_HEIGHT - card)
  local useSlider = view.grid and grid.overflow and true or false
  S.listBox:ClearAllPoints()
  S.listBox:SetPoint("TOPLEFT", 6, -top)
  S.listBox:SetPoint("BOTTOMRIGHT", -22, useSlider and SLIDER_ROOM + 6 or 6)
  S.summaryText:SetText(view.summary or "")
  S.summaryText:SetShown(S.frame.selectedTab~=TAB_DROPS and not view.plan and not view.attempts and not view.log)
  S.focusText:SetText("")
  S.gridShown = view.grid and true or false
  S.focusText:SetShown(S.gridShown)
  S.columnGlow:Hide()
  S.attemptsBar:SetShown(view.attempts and true or false)
  S.planBar:SetShown(view.plan or false)
  S.hideBar:SetShown(view.remaining and true or false)
  S.search:SetShown(view.remaining or view.attempts and view.cols ~= nil or false)   -- нет списка — нечего и искать
  if view.remaining then
    local skip = ns.HiddenKinds()
    for _, b in ipairs(S.hideButtons) do
      Skin.ChipState(b, not skip[b.kind])   -- золотая — показано, как у всех кнопок окна
    end
    -- шапка не наезжает на кнопки: ширина — до надписи «Скрыть:»
    local left, start = S.hideLabel:GetLeft(), S.toolbar:GetLeft()
    if left and start and left - start > 120 then
      S.summaryText:SetWidth(left - start - 16)
    end
  else
    S.summaryText:SetWidth(0)
  end
  S.logBar:SetShown(view.log and true or false)
  S.toolbarLine:SetShown(not view.group)   -- у «Группы» под подвкладками своя черта
  S.headRow:SetShown(view.cols ~= nil)
  S.shownHead = view.cols
  if view.cols then
    DrawHead(view.cols, view.attempts and AttemptsState() or nil, view.grid)
  end
  if (view.attempts or false) ~= (S.attemptsFoot or false) then   -- внизу у «Попыток» - что значит их шанс
    S.attemptsFoot = view.attempts
    S.frame.ShowProgramState()
  end
  if view.attempts then
    S.attemptsCount:SetText(view.count and string.format(L.attempts_count, view.count) or "")
    S.rarityButton:SetShown(ns.RarityAvailable and ns.RarityAvailable() or false)
    local st = AttemptsState()
    for _, b in ipairs(filterButtons) do
      Skin.ChipState(b, b.kind == st.kind)
    end
    S.hideZeroCheck:SetChecked(st.hideZero and true or false)
  end
  S.gridSlider:SetShown(useSlider)
  if useSlider then
    S.gridSlider:ClearAllPoints()
    S.gridSlider:SetPoint("BOTTOMLEFT", 6 + grid.x, 6)
    S.gridSlider:SetWidth(grid.shown * grid.cell)
    S.gridSlider:SetMinMaxValues(0, #grid.chars - grid.shown)
    S.gridSlider:SetValue(grid.offset)
  end
end

-- Выбранный слева персонаж — его строка из ns.GetAllRemaining(); nil — текущий (или «Все персонажи»).
local function SelectedEntry(all)
  if S.selectedChar == ALL_CHARS and #all == 1 and not all[1].current then   -- сетки из одного нет, а убрали нынешнего
    return all[1]
  end
  if not S.selectedChar or S.selectedChar == ALL_CHARS then
    return nil
  end
  for _, c in ipairs(all) do
    if c.name == S.selectedChar then
      return not c.current and c or nil
    end
  end
  return nil
end

local function TotalLeft(all)
  local total = 0
  for _, c in ipairs(all) do
    if c.r.state == "ok" then
      total = total + c.r.left
    end
  end
  return total
end

local function RefreshChars(all, sel)
  local showAll = S.selectedChar == ALL_CHARS and #all > 1
  local key = tostring(all) .. "|" .. tostring(sel) .. "|" .. tostring(showAll)
  if key == S.shownChars then
    return
  end
  S.shownChars, S.keepChars = key, { all, sel }   -- пока на экране, список жив: иначе новый мог бы занять его адрес и сойти за прежний
  local elems = {}
  if #all > 1 then   -- один персонаж: сравнивать не с кем, сразу его «Осталось»
    elems[1] = { all = true, total = TotalLeft(all), selected = showAll }
  end
  for i, c in ipairs(all) do
    elems[#elems + 1] = { listKey = c.listKey, name = c.name, classFile = c.classFile, r = c.r, current = c.current, index = i,
      low = ns.LowLevel(c.r.level),   -- уровень — рядом с именем, пока он не высший
      can = #all > 1 and ns.CanFarmLike(c),
      selected = (not showAll and ((sel and c == sel) or (not sel and c.current))) or false }
  end
  S.charBox:SetDataProvider(CreateDataProvider(elems), ScrollBoxConstants.RetainScrollPosition)
end

-- Персонаж, которым играют, убран из списка: у программы его строки остались, но слева его уже нет - и здесь тоже, как без программы.
local hiddenOwn = { state = "nochar" }
local function OwnList(all)
  local own = ns.GetRemaining()
  local here = own.state ~= "ok"
  for _, c in ipairs(all) do
    here = here or c.current
  end
  if here then
    return own
  end
  hiddenOwn.name = own.name
  return hiddenOwn
end

-- Списки перестраиваются, только когда поменялись их данные (кэши Remaining.lua отдают ту же таблицу):
-- шапка раз в 30 с, новая запись или открытие окна без изменений не трогают кадры.
function UI.Refresh()
  if not S.frame or not S.frame:IsShown() then
    return
  end
  local db = ns.GetDB()
  UI.RefreshHeader()
  local all = ns.GetAllRemaining()
  local sel = SelectedEntry(all)
  RefreshChars(all, sel)
  local showAll = S.selectedChar == ALL_CHARS and #all > 1

  local tab = S.frame.selectedTab
  if S.dropTabs then S.dropTabs:Hide() end
  if S.history then S.history:Hide() S.listBox:Show() end
  if tab==TAB_DROPS and S.showHistory then
    if S.group and S.group:IsShown() then S.group:Hide() S.frame.ShowProgramState() end
    ApplyChrome({})
    S.shownList=nil
    S.listBox:Hide()
    S.emptyText:Hide()
    S.urlBox:Hide()
    return UI.History()
  end
  if TAB_KEYS[tab]=="group" then
    ApplyChrome({group=true})
    S.shownList=nil
    S.listBox:Hide()
    S.emptyText:Hide()
    S.urlBox:Hide()
    return UI.Group(nil,all)
  end
  if S.group and S.group:IsShown() then S.group:Hide() S.listBox:Show() S.frame.ShowProgramState() end
  local key, build
  if tab == TAB_LEFT and showAll then
    local rows = ns.GetSummary()
    key = "all|" .. tostring(rows) .. "|" .. tostring(db.gridView) .. "|" .. tostring(db.showOff) .. "|" .. (P.Query() or "")
    build = function() return GridView(rows, all) end
  elseif tab == TAB_LEFT then
    local r = sel and sel.r or OwnList(all)
    key = "left|" .. tostring(r) .. "|" .. tostring(all) .. "|" .. tostring(S.foldRev) .. "|" .. tostring(db.showKilled) .. "|" .. (P.Query() or "")   -- all: на кого быть похожим, решает и чужой список
    build = function()
      local view = RemainingView(r, not sel)
      view.farm, view.all = sel, all
      for _, c in ipairs(all) do
        if not sel and c.current then view.farm = c end
      end
      return view
    end
  elseif tab == TAB_ACH then
    local rows = ns.GetAchievementRows()
    key = table.concat({ "ach", tostring(rows), tostring(S.foldRev), tostring(S.story), ns.rev }, "|")   -- story: получено достижение, rev: и маунт
    build = function() return AchievementsView(rows) end
  elseif tab == TAB_ATTEMPTS then
    local rows = ns.GetAttemptsList()
    local st = AttemptsState()
    key = table.concat({ "attempts", tostring(rows), st.sort, tostring(st.desc), st.kind, tostring(st.hideZero), tostring(ns.runsRev), P.Query() or "" }, "|")
    build = function() return AttemptsView(rows, #all) end
  elseif TAB_KEYS[tab] == "plan" then
    UI.PlanCheck()
    key = S.planView or "planning"
    build = function() return S.planView or {plan=true, list={}} end
  elseif tab == TAB_DROPS then
    local rows = ns.GetDrops()
    UI.DropTabs(rows)
    local newest = rows and rows[1]
    key = "drops|" .. tostring(rows and #rows) .. "|" .. tostring(newest and newest.id) .. "|" .. ns.CurrentLanguage() .. "|" .. tostring(S.foldRev) .. "|" .. ns.rev .. "|" .. tostring(MountSheetSyncSheet) .. "|" .. tostring(MountSheetSyncSheet and MountSheetSyncSheet.generated)
    build = function() return UI.DropsView(rows) end
  else
    local last = db.kills[#db.kills]
    key = "log|" .. #db.kills .. "|" .. tostring(last and last.id) .. "|" .. tostring(last and last.count)   -- count: ещё один моб в той же записи
    build = function() return JournalView(db) end
  end
  local minute = math.floor(time() / 60)
  if key == S.shownList then
    if S.shownTick and minute ~= S.shownMinute then
      S.shownMinute = minute
      S.shownTick()
    end
    return
  end
  S.shownList, S.keepList = key, build   -- вместе с build живы и строки, по адресу которых собран key
  local view = build()
  S.shownTick, S.shownMinute = view.tick, minute
  ApplyChrome(view)
  local rows = view.list
  if view.plan then
    rows = {}
    for _, row in ipairs(view.list) do
      if not row.band then
        rows[#rows + 1] = row
      end
    end
  end
  S.listBox:SetDataProvider(CreateDataProvider(rows), ScrollBoxConstants.RetainScrollPosition)
  S.emptyText:SetText(view.empty or "")
  S.emptyText:SetShown(#view.list == 0)
  S.urlBox:SetShown(#view.list == 0 and view.url and true or false)
end

local function ShowTabState(id)
  S.frame.selectedTab = id
  -- The characters stand beside "Left" only: the other tabs are about the whole account and take the full width.
  local own = id == TAB_LEFT
  S.side:SetShown(own)
  S.groupParent:SetPoint("TOPLEFT", S.frame, "TOPLEFT", own and 12 + SIDE_WIDTH + 10 or 12, -94)
  S.listWidth = S.fullWidth - (own and SIDE_WIDTH + 62 or 52)
  for i, tab in ipairs(tabs) do
    Skin.TabState(tab, i == id)
  end
end

P.ShowTabState = ShowTabState

function UI.SelectTab(id)
  ns.GetDB().tab = TAB_KEYS[id]
  ns.Count("tab_" .. tostring(TAB_KEYS[id]))
  ShowTabState(id)
  UI.StartPlan()
  S.shownList = nil
  S.listBox:ScrollToBegin()
  UI.Refresh()
end

-- Щелчок слева: «Осталось» персонажа (name = nil — текущий) или всех (ALL_CHARS).
function UI.SelectChar(name)
  S.selectedChar = name
  if S.frame.selectedTab ~= TAB_LEFT then
    UI.SelectTab(TAB_LEFT)
    return
  end
  S.shownList = nil
  S.listBox:ScrollToBegin()
  UI.Refresh()
end

-- Щелчок по заголовку «Попыток»: та же колонка — обратный порядок; новая — большие сверху (имена — по алфавиту).
function UI.SortAttempts(sort)
  local st = AttemptsState()
  if st.sort == sort then
    st.desc = not st.desc
  else
    st.sort = sort
    st.desc = sort ~= "name" and sort ~= "boss" and sort ~= "min"   -- короткие заходы - сверху
  end
  S.listBox:ScrollToBegin()
  UI.Refresh()
end

function UI.FilterAttempts(kind)
  AttemptsState().kind = kind
  S.listBox:ScrollToBegin()
  UI.Refresh()
end

-- Настройки: вид сетки всех персонажей («scroll» — по умолчанию, «all» — все столбцы сразу).
function UI.SetGridView(view)
  ns.GetDB().gridView = view == "all" and "all" or nil
  grid.offset = 0
  S.shownList = nil
  UI.Refresh()
end

-- Прокручиваемый список ScrollBox: кадры строк создаются только для видимой части и переиспользуются.
local function CreateList(parent, extent, initializer)
  local box = CreateFrame("Frame", nil, parent, "WowScrollBoxList")
  -- The game shows the bar whenever the list is long, even when the list itself is hidden: its own parent goes with the list.
  local side = CreateFrame("Frame", nil, parent)
  box:HookScript("OnHide", function() side:Hide() end)
  box:HookScript("OnShow", function() side:Show() end)
  local bar = CreateFrame("EventFrame", nil, side, "MinimalScrollBar")
  bar:SetPoint("TOPLEFT", box, "TOPRIGHT", 4, 0)
  bar:SetPoint("BOTTOMLEFT", box, "BOTTOMRIGHT", 4, 0)
  local view = CreateScrollBoxListLinearView()
  view:SetElementExtent(extent)
  view:SetElementInitializer("Button", initializer)
  ScrollUtil.InitScrollBoxListWithScrollBar(box, bar, view)
  ScrollUtil.AddManagedScrollBarVisibilityBehavior(box, bar)
  Skin.ScrollBar(bar)
  return box
end

-- Полоса под столбцами сетки: шаг — один персонаж, колесо тоже двигает.
local function CreateGridSlider(parent)
  local slider = CreateFrame("Slider", nil, parent)
  slider:SetOrientation("HORIZONTAL")
  slider:SetHeight(12)
  slider:SetValueStep(1)
  slider:SetObeyStepOnDrag(true)
  local back = slider:CreateTexture(nil, "BACKGROUND")
  back:SetAllPoints()
  back:SetColorTexture(1, 1, 1, 0.08)
  local thumb = slider:CreateTexture(nil, "OVERLAY")
  thumb:SetSize(36, 12)
  thumb:SetColorTexture(0.75, 0.68, 0.5, 0.9)
  slider:SetThumbTexture(thumb)
  slider:SetScript("OnValueChanged", function(_, value)
    local offset = math.floor(value + 0.5)
    if offset ~= grid.offset then
      grid.offset = offset
      RedrawGrid()
    end
  end)
  slider:EnableMouseWheel(true)
  slider:SetScript("OnMouseWheel", function(self, delta)
    self:SetValue(self:GetValue() - delta)
  end)
  AttachTooltip(slider, "tip_grid_slider")
  slider:Hide()
  return slider
end

-- Надпись кнопки по ключу и ширина под неё — сейчас и после смены языка.
local function ChipLabel(chip, key)
  local function apply()
    chip:SetText(L[key])
    chip:SetWidth(math.max(44, chip.label:GetStringWidth() + 22))
  end
  apply()
  relabel[#relabel + 1] = apply
end

-- Над списком: у «Попыток» — фильтры, у «Журнала» — ручная отметка и поиск, у остальных — строка итога.
local function CreateToolbar(inset)
  S.toolbar = CreateFrame("Frame", nil, inset)
  S.toolbar:SetPoint("TOPLEFT", 6, -2)
  S.toolbar:SetPoint("RIGHT", -6, 0)
  S.toolbar:SetHeight(TOOLBAR_HEIGHT - 4)

  UI.PlanButtons()
  S.summaryText = S.toolbar:CreateFontString(nil, "OVERLAY", "MSSFontBody")
  S.summaryText:SetPoint("LEFT", 4, 0)
  S.summaryText:SetJustifyH("LEFT")
  S.frame.summaryText = S.summaryText
  S.focusText = S.toolbar:CreateFontString(nil, "OVERLAY", "MSSFontBody")
  S.focusText:SetPoint("LEFT", 4, 0)
  S.focusText:SetJustifyH("LEFT")

  -- «Показать» на вкладке «Осталось», у персонажа и в сетке: кнопки справа налево, серая — этот вид скрыт (ns.ToggleHidden)
  S.hideBar = CreateFrame("Frame", nil, S.toolbar)
  S.hideBar:SetAllPoints()
  S.hideButtons = {}
  local rightOf
  for i = #ns.HIDE_KINDS, 1, -1 do
    local b = Skin.Chip(S.hideBar, 22)
    b.kind = ns.HIDE_KINDS[i]
    ChipLabel(b, "hide_" .. b.kind)
    b:SetScript("OnClick", function(self)
      ns.ToggleHidden(self.kind)
      S.listBox:ScrollToBegin()
      UI.Refresh()
    end)
    AttachTooltip(b, "hide_" .. b.kind, "tip_hide")
    if rightOf then
      b:SetPoint("RIGHT", rightOf, "LEFT", -6, 0)
    else
      b:SetPoint("RIGHT", -4, 0)
    end
    S.hideButtons[#S.hideButtons + 1] = b
    rightOf = b
  end
  S.hideLabel = S.hideBar:CreateFontString(nil, "OVERLAY", "MSSFontSmall")
  S.hideLabel:SetPoint("RIGHT", rightOf, "LEFT", -8, 0)
  Label(S.hideLabel, "hide_label")
  S.hideBar:Hide()

  S.attemptsBar = CreateFrame("Frame", nil, S.toolbar)
  S.attemptsBar:SetAllPoints()
  local previous
  for _, kind in ipairs(FILTER_KINDS) do
    local key = kind == "all" and "attempts_filter_all" or ("kind_" .. kind)
    local b = Skin.Chip(S.attemptsBar, 22)
    ChipLabel(b, key)
    b.kind = kind
    b:SetScript("OnClick", function(self)
      UI.FilterAttempts(self.kind)
    end)
    if previous then
      b:SetPoint("LEFT", previous, "RIGHT", 6, 0)
    else
      b:SetPoint("LEFT", 2, 0)
    end
    filterButtons[#filterButtons + 1] = b
    previous = b
  end
  S.hideZeroCheck = Skin.Check(S.attemptsBar, false)
  S.hideZeroCheck:SetPoint("LEFT", previous, "RIGHT", 14, 0)
  Label(S.hideZeroCheck.Text, "attempts_hide_zero")
  S.hideZeroCheck:SetScript("OnClick", function(self)
    AttemptsState().hideZero = self:GetChecked() and true or false
    S.listBox:ScrollToBegin()
    UI.Refresh()
  end)
  S.attemptsCount = S.attemptsBar:CreateFontString(nil, "OVERLAY", "MSSFontSmall")
  S.attemptsCount:SetPoint("RIGHT", -4, 0)
  -- «Из Rarity»: видна, только когда Rarity включён (Import.lua)
  S.rarityButton = Skin.Chip(S.attemptsBar, 22)
  ChipLabel(S.rarityButton, "attempts_rarity")
  S.rarityButton:SetPoint("RIGHT", S.attemptsCount, "LEFT", -12, 0)
  S.rarityButton:SetScript("OnClick", UI.ConfirmRarity)
  AttachTooltip(S.rarityButton, "attempts_rarity", "tip_attempts_rarity")
  S.rarityButton:Hide()

  S.logBar = CreateFrame("Frame", nil, S.toolbar)
  S.logBar:SetAllPoints()
  local manualLabel = S.logBar:CreateFontString(nil, "OVERLAY", "MSSFontBody")
  manualLabel:SetPoint("LEFT", 4, 0)
  Label(manualLabel, "manual_label")

  S.editBox = Skin.EditBox(S.logBar, 220, 24)
  S.editBox:SetPoint("LEFT", manualLabel, "RIGHT", 12, 0)
  S.editBox:SetMaxLetters(60)
  S.editBox:SetScript("OnEnterPressed", SubmitManual)
  S.editBox:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)

  local addButton = MakeButton(S.logBar, "button_mark", 100, "tip_mark", SubmitManual)
  addButton:SetPoint("LEFT", S.editBox, "RIGHT", 8, 0)
  S.addButton = addButton
  -- красная, когда есть что отметить: пустую строку «Отметить» всё равно не возьмёт
  local function Typed(self)
    Skin.Quiet(addButton, not (self:GetText() or ""):find("%S"))
    if S.syncButton then   -- окно уже собрано
      UI.SyncLook()
    end
  end
  S.editBox:SetScript("OnTextChanged", Typed)
  Typed(S.editBox)

  local scanButton = MakeButton(S.logBar, "button_scan", 156, "tip_scan", function() ns.RequestScan() end, true)
  scanButton:SetPoint("LEFT", addButton, "RIGHT", 6, 0)
  S.scanButton = scanButton

  local line = S.toolbar:CreateTexture(nil, "ARTWORK")
  line:SetPoint("BOTTOMLEFT", -5, -2)
  line:SetPoint("BOTTOMRIGHT", 5, -2)
  line:SetHeight(1)
  line:SetColorTexture(1, 1, 1, 0.06)
  S.toolbarLine = line
end

local function CreateWindow()
  -- маленький экран или крупный масштаб: окно уже, столбцы названий отдают ширину сами
  local screen = UIParent:GetWidth() or 0
  local width = screen > 0 and math.min(WIDTH, screen - 20) or WIDTH
  S.listWidth = width - SIDE_WIDTH - 62
  S.frame = Skin.Window(WINDOW_NAME, width, HEIGHT, "HIGH")
  S.frame.titleText:SetText("Mount Sheet Sync")
  S.frame:SetScript("OnDragStop", function(self)
    self:StopMovingOrSizing()
    self.SnapToPixels(self)
    local point, _, relativePoint, x, y = self:GetPoint()
    ns.GetDB().window = { point = point, relativePoint = relativePoint, x = x, y = y }
  end)

  -- Окно — на целых пикселях экрана: по центру его край часто попадает между пикселями, и текст в нём мутный.
  local function SnapToPixels(self)
    local left, top, scale = self:GetLeft(), self:GetTop(), self:GetEffectiveScale()
    if not (left and top and scale and scale > 0 and GetPhysicalScreenSize) then
      return
    end
    local _, height = GetPhysicalScreenSize()
    if not height or height <= 0 then
      return
    end
    local pixel = 768 / height / scale   -- один пиксель экрана в единицах окна
    self:ClearAllPoints()
    self:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", math.floor(left / pixel + 0.5) * pixel, math.floor(top / pixel + 0.5) * pixel)
  end
  S.frame.SnapToPixels = SnapToPixels

  local pos = ns.GetDB().window
  if type(pos) == "table" and pos.point then
    S.frame:SetPoint(pos.point, UIParent, pos.relativePoint or pos.point, pos.x or 0, pos.y or 0)
  else
    S.frame:SetPoint("CENTER")
  end

  -- Шапка: одной строкой, чтобы не отнимать высоту у списка
  S.header1 = S.frame:CreateFontString(nil, "OVERLAY", "MSSFontStrong")
  S.header1:SetPoint("LEFT", S.frame, "TOPLEFT", 16, -48)
  S.header2 = S.frame:CreateFontString(nil, "OVERLAY", "MSSFontGold")
  S.header2:SetPoint("RIGHT", S.frame, "TOPRIGHT", -38, -48)
  -- «?»: пройти по открытой вкладке (UI.Tour.lua)
  S.help = Skin.Help(S.frame)
  AttachTooltip(S.help, "tour_open", "tour_hint")
  S.help:SetScript("OnClick", function() UI.Tour() end)
  S.help:SetPoint("RIGHT", S.frame, "TOPRIGHT", -16, -48)

  -- Слева от «Осталось» — все персонажи из таблицы
  local side = Skin.Panel(S.frame)
  side:SetPoint("TOPLEFT", 12, -94)
  side:SetPoint("BOTTOMLEFT", 12, 44)
  side:SetWidth(SIDE_WIDTH)
  side:SetFrameLevel(S.frame:GetFrameLevel() + 5)   -- низ вкладок уходит под панель, как справа
  S.charBox = CreateList(side, CHAR_HEIGHT, InitCharRow)
  S.charBox:SetPoint("TOPLEFT", 4, -7)
  S.charBox:SetPoint("BOTTOMRIGHT", -14, 4)

  -- Справа — список, вкладки над ним (низ вкладок уходит под панель: у неё кадр выше)
  local inset = Skin.Panel(S.frame)
  inset:SetFrameLevel(S.frame:GetFrameLevel() + 5)
  S.side, S.groupParent, S.fullWidth = side, inset, width   -- левый край панели — в ShowTabState
  inset:SetPoint("BOTTOMRIGHT", -12, 44)

  S.frame.minTabWidth = 65
  for i, key in ipairs(TAB_LABELS) do
    local tab = Skin.Tab(S.frame)
    tab:SetID(i)
    tab:SetText(L[key])
    Skin.TabWidth(tab, S.frame.minTabWidth)
    relabel[#relabel + 1] = function()
      tab:SetText(L[key])
      Skin.TabWidth(tab, S.frame.minTabWidth)
    end
    tab:SetScript("OnClick", function(self)
      if TAB_KEYS[self:GetID()] == "group" then
        UI.GroupClick()   -- до перерисовки: после неё игра отказала в поиске
      end
      UI.SelectTab(self:GetID())
    end)
    if i == 1 then
      tab:SetPoint("BOTTOMLEFT", S.frame, "TOPLEFT", 20, -94)
    else
      tab:SetPoint("BOTTOMLEFT", tabs[i - 1], "BOTTOMRIGHT", 4, 0)
    end
    tabs[i] = tab
  end
  local selected = TAB_LEFT
  for i, key in ipairs(TAB_KEYS) do
    if ns.GetDB().tab == key then
      selected = i
    end
  end
  if ns.GetDB().tab == "all" then   -- до 3.0.3 «Все персонажи» были вкладкой
    S.selectedChar = ALL_CHARS
    ns.GetDB().tab = "left"
  end
  UI.CreateSearch()
  ShowTabState(selected)

  P.GroupList=CreateList
  CreateToolbar(inset)

  S.headRow = CreateFrame("Frame", nil, inset)
  S.headRow:SetPoint("TOPLEFT", 6, -TOOLBAR_HEIGHT)
  S.headRow:SetPoint("RIGHT", -22, 0)
  S.headRow:SetHeight(HEAD_HEIGHT)
  local headLine = S.headRow:CreateTexture(nil, "ARTWORK")
  headLine:SetPoint("BOTTOMLEFT")
  headLine:SetPoint("BOTTOMRIGHT")
  headLine:SetHeight(1)
  headLine:SetColorTexture(Skin.COLOR.line[1], Skin.COLOR.line[2], Skin.COLOR.line[3])

  S.listBox = CreateList(inset, ROW_HEIGHT, InitRow)
  S.listBox:SetPoint("TOPLEFT", 6, -TOOLBAR_HEIGHT)
  S.listBox:SetPoint("BOTTOMRIGHT", -22, 6)

  S.columnGlow = inset:CreateTexture(nil, "OVERLAY")
  S.columnGlow:SetColorTexture(1, 0.82, 0, 0.1)
  S.columnGlow:Hide()

  S.gridSlider = CreateGridSlider(inset)
  S.frame.gridSlider = S.gridSlider
  local wheel = S.listBox:GetScript("OnMouseWheel")   -- Shift: по персонажам, как полоса внизу
  S.listBox:SetScript("OnMouseWheel", function(self, delta, ...)
    if S.gridSlider:IsShown() and IsShiftKeyDown() then
      S.gridSlider:SetValue(S.gridSlider:GetValue() - delta)
    elseif wheel then
      wheel(self, delta, ...)
    end
  end)

  S.emptyText = inset:CreateFontString(nil, "OVERLAY", "MSSFontDim")
  S.emptyText:SetPoint("CENTER", 0, 14)
  S.emptyText:SetWidth(width - SIDE_WIDTH - 80)

  -- адрес сайта с программой: только выделить и скопировать (Ctrl+C), изменить нельзя
  S.urlBox = Skin.EditBox(inset, 240, 24)
  S.urlBox:SetPoint("TOP", S.emptyText, "BOTTOM", 0, -10)
  S.urlBox:SetText(ns.PROGRAM_URL)
  S.urlBox:SetCursorPosition(0)
  S.urlBox:SetScript("OnTextChanged", function(self, userInput)
    if userInput and self:GetText() ~= ns.PROGRAM_URL then
      self:SetText(ns.PROGRAM_URL)
      self:HighlightText()
    end
  end)
  S.urlBox:SetScript("OnEditFocusGained", function(self) self:HighlightText() end)
  S.urlBox:SetScript("OnMouseUp", function(self) self:HighlightText() end)
  S.urlBox:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
  S.urlBox:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
  S.urlBox:Hide()

  -- Внизу: отправка в таблицу, подсказка, настройки; редкое (чат, очистка журнала, отчёт об ошибке) — в настройках
  local syncButton = MakeButton(S.frame, "button_sync", 156, function() return L[ns.standalone and "tip_sync_solo" or "tip_sync"] end, function() ns.SyncNow() end, true)   -- красная, когда есть что отправить (UI.RefreshHeader)
  syncButton:SetPoint("BOTTOMLEFT", 12, 10)
  S.syncButton = syncButton

  local gear = CreateFrame("Button", nil, S.frame)
  gear:SetSize(26, 26)
  gear:SetPoint("BOTTOMRIGHT", -12, 10)
  Skin.Fill(gear, "Round3", Skin.COLOR.editLine, 0, 0)
  Skin.Fill(gear, "Round3", Skin.COLOR.raised, 1, 1)
  local gearIcon = gear:CreateTexture(nil, "ARTWORK")
  gearIcon:SetSize(20, 20)
  gearIcon:SetPoint("CENTER")
  gearIcon:SetTexture(Skin.GEAR)
  gearIcon:SetVertexColor(0.85, 0.83, 0.77)
  gear:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  gear:SetScript("OnClick", function() UI.ToggleSettings() end)
  S.gear = gear
  AttachTooltip(gear, "settings_title", "tip_settings")

  -- Без программы (или пока она не подключена к таблице) строка заметнее: значок предупреждения, оранжевый текст;
  -- аддон и так работает сам по себе, подробности — при наведении.
  -- Вид строки — по состоянию программы на момент показа окна (и смены языка): окно живёт весь сеанс.
  local hint = S.frame:CreateFontString(nil, "OVERLAY", "MSSFontSmall")
  hint:SetJustifyH("LEFT")
  hint:SetWordWrap(false)
  local warn = S.frame:CreateTexture(nil, "OVERLAY")
  warn:SetSize(16, 16)
  warn:SetTexture("Interface\\DialogFrame\\UI-Dialog-Icon-AlertNew")
  warn:SetPoint("LEFT", syncButton, "RIGHT", 10, 0)
  S.frame.offlineIcon = warn
  S.footerHint = hint
  local hover = CreateFrame("Frame", nil, S.frame)
  hover:SetPoint("TOPLEFT", hint, "TOPLEFT", 0, 2)
  hover:SetPoint("BOTTOMRIGHT", hint, "BOTTOMRIGHT", 0, -2)
  hover:EnableMouse(true)
  local footer=CreateFrame("Button",nil,S.frame)
  footer:SetAllPoints(hint)
  footer:Hide()
  function P.GroupFooter(text,fn)
    hint:SetFontObject(MSSFontSmall)
    hint:ClearAllPoints()
    hint:SetPoint("LEFT",syncButton,"RIGHT",10,0)
    hint:SetPoint("RIGHT",gear,"LEFT",-10,0)
    hint:SetText(text)
    hover:Hide()
    warn:Hide()
    footer:SetScript("OnClick",fn)
    footer:SetShown(fn~=nil)
  end
  local function ShowProgramState()
    footer:Hide()
    local state = ns.ProgramState()
    local online = ns.standalone or state == "online"
    hint:SetFontObject(online and MSSFontSmall or MSSFontWarn)
    hint:ClearAllPoints()
    hint:SetPoint("LEFT", online and syncButton or warn, "RIGHT", online and 10 or 6, 0)
    hint:SetPoint("RIGHT", gear, "LEFT", -10, 0)
    local chance = online and S.attemptsFoot
    hint:SetText(chance and L.attempts_hint
      or L[online and "window_hint" or ("window_" .. state)] .. (ns.ModeText and " - " .. ns.ModeText() or ""))
    warn:SetShown(not online)
    hover:SetShown(chance or ns.standalone or not online)
    if chance then
      AttachTooltip(hover, "col_chance", "attempts_hint")   -- узкому окну строка целиком не влезает
    elseif ns.standalone then
      AttachTooltip(hover, "mode_local", ns.ModeDetails)
    elseif not online then
      local old = state == "oldaddon" or state == "oldprogram"
      AttachTooltip(hover, old and "update_title" or "offline_title", "tip_" .. state)
    end
  end
  ShowProgramState()
  relabel[#relabel + 1] = ShowProgramState
  S.frame.ShowProgramState = ShowProgramState

  -- другой язык — списки собрать заново
  relabel[#relabel + 1] = function()
    S.shownList, S.shownChars = nil, nil
    if S.frame:IsShown() then
      UI.StartPlan()   -- строки «Плана» уже собраны словами прежнего языка
    end
  end

  S.frame:SetScript("OnShow", function(self)
    SnapToPixels(self)
    self.ShowProgramState()
    if S.measuring then   -- замер в «Оптимизации»: ни итогов недели, ни приветствия
      return
    end
    UI.StartPlan()
    UI.Refresh()
    if not S.testing then   -- /mss test открывает окно сам: итоги недели и приветствие — для игрока
      UI.Weekly(true)
      UI.Welcome()
    end
  end)
  local elapsedTotal = 0
  S.frame:SetScript("OnUpdate", function(_, elapsed)
    elapsedTotal = elapsedTotal + elapsed
    if elapsedTotal > 30 then   -- раз в 30 с — шапка; «Осталось» и «Попытки» — ещё «снова через …» и закончившиеся откаты
      elapsedTotal = 0
      local tab = S.frame.selectedTab
      local list = tab == TAB_LEFT or tab == TAB_ATTEMPTS or tab == TAB_DROPS and S.showHistory or S.group and S.group:IsShown()
      if list then UI.Refresh() else UI.RefreshHeader() end
      if TAB_KEYS[S.frame.selectedTab] == "plan" then UI.PlanCheck() end   -- время вечера могло выйти
    end
  end)
  S.frame:Hide()
end

-- Изменения журнала перерисовывают окно не чаще раза за кадр:
-- скан, добавивший 60 записей, — одна перерисовка, а не 60.
local pace = 0   -- растёт при новом выборе «Оптимизации»: назначенные до него перерисовки больше не ждём
function UI.RequestRefresh()
  if S.refreshQueued or not S.frame or not S.frame:IsShown() then
    return
  end
  S.refreshQueued = true
  local mine = pace
  C_Timer.After(ns.FightDelay(), function()
    if mine ~= pace then
      return
    end
    S.refreshQueued = false
    UI.Refresh()
  end)
end

-- То же, но не чаще раза в секунду (или как выбрано в «Быстродействии») — для событий, которые игра шлёт пачками (найденные группы, состав группы и гильдии):
-- «Группа» каждый раз рисуется целиком. Последнее событие не теряется: оно попадает в уже назначенную перерисовку.
local soon
function UI.RefreshSoon()
  if soon then
    return
  end
  soon = true
  local mine = pace
  C_Timer.After(ns.LoadChoice("group"), function()
    if mine ~= pace then
      return
    end
    soon = nil
    UI.Refresh()
  end)
end

function UI.Repace()
  pace, soon, S.refreshQueued = pace + 1, nil, false
  UI.RequestRefresh()
end

-- Окно одно на сеанс. false — не вышло: ошибка один раз появится в чате, игра не сломается.
function UI.CreateOnce()
  if not S.frame and (not ns.SafeCall(CreateWindow) or not S.frame) then
    S.frame = nil
  end
  return S.frame ~= nil
end

function UI.Toggle()
  if not ns.GetDB() then
    return
  end
  if not UI.CreateOnce() then
    return
  end
  if S.frame:IsShown() then
    S.frame:Hide()
  else
    ns.Count("open")
    S.frame:Show()
  end
end

ns.ToggleWindow = UI.Toggle
ns.ConfirmResetWeek = UI.ConfirmResetWeek
ns.OnChange = UI.RequestRefresh
