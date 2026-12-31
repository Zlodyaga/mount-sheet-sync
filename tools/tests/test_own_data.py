"""2.11.0: what the player keeps in the table - own columns, formulas, notes without a title - survives the program's work; a reset of one
region does not reopen what is killed in another; the copy of the local data into a new Google table loses nothing.

  python3 test_own_data.py      (needs tools/cs_host/OwnDataHost.exe)
"""
import json
import os
import subprocess
import sys
import tempfile

import paths

p = subprocess.run(["mono", os.path.join(paths.HOSTS, "OwnDataHost.exe"), tempfile.mkdtemp(prefix="mss-own-")], capture_output=True)
if p.returncode != 0:
    print(p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace"))
    sys.exit(1)
r = json.loads(p.stdout.decode("utf-8-sig"))
checks = []


def check(name, key, want):
    ok = r.get(key) == want
    checks.append(ok)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "\n     %s = %r, must be %r" % (key, r.get(key), want)))


check("weekly reset: a formula of the player's stays", "resetKeepsFormula", "Да")
check("...an ordinary mark goes back to «Нет»", "resetClearsMark", "Нет")
check("a kill does not write over that formula either", "killKeepsFormula", "Нет")
check("...the row is found all the same", "killFound", "already")
check("«Фармлю с другом» to the left of «Фармлю»: the mark goes to ours", "farmColumn", "True|False")
check("a renamed column is still found by the likeness", "renamedColumn", 1)
check("view 11: «Моя частота» is not touched, «Сброс / частота» is", "resetColumn", "Ежедневно|Раз в цикл фронта")
check("a new drop chance: the player's own total stays, only the chance is written", "ownChance", 1)
check("...our own total is written again", "ourChance", 2)
check("the reset of one region: the kill of the other one's running week is marked again, no second attempt", "otherRegion", "3|Да|again")
check("a new character's column stands to the right of the notes without a title", "notes", "Эйра||Мирна|моя заметка")
check("export: the difficulties killed this week and «not farming»", "exportParts", "N/H/M|N|False")
check("export: the dropped mounts with date, attempts and chance", "exportDrops", "2|2026-01-01|Маунт 2|Босс 2|23|0.2")
check("...once, even if it runs again", "exportTwice", 2)
check("export of data of an older view: a row whose difficulty has been corrected since keeps its mark and «Фармлю», the file stays as it was",
      "exportOld", "Да|False|True")
check("...who was taken off the list and when goes along, or he would come back", "exportRoster", "1|False")
check("a data file without its sheets is a damaged one: the backup is read, not an emptiness that would be written over it", "hurtFile", "1|True")
check("«Фармлю (с другом)» right before «Фармлю»; a header of ours with a note is still ours, «Попыток (всего)» too", "notedColumn", "2|1|1")
check("«Заметки» on «Мировые боссы» is not a character", "worldCharacters", "Эйра")
check("...and a formula in a column without a title is not written over", "worldColumns", "Эйра|Заметки||Мирна")
check("«Персонажи…»: only what was shown is removed, not a sheet another computer has added meanwhile", "otherComputer", "Рейды Эйра,Рейды Торвин")
check("«Попытки…»: a kill counted while the window was open is added to the number typed in", "attemptsMeanwhile", 21)
check("a damaged number in the addon's file does not stop the rest", "damagedNumber", "1|0|0")
check("another data folder: the program's files go there with their copies", "folderMoved", True)
check("...and only they: the player's own files are not carried along", "folderSecond", "True|False|False")
check("uninstall: a chosen folder keeps everything that is not the program's", "folderRemoved",
      "local-data-budget.xlsx,local-data.json.notes.txt,photos,settings.json.old,sync.logger.txt,диплом.docx|True")
check("...a folder with nothing else in it goes, and the usual one too", "folderAllGone", True)
check("...a chosen folder inside the usual one: what is the player's stays there too", "folderNested", "True|False|False")
print("\n%d/%d checks passed" % (sum(checks), len(checks)))
sys.exit(0 if all(checks) else 1)
