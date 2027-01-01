"""LocalBook, the data file of the «on this computer» mode, through tools/cs_host/LocalHost.exe: what reaches the disk, a stale copy
in memory, trial runs, requests that make sheets, writers taking turns, a damaged file.

  python3 test_local_book.py
"""
import json
import os
import shutil
import subprocess
import sys
import paths

W = paths.work("local_book")
shutil.rmtree(W, ignore_errors=True)
os.makedirs(W)
checks = []


def check(name, cond, extra=None):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)[:600]))


p = subprocess.run(["mono", os.path.join(paths.HOSTS, "LocalHost.exe"), W], capture_output=True)
if p.returncode != 0:
    print(p.stdout.decode("utf-8", "replace")[-800:], p.stderr.decode("utf-8", "replace")[-1500:])
r = json.loads(p.stdout.decode("utf-8"))

check("empty data: no sheets, not kept for the next call, nothing on the disk", r["emptySheets"] == 0 and r["emptyReusable"] is False and r["emptyWroteFile"] is False, r)
check("made from the catalog: the copy in memory is good to reuse", r["madeReusable"] is True)
check("…remembers who made it, its language, title and layout", r["creator"] != "" and r["langAfterLoad"] == "ru" and r["titleAfterLoad"] == "Тест" and r["layout"] == paths.LAYOUT, r)
check("…reads back in the same shape, tick boxes stay booleans", r["sameShapeAfterLoad"] is True and r["typesKept"] is True, r)
check("an unsaved change: the copy is not reused", r["dirtyNotReusable"] is True)
check("…saved: the writer's copy is fine, the value is on the disk", r["writerReusable"] is True and r["valueSaved"] == "Да", r)
check("…and another copy in memory knows it is stale (What to farm and the sync loop can't overwrite each other)", r["otherCopyStale"] is True)
check("a trial run changes nothing on the disk", r["trialValueOnDisk"] == "Да" and r["trialPropertyOnDisk"] == "" and r["trialNotReusable"] is True, r)
check("the list for the addon says when the data was made (3.2.3 tells a new table by it)", r["born"] == "True|False", r["born"])
check("properties are saved at once", r["propertySaved"] == "значение", r)
check("a new column goes into the file together with the kills of its batch, not before them", r["columnWaits"] is True, r)
check("a new column is saved; a formula stays an empty, marked cell", r["columnSaved"] == "Новая" and r["formulaCellEmpty"] is True, r)
check("deleting a row is saved, its formula goes with it", r["rowDeleted"] is True and r["formulaGoneWithRow"] is True, r)
check("sheet requests: a new sheet at its index, format requests skipped", r["addedFirst"] == "Новый", r)
check("…a deleted column shifts cells and formulas, values keep their types", r["columnRemoved"] == "B" and r["formulaShifted"] is True and r["boolKept"] is True, r)
check("…a deleted sheet is gone", r["sheetRemoved"] is True)
check("writers take turns: the second waits for the first, the same thread can enter again", r["secondWaited"] is True and r["secondGotIn"] is True and r["sameThreadAgain"] is True, r)
check("a damaged file: read from the backup, kept aside as .damaged", r["healedFromBackup"] is True and r["damagedKept"] is True, r)
check("…and the next write doesn't overwrite the good backup with it", r["backupGood"] is True)
check("2.11.0: a file without a single sheet is taken for a damaged one too, the good backup stays", r["emptyHealed"] is True and r["emptyBackupGood"] is True, (r["emptyHealed"], r["emptyBackupGood"]))
check("…a file whose sheets have no rows as well; when the copy is as empty, the file is left alone", r["bareHealed"] is True and r["bareBoth"] == "1|False", (r["bareHealed"], r["bareBoth"]))
check("2.10.1: one dated copy a day in «backups», however many writes", r["dailyToday"] == 1, r["dailyToday"])
check("…only the last 7 are kept", r["dailyKept"] == 7 and r["dailyOldestGone"] is True, r["dailyKept"])
check("2.10.2: the daily copies are listed newest first", r["copiesNewestFirst"] is True)
check("…bringing one back replaces the data and keeps the current data next to it", r["restored"] is True and r["restoreKeptCurrent"] is True, r)
check("…the kept data is not counted as a daily copy", r["restoreNotACopy"] is True)
check("…a copy that cannot be read is refused, the data stays", r["restoreBadRefused"] is True)
st = json.loads(r["statsSent"])
check("2.10.2: statistics: not chosen until asked; a test build has no receiver, the release one has the author's", r["statsOffByDefault"] is True)
check("…the message has the installation number, versions, game language, a range of characters, Mapzeroth",
      r["statsId"] is True and st.get("addon") == "3.0.7" and st.get("game") == "ruRU" and st.get("chars") == "2-5" and st.get("mapzeroth") is True, st)
