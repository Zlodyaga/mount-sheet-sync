"""3.3.0, a newcomer's first evening (Basics.lua and what uses it): where to begin, raids that need a group, what a drop depends on, a wrong
difficulty at the entrance, "Start" and "Where" lead to the place, the chance and when again."""
import re

from addon_env import start
from window_helpers import plain

env = start(guard=False, with_sheet=False, before="MountSheetSyncDB = nil MountSheetSyncProgram = nil")
L, g, check = env.L, env.g, env.check
L.execute("""
n, ui, S, P = MSS_NS, MSS_NS.UI, MSS_NS.UI.state, MSS_NS.UI.private
n.UsesListWords = function() return true end
HAVE, LEVEL, GROUP = {}, 90, false
C_QuestLog = C_QuestLog or {} C_QuestLog.IsQuestFlaggedCompleted = function() return false end
NAMES = {} for _, m in ipairs(n.CATALOG.items) do if m.id and not NAMES[m.id] then NAMES[m.id] = m.mount end end
C_MountJournal.GetMountInfoByID = function(id) return NAMES[id] or "M" .. id, 1, 1, false, true, 1, false, false, nil, false, HAVE[id] or false, id end
UnitLevel = function() return LEVEL end
GetMaxLevelForPlayerExpansion = function() return 90 end
LE_PARTY_CATEGORY_INSTANCE = 2
IsInGroup = function(kind) return kind == 2 and GROUP end
function settle() for _ = 1, 60 do RunTimers() end end
-- the guide of the game: here a raid's number in it is its map
local j, seen = { encounters = {}, instances = {} }, {}
for _, m in ipairs(n.CATALOG.items) do
  if m.im and not seen[m.im] then seen[m.im] = true j.instances[#j.instances + 1] = { id = m.im, name = n.Shown(m, "place"), map = m.im } end
  if m.je and m.im then j.encounters[#j.encounters + 1] = { j = m.je, i = m.im, id = m.e and m.e[1] } end
end
n.GetDB().journal = j
function have(what)     -- the collection: a list of numbers, "all" or all but one
  HAVE = {}
  for _, m in ipairs(n.CATALOG.items) do
    local id = m.id
    if id and (type(what) == "table" and what[id] or what == "all" or type(what) == "number" and what ~= id) then HAVE[id] = true end
  end
  local ids = {} for id in pairs(HAVE) do ids[#ids + 1] = id end
  n.GetDB().collection = { ids = ids, time = time() }
end
function fresh() n.rev = n.rev + 1 n.BuildStandalone() n.OnChange() settle() end
fresh()
function item(id, kind) for _, m in ipairs(n.CATALOG.items) do if m.id == id and (not kind or m.kind == kind) then return m end end end
""")

# --- what is known about the raids of the catalog
alone = L.eval("""(function() local out, seen = {}, {}
for _, list in ipairs({ n.CATALOG.items, n.CATALOG.mounts }) do for _, m in ipairs(list) do
  if m.kind == "raid" and m.src ~= "reward" and not n.NeedsGroup(m) and not n.RunGuess(m) and not seen[m.id] then seen[m.id] = true out[#out + 1] = m.place end end end
table.sort(out) return table.concat(out, ", ") end)()""")
check("every raid is either done with a group or has an estimate for one player; without both only what is not a run to a boss", set(alone.split(", ")) == {"Vault of Archavon", "Temple of Ahn'Qiraj", "Sporefall"}, alone)
check("a raid with an estimate for one is not among those that need a group", L.eval("(function() for _, m in ipairs(n.CATALOG.items) do if n.NeedsGroup(m) and n.RunGuess(m) then return m.place end end end)()") is None)
bad = {}
for lang in ("ruRU", "enUS", "deDE", "frFR", "esES", "ptBR"):
    L.execute("n.SetLanguage('%s') settle()" % lang)
    said = str(L.eval("""(function() local out, seen = {}, {} for _, m in ipairs(n.CATALOG.items) do local d = tostring(m.diff or "")
      if m.src ~= "reward" and d ~= "" and not seen[d] then seen[d] = true out[#out + 1] = d .. " = " .. n.DiffText(d) end end return table.concat(out, "\\n") end)()"""))
    for line in said.split("\n"):
        was, now = line.split(" = ")
        if was in ("Any difficulty", "Any / raid-specific", "Любая"):
            continue        # said by not saying anything
        if now == was and lang != "enUS" or "%" in now or lang == "ruRU" and re.search("[A-Za-z]", now):
            bad.setdefault(lang, []).append(line)
    rules = str(L.eval("""(function() local out = {} for _, m in ipairs(n.CATALOG.items) do local r = n.DropRule(m) if r then out[#out + 1] = r end end return #out .. ": " .. table.concat(out, " ") end)()"""))
    if "%s" in rules or "%%" in rules or "nil" in rules or not rules.startswith("15:"):
        bad.setdefault(lang, []).append(rules)
