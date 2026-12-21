"""MSS-07, the quick improvement before the prototype (3.0.15): a fresh install without the program. The empty «Осталось»
says what the addon already does on its own (rares and run times need the program's list, so they are not promised), when the list appears (the game writes its files on logout / reload, the
program answers, the addon reads it at the next login or /reload), that a Google sheet is optional, and /mss check;
the program's state is in the window's bottom line. The same in English.

    python3 test_addon_firstrun.py
"""
from addon_env import start
from window_helpers import Window

env = start(with_sheet=False, before='MountSheetSyncDB.mode = "program"')
L, g, check = env.L, env.g, env.check
w = Window(env)
FIND = "(function() for _, r in ipairs(ALL_REGIONS) do if r.GetText and type(r:GetText()) == 'string' and r:GetText():find('/mss check', 1, true) then return r:GetText() end end end)()"
text = L.eval(FIND)
print(text)
check("no program, no list: the empty «Осталось» says the addon works without the program and lists what (the log tab: boss kills, mounts, statistics; not rares or run times, they need the list)",
      text is not None and "без программы" in text and "«Журнал»" in text and "маунтов" in text and "статистику" in text and "раров" not in text and "заходов" not in text, text)
check("…says when the list appears (logout / reload > the program > next login or /reload)",
      text is not None and "выходе на выбор персонажа" in text and "/reload" in text, text)
check("…that Google is optional and where the diagnostics are", text is not None and "не обязательна" in text and "/mss check" in text, text)
check("…and still how to get the program", text is not None and "скачать" in text, text)
state = L.eval("MSS_NS.ProgramState()")
check("the program's state for the window's bottom line is «offline» (no Program.lua)", state == "offline", state)

L.execute('MSS_NS.SetLanguage("enUS"); RunTimers()')
L.execute("MSS_NS.UI.Refresh(); RunTimers()")
en = L.eval(FIND)
check("in English too: “Log” tab, optional Google sheet, /mss check", en is not None and "“Log”" in en and "optional" in en, en)

env.finish()
