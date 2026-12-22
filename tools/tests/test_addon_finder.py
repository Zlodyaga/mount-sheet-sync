"""«Создать группу», «Найти по названию» and /mss test on Blizzard's real Premade Groups window (blizzard_ui.py).

What it proves: our calls lead the game's own code to the right section, form and search. What it cannot: whether the
live game allows an addon to do so (protected calls) - that is what /mss test in the game is for.

Needs the network once (four files are downloaded and kept). Without it the test says so and is skipped; in CI it fails.

    python3 test_addon_finder.py
"""
import os
import sys
import blizzard_ui
from addon_env import start

try:
    src = blizzard_ui.files()
except OSError as e:
    print("SKIPPED: Blizzard's files could not be downloaded: %s" % e)
    sys.exit(1 if os.environ.get("CI") else 0)

env = start()
L, g, ns, check = env.L, env.g, env.ns, env.check
blizzard_ui.load(env, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "finder_game.lua"), encoding="utf-8").read(), src)
L.guard.wrap()
L.execute("""
ns, ui = MSS_NS, MSS_NS.UI
S, l = ui.state, ui.private.L
rare = nil
for _, m in ipairs(ns.CATALOG.items) do if m.id == 265 then rare = m end end
goals = {
  { section = 1, key = "ds", map = 967, d = { 5 }, m = { id = 445, boss = "Dragons", mount = "A", kind = "raid", place = "Dragon Soul" } },
  { section = 4, key = "tlpd", m = rare },
}
ns.GroupGoals = function(c) return c and c.who and c.current and goals or {} end   -- as the real one: nobody - no goals
EC, SP = LFGListFrame.EntryCreation, LFGListFrame.SearchPanel
ui.Toggle()
ui.SelectTab(7)
function button(label)
  for _, b in ipairs(ALL_REGIONS) do
    if b._type == "Button" and b._text == label and b._scripts.OnClick then
      local r = b
      while r and r._shown do r = r._parent end
      if not r then return b end
    end
  end
end
function press(label) local b = button(label) if b then b._scripts.OnClick(b) return true end end
function card(label)
  for _, b in ipairs(ALL_REGIONS) do
    if b._type == "FontString" and b._text == label and b._shown and b._parent._shown and b._parent._scripts.OnClick then b._parent._scripts.OnClick() return true end
  end
end
""")
z = lambda code: L.eval(code)

# ---------------------------------------------------------------- «Создать группу»
L.execute("card('Dragons') press(l.gr_create)")
check("a raid: the game's own form is open", z("PVEFrame:IsVisible() and EC:IsVisible() and LFGListFrame.activePanel==EC"), str(z("LFGListFrame.activePanel==EC")))
check("...with the right raid and difficulty", z("EC.selectedActivity") == 334 and z("EC.selectedCategory") == 3, (z("EC.selectedActivity"), z("EC.selectedCategory")))
check("...our title window is beside it", z("S.groupTitle:IsShown()"))
title = z("S.groupTitle.box:GetText()")
check("...the title fits into the game's field (%d letters)" % z("EC.Name:GetMaxLetters()"), 0 < len(title) <= z("EC.Name:GetMaxLetters()"), title)
check("the game's button is off: a playstyle is required", not z("EC.ListGroupButton:IsEnabled()") and z("EC.ListGroupButton.errorText") == "GROUP_FINDER_PLAYSTYLE_REQUIRED",
      z("EC.ListGroupButton.errorText"))
L.execute("choices = EC.PlayStyleDropdown:Entries() choices[2].pick(choices[2].data)")
check("...then the title", z("EC.ListGroupButton.errorText") == "LFG_LIST_MUST_HAVE_NAME", z("EC.ListGroupButton.errorText"))
L.execute("PLAYER_TYPES = true EC.Name:SetText(S.groupTitle.box:GetText()) PLAYER_TYPES = nil")
check("...then the button works", z("EC.ListGroupButton:IsEnabled() and not EC.ListGroupButton.errorText"), z("tostring(EC.ListGroupButton.errorText)"))
check("...the game's window took it without an error", not z("S.finderError"), z("S.finderError"))
check("nothing was listed by the addon itself", z("#LISTED") == 0)
L.execute("EC.ListGroupButton._scripts.OnClick(EC.ListGroupButton)")
check("the player's click lists the group in the right section", z("#LISTED") == 1 and z("LISTED[1].activityIDs[1]") == 334)