check("difficulties and conditions are in the language of the addon, in all six", not bad, bad)
L.execute("n.SetLanguage('ruRU') settle()")
check("...a row without a text: by the numbers of the game; without them nothing is claimed", L.eval("n.DiffOf({ id = 1, kind = 'raid', d = { 2, 6, 15 } })") == "героическая" and L.eval("n.DiffOf({ id = 1, kind = 'raid' })") is None)
check("«Heroic 25», «10/25», the drakes in words", [str(L.eval("n.DiffText('%s')" % d)) for d in ("Heroic 25", "10/25", "Normal 10, 3 drakes up", "Normal/Heroic", "Мой текст")]
      == ["героическая, 25 игроков", "10 или 25 игроков", "10 игроков", "обычная / героическая", "Мой текст"])

# --- the first window
def target():
    return str(L.eval("(function() local r = n.FirstTarget() return r and tostring(r[1].mount) .. ' ' .. #r or 'none' end)()"))
chain = [target()]
for have in ("[250]=true,[253]=true", "[250]=true,[253]=true,[349]=true"):
    L.execute("have({%s}) fresh()" % have)
    chain.append(target())
L.execute("n.AddManual('Малигос') fresh()")
chain.append(target())
check("where to begin: Sartharion, whose mount always drops; collected - Onyxia; collected - Malygos; killed this week - Attumen", chain == ["Черный дракон 1", "Дракон Ониксии 1", "Лазурный дракон 2", "Огненный боевой конь 1"], chain)
L.execute("have({[253]=true}) fresh()")
check("...one of the two drakes is missing: only it is named", target() == "Сумеречный дракон 1", target())
L.execute("have('all') fresh()")
check("...everything collected: no boss is named", target() == "none", target())

def hello(setup):
    L.execute(setup + " fresh() n.GetDB().newcomer = true if not (S.frame and S.frame:IsShown()) then ui.Toggle() end ui.Welcome() settle()")
    return plain(L.eval("S.welcome.body:GetText()"))
def red():
    return [str(x) for x in L.eval("""(function() local out = {} for _, b in ipairs({ S.welcome.go, S.welcome.show, S.welcome.ok }) do if b:IsShown() and rawget(b, "quiet") == false then out[#out + 1] = b:GetText() end end return out end)()""").values()]
