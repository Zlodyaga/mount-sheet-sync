"""Mount Sheet Sync 3.3.0: the tick "Track" on "Achievements" - the game itself tracks the achievement in its objective list.

    python3 test_addon_track.py
"""
from addon_env import start
from window_helpers import Window

GAME = """
LIMIT, ANSWERS, EARNED = 10, true, {}
local function count() local n = 0 for _ in pairs(TRACKED) do n = n + 1 end return n end
C_ContentTracking = {
  IsTracking = function(kind, id) return kind == 2 and TRACKED[id] == true end,
  StartTracking = function(kind, id)
    if not ANSWERS then return 0 end
    if count() >= LIMIT then return 1 end
    TRACKED[id] = true
    Fire("CONTENT_TRACKING_UPDATE", 2, id, true)
  end,
  StopTracking = function(kind, id, why) TRACKED[id] = nil STOPPED = why Fire("CONTENT_TRACKING_UPDATE", 2, id, false) end,
}
GetAchievementInfo = function(id) return id, "Достижение " .. id, 10, EARNED[id] == true, 1, 1, 27, "Условие " .. id, 0, 1, "", false, EARNED[id] == true, "", false end
"""
env = start(with_sheet=False, game=GAME)
L, g, ns, check = env.L, env.g, env.ns, env.check
w = Window(env)
L.execute("""
ui, S = MSS_NS.UI, MSS_NS.UI.state
-- the rows on the screen that have a tick: { button =, elem = }
function Ticks()
  local out = {}
  for _, f in ipairs(S.listBox._pool or {}) do
    if f:IsShown() and f.track and f.track:IsShown() then out[#out + 1] = f end
  end
  return out
end
function Press(box) box:SetChecked(not box:GetChecked()) box:GetScript("OnClick")(box, "LeftButton") end
""")
w.tab(1)
rows = [r for r in w.pool(22) if r.elem]
ticks = [r for r in rows if r.track and r.track.IsShown(r.track)]
check("the achievements still to do have a tick, the headings and the earned ones do not", ticks and all(r.elem.track for r in ticks)
      and not any(r.track and r.track.IsShown(r.track) for r in rows if not r.elem.track), (len(rows), len(ticks)))
first = ticks[0]
one = first.elem.track
check("nothing is tracked yet: the tick is empty", not first.track.GetChecked(first.track))
g.Press(first.track)
check("a click: the game tracks it, the tick is there", g.TRACKED[one] is True and first.track.GetChecked(first.track), one)
L.execute("RunTimers()")
again = [r for r in w.pool(22) if r.elem and r.elem.track == one][0]
check("and stays after the list is drawn again", again.track.GetChecked(again.track))
before = env.chat()
g.Press(again.track)
check("another click: it is taken off, by hand", g.TRACKED[one] is None and g.STOPPED == 2 and not again.track.GetChecked(again.track))
check("without a word in the chat", env.chat() == before)

L.execute('TRACKED[%d] = true Fire("CONTENT_TRACKING_UPDATE", 2, %d, true) RunTimers()' % (one, one))
again = [r for r in w.pool(22) if r.elem and r.elem.track == one][0]
check("ticked in the game's own window: the tick is here too", again.track.GetChecked(again.track))
L.execute('TRACKED[%d] = nil Fire("CONTENT_TRACKING_UPDATE", 2, %d, false) RunTimers()' % (one, one))

L.execute("LIMIT = 0")
g.Press(again.track)
check("the game's limit is said, the tick stays empty", "не больше чем за 10 достижениями" in env.chat() and not again.track.GetChecked(again.track), env.chat()[-200:])
L.execute("LIMIT = 10 ANSWERS = false")
g.Press(again.track)
check("a refusal is said too", "не стала следить" in env.chat() and not again.track.GetChecked(again.track), env.chat()[-200:])
L.execute("ANSWERS = true")

L.execute('EARNED[%d] = true Fire("ACHIEVEMENT_EARNED", %d) RunTimers()' % (one, one))
check("earned: the row has no tick any more", not [r for r in w.pool(22) if r.elem and r.elem.track == one])

again = [r for r in w.pool(22) if r.elem and r.elem.track][0]
again.track.GetScript(again.track, "OnEnter")(again.track)
check("the tick has a hint of its own", g.GameTooltip.shown and "списке заданий" in str(g.GameTooltip.lines[2]), g.GameTooltip.lines[2])
again.track.GetScript(again.track, "OnLeave")(again.track)
for i, name in ((0, "Осталось"), (2, "Попытки"), (4, "Выпавшие")):
    w.tab(i)
    L.execute("RunTimers()")
    check("the tick does not stay on the rows of «%s»" % name, not [r for r in w.pool(22) if r.track and r.track.IsShown(r.track)])
env.finish()
