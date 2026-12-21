"""MSS-05 (3.0.15): the journal moved out of MountSheetSync.lua into Journal.lua. The load order, room under Lua's limit of
200 locals in a file's main chunk, a second ADDON_LOADED (no second Init, no events registered twice) and a second
Journal.Attach (no duplicates, the id index kept).

    python3 test_addon_modules.py
"""
import os, re

import paths
from addon_env import start

env = start()
L, check = env.L, env.check

# ---------------------------------------------------------------- the load order
toc = [ln.strip().replace("\\", "/") for ln in open(os.path.join(paths.ADDON_DIR, "MountSheetSync.toc"), encoding="utf-8")
       if ln.strip() and not ln.startswith("#")]
check("toc: Locales.lua > Journal.lua > MountSheetSync.lua (the core takes ns.Journal when it loads)",
      toc.index("Locales.lua") < toc.index("Journal.lua") < toc.index("MountSheetSync.lua"), toc[:16])

# ---------------------------------------------------------------- locals of the main chunk
def main_locals(path):
    """names declared by «local …» at column 0 (the file's main chunk); «local function f» is one"""
    n = 0
    for line in open(path, encoding="utf-8"):
        m = re.match(r"local\s+function\s+\w+", line)
        if m:
            n += 1
            continue
        m = re.match(r"local\s+([\w\s,]+?)\s*(=|$|--)", line)
        if m:
            n += len([x for x in m.group(1).split(",") if x.strip()])
    return n

counts = {f: main_locals(os.path.join(paths.ADDON_DIR, f)) for f in toc if f.endswith(".lua") and not f.startswith("Libs/")}
worst = max(counts.items(), key=lambda kv: kv[1])
print("main-chunk locals:", sorted(counts.items(), key=lambda kv: -kv[1])[:5])
check("every file has room under Lua's 200 locals (at most 185; the most: %s, %d)" % worst, worst[1] <= 185, worst)
check("MountSheetSync.lua lost the journal's locals (86 in its main chunk before Journal.lua)", counts["MountSheetSync.lua"] < 86,
      counts["MountSheetSync.lua"])

# ---------------------------------------------------------------- a second ADDON_LOADED and a second Attach
L.execute("""
MOCK.inst = { name = "", type = "none", diff = 0, max = 0, id = 0 }
function KillOnce(name)
  local before = #MountSheetSyncDB.kills
  Fire("ENCOUNTER_END", 0, name, 0, 1, 1); RunTimers()
  MOCK.now = MOCK.now + 200
  return #MountSheetSyncDB.kills - before
end
""")
first = L.eval('KillOnce("Босс модулей 1")')
L.execute('Fire("ADDON_LOADED", "MountSheetSync"); RunTimers()')
second = L.eval('KillOnce("Босс модулей 2")')
check("a second ADDON_LOADED does not register the events again: one kill, one record (%d, %d)" % (first, second),
      first == 1 and second == 1, (first, second))
n = L.eval("#MountSheetSyncDB.kills")
again = L.eval("""(function()
  local k = MountSheetSyncDB.kills
  local last = k[#k]
  MSS_NS.Journal.Attach(MountSheetSyncDB)
  local copy = {}
  for key, v in pairs(last) do copy[key] = v end
  return MSS_NS.Journal.Add(copy)
end)()""")
check("Journal.Attach again keeps the journal and its ids: the same record is refused", L.eval("#MountSheetSyncDB.kills") == n
      and again is False, (n, L.eval("#MountSheetSyncDB.kills"), again))

env.finish()
