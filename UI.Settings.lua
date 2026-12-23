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
local alertRarityCheck, showOffCheck, tellGroupCheck, tellGuildCheck, guildOldCheck
local defaultOn = {}   -- галочки «включено, пока не выключили»: { check, поле db }
local gridButtons = {}
local speedButtons = {}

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
  for _, b in ipairs(gridButtons) do
    b:SetChecked(b.view == (db and db.gridView or "scroll"))
  end
  for _, b in ipairs(speedButtons) do
    b:SetChecked(b.speed == (db and db.speed or "normal"))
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
  add("Addon: %s, language %s (setting %s), chat messages %s, minimap button %s", tostring(ns.VERSION), tostring(ns.CurrentLanguage()),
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
    add("List %s, characters %d, rows %d, attempt rows %s", ns.standalone and "made by the addon" or "from the sheet: "..Ago(data.generated).." by program "..tostring(data.version),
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
  add("Addons loaded: %d; performance setting: %s", loaded, tostring(db.speed or "normal"))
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
end

-- Кнопка и под ней - что она сделает.
local function Action(parent, y, key, tip, onClick)
  local b = MakeButton(parent, key, 200, nil, onClick)
  b:SetPoint("TOPLEFT", 6, y)
  Note(parent, 6, y - 32, tip)
end

local function CreateSettings()
  settingsFrame = Skin.Window(SETTINGS_NAME, 610, 400, "DIALOG")
  settingsFrame:SetPoint("CENTER", 0, 60)
  Label(settingsFrame.titleText, "settings_title")
  local split = settingsFrame:CreateTexture(nil, "ARTWORK")
  split:SetPoint("TOPLEFT", PAGE_X - 8, -40)
  split:SetPoint("BOTTOMLEFT", PAGE_X - 8, 12)
  split:SetWidth(1)
  split:SetColorTexture(Skin.COLOR.line[1], Skin.COLOR.line[2], Skin.COLOR.line[3])

  -- Основное: язык, откуда список, кто в нём, кнопка и дорога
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
  local roster = MakeButton(page, "roster_title", 200, not ns.standalone and "roster_program" or nil, UI.ShowRoster)
  roster:SetPoint("TOPLEFT", 6, -168)

  Head(-212, "settings_other")
  settingsMinimap = SettingsCheck(page, 6, -236, "settings_minimap", function(self)
    local db = ns.GetDB()
    local shown = not (db and type(db.minimap) == "table" and db.minimap.hide)
    if shown ~= (self:GetChecked() and true or false) then
      ns.ToggleMinimapButton()
    end
  end)
  DefaultOnCheck(page, 6, -260, "settings_mapzeroth", "mapzeroth", "tip_mapzeroth")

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
      UI.Refresh(true)
    end
  end)

  Head(-210, "settings_other")
  DefaultOnCheck(page, 6, -234, "hist_show", "weeklyReport", "hist_last")
  -- старые рейды и подземелья среди целей «Группа > Гильдия» (ns.GroupGoals)
  guildOldCheck = OffCheck(page, 6, -258, "settings_guild_old", "guildOld", "tip_settings_guild_old", true)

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
  end)
  testButton:SetPoint("TOPLEFT", 6, -150)

  Head(-194, "settings_notes_chat")
  settingsQuiet = SettingsCheck(page, 6, -218, "quiet", function(self)
    ns.SetQuiet(self:GetChecked())
    RefreshSettings()
  end)
  AttachTooltip(settingsQuiet, "quiet", "tip_quiet")
  local function talks(db) return not db.quiet end
  for i, note in ipairs({ { "settings_login", "loginNote", "tip_settings_login" }, { "settings_enter", "enterNote", "tip_settings_enter" } }) do
    dependent[#dependent + 1] = { check = DefaultOnCheck(page, 6, -218 - i * 24, unpack(note)), needs = talks }
  end

  -- Быстродействие: один выбор из трёх (ns.BySpeed), под каждым - что от него меняется
  page, Head = AddPage("settings_page_speed")
  Head(0, "speed_head")
  local y = -24
  -- высота - под самый длинный перевод: 6, 2 и 3 строки (test_locale.py)
  for _, choice in ipairs({ { "light", 116 }, { "normal", 62 }, { "full", 76 } }) do
    local speed = choice[1]
    local b = Skin.Check(page, true)
    b:SetPoint("TOPLEFT", 6, y)
    b.speed = speed
    Label(b.Text, "speed_" .. speed)
    b:SetScript("OnClick", function()
      UI.SetSpeed(speed)
      RefreshSettings()
    end)
    speedButtons[#speedButtons + 1] = b
    Note(page, 34, y - 23, "speed_" .. speed .. "_tip")
    y = y - choice[2]
  end
  Note(page, 6, y - 6, "speed_note")

  -- Данные: редкое и необратимое - отдельно от галочек
  page, Head = AddPage("settings_page_data")
  Head(0, "settings_data")
  Action(page, -24, "button_reset", "tip_reset", UI.ConfirmResetWeek)
  Action(page, -112, "button_clear", "tip_clear", ConfirmClear)
  Head(-200, "settings_help")
  Action(page, -224, "button_report", "tip_report", function() ns.SafeCall(ShowReport) end)

  ShowPage(S.settingsPage or 1)
  settingsFrame.pages, settingsFrame.ShowPage, settingsFrame.speeds = pages, ShowPage, speedButtons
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

-- Смена языка: все надписи заново, окно перерисовать.
ns.OnLanguageChanged(function()
  for _, fn in ipairs(relabel) do
    fn()
  end
  if S.frame and S.frame:IsShown() then
    UI.Refresh()
  end
  RefreshSettings()
end)

local rosterFrame
local function CreateRoster()
  local f = Skin.Window("MountSheetSyncRoster", 620, 438, "DIALOG")
  f:SetPoint("CENTER")
  f.rows = {}
  f.auto = Skin.Check(f)
  f.auto:SetPoint("TOPLEFT", 20, -45)
  f.auto:SetScript("OnClick", function(self)
    if ns.standalone then ns.GetDB().standalone.autoAdd = not not self:GetChecked() end
  end)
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
    b:SetText(delta < 0 and "<" or ">")
    b:SetScript("OnClick", function() UI.ShowRoster(f.offset + delta * #f.rows) end)
  end
  f.done = Skin.Button(f, 160, 26)
  f.done:SetPoint("BOTTOMRIGHT", -20, 16)
  f.done:SetScript("OnClick", function() f:Hide() end)
  return f
end

function UI.ShowRoster(offset)
  if not ns.standalone then
    DEFAULT_CHAT_FRAME:AddMessage(L.roster_program)
    return
  end
  rosterFrame = rosterFrame or CreateRoster()
  local f, state, list = rosterFrame, ns.GetDB().standalone, ns.ListCharacters()
  if type(offset) ~= "number" then f:Hide() end
  local size = #f.rows
  local pages = math.max(1, math.ceil(#list / size))
  f.offset = math.max(0, math.min(tonumber(offset) or 0, (pages-1)*size))
  f.page:SetText(string.format("%d / %d", 1 + f.offset/size, pages))
  f.titleText:SetText(L.roster_title)
  f.heading:SetText(L.roster_listed)
  f.last:SetText(L.roster_seen)
  f.done:SetText(L.roster_done)
  f.auto.Text:SetText(L.roster_auto)
  f.auto:SetChecked(state.autoAdd ~= false)
  for i, row in ipairs(f.rows) do
    local c = list[f.offset+i]
    row:SetShown(c ~= nil)
    if c then
      row.key = c.key
      row:SetChecked(not state.skipped[c.key])
      row.Text:SetText(P.ClassColored(c.name, ns.GetDB().chars[c.key].classFile)
        .. " - " .. (c.realm or "?") .. (c.level and " (" .. c.level .. ")" or ""))
      row.last:SetText(c.seen and date("%d.%m.%Y %H:%M", c.seen) or "-")
    end
  end
  f:Show()
end