L.execute("HideUIPanel(PVEFrame) LISTED = {} card(ui.private.Safe(ns.Shown(rare,'boss')))")
created = z("press(l.gr_create)")
check("a rare: the form opens in the game's «Custom»", created and z("EC:IsVisible() and EC.selectedCategory==6 and EC.selectedActivity==16"),
      (created, z("EC.selectedCategory"), z("EC.selectedActivity")))

# Without an authenticator the form writes the title itself, with a call that is closed to addons.
L.execute("""
local base = LFGListFrame_SetBaseFilters
function LFGListFrame_SetBaseFilters(...) TOUCHED = not PLAYER return base(...) end
function byhand(name)   -- the player opens the window with the key and lists the group in the usual way
  PLAYER = true
  PVEFrame_ShowFrame("GroupFinderFrame", LFGListPVEStub)
  local cs = LFGListFrame.CategorySelection
  LFGListCategorySelection_SelectCategory(cs, 3, 2)
  cs.StartGroupButton._scripts.OnClick(cs.StartGroupButton)
  PLAYER = nil
end
AUTHENTICATED, BLOCKED, TITLED = false, 0, nil
HideUIPanel(PVEFrame) card('Dragons') press(l.gr_create)
steps = S.groupSteps and S.groupSteps:IsShown() and S.groupSteps.text:GetText() or ""
""")
check("no authenticator: nothing forbidden is called, the game's window stays closed", z("BLOCKED") == 0 and not z("PVEFrame:IsShown()"), z("BLOCKED"))
steps = z("steps")
check("...the steps are shown: the section, the game's button, the raid", all(x in steps for x in ("«Premade Groups»", "«Raids - Legacy»", "START_A_GROUP", "Dragon Soul (Heroic)")), steps)
L.execute("byhand()")
check("...and by hand it works", z("BLOCKED") == 0 and z("EC:IsVisible()") and z("TITLED") is not None, (z("BLOCKED"), z("TITLED")))
L.execute("press(l.gr_create)")
check("...pressed again with the window open: closed, so that the player opens it clean", z("BLOCKED") == 0 and not z("PVEFrame:IsShown()") and z("S.groupSteps:IsShown()"))
L.execute("TITLED = nil card(ui.private.Safe(ns.Shown(rare,'boss'))) press(l.gr_byname) PLAYER, EC.selectedCategory = true local cs = LFGListFrame.CategorySelection "
          "LFGListFrame_SetActivePanel(LFGListFrame, cs) LFGListCategorySelection_SelectCategory(cs, 3, 2) cs.StartGroupButton._scripts.OnClick(cs.StartGroupButton) PLAYER = nil")
check("a group by hand in a window the addon has opened: said how to do it", z("BLOCKED") == 1 and not z("PVEFrame:IsShown()") and "аддон" in env.chat().split(chr(10))[-1], (z("BLOCKED"), env.chat()[-200:]))
L.execute("AUTHENTICATED = true S.groupSteps:Hide() HideUIPanel(PVEFrame) card('Dragons') press(l.gr_create)")
check("with an authenticator the form opens as before, whatever was blocked earlier", z("EC:IsVisible() and EC.selectedActivity==334 and S.groupTitle:IsShown()"))
L.execute("HideUIPanel(PVEFrame) card(ui.private.Safe(ns.Shown(rare,'boss')))")

# ---------------------------------------------------------------- «Найти по названию»
L.execute("SEARCHES = {} found = press(l.gr_byname)")
check("search by title: the game's own search panel in «Custom»", z("found and SP:IsVisible() and SP.categoryID==6 and LFGListFrame.activePanel==SP"),
      (z("found"), z("SP.categoryID")))
check("...one search, in that category", z("#SEARCHES") == 1 and z("SEARCHES[1][1]") == 6, z("#SEARCHES"))
check("...without an error in the game's window", not z("S.finderError"), z("S.finderError"))
check("...the word to paste is offered", z("S.groupTitle:IsShown() and S.groupTitle.box:GetText()~=''"))
L.execute("HideUIPanel(PVEFrame) ui.Toggle()")

