"""A «monkey»: thousands of random clicks, hovers, typed texts and game events over every tab, with and without the program.
Any Lua error of the addon is a failure; the last steps before it are printed. The seed is fixed, so a failure repeats.

    python3 test_addon_monkey.py [seed] [steps]
"""
import os
import sys
from addon_env import start

HERE = os.path.dirname(os.path.abspath(__file__))
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
steps = int(sys.argv[2]) if len(sys.argv) > 2 else 2500
checks = []

for mode in ("program", "local"):
    env = start(guard=False)
    env.checks = checks   # one count for both modes
    L, check = env.L, env.check
    L.execute(open(os.path.join(HERE, "selftest_widgets.lua"), encoding="utf-8").read())
    L.globals().SEED, L.globals().STEPS, L.globals().MODE = seed, steps, mode
    L.execute(r"""
math.randomseed(SEED)
local ns = MSS_NS
if MODE == "local" then ns.GetDB().mode = "local" ns.StartMode() end
GetNormalizedRealmName = function() return "Fjord" end
IsInGuild = function() return true end
GetGuildInfo = function() return "Гильдия", "x", 1, nil end
GetNumGuildMembers = function() return 3 end
GetGuildRosterInfo = function(i) return ({ "Аня-Fjord", "Боб-Fjord", "Эйра-Fjord" })[i], nil, nil, 90, nil, nil, nil, nil, i ~= 2, nil, "MAGE" end
C_ChatInfo = { RegisterAddonMessagePrefix = function() return 0 end, SendAddonMessage = function() return 0 end, SendChatMessage = function() end }
C_Map = C_Map or setmetatable({}, { __index = function() return function() end end })
C_LFGList = C_LFGList or setmetatable({}, { __index = function() return function() end end })
errors, count = {}, 0
local trail = {}
local function try(what, fn, ...)
  trail[#trail + 1] = what
  if #trail > 8 then table.remove(trail, 1) end
  local args, n, before = { ... }, select("#", ...), ns.lastError
  local ok, err = pcall(function() fn(unpack(args, 1, n)) end)
  if ok and ns.lastError ~= before and ns.lastError then ok, err = false, "caught by the addon: " .. tostring(ns.lastError.text) end
  if not ok and not errors[tostring(err)] then errors[tostring(err)], count = table.concat(trail, " > "), count + 1 end
end
local function visible(r) while r do if not r._shown then return false end r = r._parent end return true end
local down = {}
for _, m in ipairs({ "IsControlKeyDown", "IsShiftKeyDown", "IsAltKeyDown" }) do _G[m] = function() return down[m] end end
local events = {
  function() Fire("GUILD_ROSTER_UPDATE") end,
  function() Fire("CHAT_MSG_ADDON", "MSSGroup1", "1:S:363,69:363,69:3000:1,2:1:", "GUILD", "Аня-Fjord") end,
  function() Fire("CHAT_MSG_ADDON", "MSSGroup1", "1:D", "GUILD", "Аня-Fjord") end,
  function() Fire("CHAT_MSG_ADDON", SECRET, SECRET, SECRET, SECRET) end,
  function() Fire("UPDATE_INSTANCE_INFO") end,
  function() Fire("PLAYER_ENTERING_WORLD") end,
  function() Fire("ZONE_CHANGED_NEW_AREA") end,
  function() Fire("BAG_UPDATE_DELAYED") end,
  function() Fire("ENCOUNTER_END", 2537, "Тюремщик", 16, 20, 1) end,
  function() Fire("ENCOUNTER_END", SECRET, SECRET, SECRET, SECRET, SECRET) end,
  function() Fire("CURRENCY_DISPLAY_UPDATE", SECRET, 1, SECRET) end,
  function() Fire("NEW_MOUNT_ADDED", 1587) end,
  function() Advance(math.random(1, 4000)) end,
  function() Advance(86400 * math.random(1, 8)) if MOCK.untilReset <= 0 then MOCK.untilReset = MOCK.untilReset % 604800 + 1 end end,
  function() ns.UI.Toggle() end,
}
local texts = { "", "a", "Король", "%", "[[", "-5", "999999999", "12" }
ns.UI.Toggle()
local function step(n)
  for _, m in ipairs({ "IsControlKeyDown", "IsShiftKeyDown", "IsAltKeyDown" }) do down[m] = math.random(6) == 1 end
  local x = math.random(100)
  if x <= 8 then
    local i = math.random(#events)
    try("event " .. i, events[i])
  elseif x <= 16 then
    local t = math.random(7)
    try("tab " .. t, ns.UI.SelectTab, t)
  else
    local list = {}
    for _, f in ipairs(FRAMES) do if next(f._scripts) and f ~= UIParent and visible(f) then list[#list + 1] = f end end
    local f = list[math.random(#list)]
    if f then
      local s, label = f._scripts, tostring(f._type) .. " " .. tostring(f._text or f._name or "")
      if x <= 70 and s.OnClick then try("click " .. label, s.OnClick, f, math.random(3) == 1 and "RightButton" or "LeftButton")
      elseif s.OnEnter and x <= 85 then
        try("enter " .. label, s.OnEnter, f)
        if s.OnLeave then try("leave " .. label, s.OnLeave, f) end
      elseif s.OnTextChanged then
        f._text = texts[math.random(#texts)]
        try("text " .. label, s.OnTextChanged, f, true)
        if s.OnEnterPressed then try("Enter", s.OnEnterPressed, f) end
      end
    end
  end
  local menu = table.remove(MENUS)
  while menu do   -- an open menu: one entry or none
    local e = menu.items and menu.items[math.random(math.max(1, #menu.items))]
    if e and e.cb and math.random(2) == 1 then try("menu " .. e.text, e.cb) end
    if e and e.on then try("menu state " .. e.text, e.on) end
    menu = e and e.items and #e.items > 0 and e or nil
  end
  if n % 3 == 0 then try("timers", RunTimers) end
  if not ns.UI.state.frame:IsShown() and math.random(4) == 1 then try("open", ns.UI.Toggle) end
end
for n = 1, STEPS do step(n) end
function more() half = #ALL_REGIONS for n = 1, STEPS do step(n) end end
more()
""")
    errors = L.globals().errors
    found = ["%s\n        after: %s" % (k, v) for k, v in errors.items()]
    check("%s: %d random steps without an error" % (mode, 2 * steps), not found, "\n     ".join(found[:6]))
    grown, half = L.eval("#ALL_REGIONS"), L.eval("half")
    if grown >= half * 1.35:     # a list that was first filled in the second half, or a leak? A leak goes on growing
        L.execute("more()")
        grown, half = L.eval("#ALL_REGIONS"), L.eval("half")
    check("%s: the window does not keep creating widgets" % mode, grown < half * 1.35, (half, grown))
env.finish()