L.execute("n.GetDB().kills = {}")
first = hello("have({})")
check("the first window: where, whom, that it always drops and on what condition; one size of the raid - a week it is one of them", "Сумеречный дракон" not in first and all(x in first for x in ("Обсидиановое святилище", "Сартарион", "Черный дракон (10 игроков)", "всегда, если не трогать", "«План»")) and "%" not in first.replace("1%", ""), first)
check("...one red button: the way there", red() == ["Показать путь"], red())
L.execute("""
WAY = nil route = P.ShowRoute P.ShowRoute = function(e) WAY = e end
S.welcome.go:GetScript("OnClick")(S.welcome.go) settle()
""")
check("...it shows the way and leaves the screen; the window does not come back", L.eval("WAY ~= nil and WAY.instance == 615 and not S.frame:IsShown() and not S.welcome:IsShown() and n.GetDB().newcomer == nil"))
half = hello("have({[253]=true})")
check("...only one drake is missing: the size of the raid is named", "Сумеречный дракон (25 игроков)" in half and "Черный дракон" not in half, half)
second = hello("have({[250]=true,[253]=true})")
check("...without the drakes: a short raid, the mount may drop - not «always»", "Логово Ониксии" in second and "может выпасть Дракон Ониксии" in second and "всегда" not in second, second)
third = hello("have(304)")
check("...nothing easy left: the plan knows", "подскажет вкладка «План»" in third and red() == ["Открыть «План»"], (third, red()))
L.execute("S.welcome.go:GetScript('OnClick')(S.welcome.go) settle()")
check("...and the button opens it", L.eval("P.TAB_KEYS[S.frame.selectedTab]") == "plan" and L.eval("S.frame:IsShown()"))
low = hello("have({}) LEVEL = 34")
check("...a low character is not sent to raids alone", "34-го уровня" in low and "Сартарион" not in low and red() == ["Показать по шагам"] and not L.eval("S.welcome.go:IsShown()"), (low, red()))
mid = hello("LEVEL = 41")
check("...from the level the raid is for it is", "Сартарион" in mid and red() == ["Показать путь"], (mid, red()))
L.execute("S.welcome:Hide() LEVEL = 82 fresh()")
check("...ten levels below the highest one are fine", L.eval("n.TooLow()") is None)
bad = {}
for lang in ("ruRU", "enUS", "deDE", "frFR", "esES", "ptBR"):
    L.execute("n.SetLanguage('%s') LEVEL = 90" % lang)
    texts = [hello("have({})"), hello("have({[250]=true,[253]=true})"), hello("LEVEL = 20")]
    L.execute("LEVEL = 90")
    if any("%s" in t or "nil" in t or len(t) > 720 for t in texts) or len(set(texts)) != 3:
        bad[lang] = texts
check("...in six languages", not bad, bad)
L.execute("n.SetLanguage('ruRU') S.welcome:Hide() have({}) fresh()")

# --- at the entrance
L.execute("""
for i = #CHAT, 1, -1 do CHAT[i] = nil end
function Enter(map, diff) for i = #CHAT, 1, -1 do CHAT[i] = nil end MOCK.inst = { name = "x", type = "raid", diff = diff, max = 25, id = map } Fire("PLAYER_ENTERING_WORLD") settle() local out = {} for i, x in ipairs(CHAT) do out[i] = tostring(x) end return table.concat(out, "\\n") end
function Leave(wait) MOCK.inst = { name = "Даларан", type = "none", diff = 0, max = 0, id = 1 } Fire("ZONE_CHANGED_NEW_AREA") Advance(wait or 700) end
""")
def enter(im, diff, wait=700):
    text = plain(L.eval("Enter(%d, %d)" % (im, diff)))
    L.eval("(function() Leave(%d) end)()" % wait)
    return text
icc = enter(631, 3)
check("Icecrown Citadel for 10 on normal: a wrong difficulty, which one is needed and how to change it", "Не та сложность: сейчас обычная, 10 игроков" in icc and "Непобедимый (Король-лич) - героическая, 25 игроков" in icc
      and "по своему портрету" in icc and "Здесь маунт" not in icc, icc)