# ---------------------------------------------------------------- /mss test
L.execute(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "selftest_widgets.lua"), encoding="utf-8").read())
L.execute("""
GetNormalizedRealmName = function() return "Fjord" end
usage = 0
local count = ns.Count
ns.Count = function(...) usage = usage + 1 return count(...) end
counter = ns.Count
ns.GetDB().tab = "log"
sent = 0
C_ChatInfo = { RegisterAddonMessagePrefix = function() return 0 end, SendAddonMessage = function() sent = sent + 1 return 0 end, SendChatMessage = function() sent = sent + 1 end }
SEARCHES, LISTED = {}, {}
report = nil
ns.ShowCheck = function(text) report = text end
SlashCmdList["MOUNTSHEETSYNC"]("test")
""")
check("/mss test: the search leaves at once, while the game still counts the player's Enter", z("#SEARCHES") == 1, z("#SEARCHES"))
L.execute("""
RESULTS = { 1, 2, 3 }
Fire("LFG_LIST_SEARCH_RESULTS_RECEIVED")
for i = 1, 40 do Advance(0.2) RunTimers() if report then break end end
""")
report = z("report") or ""
lines = report.split("\n\n")[0].split("\n")
bad = [x for x in lines if x.startswith("[!!]")]
check("...ends with a report without problems", len(lines) > 25 and not bad and lines[1].startswith("Problems: 0;"), bad or lines)
for want in ("[OK] finder: all functions present", "[OK] form: Dragons: activity 334, open true; own title allowed; the game's button waits for: GROUP_FINDER_PLAYSTYLE_REQUIRED",
             "[OK] goals: %d," % z("#goals"), "[OK] plan: ", "[OK] form for a rare:", "[OK] search by title: panel open true, category 6", "[OK] search answer: ok, 3 groups", "[OK] refused by the game: nothing"):
    check("...line «%s»" % want, any(x.startswith(want) for x in lines), lines[:14])
for view in ("left", "all", "ach", "attempts", "log", "drops", "history", "plan", "group", "guild"):
    check("...«%s» drawn and its guide passed" % view, any(x.startswith("[OK] view %s:" % view) for x in lines) and any(x.startswith("[OK] guide %s:" % view) for x in lines),
          [x for x in lines if view in x])
check("...with /mss check below", "Mount Sheet Sync self-check" in report)
check("...nothing listed, nothing sent, one search", z("#LISTED==0 and sent==0 and #SEARCHES==1"), (z("#LISTED"), z("sent"), z("#SEARCHES")))
check("...everything is as it was: windows closed, the tab, the counters", z("not S.frame:IsShown() and not PVEFrame:IsShown() and ns.GetDB().tab=='log' and ns.Count==counter and usage<=1 and not S.demo"),
      (z("S.frame:IsShown()"), z("PVEFrame:IsShown()"), z("ns.GetDB().tab"), z("usage")))

# the game refuses and a dialog does not fit: the report says so
L.execute("""
report, SEARCHES = nil, {}
local real = LFGListEntryCreation_Show
LFGListEntryCreation_Show = function(...) Fire("ADDON_ACTION_BLOCKED", "MountSheetSync", "C_LFGList.ClearCreationTextFields()") return real(...) end
OFF_SCREEN = true
local start = LFGListCategorySelection_StartFindGroup
LFGListCategorySelection_StartFindGroup = function() error("the window broke") end
SlashCmdList["MOUNTSHEETSYNC"]("test")
for i = 1, 60 do Advance(0.2) RunTimers() if report then break end end
LFGListEntryCreation_Show, LFGListCategorySelection_StartFindGroup = real, start
OFF_SCREEN = nil
""")
report = z("report") or ""
check("a refusal of the game is named", "[!!] refused by the game: C_LFGList.ClearCreationTextFields()" in report, report[:900])
check("an error inside the game's window is named", "[!!] search by title: error in the game's window:" in report and "the window broke" in report)
check("no answer to the search is a problem", "[!!] search answer: none in 5 seconds" in report)
check("a guide window off the screen is a problem", "[!!] guide left:" in report and "off the screen" in report)
env.finish()
