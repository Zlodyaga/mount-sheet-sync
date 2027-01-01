--[[
Mount Sheet Sync — окно: поиск по названию (3.3.0)
==================================================
Поле справа от вкладок, одно на «Осталось», «Все персонажи» и «Попытки»: маунт, босс или место, каждое слово (ns.SearchNames).
Работает поверх «Показать» и кнопок «Попыток», ничего в них не меняет. Ищут чаще всего то, чего в списке не видно, поэтому находятся
и убитые, и снятые с фарма, и те, кому рано: их строки на время поиска раскрыты. Закрыл окно — в следующий раз весь список.
]]

local _, ns = ...
local UI = ns.UI
local S, P = UI.state, UI.private
local L = P.L

local query = ""

--- Что ищут (Norm); nil — ничего, или на экране пример из «?».
function P.Query()
  return query ~= "" and not S.demo and query or nil
end

--- Подходит ли строка списка или её маунт.
function P.Found(item)
  return ns.FoundIn(ns.SearchNames(item), query)
end

--- Список персонажа (ns.GetRemaining) — только из подходящих строк.
function P.FoundList(r)
  local out = setmetatable({}, { __index = r })
  for _, field in ipairs({ "items", "off", "early", "closed", "marked", "skipped" }) do
    local rows = {}
    for _, e in ipairs(r[field] or {}) do
      if P.Found(type(e.item) == "table" and e.item or e) then   -- снятые и отмеченные — сами маунты, остальные — записи о них
        rows[#rows + 1] = e
      end
    end
    out[field] = rows
  end
  return out
end

--- «Найдено: 3» вместо обычной шапки.
function P.FoundHead(n)
  return "|cff8c8c8c" .. string.format(L.search_found, n) .. "|r"
end

--- Не нашлось: маунт не для этих персонажей (lists - их списки) или он на другой вкладке.
function P.NotFound(lists)
  local got = ns.OwnedMounts()
  for _, item in ipairs(lists and ns.CATALOG and ns.CATALOG.items or {}) do
    if not got[item.id] and P.Found(item) then
      local free = false
      for _, r in ipairs(lists) do
        free = free or not ns.OtherSide(item, r.key)
      end
      if not free then   -- ковенант нужен такой-то - так и сказать
        local name = ns.Shown(item, "mount")
        return ns.COVENANT_MOUNTS[item.id] and name .. ": " .. ns.DropRule(item) or string.format(L.search_other, name)
      end
    end
  end
  return string.format(L.search_none, L.tab_drops, L.tab_ach)
end

function UI.CreateSearch()
  local box = P.Skin.SearchBox(S.frame, 220, 24, function(text)
    local now = ns.Norm(text)
    if now ~= query then
      query = now
      if S.listBox then
        S.listBox:ScrollToBegin()
      end
      UI.Refresh()
    end
  end)
  box:SetPoint("BOTTOMRIGHT", S.frame, "TOPRIGHT", -12, -91)
  box:SetMaxLetters(40)
  box:SetScript("OnEnterPressed", box.ClearFocus)
  P.Label(box.hint, "gr_search")
  S.frame:HookScript("OnHide", box.empty)
  box:Hide()
  S.search = box
end
