--[[
Mount Sheet Sync — самопроверка в игре: /mss check (3.0.8)

Одна команда вместо ручного прохода по списку проверки: аддон сам смотрит, есть ли в этом клиенте всё, на что опираются
его части (журнал маунтов, сохранения, статистика, праздники, Rarity, чат, карта, подсказки), где игрок сейчас, какие
события игры уже приходили за сеанс (ns.Seen — счётчик и время, у боя — номер, сложность, успех) и что лежит в данных.
Итог — окно с выделенным текстом (то же, что «Сведения для отчёта об ошибке», плюс сам отчёт): Ctrl+C и прислать.

Строки — по-английски (их читает автор), метки: [OK] есть / работает, [--] нет данных или выключено (не ошибка),
[!!] нет того, без чего часть аддона не работает. «Секретные» значения не печатаются — вместо них «secret».
]]

local ADDON_NAME, ns = ...

local seen = {}   -- [событие] = { n = сколько раз, t = когда последний, info = подробности боя }

local function Secret(v)
  return issecretvalue and issecretvalue(v)
end

local function V(v)
  if Secret(v) then
    return "secret"
  end
  return tostring(v)
end

--- Из обработчика событий: дёшево (счётчик и время), подробности — только у боёв.
function ns.Seen(event, a, b, c, d, e)
  local s = seen[event]
  if not s then
    s = { n = 0 }
    seen[event] = s
  end
  s.n = s.n + 1
  s.t = time()
  if event == "ENCOUNTER_END" then
    s.info = string.format("id %s, difficulty %s, size %s, success %s", V(a), V(c), V(d), V(e))
  elseif event == "BOSS_KILL" then
    s.info = string.format("id %s", V(a))
  end
end

local function Ago(t)
  if not t then
    return "never"
  end
  local s = time() - t
  if s < 120 then
    return s .. " s ago"
  elseif s < 7200 then
    return math.floor(s / 60) .. " min ago"
  end
  return math.floor(s / 3600) .. " h ago"
end

local EVENTS = { "ENCOUNTER_END", "BOSS_KILL", "LOOT_READY", "CURRENCY_DISPLAY_UPDATE", "NEW_MOUNT_ADDED",
                 "UPDATE_INSTANCE_INFO", "PLAYER_TARGET_CHANGED", "UPDATE_MOUSEOVER_UNIT", "NAME_PLATE_UNIT_ADDED",
                 "BAG_UPDATE_DELAYED" }

-- Сколько времени аддон занимает у игры, по её собственному счётчику за сеанс (он включён у всех): так рывок виден без догадок.
function ns.LoadText()
  local api, metric = C_AddOnProfiler, Enum and Enum.AddOnProfilerMetric
  if not (api and api.GetAddOnMetric and metric) or api.IsEnabled and not api.IsEnabled() then
    return nil
  end
  local function get(key, fmt)
    local value = metric[key] and api.GetAddOnMetric(ADDON_NAME, metric[key])
    value = not Secret(value) and tonumber(value)
    return value and string.format(fmt, value) or "?"   -- the game does not say: not a zero
  end
  return string.format("since the game was started: %s ms a frame on average, the longest %s ms; frames over 5 ms: %s, over 10 ms: %s, over 50 ms: %s",
    get("SessionAverageTime", "%.3f"), get("PeakTime", "%.0f"), get("CountTimeOver5Ms", "%d"), get("CountTimeOver10Ms", "%d"), get("CountTimeOver50Ms", "%d"))
end