a, b, c = enter(631, 3, 30), enter(631, 6, 30), enter(631, 6, 30)
check("...changed and back at once: the mount is named; the same once more: silence", "Не та" in a and "Здесь маунт: Непобедимый" in b and "Не та" not in b and c == "", (a, b, c))
kara = enter(1651, 2)
check("Return to Karazhan on heroic: both mounts are named, mythic", kara.count("эпохальная") >= 2 and "Не та сложность: сейчас героическая" in kara and "Пылающий угольный змей" in kara, kara)
kara = enter(1651, 23)
check("...on mythic: Nightbane's condition", "Здесь маунт" in kara and "Важно: Ночная Погибель появится, если собрать на время 5 кристаллов, разбросанных по подземелью, и за 5 минут дойти до духа Медива на террасе." in kara and "Не та" not in kara, kara)
soul = enter(967, 3)
once = "Сохранение здесь одно на все сложности: каждого босса убивают раз в неделю."
check("Dragon Soul on normal: what is here, then quietly what heroic has besides, and that it is the one or the other", "Здесь маунт" in soul and "На другой сложности ещё: Служанка Хранительницы жизни" in soul and "Не та сложность" not in soul and soul.count(once) == 1, soul)
os10 = enter(615, 3)
check("the Obsidian Sanctum: the mount that always drops, the condition once, the other size", "Черный дракон (Сартарион) - падает всегда" in os10 and os10.count("Важно: Не трогай трёх драконов") == 1 and "ещё: Сумеречный дракон (Сартарион) - 25 игроков" in os10 and once in os10, os10)
L.execute("GetNumSavedInstances = function() return 1 end GetSavedInstanceInfo = function() return 'x', 1, 86400, 4, true, false, 0, true, 25, '', 12, 5, false, 631 end")
back = enter(631, 4)
L.execute("GetNumSavedInstances, GetSavedInstanceInfo = nil, nil")
fresh_icc = enter(631, 4)
check("Icecrown on normal with bosses dead on it: how to change it, and that the game may bring back here", "Не та сложность" in back and "Здесь уже есть сохранение: обычная, 25 игроков." in back and "Не та сложность" in fresh_icc
      and "Смени до первого босса: сохранение здесь одно на неделю." in fresh_icc and "уже есть" not in fresh_icc and "до первого босса" not in back, (back, fresh_icc))
check("...the difficulty not known: no promise of both drakes", L.eval("n.EnterNoteText(615, nil)") is None, L.eval("n.EnterNoteText(615, nil)"))
L.execute("MOCK.inst = { name = 'x', type = 'raid', diff = 0, max = 25, id = 615 } Fire('PLAYER_ENTERING_WORLD') for _ = 1, 8 do Advance(3) settle() end")
late = plain(L.eval("Enter(615, 3)"))
L.execute("Leave(700)")
check("...once it is known, it is said after all", "Черный дракон (Сартарион) - падает всегда" in late, late)
za, za1 = enter(568, 2), enter(568, 1)
check("Zul'Aman: the bear always drops, with the condition; on normal the difficulty is said", "(Мешок Каши) - падает всегда" in za and "Важно: Ударь в гонг и убей четырёх боссов-зверей, пока идёт время" in za and "Аманийский боевой медведь" in za1 and "героическая" in za1, (za, za1))
uld = enter(603, 14)
check("Ulduar: the Keepers", "Голова Мимирона" in uld and "Важно: Не принимай помощь хранителей" in uld, uld)
L.execute("n.GetDB().standalone.attempts = n.GetDB().standalone.attempts or {} old = n.GetAttemptsList n.GetAttemptsList = function() local out = {} for i, m in ipairs(old()) do out[i] = setmetatable({ n = m.id == 304 and 5 or m.n }, { __index = m }) end return out end")
uld = enter(603, 14)
check("...after five attempts it is known", "Голова Мимирона" in uld and "Важно" not in uld, uld)
L.execute("n.GetAttemptsList = old")
check("a raid done with a group: its difficulty is the group's business", enter(2657, 15).count("Не та") == 0)
L.execute("GROUP = true")
check("...nor is a dungeon from the finder", "Не та" not in enter(556, 1))
L.execute("GROUP = false")
check("...the same dungeon alone on normal: heroic is needed", "Повелитель воронов (Анзу) - героическая" in enter(556, 1))
check("Raid Finder, Timewalking, a keystone: not chosen at the portrait", all("Не та" not in enter(im, d) for im, d in ((967, 17), (556, 24), (1651, 8))))
L.execute("n.GetDB().enterNote = false")
check("switched off in the settings: nothing of it", enter(631, 3) == "")
L.execute("n.GetDB().enterNote = nil")