check("…the counters of the last full day only, numbers under plain names", st.get("use") == {"tab_left": 3, "route": 2}, st.get("use"))
check("…no character names, realms or texts from the game file", r["statsNoNames"] is True)
check("…characters as a range", r["statsBuckets"] == "0 1 2-5 6-10 11+", r["statsBuckets"])
check("2.10.6: a game file held by another program is named as unread, the other one is read", r["busyRead"] == "1|True|False" and r["freeRead"] == "2|0", (r["busyRead"], r["freeRead"]))
check("the list of sent kills replaced by an import is read again, a removed one is forgotten", r["ledgerSwapped"] == "True!|False|True" and r["ledgerDropped"] == "False", (r["ledgerSwapped"], r["ledgerDropped"]))
check("\"the program is running\" is written again at once when an addon update replaced the file, and only then", r["markReplaced"] == "True|True|True", r["markReplaced"])
check("a request to mark a character again waits while a game file is held, then it is done", r["replayWaits"] == "True|True" and r["replayDone"] == "False", (r["replayWaits"], r["replayDone"]))
check("…the week reset waits for it: that file's kills could not be marked again", "сброс недели подождёт" in r["busyReset"], r["busyReset"])
check("2.11.0: a file the game is still writing (empty, no closing brace, changed just now) counts as unread, an old one is read as it is",
      r["partRead"].startswith("1/1 1/0|1/1 1/0|1/1 2/0|2/0 2/0|"), r["partRead"])
check("…whatever it ends with: a brace of a kill, the middle of a name; «= nil» and a remark after the table are a whole file",
      r["partRead"].split("|")[4:] == ["1/1 2/0", "1/1 1/0", "1/0 1/0", "2/0 2/0"], r["partRead"])
check("…the week reset waits for it as well", "сброс недели подождёт" in r["partReset"], r["partReset"])
check("another table: the list of the one before is not written for the addon any more; the same table keeps it", r["oldList"] == "-+-", r["oldList"])
check("2.10.6: moving the data takes the list of what is sent along; none there - the old one is put aside", r["sentTaken"] == "new" and r["sentDropped"] == "False|new", (r["sentTaken"], r["sentDropped"]))
check("2.10.7: a new character is added by itself, without a date; not with the setting off, not when unticked in the game; ticked - always",
      r["rosterAuto"] == "Бета||||Гамма", r["rosterAuto"])
check("…removed in the window: the date is kept, neither the login nor an older tick brings the character back", r["rosterRemoved"] == "Бета-now||", r["rosterRemoved"])
check("…the addon is told", r["rosterTold"] is True)
check("…a newer tick in the game does", r["rosterBack"] == "Бета|", r["rosterBack"])
check("…added in the window: dated too", r["rosterWindow"] == "Бета+now;Гамма-now", r["rosterWindow"])
check("…a group added to a character of the list is not an addition", r["rosterGroup"] == "Гамма-0", r["rosterGroup"])
check("…removed before 2.10.7, no date: only a tick in the game brings back", r["rosterUndated"] == "Гамма-0||Гамма|", r["rosterUndated"])
check("an old raid has one lockout: a boss done on one difficulty is done on the others, the table keeps its own marks; Gul'dan's two rows do not touch",
      r["oneLock"] == "Черный дракон, Сумеречный дракон:2:1 | Пылающий дракон, Служанка Хранительницы жизни:2:1 | Пылающий дракон, Служанка Хранительницы жизни:2:1 | Непобедимый:1:1 | Инфернал адского пламени:1:1", r["oneLock"])
check("no file and no backup: a clear error", "не удалось прочитать" in r["missing"], r["missing"])
check("2.10.2: tray «Осталось на неделе», nothing hidden: 3 left of 4 (as before)", r["hideNone"] == "3/4 3/4", r["hideNone"])
check("…dungeons and rares hidden: 1 of 1, only the raid line", r["hideSome"] == "1/1 Рагнарос", r["hideSome"])
check("…the choice is kept in the settings; nothing hidden by default", r["hideSaved"] == "dungeon|0", r["hideSaved"])

passed = sum(1 for _, ok in checks if ok)
print("\n%d/%d checks passed" % (passed, len(checks)))
sys.exit(0 if passed == len(checks) else 1)