--- Текст проверки (без окна) — для теста и для окна. load — нагрузка, снятая до /mss test: сам он тоже нагружает.
function ns.SelfCheck(load)
  local out = {}
  local function add(mark, name, fmt, ...)
    out[#out + 1] = string.format("[%s] %s: " .. fmt, mark, name, ...)
  end
  local function try(name, fn)
    local ok, err = pcall(fn)
    if not ok then
      add("!!", name, "error %s", tostring(err))
    end
  end
  out[1] = "Mount Sheet Sync self-check (/mss check)"
  if ns.ModeText then out[2] = ns.ModeText() end
  local db = ns.GetDB and ns.GetDB() or {}

  try("secret values", function()
    add(issecretvalue and "OK" or "--", "secret values", issecretvalue and "issecretvalue present" or "no issecretvalue (older client)")
  end)

  try("load", function()
    local text = load or ns.LoadText()
    add(text and "OK" or "--", "load", "%s", text or "the game does not say")
  end)

  try("mount journal", function()
    if not (C_MountJournal and C_MountJournal.GetMountIDs and C_MountJournal.GetMountInfoByID) then
      add("!!", "mount journal", "C_MountJournal missing: collection and attempts will not work")
      return
    end
    local ids, have = C_MountJournal.GetMountIDs() or {}, 0
    for _, id in ipairs(ids) do
      local isCollected = select(11, C_MountJournal.GetMountInfoByID(id))
      if not Secret(isCollected) and isCollected then
        have = have + 1
      end
    end
    add(#ids > 0 and "OK" or "!!", "mount journal", "%d mounts in the game, %d collected", #ids, have)
  end)

  try("place", function()
    local name, kind, diff, _, _, _, _, map = GetInstanceInfo()
    local inst = ns.RunsWhere and ns.RunsWhere() or nil
    add("OK", "place", "%s, type %s, difficulty %s, map %s, journal instance %s", V(name), V(kind), V(diff), V(map), tostring(inst or "-"))
  end)

  try("journal", function()
    local j = type(db.journal) == "table" and db.journal or nil
    local ni = j and type(j.instances) == "table" and #j.instances or 0
    local ne = j and type(j.encounters) == "table" and #j.encounters or 0
    add(ni > 0 and "OK" or ns.journalAsked and "!!" or "--", "journal", "%d instances, %d encounters (needed for runs and boss tooltips)%s", ni, ne,
      ni == 0 and not ns.journalAsked and "; not read yet, 12 seconds after login" or "")
  end)

  try("runs", function()
    local total, places = 0, 0
    for _, list in pairs(type(db.runs) == "table" and db.runs or {}) do
      places = places + 1
      total = total + (type(list) == "table" and #list or 0)
    end
    local open = type(db.runOpen) == "table" and db.runOpen or nil
    local need = 0
    for _ in pairs(open and type(open.need) == "table" and open.need or {}) do
      need = need + 1
    end
    add(total > 0 and "OK" or "--", "runs", "%d stored in %d instances; open run: %s", total, places,
      open and string.format("instance %s, %d of %d mount bosses, started %s%s", tostring(open.inst), open.kills or 0, need, Ago(open.start),
        open.left and ", outside since " .. Ago(open.left) or "") or "none")
  end)

  try("kill log", function()
    local h = ns.GetDB().history
    add(h and "OK" or "!!", "history", h and date("%Y-%m-%d", h.since) or "?")
    local n, unseen, hasSeen, lost = ns.JournalState()
    local lostText = ""
    if lost then
      lostText = string.format("; removed before the program read them: %d (%s - %s)", tonumber(lost.n) or 0,
        lost.first and date("%Y-%m-%d", lost.first) or "?", lost.last and date("%Y-%m-%d", lost.last) or "?")
    end
    if ns.standalone then
      add(lost and "!!" or "OK", "kill log", "%s%s", ns.ModeDetails(), lostText)
      return
    end
    add(lost and "!!" or "OK", "kill log", "%d records, %d not yet handled by the program%s%s", n, unseen,
      hasSeen and "" or " (no ids from program 2.10.4+: by the list time)", lostText)
  end)

  try("lockouts", function()
    if not GetNumSavedInstances then
      add("!!", "lockouts", "GetNumSavedInstances missing")
      return
    end
    add("OK", "lockouts", "%s saved instances on this character", V(GetNumSavedInstances()))
  end)

  try("statistics", function()
    if not GetStatistic then
      add("!!", "statistics", "GetStatistic missing: attempts from kill statistics will not work")
      return
    end
    local id = ns.STATISTIC_IDS and ns.STATISTIC_IDS[1]
    add("OK", "statistics", "%d statistics known, first (%s) = %s", ns.STATISTIC_IDS and #ns.STATISTIC_IDS or 0, tostring(id), id and V(GetStatistic(id)) or "-")
  end)

  try("difficulty at the door", function()
    local text, ok = ns.DoorInfo()
    add(ok == false and "!!" or "OK", "difficulty at the door", "%s%s", text, db.doorNote == false and "; turned off" or "")
  end)

  try("story places", function()   -- места, куда дорогу открывает сюжет: «План» ведёт только туда, где персонаж уже был (Access.lua)
    local c, been, never = ns.CharInfo(ns.GetPlayer().key), {}, {}
    for inst, a in pairs(ns.ACCESS) do
      local list = a.been and (ns.HasBeen(c, inst) and been or never)
      if list then list[#list + 1] = inst end
    end
    table.sort(been)
    table.sort(never)
    add("OK", "story places", "been to: %s; never: %s", #been > 0 and table.concat(been, " ") or "-", #never > 0 and table.concat(never, " ") or "-")
  end)

  try("holidays", function()
    local fault = not IsLFGDungeonJoinable and "IsLFGDungeonJoinable missing" or ns.CalendarFault()
    if fault then
      add("!!", "holidays", "%s", fault)
      return
    end
    local now, names = ns.HolidayNow and ns.HolidayNow() or {}, {}
    for _, h in ipairs(now) do
      names[#names + 1] = h.name .. (h.quest and ": " .. h.quest or "") .. (h.done and " (done today)" or "")
    end
    add("OK", "holidays", "%s", #names > 0 and table.concat(names, ", ") or "no holiday with a missing mount now")
  end)

  try("rarity", function()
    if not (ns.RarityAvailable and ns.RarityAvailable()) then
      add("--", "rarity", "Rarity not loaded")
      return
    end
    local plan, shared = ns.RarityPlan()
    add("OK", "rarity", "loaded; %d mounts with more attempts there, %s skipped (several rows)", plan and #plan or 0, tostring(shared and #shared or 0))
  end)

  try("chat", function()
    local send = C_ChatInfo and C_ChatInfo.SendChatMessage
    add(send and "OK" or "!!", "chat", "SendChatMessage %s; drop line to group %s, guild %s", send and "present" or "missing",
      db.tellGroup and "on" or "off", db.tellGuild and "on" or "off")
  end)

  try("quests", function()
    local q = C_QuestLog and C_QuestLog.IsQuestFlaggedCompleted
    add(q and "OK" or "!!", "quests", "IsQuestFlaggedCompleted %s (story-locked entrances)", q and "present" or "missing")
  end)

  try("warfronts", function()
    local collector = C_ContributionCollector and C_ContributionCollector.GetState
    if not collector or not (C_QuestLog and C_QuestLog.IsQuestFlaggedCompleted) then
      add("--", "warfronts", "C_ContributionCollector or the quest log missing: rares there wait for the daily reset")
      return
    end
    local taken = {}
    for mount in pairs(ns.FRONT_RARES) do
      if ns.FrontTaken(mount, ns.GetPlayer().key) then taken[#taken + 1] = tostring(C_MountJournal.GetMountInfoByID(mount) or mount) end
    end
    table.sort(taken)
    add("OK", "warfronts", "Arathi: %s (%s), Darkshore: %s (%s); loot of this cycle taken: %s", tostring(ns.FrontSide(14)), V(collector(11)),
      tostring(ns.FrontSide(62)), V(collector(118)), #taken > 0 and table.concat(taken, ", ") or "none")
  end)

  try("shadowlands", function()
    add(ns.Covenant() and "OK" or "--", "shadowlands", "%s", ns.ShadowlandsInfo())
  end)

  try("tooltips", function()
    local t = TooltipDataProcessor and TooltipDataProcessor.AddTooltipPostCall
    add(t and "OK" or "!!", "tooltips", "TooltipDataProcessor %s", t and "present" or "missing")
  end)

  try("world map", function()
    if not WorldMapFrame then
      add("!!", "world map", "WorldMapFrame missing")
      return
    end
    local nLines, nDots = 0, 0
    if ns.MapRoutesDrawn then
      nLines, nDots = ns.MapRoutesDrawn()
    end
    add("OK", "world map", "routes drawn now: %s lines, %s spots", tostring(nLines or 0), tostring(nDots or 0))
  end)

  try("mapzeroth", function()
    local loaded = C_AddOns and C_AddOns.IsAddOnLoaded and C_AddOns.IsAddOnLoaded("Mapzeroth")
    add(loaded and "OK" or "--", "mapzeroth", "%s", loaded and "loaded" or "not loaded")
  end)

  try("hide", function()
    local text = ns.HiddenText and ns.HiddenText() or ""
    add("OK", "hide", "%s", text ~= "" and text or "nothing hidden")
    add("OK", "mounts collected", "%s", ns.MovesText() and "all but: " .. ns.MovesText() or "all kinds")
  end)

  for event in pairs(ns.refused) do
    add("!!", "event " .. event, "the game does not know it any more")
  end
  for _, event in ipairs(EVENTS) do
    local s = seen[event]
    add(s and "OK" or "--", "event " .. event, "%s", s and string.format("%d times, last %s%s", s.n, Ago(s.t), s.info and " (" .. s.info .. ")" or "")
      or "not seen this session")
  end

  add(C_LFGList and "OK" or "--", ns.L.gr_open, "%s", C_LFGList and "C_LFGList" or "-")
  try(ns.L.gr_guild, function()
    add("OK", ns.L.gr_guild, "%s", ns.Guild and ns.Guild.Current() and "GUILD" or ns.L.gg_off)
  end)
  if ns.BugReport then
    out[#out + 1] = ""
    local ok, text = pcall(ns.BugReport)
    out[#out + 1] = ok and text or ("bug report: " .. tostring(text))
  end
  return table.concat(out, "\n")
end

---------------------------------------------------------------------------
-- /mss perf (3.2.3): из чего складывается время открытия окна
---------------------------------------------------------------------------
-- По умолчанию выключено и ничего не оборачивает. Включено (db.perf) — каждое открытие окна пишет строку в чат и в
-- db.perfLog (последние 20): сколько заняли кадры окна, расчёт списков, строки, остальное и время до следующего кадра —
-- в него попадает то, что игра делает сама: шрифты, текстуры, раскладка.
local parts, wrapped, loginAt

local function Timed(owner, name, label)
  local real = owner[name]
  local function done(from, ...)
    if parts then
      parts[label] = (parts[label] or 0) + debugprofilestop() - from
    end
    return ...
  end
  owner[name] = function(...)
    if not parts then
      return real(...)
    end
    return done(debugprofilestop(), real(...))
  end
end

local function WrapPerf()
  if wrapped or not debugprofilestop then
    return
  end
  wrapped = true
  local UI, S = ns.UI, ns.UI.state
  for _, v in ipairs({ { ns, "GetAllRemaining", "lists" }, { ns, "GetRemaining", "lists" }, { UI, "StartPlan", "plan" },
      { UI, "Refresh", "refresh" }, { UI, "Weekly", "weekly" }, { UI, "Welcome", "welcome" } }) do
    Timed(v[1], v[2], v[3])
  end
  -- StartPlan — первое, что зовёт OnShow: к этому времени окно создано, а строк ещё нет
  local plan, boxes = UI.StartPlan, nil
  UI.StartPlan = function(...)
    if parts and not parts.frames then
      parts.frames = debugprofilestop() - parts.from
    end
    if not boxes and S.listBox and S.charBox then
      boxes = true
      Timed(S.listBox, "SetDataProvider", "rows")
      Timed(S.charBox, "SetDataProvider", "characters")
    end
    return plan(...)
  end
  local toggle = UI.Toggle
  UI.Toggle = function(...)
    local db = ns.GetDB()
    if not db or not db.perf or S.frame and S.frame:IsShown() then
      return toggle(...)
    end
    local first, p = not S.frame and "first" or S.prepared and "first, prepared," or "next", { from = debugprofilestop() }
    parts = p
    toggle(...)
    S.prepared = nil
    local finish = debugprofilestop()
    parts = nil
    C_Timer.After(0, function()
      if not db.perf then   -- выключили в том же кадре
        return
      end
      local function ms(key) return p[key] or 0 end
      local text = string.format("perf: %s open %.0f ms (frames %.0f, lists %.0f, rows %.0f, characters %.0f, other drawing %.0f, plan %.0f, weekly %.0f, welcome %.0f), next frame +%.0f ms, tab %s, %d s after login",
        first, finish - p.from, ms("frames"), ms("lists"), ms("rows"), ms("characters"),
        math.max(0, ms("refresh") - ms("lists") - ms("rows") - ms("characters")), ms("plan"), ms("weekly"), ms("welcome"),
        debugprofilestop() - finish, tostring(db.tab or "left"), time() - (loginAt or time()))
      db.perfLog = type(db.perfLog) == "table" and db.perfLog or {}
      table.insert(db.perfLog, date("%d.%m %H:%M ") .. text)
      while #db.perfLog > 20 do
        table.remove(db.perfLog, 1)
      end
      ns.Print(text)
    end)
  end
  ns.ToggleWindow = UI.Toggle
end

function ns.StartPerf()
  loginAt = time()
  if ns.GetDB().perf then
    WrapPerf()
  end
end

function ns.TogglePerf()
  local db = ns.GetDB()
  db.perf = not db.perf or nil
  if db.perf then
    WrapPerf()
  else
    db.perfLog = nil
  end
  ns.Print("perf: " .. (db.perf and "on - restart the game and open the window" or "off"))
end
