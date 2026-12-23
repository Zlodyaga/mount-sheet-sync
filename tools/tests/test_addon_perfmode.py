"""«Настройки > Быстродействие» (3.2.3): db.speed меняет только показ и темп расчётов, а не то, что записывается.

    python3 test_addon_perfmode.py
"""
from addon_env import start

env = start()
L, check, g = env.L, env.check, env.g
L.execute(r"""
s, db = MSS_NS, MountSheetSyncDB
fight = false
function InCombatLockdown() return fight end
waits = {}
local after = C_Timer.After
C_Timer.After = function(sec, fn) waits[#waits+1] = sec return after(sec, fn) end
function wait_of(fn) waits = {} fn() local w = waits[1] for _ = 1, 5 do RunTimers() end return w end
s.UI.Toggle()
s.ToggleSettings()
for _ = 1, 20 do RunTimers() end
""")
picks = {str(b.speed): b for b in g.MountSheetSyncSettingsFrame.speeds.values()}
ticked = lambda: [k for k, r in sorted(picks.items()) if r.GetChecked(r)]
soon = lambda: L.eval("wait_of(s.UI.RefreshSoon)")
now = lambda: L.eval("wait_of(s.UI.RequestRefresh)")
check("three choices on a page of their own; “Normal” until something is chosen", sorted(picks) == ["full", "light", "normal"]
      and ticked() == ["normal"] and L.eval("db.speed == nil"), (sorted(picks), ticked()))
check("normal: the group list once a second, a new record at once, in combat too", (soon(), now()) == (1, 0) and L.eval("(function() fight=true local w=wait_of(s.UI.RequestRefresh) fight=false return w end)()") == 0)

picks["light"].MockClick(picks["light"])
check("“Save resources”: remembered, the only one ticked", L.eval("db.speed") == "light" and ticked() == ["light"], ticked())
check("…the group list every 3 seconds, a new record at once out of combat", (soon(), now()) == (3, 0), (soon(), now()))
L.execute("fight = true")
check("…in combat the window waits 3 seconds", now() == 3, now())
L.execute("waits = {} for _ = 1, 9 do s.UI.RequestRefresh() end burst = #waits for _ = 1, 5 do RunTimers() end")
check("…nine changes in a row are one redraw", L.eval("burst") == 1, L.eval("burst"))
L.execute("fight = false")

L.execute("fight = true s.UI.RequestRefresh() s.UI.RefreshSoon() fight = false waits = {} DRAWN = 0 local real = s.UI.Refresh s.UI.Refresh = function(...) DRAWN = DRAWN + 1 return real(...) end")
picks["full"].MockClick(picks["full"])
check("a new choice does not wait for what was put off before it: redrawn at once, and once", L.eval("waits[1]") == 0 and
      L.eval("(function() for _ = 1, 9 do RunTimers() end return DRAWN end)()") == 1, (L.eval("waits[1]"), L.eval("DRAWN")))
check("“No limits”: the group list up to 4 times a second", L.eval("db.speed") == "full" and ticked() == ["full"] and soon() == 0.25, soon())
L.execute("fight = true")
check("…and nothing is put off in combat", now() == 0, now())
L.execute("fight = false")

# the plan: the same result, only the number of frames differs
L.execute(r"""
function plan(speed)
  db.speed = speed
  s.UI.SelectTab(6)
  s.UI.StartPlan()
  local frames = 0
  while not s.UI.state.planView and frames < 5000 do RunTimers() frames = frames + 1 end
  local out = {}
  for _, row in ipairs(s.UI.state.planView and s.UI.state.planView.list or {}) do out[#out+1] = tostring(row.text or row.mount or row.kind) end
  return frames, table.concat(out, "|")
end
fl, pl = plan("light") fn, pn = plan(nil) ff, pf = plan("full")
""")
check("the plan is the same at every choice, only spread over more or fewer frames", L.eval("pl == pn and pn == pf and fl >= fn and fn >= ff and s.UI.state.planView ~= nil"),
      (L.eval("fl"), L.eval("fn"), L.eval("ff")))

# what is recorded does not depend on the choice
L.execute(r"""
function kill(speed, id)
  db.speed = speed
  fight = true
  local n = #db.kills
  Fire("ENCOUNTER_END", id, "Boss "..id, 16, 25, 1)
  fight = false
  return #db.kills - n
end
kn, kl, kf = kill(nil, 990001), kill("light", 990002), kill("full", 990003)
""")
check("a kill is recorded the same way at every choice", L.eval("kn == kl and kl == kf"), (L.eval("kn"), L.eval("kl"), L.eval("kf")))
L.execute("db.speed = 'light'")
check("the bug report says what is chosen", "performance setting: light" in str(L.eval("s.BugReport()")))
picks["normal"].MockClick(picks["normal"])
check("back to “Normal”: nothing kept in the saved variables", L.eval("db.speed == nil") and ticked() == ["normal"])
env.finish()