# --- raids that need a group: a section of their own
L.execute("have({}) fresh()")
sections, name = {}, None
for e in L.eval("P.RemainingView(n.GetRemaining(), true).list").values():
    if e.group:
        name = plain(e.text)
        sections[name] = []
    elif e["values"]:
        sections[name].append(plain(e["values"].place))
party = sections.get("Рейды, где нужна группа", [])
check("«Remaining»: raids that need a group stand after the old ones", list(sections)[:2] == ["Рейды", "Рейды, где нужна группа"] and len(party) == 8 and "Неруб'арский дворец" in party
      and not set(party) & set(sections["Рейды"]) and "Хранилище Аркавона" in sections["Рейды"], (list(sections), party))
L.execute("own = setmetatable({}, { __index = function(_, k) if k == 'im' then return nil end return item(2219)[k] end })")
check("...also a row of the player's own table without the map of the raid", L.eval("n.GroupOf(own)") == "party" and L.eval("n.GroupOf(item(349))") == "raid")
L.execute("n.GetDB().drops = { ['2223'] = { n = 4, time = time() - 100, char = 'Эйра' } }")
check("...a mount that has dropped there stands under «Raids»", L.eval("(function() for _, d in ipairs(n.GetDrops()) do if d.id == 2223 then return d.group end end end)()") == "raid")
L.execute("n.GetDB().drops = nil")

# --- tooltips: the chance, how often, the condition
def tip(mid, kind=None):
    L.execute("""LINES = {} local add, set = GameTooltip.AddLine, GameTooltip.SetText
      GameTooltip.AddLine = function(self, t, ...) LINES[#LINES + 1] = tostring(t) return add(self, t, ...) end GameTooltip.SetText = function(self, t, ...) LINES = { tostring(t) } return set(self, t, ...) end
      local view = P.RemainingView(n.GetRemaining(), true).list
      for _, e in ipairs(view) do if e.values and e.mountID == %d and (not %s or e.instance) then ROW = e end end
      BTN = BTN or CreateFrame("Button", nil, S.listBox) P.InitRow(BTN, ROW) BTN:GetScript("OnEnter")(BTN)
      GameTooltip.AddLine, GameTooltip.SetText = add, set""" % (mid, "true" if kind else "false"))
    return [plain(x) for x in L.eval("LINES").values()]
ony, anzu, lich, yogg, sart, sep = tip(349), tip(185), tip(363), tip(304), tip(253), tip(1500)
check("a row's tooltip: the chance of one try and how often", "Шанс: 1% за попытку. Раз в неделю на персонажа." in ony and any("Раз в день на персонажа." in x for x in anzu) and any("на каждой сложности" in x for x in sep), (ony, anzu, sep))
check("...the difficulty in words", "Король-лич (героическая, 25 игроков)" in lich, lich)
check("...the condition; where the tip says the same it is not said twice", any("хранителей" in x for x in yogg) and sum("драконов" in x for x in sart) == 1 and "Падает всегда, если выполнить условие." in sart, (yogg, sart))
rows = {plain(e["values"].mount): e.ruleTip for e in L.eval("P.RemainingView(n.GetRemaining(), true).list").values() if e["values"]}
check("the two drakes of Sartharion on Remaining: the tip says that it is the one or the other, other rows do not", all(once in str(rows.get(x)) for x in ("Черный дракон", "Сумеречный дракон"))
      and sum(once in str(t) for t in rows.values()) == 2, [(k, str(t)[:60]) for k, t in rows.items() if once in str(t)])
check("...and an orange mark before the name (test_addon_killed_line.py): there is one", bool(rows["Голова Мимирона"]) and bool(rows["Черный дракон"]) and rows["Дракон Ониксии"] is None, (rows["Голова Мимирона"], rows["Дракон Ониксии"]))
L.execute("n.AddManual('Ониксия') fresh()")
check("a killed boss: when again", any(x.startswith("Этим персонажем снова - через") for x in tip(349)), tip(349))

