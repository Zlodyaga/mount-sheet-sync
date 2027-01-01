"""The day of a game patch: the addon is still the old one, and the game has dropped something it uses. One lost event or a
refused call must not take the rest of the addon with it (3.3.0; Codex's review).

    python3 test_addon_patch.py
"""
import glob, io, os, re
from addon_env import start, lua_str
from window_helpers import Window

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

LISTENED = """(function()
  local out = {}
  for i, f in ipairs(FRAMES) do for e in pairs(f._events or {}) do out[#out + 1] = e end end
  table.sort(out)
  return table.concat(out, " ")
end)()"""
# the game answers an unknown event with an error, both when it is asked for and when it is given up
NO_EVENT = """
local gone, make = { %s }, CreateFrame
function CreateFrame(...)
  local f = make(...)
  for _, name in ipairs({ "RegisterEvent", "UnregisterEvent" }) do
    local real = f[name]
    f[name] = function(self, e) if gone[e] then error("unknown event " .. e) end return real(self, e) end
  end
  return f
end
"""


def without(*events):
    return NO_EVENT % ", ".join("[%s] = true" % lua_str(e) for e in events)


env = start()
check = env.check
all_events = env.L.eval(LISTENED).split()
names = sorted(set(all_events) - {"ADDON_LOADED"})
check("the addon listens to the game (%d events)" % len(names), len(names) > 18, names)

# ---------------------------------------------------------------- every event gone, a quarter of them at a time
for part in range(4):
    gone = names[part::4]
    try:
        e = start(game=without(*gone))
        left, loaded = e.L.eval(LISTENED).split(), None
    except Exception as error:
        left, loaded = [], str(error).splitlines()[0]
    want = [x for x in all_events if x not in gone]
    check("without %s the addon loads and hears all the others" % ", ".join(gone), left == want, loaded or sorted(set(want) - set(left)))
    if not loaded:
        text = e.ns.SelfCheck()
        check("... and /mss check names what is gone", all("event " + x + ": the game does not know it" in text for x in gone),
              [ln for ln in text.splitlines() if "does not know" in ln])

# the guild exchange asks for its messages later, when the player shares something
e = start(game=without("CHAT_MSG_ADDON"))
e.L.execute("""
IsInGuild = function() return true end
GetGuildInfo = function() return "Гильдия", nil, nil, MOCK.realm end
GetNormalizedRealmName = GetNormalizedRealmName or GetRealmName
C_ChatInfo = C_ChatInfo or {} C_ChatInfo.RegisterAddonMessagePrefix = function() end C_ChatInfo.SendAddonMessage = function() end
OK, WHY = pcall(function()
  MSS_NS.Guild.Sync() MSS_NS.Guild.Save({ true, true, true, false })
  local _, _, state = MSS_NS.Guild.Info()
  ON = state.on
  MSS_NS.Guild.Save(nil)
  OFF = not state.on
end)
""")
check("without CHAT_MSG_ADDON the guild exchange switches on and off without an error", e.L.eval("OK and ON and OFF") is True, e.L.eval("tostring(WHY)"))
check("... and /mss check names the event", "event CHAT_MSG_ADDON: the game does not know it" in e.ns.SelfCheck())

# a row of the window listens to Shift while the mouse is over it
e = start(game=without("MODIFIER_STATE_CHANGED"))
w = Window(e)
w.tab(0)
e.L.execute("""
ROWS, BAD = 0, nil
MSS_NS.UI.state.listBox:ForEachFrame(function(f)
  if f.elem and f.elem.entry and ROWS < 5 then
    local ok, why = pcall(function() f._scripts.OnEnter(f) f._scripts.OnLeave(f) end)
    ROWS, BAD = ROWS + 1, BAD or not ok and tostring(why) or nil
  end
end)
""")
check("without MODIFIER_STATE_CHANGED the tooltips of the rows still open and close", e.L.eval("ROWS") == 5 and e.L.eval("BAD") is None, (e.L.eval("ROWS"), e.L.eval("BAD")))

# every event goes through ns.Listen: whoever asks the game directly breaks on the day the event is gone
direct = []
for path in sorted(glob.glob(os.path.join(ROOT, "*.lua"))):
    for i, line in enumerate(io.open(path, encoding="utf-8").read().splitlines(), 1):
        for event in re.findall(r":(?:Unr|R)egisterEvent\(([^)]*)\)", line.split("--")[0]):
            if event != '"ADDON_LOADED"':   # without this one no addon works at all
                direct.append("%s:%d %s" % (os.path.basename(path), i, event))
check("no event is asked for or given up directly", not direct, direct)

# ---------------------------------------------------------------- calls that fail
def outcome(game, before, expr):
    try:
        return start(game=game, before=before).L.eval(expr)
    except Exception as error:
        return str(error).splitlines()[0]


got = outcome(None, 'MSS_NS.StartMode = function() error("broken") end MSS_NS.StartPerf = function() REACHED = true end', "REACHED")
check("a fault in choosing the mode leaves the rest of the login in place", got is True, got)

got = outcome('function RespondInstanceLock() end local real = hooksecurefunc function hooksecurefunc(a, ...) '
              'if a == "RespondInstanceLock" then error("blocked") end return real(a, ...) end', None, LISTENED)
check("a refused hook of the instance lock leaves the events in place", got.split() == all_events, got)

got = outcome('Enum = Enum or {} Enum.TooltipDataType = { Unit = 2 } TooltipDataProcessor = { AddTooltipPostCall = function() error("blocked") end }',
              None, LISTENED)
check("refused unit tooltips leave the Adventure Guide its lines", got.split() == all_events, got)

env.finish()
