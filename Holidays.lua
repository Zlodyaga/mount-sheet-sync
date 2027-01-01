--[[
Mount Sheet Sync — праздничные маунты (3.0.7)

Маунты с праздничных боссов (раз в день, через поиск подземелий) и за ежедневные задания праздников (3.3.0). Их нет в каталоге
программы: список — здесь, номера маунтов из таблицы игры Mount (wago.tools). Праздник идёт, если его подземелье можно выбрать в
поиске (IsLFGDungeonJoinable), а без подземелья — если он сейчас стоит в календаре игры; «сегодня уже» — по ежедневной награде
(GetLFGDungeonRewards, первое значение) или по выполненному заданию. Названия босса, праздника и задания — из игры, маунты — из
журнала маунтов, поэтому переводов нет.

Видно игроку: строка при входе (вместе с «что осталось», та же галочка) и « - праздник: …» в шапке «Осталось».
]]

local _, ns = ...
local L = ns.L

-- lfg — подземелье праздника в поиске; mounts — номера маунтов (журнал), которые с него падают.
-- event — праздник в календаре игры, quest — его ежедневное задание (раз в день каждым персонажем, с уровня level)
local HOLIDAYS = {
  { lfg = 285, mounts = { 219, 2623 } },        -- Тыквовин: Всадник без головы
  { lfg = 286, mounts = { 3036 } },             -- Огненный солнцеворот: Ахун
  { lfg = 287, mounts = { 202, 226, 2640 } },   -- Хмельной фестиваль: Корен Худовар
  { lfg = 288, mounts = { 352, 2328, 2492 } },  -- Любовная лихорадка: Аптекарь Хаммел
  { event = 141, quest = { Alliance = 7043, Horde = 6983 }, level = 30, mounts = { 3172 } },   -- Зимний Покров: Гринч, Украденный подарок
  { event = 181, quest = { Alliance = 73192, Horde = 79558 }, mounts = { 2023 } },   -- Сад чудес: Плутокрыл, Корзинка с добычей
}

local function Secret(v)
  return issecretvalue and issecretvalue(v)
end

local function QuestOf(h)
  return h.quest[UnitFactionGroup and UnitFactionGroup("player") or ""]
end

--- Календарь и названия заданий приходят с сервера: спросить заранее (при входе), иначе к строке при входе их ещё нет.
function ns.HolidayAsk()
  if C_Calendar and C_Calendar.OpenCalendar then
    C_Calendar.OpenCalendar()
  end
  for _, h in ipairs(HOLIDAYS) do
    local quest = h.quest and QuestOf(h)
    if quest and C_QuestLog and C_QuestLog.RequestLoadQuestByID then
      C_QuestLog.RequestLoadQuestByID(quest)
    end
  end
end

-- Праздники, которые сейчас идут по календарю игры: { [номер] = название }. День читаем раз в минуту - спрашивает каждая перерисовка
-- «Осталось», - а час сверяем всякий раз: начинаются и кончаются праздники не в полночь.
local today = {}
local function ReadDay(now)
  local open = C_Calendar.GetMonthInfo()
  local months = (now.year - open.year) * 12 + now.month - open.month   -- счёт месяцев - от того, который открыт в календаре
  local day = { date = now.year .. "-" .. now.month .. "-" .. now.monthDay, at = GetTime() }
  for i = 1, C_Calendar.GetNumDayEvents(months, now.monthDay) do
    local e = C_Calendar.GetDayEvent(months, now.monthDay, i)
    if Secret(e.calendarType) or Secret(e.eventID) or Secret(e.title) then
      error("the game hides it now")
    elseif e.calendarType == "HOLIDAY" then
      day[#day + 1] = { id = e.eventID, title = e.title,
        from = e.sequenceType == "START" and e.startTime.hour * 60 + e.startTime.minute or 0,
        till = e.sequenceType == "END" and e.endTime.hour * 60 + e.endTime.minute or 24 * 60 }
    end
  end
  return day