# --- «Where» leads there
L.execute("""
C_Map = C_Map or setmetatable({}, { __index = function() return function() end end })
function said() local out = {} for i, x in ipairs(CHAT) do out[i] = tostring(x) end for i = #CHAT, 1, -1 do CHAT[i] = nil end return table.concat(out, "\\n") end
said()
view = P.RemainingView(n.GetRemaining(), true).list
for _, e in ipairs(view) do if e.values and e.mountID == 246 then ROW = e end end
P.InitRow(BTN, ROW)
col = {} local used = 0 for _, c in ipairs(ROW.cols) do if c.key ~= "icon" then used = used + 1 end col[c.key] = { x = c.x, i = used } end
cursor = GetCursorPosition
function at(key) GetCursorPosition = function() return ((BTN:GetLeft() or 0) + col[key].x + 3) * BTN:GetEffectiveScale(), 0 end end
at("place") BTN:GetScript("OnEnter")(BTN) lit = BTN.cells[col.place.i]:GetText()
BTN:GetScript("OnClick")(BTN, "LeftButton")
BTN:GetScript("OnLeave")(BTN) dark = BTN.cells[col.place.i]:GetText()
way = said() at("mount") BTN:GetScript("OnClick")(BTN, "LeftButton") other = said()
GetCursorPosition = cursor
""")
check("a click on the place shows the way, a click on the mount does not", "Око Вечности" in str(L.eval("way")) and "Око Вечности" not in str(L.eval("other")), (L.eval("way"), L.eval("other")))
check("...and the place lights up under the mouse", str(L.eval("lit")).startswith("|cffffd24aОко Вечности") and str(L.eval("dark")) == "|cff8c8c8cОко Вечности|r", (L.eval("lit"), L.eval("dark")))

# --- «Start» leads too
L.execute("""
if not S.frame:IsShown() then ui.Toggle() end
n.GetDB().plan = { min = 60 } ui.SelectTab(6) settle() settle() WAY = nil
for _, e in ipairs(S.planView.list) do if e.plan and e.stop and not e.out then FIRST = FIRST or e end end
S.planGo:GetScript("OnClick")(S.planGo) settle()
""")
check("a newcomer's plan begins with a mount that always drops", L.eval("FIRST.instance") in (568, 615) and plain(L.eval("FIRST['values'].chance")) == "100%" and L.eval("FIRST.ruleTip") is not None, plain(L.eval("FIRST['values'].boss")))
L.execute("""
function sanctum() local out = {} for _, e in ipairs(S.planView.list) do if e.plan and e.stop and not e.out and e.instance == 615 then out[#out + 1] = e end end return out end
function os() local t = sanctum() return #t .. " " .. tostring(t[1] and t[1].stop.size) .. " " .. (t[1] and table.concat(t[1].tip, " / ") or "") end
function mark(what, size, on) ui.PlanMark(what, KEYS[size], on) settle() settle() end
KEYS = {} for _, e in ipairs(sanctum()) do KEYS[e.stop.size] = e.stop.key KEYS[e.stop.either.size] = e.stop.either.key end
""")
either = plain(L.eval("os()"))
check("...Sartharion once, not twice: 10 and 25 share the lockout; the tip names the other drake", either.startswith("1 10 ") and "Или 25 игроков: Сумеречный дракон. Сохранение одно на оба, за неделю - что-то одно. Нужен он - пропусти этот (правый щелчок)." in either, either)
L.execute("mark('pin', 25, true)")
check("...the other one pinned: that one is planned", plain(L.eval("os()")).startswith("1 25 ") and "Или 10 игроков: Черный дракон" in plain(L.eval("os()")), L.eval("os()"))
L.execute("mark('pin', 10, true)")
check("...both pinned: one of them, and of the other it is not said that everything there is dead or collected", plain(L.eval("os()")).startswith("1 10 ")
      and L.eval("(function() for _, e in ipairs(S.planView.parts.out) do if type(e.stop) == 'table' and (e.stop.key == KEYS[10] or e.stop.key == KEYS[25]) then return false end end return true end)()") is True, L.eval("os()"))
