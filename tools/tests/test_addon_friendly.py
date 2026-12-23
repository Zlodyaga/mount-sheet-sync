"""Mounts that are caught, not killed (3.2.3): they are in the list without the program, nothing counts attempts for them, and
the tooltip of a mount that needs one of N'Zoth's assaults says which one is on now.

    python3 test_addon_friendly.py
"""
from addon_env import start

env = start(with_sheet=False)
L, g, check = env.L, env.g, env.check
ev = L.eval
L.execute(r"""
s = MSS_NS
by = {}
for _, m in ipairs(s.CATALOG.items) do if m.id then by[m.id] = m end end
ids = { 682, 802, 1201, 1258, 1307, 1311, 1324, 1329, 1414, 1507, 1511, 2749 }
missing, tips = {}, 0
for _, id in ipairs(ids) do
  if not by[id] or by[id].group ~= "guaranteed" then missing[#missing + 1] = id end
  for _, lang in ipairs({ "ru", "en", "de", "fr", "es", "pt" }) do if s.FARM_TIPS[lang][id] then tips = tips + 1 end end
end
missing = table.concat(missing, ",")
art, asked = nil, nil
C_MapExplorationInfo = { GetExploredMapTextures = function(map) asked = map return art and { { fileDataIDs = { art } } } or nil end }
C_QuestLog = C_QuestLog or {}
titles = { [57008] = "Нападение: враждебные кланы", [56064] = "Нападение: Темная Империя", [55350] = "Нападение: наступление аматетов" }
C_QuestLog.GetTitleForQuestID = function(q) return titles[q] end
function note(id, file) art = file local text, right = s.AssaultNote(id) return tostring(text) .. "|" .. tostring(right) end
""")
check("the twelve are in the addon's own catalogue, in the group of sure mounts", ev("missing") == "", ev("missing"))
check("...each with a farming tip in six languages", ev("tips") == 72, ev("tips"))
check("the serpent has a pin on the map of the Vale", ev("s.RARE_SPOTS[1311].map") == 1530)
check("the mogu are there: go", "враждебные кланы" in ev("note(1311, 3155832)") and ev("note(1311, 3155832)").endswith("|true"), ev("note(1311, 3155832)"))
check("the Black Empire: named, and no use waiting", "Темная Империя" in ev("note(1311, 3155841)") and ev("note(1311, 3155841)").endswith("|false") and "бесполезно" in ev("note(1311, 3155841)"), ev("note(1311, 3155841)"))
check("a rare of Uldum asks the map of Uldum", ev("note(1317, 3165098)").endswith("|true") and ev("asked") == 1527)
check("an unknown picture, no answer, a mount without an assault: silence", ev("note(1311, 5)..note(1311)..note(265, 3155832)") == "nil|nil" * 3, ev("note(1311, 5)..note(1311)..note(265, 3155832)"))
check("the game has not loaded the name yet: still said", ev("note(1311, 3155826)").endswith("|false"), ev("note(1311, 3155826)"))
L.execute(r"""
lines = {}
GameTooltip.AddLine = function(_, t) lines[#lines + 1] = t end
art = 3155841
s.UI.Toggle() s.UI.SelectTab(1) for i = 1, 5 do RunTimers() end
hit = false
for _, b in ipairs(ALL_REGIONS) do
  local elem = rawget(b, "elem") or rawget(b, "_keys") and rawget(b, "_keys").elem
  if elem and elem.assaultFor == 1311 and b:GetScript("OnEnter") and not hit then b:GetScript("OnEnter")(b) hit = true end
end
said = table.concat(lines, "\n")
""")
check("the row of the serpent on «Remaining» says it", ev("hit") and "Сейчас идёт «Нападение: Темная Империя»" in ev("said"), (ev("hit"), ev("said")[:400]))
env.finish()
