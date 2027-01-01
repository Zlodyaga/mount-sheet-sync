--[[
Mount Sheet Sync — окно настроек и отчёт об ошибке
Язык, галочки, вид сетки, кнопки «Сброс недели» и «Очистить журнал», сведения для отчёта.
]]

local _, ns = ...
local UI = ns.UI
local S, P = UI.state, UI.private
local L, Skin, relabel, AttachTooltip, Label, MakeButton = P.L, P.Skin, P.relabel, P.AttachTooltip, P.Label, P.MakeButton
local ConfirmClear = P.ConfirmClear

---------------------------------------------------------------------------
-- Настройки: язык, сообщения в чате, кнопка у миникарты (ПКМ по иконке, /mss settings)
---------------------------------------------------------------------------
local SETTINGS_NAME = "MountSheetSyncSettingsFrame"
local settingsFrame
local settingsQuiet, settingsMinimap
local pages = {}      -- разделы окна: { кадр, кнопка слева }
local refreshers = {} -- надписи, которые зависят не только от языка
local dependent = {}  -- галочки, которые без другой ничего не делают: { check, needs = функция }
local alertRarityCheck, showOffCheck, tellGroupCheck, tellGuildCheck, guildOldCheck, showKilledCheck
local defaultOn = {}   -- галочки «включено, пока не выключили»: { check, поле db }
local gridButtons = {}
local moveChecks = {}   -- «Какие маунты собираю»: { [вид] = галочка }

local function RefreshSettings()
  if not settingsFrame then
    return
  end
  local db = ns.GetDB()
  settingsQuiet:SetChecked(db and db.quiet and true or false)
  local mm = db and type(db.minimap) == "table" and db.minimap or {}
  settingsMinimap:SetChecked(not mm.hide)
  for _, c in ipairs(defaultOn) do
    c.check:SetChecked(not (db and db[c.field] == false))
  end
  alertRarityCheck:SetChecked(db and db.alertRarity and true or false)
  tellGroupCheck:SetChecked(db and db.tellGroup and true or false)
  tellGuildCheck:SetChecked(db and db.tellGuild and true or false)
  guildOldCheck:SetChecked(db and db.guildOld and true or false)
  showOffCheck:SetChecked(db and db.showOff and true or false)
  showKilledCheck:SetChecked(db and db.showKilled and true or false)
  for _, b in ipairs(gridButtons) do
    b:SetChecked(b.view == (db and db.gridView or "scroll"))
  end
  for move, check in pairs(moveChecks) do
    check:SetChecked(not (db and type(db.hideMoves) == "table" and db.hideMoves[move]))
  end
  for _, d in ipairs(dependent) do
    local on = d.needs(db or {})
    if on then d.check:Enable() else d.check:Disable() end
    d.check:SetAlpha(on and 1 or 0.4)
  end
  for _, fn in ipairs(refreshers) do
    fn()
  end
end

local NAV, PAGE_X = 146, 174   -- слева разделы, справа только выбранный

local function SettingsCheck(parent, x, y, key, onClick)
  local c = Skin.Check(parent, false)
  c:SetPoint("TOPLEFT", x, y)
  Label(c.Text, key)
  c:SetScript("OnClick", onClick)
  return c
end