end

--- Почему календарь не читается (nil - читается): для /mss check.
function ns.CalendarFault()
  local ok, why = pcall(function() ReadDay(C_DateAndTime.GetCurrentCalendarTime()) end)
  return not ok and "the calendar cannot be read: " .. tostring(why) or nil
end

local function Events()
  local found = {}
  pcall(function()   -- календаря может не быть вовсе
    local now = C_DateAndTime.GetCurrentCalendarTime()
    local date = now.year .. "-" .. now.month .. "-" .. now.monthDay
    if today.date ~= date or GetTime() - today.at >= (#today == 0 and 5 or 60) then   -- пусто: календарь мог ещё не прийти с сервера
      local ok, day = pcall(ReadDay, now)
      today = ok and day or today.date == date and today or {}   -- скрыт игрой (бой): что знали об этом дне, то и знаем
    end
    local minute = now.hour * 60 + now.minute
    for _, e in ipairs(today) do
      if minute >= e.from and minute < e.till then
        found[e.id] = e.title
      end
    end
  end)
  return found
end

local function Missing(ids)
  local out = {}
  local journal = C_MountJournal
  for _, id in ipairs(ids) do
    if journal and journal.GetMountInfoByID and ns.Wanted({ id = id }) then
      local name, _, _, _, _, _, _, _, _, _, collected = journal.GetMountInfoByID(id)
      if not Secret(name) and not Secret(collected) and name and not collected then
        out[#out + 1] = name
      end
    end
  end
  return out
end

-- Идёт ли праздник: название (босса или праздника), пройдено ли сегодня, название задания.
local function Running(h)
  if h.lfg then
    local ok, open = pcall(IsLFGDungeonJoinable or error, h.lfg)
    if ok and open then
      return GetLFGDungeonInfo and GetLFGDungeonInfo(h.lfg) or "?", GetLFGDungeonRewards and GetLFGDungeonRewards(h.lfg)
    end
    return
  end
  local name, quest = Events()[h.event], QuestOf(h)
  if name and quest and (UnitLevel("player") or 0) >= (h.level or 0) then
    return name, C_QuestLog.IsQuestFlaggedCompleted(quest), C_QuestLog.GetTitleForQuestID(quest) or "?"
  end
end

--- Праздники, которые идут сейчас и где есть несобранные маунты: { { name, mounts = { имена }, done, quest } }.
function ns.HolidayNow()
  local out = {}
  for _, h in ipairs(HOLIDAYS) do
    local mounts = Missing(h.mounts)
    if #mounts > 0 then
      local name, done, quest = Running(h)
      if not Secret(name) and not Secret(done) and not Secret(quest) and name then
        out[#out + 1] = { name = tostring(name), mounts = mounts, done = done and true or false, quest = quest }
      end
    end
  end
  return out
end

--- « - праздник: Корен Худовар» для шапки «Осталось»: только то, что сегодня ещё не пройдено.
function ns.HolidayHead()
  local names = {}
  for _, h in ipairs(ns.HolidayNow()) do
    if not h.done then
      names[#names + 1] = h.name
    end
  end
  return #names > 0 and (" - " .. string.format(L.holiday_head, table.concat(names, ", "))) or ""
end

--- Строка при входе (через 12 с; галочка «При входе - что осталось», «Не писать в чат»).
function ns.HolidayNote()
  local db = ns.GetDB()
  if not db or db.quiet or db.loginNote == false then
    return
  end
  for _, h in ipairs(ns.HolidayNow()) do
    local mounts = table.concat(h.mounts, ", ")
    if h.quest then
      ns.Print(string.format(h.done and L.holiday_quest_done or L.holiday_quest, h.name, h.quest, mounts))
    else
      ns.Print(string.format(h.done and L.holiday_done or L.holiday_left, h.name, mounts))
    end
  end
end