L.execute("mark('pin', 10, false) mark('pin', 25, false) mark('skip', 10, true)")
check("...the first one skipped for today: the other takes its place, and the skipped one can be taken back", plain(L.eval("os()")).startswith("1 25 ") and "Или" not in plain(L.eval("os()"))
      and L.eval("n.GetDB().plan.skip[KEYS[10]] ~= nil"), L.eval("os()"))
L.execute("mark('skip', 10, false)")
check("...taken back: as before", plain(L.eval("os()")) == either, L.eval("os()"))
check("«Start» shows the way to the first place and starts the clock", L.eval("WAY ~= nil and WAY.instance == FIRST.instance and n.GetDB().plan.finish ~= nil"))
L.execute("WAY = nil S.planGo:GetScript('OnClick')(S.planGo) settle()")
check("...«Stop» leads nowhere", L.eval("WAY == nil and n.GetDB().plan.finish == nil"))
L.execute("""
for i = #CHAT, 1, -1 do CHAT[i] = nil end
for _, e in ipairs(S.planView.list) do if e.stop then e.stop.current = false e.stop.name = "Каэлия" end end
S.planGo:GetScript("OnClick")(S.planGo)
""")
check("...another character goes first: whom to log in on", L.eval("WAY == nil") and "Начинает Каэлия" in env.chat(), env.chat()[-300:])
L.execute("n.GetDB().plan.finish = nil P.ShowRoute = route")

# --- after a kill: when again, while one is new
L.execute("""
function Kill(enc, name, diff, kind) for i = #CHAT, 1, -1 do CHAT[i] = nil end Advance(100)
  MOCK.inst = { name = "x", type = kind or "raid", diff = diff, max = 25, id = 249 } Fire("ENCOUNTER_END", enc, name, diff, 25, 1) settle()
  local out = {} for i, x in ipairs(CHAT) do out[i] = tostring(x) end return table.concat(out, "\\n") end
n.GetDB().kills = {} have({}) fresh()
C_DateAndTime.GetSecondsUntilDailyReset = function() return 5 * 3600 end
""")
weekly = plain(L.eval("Kill(item(349).e[1], 'Ониксия', 4)"))
daily = plain(L.eval("Kill(item(185).e[1], 'Анзу', 2, 'party')"))
check("the first kills: when this character can try again, and that another one can now", "Дракон Ониксии мог выпасть" in weekly and "Этим персонажем снова - через" in weekly and "Другим можно уже сейчас" in weekly and "Этим персонажем снова" in daily, (weekly, daily))
sep = plain(L.eval("Kill(item(1500).e[1], 'Девятка', 14)"))
check("...separate saves: another difficulty is open now, nothing is said", "мог выпасть" in sep and "снова" not in sep, sep)
L.execute("n.GetDB().hideKinds = { raid = true } fresh()")
check("...also with the raids hidden", L.eval("n.NextTryAfter((function() for _, m in ipairs(MountSheetSyncSheet.mounts) do if m.id == 1500 then return m end end end)())") is None)
L.execute("n.GetDB().hideKinds = nil fresh()")
L.execute("for i = 1, 10 do table.insert(n.GetDB().kills, 1, { id = 'old' .. i, kind = 'raid', boss = 'Старый', time = time() - 86400 * 40, charKey = 'x', char = 'x' }) end")
later = plain(L.eval("Kill(item(425).e[1], 'Алисразор', 14)"))
check("...later it is known", "мог выпасть" in later and "снова" not in later, later)
check("no errors on the way", L.eval("n.lastError == nil"), L.eval("n.lastError and n.lastError.text"))
env.finish()
