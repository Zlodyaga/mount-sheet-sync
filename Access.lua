--[[
Mount Sheet Sync — входы, закрытые сюжетом или фазой зоны.

ns.ACCESS[journalInstanceID]: что нужно, чтобы дойти до входа.
  quests  — задания, любое из которых открывает доступ (C_QuestLog.IsQuestFlaggedCompleted);
  inlog   — доступ открыт уже тогда, когда такое задание взято (вход в Ни'алоту — с «Surfacing Threats» в журнале);
  ach     — достижения, любое из которых получено этим персонажем (GetAchievementInfo → wasEarnedByMe);
  account — доступ общий на весь аккаунт: раз увидели его у одного персонажа — помним в MountSheetSyncDB.access
            (и спрашиваем игру C_QuestLog.IsQuestFlaggedCompletedOnAccount, где она это умеет);
  steps   — шаги цепочки по порядку: { quest, faction, name (английское, если игра не знает названия), map, x, y,
            where (ключ L.access_where_<…>) }; первый невыполненный — следующий шаг: задание в журнале — цель на него,
            иначе метка там, где его выдают (map, x, y), иначе слова «где»;
  hint    — ключ подсказки в Locales (access_<hint>); без quests/ach — только подсказка, проверки нет;
  after   — пометка, когда доступ уже открыт (access_<after>: вход в Ни'алоту в другой фазе зоны — Зидорми).
Номера и места — с Wowhead (ноябрь 2026): проверить в игре на персонаже без цепочки (docs/TODO.md).
]]
local _, ns = ...

ns.ACCESS = {
  -- Анторус: «Рука судьбы» (Аргус), каждому персонажу: хотфикс 7.3 сделал общими только задания и вторжения Аргуса,
  -- а телепорт с корабля по-прежнему у каждого свой («на аккаунте» у сборщика — лишь «кто-то на аккаунте сделал»)
  [946] = { quests = { 47221, 47835, 48506, 48507 }, hint = "argus" },
  -- Операция «Мехагон»: на остров пускают после цепочки «The Legend of Mechagon»; достижение «Мехагонская угроза» —
  -- для союзной расы, вход им не закрыт (у сборщика его нет ни у кого) — только пометка
  [1178] = { hint = "mechagon" },
  -- Подгнилье: у Орды вход открывается сюжетом Зандалара, на максимальном уровне — всем
  [1022] = { hint = "underrot" },
  -- Ни'алота: цепочка «Видения Н'Зота» до «Surfacing Threats» (взять его достаточно); потом вход раз в неделю
  -- в Ульдуме или в долине, другую фазу показывает Зидорми
  [1180] = {
    quests = { 56376 }, inlog = true, hint = "nyalotha", after = "nyalotha_phase",
    steps = {
      -- самое начало — путь в Назжатар (8.2): «Отправка флота» у каждой фракции своя (номера и порядок — с Wowhead, цепочки
      -- «Welcome to Nazjatar»: Send the Fleet > A Way Home > Essential Empowerment)
      { quest = 56043, faction = "Alliance", name = "Send the Fleet", where = "fleet" },
      { quest = 56044, faction = "Horde", name = "Send the Fleet", where = "fleet" },
      -- начало цепочки к Залу Сердца (8.2): без него Транслокатор титанов в Силитусе не пускает (проверено в игре 13.11.2026);
      -- приходит от Магни после прибытия в Назжатар — по тексту задания, в игре не проверено
      { quest = 55851, name = "Essential Empowerment", where = "nazjatar" },
      -- выдают в Зале Сердца; туда переносит Транслокатор титанов в Силитусе (объект 289521, точка с Wowhead)
      { quest = 57010, name = "Harnessing the Power", where = "heart", map = 81, x = 0.43, y = 0.445 },
      -- задание начинается с письма «Urgent Missive» на корабле в порту (Warcraft Wiki: Зулдазар 58.5, 62.6 — у Натаноса;
      -- Боралус 68.1, 22.4 — у Сайруса); в игре точки не проверены
      { quest = 58582, faction = "Horde", name = "Return of the Black Prince", where = "missive_horde", map = 862, x = 0.585, y = 0.626 },
      { quest = 58496, faction = "Alliance", name = "An Unwelcome Advisor", where = "missive_alliance", map = 1161, x = 0.681, y = 0.224 },
      { quest = 56376, name = "Surfacing Threats", map = 1527, x = 0.548, y = 0.328 },
    },
  },
  -- Ульдум и долина в фазе нападения Н'Зота: старый вход может быть не виден — Зидорми покажет зону, как была
  [68] = { hint = "uldum_phase" },    -- Вершина Смерча
  [74] = { hint = "uldum_phase" },    -- Трон Четырех Ветров
  [369] = { hint = "vale_phase" },    -- Осада Оргриммара
  -- Тазавеш: цепочка от трактирщицы Та'релы в Орибосе до «The Veiled Market»; точка полёта потом открыта всем персонажам
  [1194] = {
    quests = { 63985 }, account = true, hint = "tazavesh",
    steps = { { quest = 63985, name = "The Veiled Market", where = "tarela" } },
  },
  -- Гробница Предвечных: Древний транслокатор открывает «The Pilgrimage Ends» (4-я глава кампании 9.2, выдаёт старейшина Ара);
  -- с полётами в Зерет Морте («Unlocking the Secrets») можно долететь и без него
  [1195] = {
    quests = { 64844 }, ach = { 15514 }, hint = "sepulcher",
    steps = { { quest = 64844, name = "The Pilgrimage Ends", map = 1970, x = 0.474, y = 0.884 } },
  },
  -- Святилище Господства: сюжетом не закрыто, вход в Утробе (Десмотарон) — только пометка о дороге
  [1193] = { hint = "sanctum" },
  -- Освобождение Нижней Шахты: в зону попадают заданием «When Opportunity Explodes» (Рензик в Дорногале, после кампании Каз Алгара)
  [1296] = {
    quests = { 83137 }, hint = "undermine",
    steps = { { quest = 83137, name = "When Opportunity Explodes", map = 2339, x = 0.422, y = 0.27 } },
  },
  -- Манагорн Омега: без плаща «Reshii Wraps» не пустят; плащ — кампания К'ареша, глава 3, «The Tabiqa»
  [1302] = {
    quests = { 84910 }, hint = "karesh",
    steps = { { quest = 84910, name = "The Tabiqa", map = 2371, x = 0.758, y = 0.342 } },
  },
  -- Амирдрассил: доступ в Изумрудный Сон; «Emerald Welcome» открывает портал в Вальдраккене всем персонажам
  [1207] = {
    quests = { 76318 }, account = true, hint = "dream",
    steps = {
      { quest = 75918, name = "Fire Season", map = 2112, x = 0.502, y = 0.53 },
      { quest = 76317, name = "Call of the Dream", map = 2023, x = 0.186, y = 0.518 },
      { quest = 76318, name = "Emerald Welcome", map = 2023, x = 0.186, y = 0.518 },
    },
  },
}

local function Call(f, ...)
  if not f then
    return nil
  end
  local ok, v = pcall(f, ...)
  return ok and v or nil
end

local function QuestDone(id, account)
  local q = C_QuestLog
  if not q then
    return false
  end
  if Call(q.IsQuestFlaggedCompleted, id) == true then
    return true
  end
  return account and Call(q.IsQuestFlaggedCompletedOnAccount, id) == true or false
end

local function QuestInLog(id)
  local q = C_QuestLog
  return q and (Call(q.IsOnQuest, id) == true or (tonumber(Call(q.GetLogIndexForQuestID, id)) or 0) > 0) or false
end

local function AchievementEarnedHere(id)
  if not GetAchievementInfo then
    return false
  end
  local ok, _, _, _, _, _, _, _, _, _, _, _, _, wasEarnedByMe = pcall(GetAchievementInfo, id)
  return ok and wasEarnedByMe == true
end

-- Название достижения на языке игры (для подсказки): первое из списка, которое игра знает.
local function AchievementName(list)
  for _, id in ipairs(list or {}) do
    local ok, _, name = pcall(GetAchievementInfo or error, id)
    if ok and type(name) == "string" and name ~= "" and not (issecretvalue and issecretvalue(name)) then
      return name
    end
  end
  return nil
end

-- Название задания: у игры (на языке клиента), иначе английское из таблицы.
function ns.QuestTitle(step)
  local title = C_QuestLog and Call(C_QuestLog.GetTitleForQuestID, step.quest)
  if type(title) == "string" and title ~= "" and not (issecretvalue and issecretvalue(title)) then
    return title
  end
  if C_QuestLog and C_QuestLog.RequestLoadQuestByID then
    pcall(C_QuestLog.RequestLoadQuestByID, step.quest)   -- к следующему наведению игра уже знает название
  end
  return step.name or tostring(step.quest)
end

-- Следующий шаг цепочки для фракции этого персонажа: первый невыполненный после последнего выполненного (ранние шаги
-- игра могла и не отметить — пропуск сюжета, старые персонажи; зря назад не отправляем). inLog — задание уже взято.
local function NextStep(a)
  local faction = UnitFactionGroup and Call(UnitFactionGroup, "player")
  local mine, last = {}, 0
  for _, s in ipairs(a.steps or {}) do
    if not s.faction or s.faction == faction then
      mine[#mine + 1] = s
      if QuestInLog(s.quest) then   -- раньше него игра могла ничего не отметить: ведём туда, где игрок сейчас
        last = #mine - 1
      elseif QuestDone(s.quest) then   -- этим персонажем: пройденное другим его цепочку не двигает
        last = #mine
      end
    end
  end
  local s = mine[last + 1]
  if s then
    return s, QuestInLog(s.quest)
  end
  return nil
end

-- Что известно о доступе к входу: nil — ограничений не знаем; иначе { open, hint, step, stepInLog }:
-- open = false — проверка говорит «не пройдено», nil — проверить нечем; step — следующий шаг цепочки.
function ns.AccessCheck(instance)
  instance = tonumber(instance) or 0
  local a = ns.ACCESS[instance]
  if not a then
    return nil
  end
  local db = ns.GetDB and ns.GetDB()
  if db then
    db.access = type(db.access) == "table" and db.access or {}
  end
  local open
  if a.quests or a.ach then
    open = a.account and db and db.access[instance] == true or false
    for _, id in ipairs(a.quests or {}) do
      open = open or QuestDone(id, a.account) or (a.inlog and QuestInLog(id)) or false
    end
    for _, id in ipairs(a.ach or {}) do
      open = open or AchievementEarnedHere(id)
    end
    if open and a.account and db then
      db.access[instance] = true   -- общий на аккаунт: другим персонажам проверять больше не нужно
    end
  end
  -- Never infer another character's quest progress from the active one.
  -- An unfinished quest in the log can be abandoned between visits.
  if db and open ~= nil and not a.account and ns.GetPlayer then
    local key = ns.GetPlayer().key
    db.personalAccess = db.personalAccess or {}
    local known = db.personalAccess[key] or {}
    db.personalAccess[key] = known
    known[instance] = open and (not a.inlog or QuestDone(a.quests[1], false)) or nil
  end
  local L = ns.L or {}
  local text = L["access_" .. a.hint] or ""
  if text:find("%%s") then
    text = string.format(text, AchievementName(a.ach) or "?")
  end
  local result = { open = open, hint = text, after = a.after and L["access_" .. a.after] or nil }
  if open == false then
    result.step, result.stepInLog = NextStep(a)
  end
  return result
end

-- При входе запоминаем общий доступ и подтверждённые личные задания для плана альтов.
function ns.RememberAccess()
  for instance, a in pairs(ns.ACCESS) do
    if a.account or a.quests or a.ach then
      local ok, r = pcall(ns.AccessCheck, instance)
      if ok and r and r.step then
        ns.QuestTitle(r.step)   -- название понадобится по щелчку, а игра отдаёт его не сразу
      end
    end
  end
end

-- 3.2.3: нападения Н'Зота в доле и Ульдуме (фаза Битвы за Азерот). Некоторые маунты бывают только при одном из трёх, а какое
-- идёт, игра показывает рисунком карты зоны: номера рисунков и кому что нужно - из HandyNotes (Visions of N'Zoth), номера
-- заданий - Wowhead (по ним игра даёт название нападения на своём языке). В игре не проверено; рисунок незнаком - молчим.
local ASSAULTS = {
  [1530] = { [3155826] = 57728, [3155832] = 57008, [3155841] = 56064 },   -- рой, могу, Темная Империя
  [1527] = { [3165083] = 56308, [3165092] = 57157, [3165098] = 55350 },   -- акиры, Темная Империя, аматеты
}
-- маунт -> карта и задание нужного нападения
ns.ASSAULT_MOUNTS = {
  [1311] = { 1530, 57008 }, [1297] = { 1530, 57008 }, [1327] = { 1530, 57008 }, [1328] = { 1530, 57008 },
  [1317] = { 1527, 55350 }, [1319] = { 1527, 56308 },
}

-- Их ловят, кормят, успокаивают или фотографируют: слова «может убить» и откат - не про них (карта, Map.lua).
ns.CAUGHT = { [682] = true, [802] = true, [1201] = true, [1258] = true, [1311] = true, [1324] = true, [1329] = true, [1414] = true,
  [1507] = true, [1511] = true, [2749] = true }

--- Что сейчас в зоне рара, для подсказок строки и точки на карте: чья зона фронта или какое идёт нападение Н'Зота; и годится ли это.
function ns.ZoneNote(id)
  if ns.FRONT_RARES[tonumber(id) or 0] then
    return ns.FrontNote(id)
  end
  return ns.AssaultNote(id)
end

--- «Сейчас идёт «Нападение: …»» для подсказки строки и то ли это нападение. nil - маунту нападение не нужно или игра молчит.
function ns.AssaultNote(id)
  local need = ns.ASSAULT_MOUNTS[tonumber(id) or 0]
  local api = C_MapExplorationInfo and C_MapExplorationInfo.GetExploredMapTextures
  if not need or not api then
    return nil
  end
  local ok, list = pcall(api, need[1])
  local first = ok and type(list) == "table" and list[1]
  local file = type(first) == "table" and type(first.fileDataIDs) == "table" and first.fileDataIDs[1]
  if not file or (issecretvalue and issecretvalue(file)) then
    return nil
  end
  local quest = ASSAULTS[need[1]][file]
  if not quest then
    return nil
  end
  local named, title = false, nil
  if C_QuestLog and C_QuestLog.GetTitleForQuestID then
    named, title = pcall(C_QuestLog.GetTitleForQuestID, quest)
  end
  if not named or type(title) ~= "string" or (issecretvalue and issecretvalue(title)) or title == "" then
    title = "?"
    if C_QuestLog and C_QuestLog.RequestLoadQuestByID then
      pcall(C_QuestLog.RequestLoadQuestByID, quest)   -- к следующему наведению игра уже знает название
    end
  end
  local right = quest == need[2]
  return string.format(right and ns.L.assault_right or ns.L.assault_wrong, title), right
end