-- Галочка «включено, пока не выключили»: в сохранениях только false (нет поля — включено).
local function DefaultOnCheck(parent, x, y, key, field, tip)
  local c = SettingsCheck(parent, x, y, key, function(self)
    local db = ns.GetDB()
    if db then
      if self:GetChecked() then
        db[field] = nil
      else
        db[field] = false
      end
      RefreshSettings()
    end
  end)
  AttachTooltip(c, key, tip)
  defaultOn[#defaultOn + 1] = { check = c, field = field }
  return c
end

---------------------------------------------------------------------------
-- Сведения для отчёта об ошибке (кнопка в настройках): текст, который можно скопировать в сообщение на GitHub.
-- Без личного: ни имён персонажей, ни сервера, ни таблицы — только версии, состояние и числа.
---------------------------------------------------------------------------
local REPORT_NAME = "MountSheetSyncReportFrame"
local reportFrame, reportBox

local function Ago(stamp)
  local t = tonumber(stamp)
  if not t or t <= 0 then
    return "never"
  end
  local s = time() - t
  if s < 120 then
    return string.format("%d s ago", s)
  elseif s < 7200 then
    return string.format("%d min ago", math.floor(s / 60))
  elseif s < 172800 then
    return string.format("%d h ago", math.floor(s / 3600))
  end
  return string.format("%d days ago", math.floor(s / 86400))
end

local function Count(t)
  local n = 0
  if type(t) == "table" then
    for _ in pairs(t) do
      n = n + 1
    end
  end
  return n
end

function ns.BugReport()
  local db = ns.GetDB() or {}
  local lines = {}
  local function add(fmt, ...)
    lines[#lines + 1] = string.format(fmt, ...)
  end
  add("Mount Sheet Sync bug report")
  local version, build, _, toc = "?", "?", nil, "?"
  if GetBuildInfo then
    version, build, _, toc = GetBuildInfo()
  end
  add("Game: %s (build %s, interface %s), client %s", tostring(version), tostring(build), tostring(toc), tostring(GetLocale and GetLocale() or "?"))
  local mm = type(db.minimap) == "table" and db.minimap or {}
  add("Addon: %s, language %s (setting %s), chat messages %s, minimap button %s", tostring(ns.BUILD), tostring(ns.CurrentLanguage()),
    tostring(ns.LanguageSetting()), db.quiet and "off" or "on", mm.hide and "hidden" or "shown")
  local p = type(MountSheetSyncProgram) == "table" and MountSheetSyncProgram or nil
  add("Program: %s%s", ns.ProgramState(), p and string.format(" (version %s, sheet %s, last mark %s)", tostring(p.version),
    p.sheet == false and "not set up" or "connected", Ago(p.seen)) or " (no mark from the program)")
  local data = type(MountSheetSyncSheet) == "table" and MountSheetSyncSheet or nil
  if data then
    local rows = 0
    for _, ch in ipairs(type(data.chars) == "table" and data.chars or {}) do
      rows = rows + (type(ch) == "table" and type(ch.items) == "table" and #ch.items or 0)
    end
    -- without the program the addon makes the list itself, for the week: there is no date of the sheet to show
    add("List %s, characters %d, rows %d, attempt rows %s", ns.standalone and "made by the addon" or "from the sheet: "..Ago(data.generated).." by program "..tostring(data.version or "?"),
      type(data.chars) == "table" and #data.chars or 0, rows, type(data.mounts) == "table" and tostring(#data.mounts) or "none")
  else
    add("List from the sheet: none")
  end
  local kills = type(db.kills) == "table" and db.kills or {}
  local kinds = {}
  for _, rec in ipairs(kills) do
    local k = tostring(rec.kind or "?")
    kinds[k] = (kinds[k] or 0) + 1
  end
  local parts = {}
  for k, n in pairs(kinds) do
    parts[#parts + 1] = k .. " " .. n
  end
  table.sort(parts)
  local last = kills[#kills]
  add("Journal: %d records (%s), this week %d, last %s", #kills, #parts > 0 and table.concat(parts, ", ") or "-",
    ns.CountThisWeek(), last and string.format("%s, %s", tostring(last.kind), Ago(last.time)) or "-")
  local col = type(db.collection) == "table" and db.collection or {}
  add("Characters remembered: %d; collection: %s mounts, %s", Count(db.chars), tostring(col.collected or "?"),
    col.updated and ("read " .. Ago(col.updated)) or "not read yet")
  local loaded = 0
  local getNum = C_AddOns and C_AddOns.GetNumAddOns
  local isLoaded = C_AddOns and C_AddOns.IsAddOnLoaded
  if getNum and isLoaded then
    for i = 1, getNum() do
      if isLoaded(i) then
        loaded = loaded + 1
      end
    end
  end
  local preset = UI.Load.Current()
  local cost = UI.Load.Cost()
  add("Addons loaded: %d; optimization: %s, measured %s", loaded, preset and UI.Load.PRESETS[preset].key or "custom",
    cost and string.format("group %s, kill %s, tooltips %s ms", tostring(cost.group), tostring(cost.fight), tostring(cost.tip)) or "never")
  local err = ns.lastError
  add("Last addon error: %s", err and string.format("%s (%s)", err.text, Ago(err.time)) or "none this session")
  return table.concat(lines, "\n")
end

-- what: nil — сведения для отчёта об ошибке; "check" — самопроверка (/mss check, Check.lua)
local reportWhat, reportRelabel
local function ShowReport(what,text)
  if not reportFrame then
    reportFrame = Skin.Window(REPORT_NAME, 520, 300, "DIALOG")
    reportFrame:SetPoint("CENTER", 0, 40)
    local function title()
      reportFrame.titleText:SetText(reportWhat == "check" and L.check_title or L.report_title)
    end
    title()
    relabel[#relabel + 1] = title
    local hint = reportFrame:CreateFontString(nil, "OVERLAY", "MSSFontBody")
    hint:SetPoint("TOPLEFT", 18, -38)
    hint:SetPoint("TOPRIGHT", -18, -38)
    hint:SetJustifyH("LEFT")
    local function hintText()
      hint:SetText(reportWhat == "check" and L.check_hint or string.format(L.report_hint, ns.ISSUES_URL))
    end
    hintText()
    relabel[#relabel + 1] = hintText
    reportRelabel = function()
      title()
      hintText()
    end
    local scroll = CreateFrame("ScrollFrame", nil, reportFrame, "UIPanelScrollFrameTemplate")
    scroll:SetPoint("TOPLEFT", 16, -76)
    scroll:SetPoint("BOTTOMRIGHT", -34, 16)
    reportBox = CreateFrame("EditBox", nil, scroll)
    reportBox:SetMultiLine(true)
    reportBox:SetFontObject(ChatFontNormal)
    reportBox:SetWidth(460)
    reportBox:SetAutoFocus(false)
    reportBox:SetScript("OnEscapePressed", function()
      reportFrame:Hide()
    end)
    reportBox:SetScript("OnTextChanged", function(self, userInput)
      if userInput then
        self:SetText(reportFrame.text or "")   -- только для чтения: правка возвращается
        self:HighlightText()
      end
    end)
    scroll:SetScrollChild(reportBox)
  end
  reportWhat = what
  reportRelabel()
  reportFrame.text = text or what == "check" and ns.SelfCheck() or ns.BugReport()
  reportBox:SetText(reportFrame.text)
  reportFrame:Show()
  reportBox:SetFocus()
  reportBox:HighlightText()
end
UI.ShowReport = ShowReport
function ns.ShowCheck(text)
  ShowReport("check",text)
end

-- Галочка «выключено, пока не включили»: в сохранениях только true.
local function OffCheck(parent, x, y, key, field, tip, redraw)
  local c = SettingsCheck(parent, x, y, key, function(self)
    local db = ns.GetDB()
    if db then
      db[field] = self:GetChecked() and true or nil
      if redraw and S.frame and S.frame:IsShown() then
        UI.Refresh()
      end
    end
  end)
  AttachTooltip(c, key, tip)
  return c
end

-- Один выбор из списка: на кнопке - что выбрано, по щелчку меню. choices: { значение, … }, name(значение) - надпись.
local function Choice(parent, x, y, choices, name, get, set)
  local b = Skin.Secondary(parent, 230, 26)
  b:SetPoint("TOPLEFT", x, y)
  local mark = b:CreateTexture(nil, "ARTWORK")
  mark:SetTexture(Skin.ARROW)
  mark:SetSize(12, 12)
  mark:SetPoint("RIGHT", -8, 0)
  b:SetScript("OnClick", function(self)
    MenuUtil.CreateContextMenu(self, function(_, root)
      for _, value in ipairs(choices) do
        root:CreateRadio(name(value), function() return get() == value end, function()
          set(value)
          RefreshSettings()
        end)
      end
    end)
  end)
  refreshers[#refreshers + 1] = function() b:SetText(name(get())) end
  return b
end

local function ShowPage(index)
  S.settingsPage = index   -- до конца сеанса открываем там, где закрыли
  for i, page in ipairs(pages) do
    page.frame:SetShown(i == index)
    page.nav.sel:SetShown(i == index)
    local c = i == index and Skin.COLOR.gold or Skin.COLOR.text
    page.nav.label:SetTextColor(c[1], c[2], c[3])
  end
end

local function AddPage(key)
  local index = #pages + 1
  local nav = CreateFrame("Button", nil, settingsFrame)
  nav:SetSize(NAV, 28)
  nav:SetPoint("TOPLEFT", 14, -44 - (index - 1) * 30)
  nav.sel = nav:CreateTexture(nil, "BACKGROUND")
  nav.sel:SetAllPoints()
  nav.sel:SetColorTexture(0.227, 0.184, 0.071)
  local hover = nav:CreateTexture(nil, "HIGHLIGHT")
  hover:SetAllPoints()
  hover:SetColorTexture(1, 1, 1, 0.08)
  nav.label = nav:CreateFontString(nil, "OVERLAY", "MSSFontStrong")
  nav.label:SetPoint("LEFT", 10, 0)
  Label(nav.label, key)
  nav:SetScript("OnClick", function() ShowPage(index) end)
  local frame = CreateFrame("Frame", nil, settingsFrame)
  frame:SetPoint("TOPLEFT", PAGE_X, -44)
  frame:SetPoint("BOTTOMRIGHT", -16, 14)
  pages[index] = { frame = frame, nav = nav }

  local function head(y, title)
    local h = frame:CreateFontString(nil, "OVERLAY", "MSSFontTitle")
    h:SetPoint("TOPLEFT", 0, y)
    Label(h, title)
  end
  return frame, head
end

-- Пояснение под кнопкой или выбором, до правого края раздела.
local function Note(parent, x, y, key)
  local text = parent:CreateFontString(nil, "OVERLAY", "MSSFontSmall")
  text:SetPoint("TOPLEFT", x, y)
  text:SetWidth(406 - x)
  text:SetWordWrap(true)
  text:SetJustifyH("LEFT")
  Label(text, key)
  return text
end

-- Кнопка и под ней - что она сделает.
local function Action(parent, y, key, tip, onClick)
  local b = MakeButton(parent, key, 200, nil, onClick, true)
  b:SetPoint("TOPLEFT", 6, y)
  return Note(parent, 6, y - 32, tip)
end

-- Кнопка ряда «выбрано одно»: Mark(true) — выбрана.
local function Segment(parent, width, key, onClick)
  local b = Skin.Secondary(parent, width, 22)
  local sel = b:CreateTexture(nil, "ARTWORK")
  sel:SetPoint("TOPLEFT", 1, -1)
  sel:SetPoint("BOTTOMRIGHT", -1, 1)
  sel:SetColorTexture(0.227, 0.184, 0.071)
  Label(b, key)
  b:SetScript("OnClick", onClick)
  function b.Mark(on)
    sel:SetShown(on)
    local c = on and Skin.COLOR.gold or Skin.COLOR.text
    b:GetFontString():SetTextColor(c[1], c[2], c[3])
  end
  return b
end

-- Оптимизация (UI.Load.lua): наборы, полоса нагрузки с чертой этого компьютера, функции по одной, замер.
local LOAD_ROWS = {
  { key = "group", color = { 0.85, 0.65, 0.18 }, width = 58, { 3, "speed_3s" }, { 1, "speed_1s" }, { 0.25, "speed_quarter" } },
  { key = "fight", color = { 0.78, 0.44, 0.27 }, width = 88, { 3, "speed_later" }, { 0, "speed_now" } },
  { key = "tip", color = { 0.50, 0.68, 0.33 }, width = 88, { "off", "speed_no" }, { "on", "speed_yes" } },
  { key = "ready", width = 88, { false, "speed_no" }, { true, "speed_yes" } },
}
local PAGE_WIDTH = 420

local function LoadPage(page)
  local Load = UI.Load
  local view = { presets = {}, rows = {}, parts = {} }
  settingsFrame.load = view
  local note   -- чем кончился последний замер, если не цифрами

  for i, preset in ipairs(Load.PRESETS) do
    local b = Segment(page, 106, "speed_" .. preset.key, function()
      Load.Preset(i)
      RefreshSettings()
    end)
    b:SetPoint("TOPLEFT", (i - 1) * 110, 0)
    view.presets[i] = b
  end
  view.custom = page:CreateFontString(nil, "OVERLAY", "MSSFontGold")
  view.custom:SetPoint("LEFT", view.presets[3], "RIGHT", 8, 0)
  Label(view.custom, "speed_custom")

  local title = page:CreateFontString(nil, "OVERLAY", "MSSFontStrong")
  title:SetPoint("TOPLEFT", 0, -36)
  Label(title, "speed_bar")
  local bar = CreateFrame("Frame", nil, page)
  bar:SetSize(PAGE_WIDTH, 20)
  bar:SetPoint("TOPLEFT", 0, -74)
  local back = bar:CreateTexture(nil, "BACKGROUND")
  back:SetAllPoints()
  back:SetColorTexture(0.165, 0.153, 0.125)
  for i = 1, 3 do
    local c = LOAD_ROWS[i].color
    local part = bar:CreateTexture(nil, "ARTWORK")
    part:SetHeight(20)
    part:SetColorTexture(c[1], c[2], c[3])
    part.number = bar:CreateFontString(nil, "OVERLAY", "MSSFontStrong")
    part.number:SetPoint("LEFT", part, "LEFT", 4, 0)   -- не по середине: там её закрывала бы черта
    part.number:SetTextColor(0.07, 0.07, 0.05)
    part.number:SetText(tostring(i))
    view.parts[i] = part
  end
  view.line = bar:CreateTexture(nil, "OVERLAY")
  view.line:SetColorTexture(1, 1, 1)
  view.line:SetSize(2, 30)
  view.limit = page:CreateFontString(nil, "OVERLAY", "MSSFontSmall")
  Label(view.limit, "speed_limit")
  view.verdict = page:CreateFontString(nil, "OVERLAY", "MSSFontBody")
  view.verdict:SetPoint("TOPLEFT", 0, -102)
  view.verdict:SetWidth(PAGE_WIDTH)
  view.verdict:SetWordWrap(true)
  view.verdict:SetJustifyH("LEFT")

  local y = -140
  for i, row in ipairs(LOAD_ROWS) do
    if not row.color then   -- разовая нагрузка: отдельно от полосы
      local split = page:CreateTexture(nil, "ARTWORK")
      split:SetPoint("TOPLEFT", 0, y - 2)
      split:SetSize(PAGE_WIDTH, 1)
      split:SetColorTexture(Skin.COLOR.line[1], Skin.COLOR.line[2], Skin.COLOR.line[3])
      y = y - 10
    end
    local hover = CreateFrame("Frame", nil, page)
    hover:SetPoint("TOPLEFT", 0, y)
    hover:SetSize(PAGE_WIDTH - #row * (row.width + 4) - 4, 24)
    AttachTooltip(hover, "speed_" .. row.key, "speed_" .. row.key .. "_tip")
    if row.color then
      local box = hover:CreateTexture(nil, "ARTWORK")
      box:SetSize(16, 16)
      box:SetPoint("LEFT", 0, 0)
      box:SetColorTexture(row.color[1], row.color[2], row.color[3])
      local number = hover:CreateFontString(nil, "OVERLAY", "MSSFontStrong")
      number:SetPoint("CENTER", box)
      number:SetTextColor(0.07, 0.07, 0.05)
      number:SetText(tostring(i))
    end
    local name = hover:CreateFontString(nil, "OVERLAY", "MSSFontGold")
    name:SetPoint("LEFT", row.color and 24 or 0, 0)
    Label(name, "speed_" .. row.key)
    local built = { name = name, room = PAGE_WIDTH - #row * (row.width + 4) - (row.color and 24 or 0) }
    for n, choice in ipairs(row) do
      local b = Segment(page, row.width, choice[2], function()
        Load.Choose(row.key, choice[1])
        RefreshSettings()
      end)
      b:SetPoint("TOPLEFT", PAGE_WIDTH - (#row - n + 1) * (row.width + 4) + 4, y - 1)
      built[n] = b
    end
    view.rows[row.key] = built
    y = y - 30
  end
  Note(page, 0, y + 2, "speed_ready_note")

  view.measure = MakeButton(page, "speed_measure", 210, "speed_measure_tip", function()
    note = nil
    if not Load.Measure(function() return settingsFrame:IsShown() and page:IsShown() end, function(ok)
      note = not ok and "speed_stopped" or nil
      RefreshSettings()
    end) then
      note = not Load.Measuring() and (InCombatLockdown and InCombatLockdown() and "speed_combat" or "speed_stopped") or nil
    end
    RefreshSettings()
  end, true)
  view.measure:SetPoint("TOPLEFT", 0, y - 20)
  view.state = page:CreateFontString(nil, "OVERLAY", "MSSFontSmall")
  view.state:SetPoint("LEFT", view.measure, "RIGHT", 10, 0)
  view.state:SetWidth(PAGE_WIDTH - 220)
  view.state:SetWordWrap(true)
  view.state:SetJustifyH("LEFT")
  Note(page, 0, y - 52, "speed_note")

  page:SetScript("OnShow", function()   -- «в бою нельзя», «прерван» — о прошлой попытке
    note = nil
    RefreshSettings()
  end)

  refreshers[#refreshers + 1] = function()
    local preset = Load.Current()
    for i, b in ipairs(view.presets) do b.Mark(i == preset) end
    view.custom:SetShown(preset == nil)
    for _, row in ipairs(LOAD_ROWS) do
      for n, choice in ipairs(row) do view.rows[row.key][n].Mark(ns.LoadChoice(row.key) == choice[1]) end
    end
    local parts, full, sum, measured, at, helps = Load.Bar()
    local x = 0
    for i, part in ipairs(view.parts) do
      local width = parts[i] / full * PAGE_WIDTH
      part:SetShown(width > 0)
      part.number:SetShown(width >= 12)
      part:SetWidth(math.max(width, 2))
      part:ClearAllPoints()
      part:SetPoint("LEFT", bar, "LEFT", x, 0)
      x = x + width
    end
    view.line:SetShown(measured)
    view.limit:SetShown(measured)
    if measured then
      local line = Load.LIMIT / full * PAGE_WIDTH
      view.line:ClearAllPoints()
      view.line:SetPoint("CENTER", bar, "LEFT", line, 0)
      view.limit:ClearAllPoints()
      if line > PAGE_WIDTH / 2 then
        view.limit:SetPoint("BOTTOMRIGHT", bar, "TOPLEFT", line, 5)
      else
        view.limit:SetPoint("BOTTOMLEFT", bar, "TOPLEFT", line, 5)
      end
    end
    view.verdict:SetText(not measured and L.speed_wait or sum > Load.LIMIT
      and L.speed_over .. (helps and " " .. string.format(L.speed_over_help, L.speed_light) or "") or sum > Load.LIMIT * 0.8 and L.speed_near or L.speed_fine)
    view.state:SetText(Load.Measuring() and L.speed_measuring or note and L[note]
      or at and string.format(L.speed_measured, ns.FullDate(at, true)) or "")
  end
end

local function CreateSettings()
  settingsFrame = Skin.Window(SETTINGS_NAME, 610, 420, "DIALOG")
  settingsFrame:SetPoint("CENTER", 0, 60)
  Label(settingsFrame.titleText, "settings_title")
  local split = settingsFrame:CreateTexture(nil, "ARTWORK")
  split:SetPoint("TOPLEFT", PAGE_X - 8, -40)
  split:SetPoint("BOTTOMLEFT", PAGE_X - 8, 12)
  split:SetWidth(1)
  split:SetColorTexture(Skin.COLOR.line[1], Skin.COLOR.line[2], Skin.COLOR.line[3])

  -- Основное: язык, откуда список, кто и какие маунты в нём, кнопка и дорога
  local page, Head = AddPage("settings_page_main")
  Head(0, "settings_language")
  local codes = { "auto" }
  for _, code in ipairs(ns.LANGUAGES) do
    codes[#codes + 1] = code
  end
  settingsFrame.language = Choice(page, 6, -22, codes, function(code)
    return code == "auto" and string.format(L.settings_auto, ns.LANGUAGE_NAMES[ns.ClientLanguage()]) or ns.LANGUAGE_NAMES[code]
  end, ns.LanguageSetting, ns.SetLanguage)

  Head(-66, "mode_title")
  for i, mode in ipairs({ "auto", "local", "program" }) do
    local button = Skin.Check(page, true)
    button:SetPoint("TOPLEFT", 6, -66 - i * 24)
    button.mode = mode
    if mode == "auto" then
      local function text()
        -- «Авто» выбирает само: сказать, что выбрало
        local auto = (ns.GetDB().mode or "auto") == "auto"
        button.Text:SetText(L.mode_auto .. (auto and " |cff8c8c8c(" .. string.format(L.settings_mode_now, ns.ModeText()) .. ")|r" or ""))
      end
      text()
      relabel[#relabel + 1] = text
    else
      Label(button.Text, "mode_" .. mode)
    end
    button:SetChecked((ns.GetDB().mode or "auto") == mode)
    button:SetScript("OnClick", function()
      if ns.GetDB().mode ~= mode then
        ns.GetDB().mode = mode
        ReloadUI()
      else
        button:SetChecked(true)
      end
    end)
  end
  local roster = MakeButton(page, "roster_title", 200, not ns.standalone and "roster_program" or nil, function() UI.ShowRoster() end, true)
  roster:SetPoint("TOPLEFT", 6, -168)

  Head(-206, "settings_moves")
  for i, move in ipairs(ns.MOVES) do
    moveChecks[move] = SettingsCheck(page, 6 + (i - 1) * 138, -230, "move_" .. move, function(self)
      ns.SetMove(move, self:GetChecked())
      if S.frame and S.frame:IsShown() then
        UI.StartPlan()   -- только если открыт «План»
      end
      RefreshSettings()   -- последняя галочка остаётся
    end)
    moveChecks[move].move = move
    AttachTooltip(moveChecks[move], "settings_moves", "tip_settings_moves")
  end

  Head(-268, "settings_other")
  settingsMinimap = SettingsCheck(page, 6, -292, "settings_minimap", function(self)
    local db = ns.GetDB()
    local shown = not (db and type(db.minimap) == "table" and db.minimap.hide)
    if shown ~= (self:GetChecked() and true or false) then
      ns.ToggleMinimapButton()
    end
  end)
  DefaultOnCheck(page, 6, -316, "settings_mapzeroth", "mapzeroth", "tip_mapzeroth")

  -- Отображение: сетка «Все персонажи», подсказка строки, что ещё показывать в окне
  page, Head = AddPage("settings_page_view")
  Head(0, "settings_grid")
  for i, choice in ipairs({ { "scroll", "settings_grid_scroll", "tip_grid_scroll" }, { "all", "settings_grid_all", "tip_grid_all" } }) do
    local b = Skin.Check(page, true)
    b:SetPoint("TOPLEFT", 6, -i * 24)
    b.view = choice[1]
    Label(b.Text, choice[2])
    AttachTooltip(b, choice[2], choice[3])
    b:SetScript("OnClick", function(self)
      UI.SetGridView(self.view)
      RefreshSettings()
    end)
    gridButtons[#gridButtons + 1] = b
  end
  showOffCheck = OffCheck(page, 6, -72, "set_show_off", "showOff", "set_show_off_tip", true)

  -- какой клавишей открываются подробности подсказки (UI.Rows.lua, DetailsNow); в сохранениях - только не Alt
  Head(-112, "settings_details")
  local keys = { alt = "Alt", shift = "Shift", ctrl = "Ctrl" }
  settingsFrame.details = Choice(page, 6, -134, { "alt", "shift", "ctrl", "always" }, function(key)
    return keys[key] and string.format(L.settings_details_key, keys[key]) or L.settings_details_always
  end, function()
    local db = ns.GetDB()
    return db and db.detailsKey or "alt"
  end, function(key)
    ns.GetDB().detailsKey = key ~= "alt" and key or nil
  end)
  AttachTooltip(settingsFrame.details, "settings_details", "tip_settings_details")
  local tipsCheck = DefaultOnCheck(page, 6, -170, "settings_tips", "tips", "tip_settings_tips")
  tipsCheck:HookScript("OnClick", function()
    if S.frame and S.frame:IsShown() then
      S.shownList = nil   -- совет лежит в самих строках
      UI.Refresh()
    end
  end)

  Head(-210, "settings_other")
  DefaultOnCheck(page, 6, -234, "hist_show", "weeklyReport", "hist_last")
  -- старые рейды и подземелья среди целей «Группа > Гильдия» (ns.GroupGoals)
  guildOldCheck = OffCheck(page, 6, -258, "settings_guild_old", "guildOld", "tip_settings_guild_old", true)
  -- «Осталось»: убитые - под строкой «Убито» в конце раздела
  showKilledCheck = OffCheck(page, 6, -282, "set_show_killed", "showKilled", "set_show_killed_tip", true)

  -- Сообщения: выпал маунт (Alert.lua, ns.TellDrop), строки в чате
  page, Head = AddPage("settings_page_notes")
  Head(0, "settings_alert_head")
  DefaultOnCheck(page, 6, -24, "settings_alert", "alert", "tip_alert")
  local sound = DefaultOnCheck(page, 28, -48, "settings_alert_sound", "alertSound", "tip_alert")
  alertRarityCheck = OffCheck(page, 28, -72, "settings_alert_rarity", "alertRarity", "tip_alert_rarity")
  local function alerts(db) return db.alert ~= false end
  dependent[#dependent + 1] = { check = sound, needs = alerts }
  dependent[#dependent + 1] = { check = alertRarityCheck, needs = alerts }
  tellGroupCheck = OffCheck(page, 6, -96, "settings_tell_group", "tellGroup", "tip_settings_tell")
  tellGuildCheck = OffCheck(page, 6, -120, "settings_tell_guild", "tellGuild", "tip_settings_tell")
  local testButton = MakeButton(page, "button_alert_test", 200, "tip_alert_test", function()
    ns.SafeCall(ns.TestDrop)
  end, true)
  testButton:SetPoint("TOPLEFT", 6, -150)

  Head(-194, "settings_notes_chat")
  settingsQuiet = SettingsCheck(page, 6, -218, "quiet", function(self)
    ns.SetQuiet(self:GetChecked())
    RefreshSettings()
  end)
  AttachTooltip(settingsQuiet, "quiet", "tip_quiet")
  local function talks(db) return not db.quiet end
  for i, note in ipairs({ { "settings_login", "loginNote", "tip_settings_login" }, { "settings_enter", "enterNote", "tip_settings_enter" } }) do
    dependent[#dependent + 1] = { check = DefaultOnCheck(page, 28, -218 - i * 24, unpack(note)), needs = talks }
  end
  Head(-302, "settings_door_head")
  DefaultOnCheck(page, 6, -326, "settings_door", "doorNote", "tip_settings_door"):HookScript("OnClick", function() ns.DoorLook() end)

  LoadPage((AddPage("settings_page_speed")))

  -- Данные: редкое и необратимое - отдельно от галочек
  page, Head = AddPage("settings_page_data")
  Head(0, "settings_data")
  Action(page, -24, "button_reset", "tip_reset", UI.ConfirmResetWeek)
  local clearNote = Action(page, -112, "button_clear", "tip_clear", ConfirmClear)
  refreshers[#refreshers + 1] = function()   -- журнал ждёт программу: что она не прочла, не удаляется (ns.Journal.Clear)
    local state = ns.GetDB() and ns.GetDB().standalone
    clearNote:SetText(L.tip_clear .. (ns.standalone and not (state and state.hadProgram) and "" or " " .. L.tip_clear_program))
  end
  Head(-200, "settings_help")
  Action(page, -224, "button_report", "tip_report", function() ns.SafeCall(ShowReport) end)

  ShowPage(S.settingsPage or 1)
  settingsFrame.pages, settingsFrame.ShowPage = pages, ShowPage
  settingsFrame:SetScript("OnShow", RefreshSettings)
  settingsFrame:Hide()
end

function UI.ToggleSettings()
  if not ns.GetDB() then
    return
  end
  if not settingsFrame then
    if not ns.SafeCall(CreateSettings) or not settingsFrame then
      settingsFrame = nil
      return
    end
  end
  if settingsFrame:IsShown() then
    settingsFrame:Hide()
  else
    settingsFrame:Show()
  end
end

ns.ToggleSettings = UI.ToggleSettings

--- Настройки на нужном разделе: щелчок по «Не собираю: …» в конце списка.
function UI.ShowSettings(page)
  S.settingsPage = page
  if settingsFrame and settingsFrame:IsShown() then
    settingsFrame.ShowPage(page)
  else
    UI.ToggleSettings()
  end
end

--- Настройку поменяла команда (/mss quiet, /mss minimap): открытое окно настроек показывает то же.
function ns.SettingsChanged()
  if settingsFrame and settingsFrame:IsShown() then
    RefreshSettings()
  end
end

local rosterFrame

-- Смена языка: все надписи заново, окно перерисовать.
ns.OnLanguageChanged(function()
  for _, fn in ipairs(relabel) do
    fn()
  end
  if S.frame and S.frame:IsShown() then
    UI.Refresh()
  end
  RefreshSettings()
  if rosterFrame and rosterFrame:IsShown() then
    UI.ShowRoster(rosterFrame.offset)
  end
end)

local function CreateRoster()
  local f = Skin.Window("MountSheetSyncRoster", 620, 438, "DIALOG")
  f:SetPoint("CENTER")
  f.rows = {}
  f.auto = Skin.Check(f)
  f.auto:SetPoint("TOPLEFT", 20, -45)
  f.auto:SetScript("OnClick", function(self)
    if ns.standalone then ns.GetDB().standalone.autoAdd = not not self:GetChecked() end
  end)
  f.note = f:CreateFontString(nil, "OVERLAY", "MSSFontSmall")
  f.note:SetPoint("TOPLEFT", 20, -42)
  f.note:SetWidth(580)
  f.note:SetJustifyH("LEFT")
  f.heading = f:CreateFontString(nil, "OVERLAY", "MSSFontBody")
  f.heading:SetPoint("TOPLEFT", 20, -74)
  f.last = f:CreateFontString(nil, "OVERLAY", "MSSFontBody")
  f.last:SetPoint("TOPLEFT", 445, -74)
  for i = 1, 10 do
    local row = Skin.Check(f)
    row:SetPoint("TOPLEFT", 20, -100 - (i-1)*28)
    row.last = row:CreateFontString(nil, "OVERLAY", "MSSFontBody")
    row.last:SetPoint("LEFT", 425, 0)
    row:SetScript("OnClick", function(self) ns.SetListed(self.key, self:GetChecked()) end)
    f.rows[i] = row
  end
  f.page = f:CreateFontString(nil, "OVERLAY", "MSSFontBody")
  f.page:SetPoint("BOTTOMLEFT", 84, 22)
  for i, delta in ipairs({-1, 1}) do
    local b = Skin.Button(f, 44, 26)
    b:SetPoint("BOTTOMLEFT", 20 + (i-1)*128, 16)
    f[delta < 0 and "prev" or "next"] = b
    b:SetText(delta < 0 and "<" or ">")
    b:SetScript("OnClick", function() UI.ShowRoster(f.offset + delta * #f.rows) end)
  end
  f.done = Skin.Button(f, 160, 26)
  f.done:SetPoint("BOTTOMRIGHT", -20, 16)
  f.done:SetScript("OnClick", function() f:Hide() end)
  return f
end

function UI.ShowRoster(offset)
  rosterFrame = rosterFrame or CreateRoster()
  local f, state, list = rosterFrame, ns.GetDB().standalone, ns.RosterList()
  if type(offset) ~= "number" then f:Hide() end
  local size = #f.rows
  local pages = math.max(1, math.ceil(#list / size))
  f.offset = math.max(0, math.min(tonumber(offset) or 0, (pages-1)*size))
  f.page:SetText(string.format("%d / %d", 1 + f.offset/size, pages))
  for _, part in ipairs({ f.page, f.prev, f.next }) do part:SetShown(pages > 1) end
  for button, on in pairs({ [f.prev] = f.offset > 0, [f.next] = f.offset < (pages-1)*size }) do
    button:SetEnabled(on)
    button:SetAlpha(on and 1 or 0.4)
  end
  f.titleText:SetText(L.roster_title)
  f.heading:SetText(L.roster_listed)
  f.last:SetText(L.roster_seen)
  f.done:SetText(L.roster_done)
  f.auto.Text:SetText(L.roster_auto)
  f.auto:SetChecked(state.autoAdd ~= false)
  f.auto:SetShown(ns.standalone and true or false)   -- новых в список программы добавляет она сама
  f.note:SetText(L.roster_program)
  f.note:SetShown(not ns.standalone)
  for i, row in ipairs(f.rows) do
    local c = list[f.offset+i]
    row:SetShown(c ~= nil)
    if c then
      row.key = c.key
      row:SetChecked(ns.IsListed(c.key))
      row.Text:SetText(P.ClassColored(c.name, (ns.GetDB().chars[c.key] or {}).classFile)
        .. (c.realm and " - " .. c.realm or "") .. (c.level and " (" .. c.level .. ")" or ""))
      row.last:SetText(c.seen and ns.FullDate(c.seen, true) or "-")
    end
  end
  f:Show()
end

-- Список поменяли не здесь (правый щелчок, /mss forget): открытое окно показывало бы старые галочки.
function UI.RosterChanged()
  S.planStamp = nil   -- the plan is made again without the hidden one
  if rosterFrame and rosterFrame:IsShown() then
    UI.ShowRoster(rosterFrame.offset)
  end
end
