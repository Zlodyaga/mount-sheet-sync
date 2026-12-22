"""What the addon calls exists in the game and is called the way the game wants it.

The answers come from the game itself: tools/tests/wow_api.json is taken by tools/catalog/wow_api.py from the description
Blizzard ships with the client. A new game function in the addon -> run that script with --write.

    python3 test_addon_api.py
"""
import os
import sys
import paths
sys.path.insert(0, os.path.join(paths.ROOT, "tools", "catalog"))
from addon_env import start  # noqa: E402
from api_guard import DATA  # noqa: E402
import wow_api  # noqa: E402

env = start()
L, g, check = env.L, env.g, env.check

# Real, but not in the game's Lua or its description - each one seen working or guarded by a check in our code.
OTHER = {
    "LibStub": "our library", "GetMinimapShape": "a function other addons give, asked with «if»",
    "PlaySoundFile": "a game function without a description", "GetGuildRosterInfo": "same", "GetLootSourceInfo": "same",
    "GetSavedInstanceEncounterInfo": "same",
}
names, _ = wow_api.used()
spaces = {n.split(".")[0] for n in DATA["functions"] if "." in n} | {n.split(".")[0] for n in DATA["known"] if "." in n}
unknown = sorted(n for n in names if n not in DATA["functions"] and n not in DATA["known"] and n not in spaces and n not in OTHER
                 and not n.startswith("MSSFont"))
check("every game function the addon names exists in game version %s" % DATA["version"], not unknown, unknown)
check("no stale exceptions", not [n for n in OTHER if n not in names], [n for n in OTHER if n not in names])

guard = L.guard
L.execute("""
ui = MSS_NS.UI
ui.Toggle()
for tab = 1, 7 do ui.SelectTab(tab) RunTimers() end
MSS_NS.SelfCheck()
Fire("ENCOUNTER_END", 1106, "x", 16, 20, 1)
Fire("UPDATE_INSTANCE_INFO")
RunTimers()
events = {}
for _, f in ipairs(FRAMES) do for e in pairs(f._events or {}) do events[e] = true end end
""")
events = sorted(L.eval("events").keys())
wrong = [e for e in events if e not in DATA["events"]]
check("every event the addon listens to exists (%d)" % len(events), len(events) > 8 and not wrong, wrong)
check("arguments and answers match the game's description", not guard.errors(), guard.errors())

# the check itself: wrong calls and wrong answers of a stub are caught
L.execute("""
C_LFGList = {
  Search = function() end,
  GetSearchResultInfo = function() return { name = "x", leader = "y", numMembers = "5" } end,
  GetFilteredSearchResults = function() return { 1, 2 } end,
  HasActiveEntryInfo = function() return false, 1 end,
}
""")
for code, said in (("C_LFGList.Search()", "argument 1 «categoryID» must be number, not nil"),
                   ("C_LFGList.Search(3, 0, 0, nil, false, nil, {}, 1)", "called with 8 arguments, the game takes 7"),
                   ("C_LFGList.GetSearchResultInfo(1)", "has no field «leader»"),
                   ("C_LFGList.GetSearchResultInfo(1)", "numMembers must be number, not string"),
                   ("C_LFGList.GetFilteredSearchResults()", "result 1 «totalResultsFound» must be number"),
                   ("C_LFGList.HasActiveEntryInfo()", "the game returns 1 values, the imitation 2")):
    guard.found.clear()
    L.eval(code)
    check("caught: %s" % said, any(said in e for e in guard.errors()), guard.errors())
guard.found.clear()
L.eval("C_LFGList.Search(3, 0, 0, nil, false, nil, {})")
check("a right call is not an error", not guard.errors(), guard.errors())
env.finish()
