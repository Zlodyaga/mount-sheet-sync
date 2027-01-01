// Test host: LocalBook, the data file of the «on this computer» mode. args[0] is an empty folder; prints JSON with what happened.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Threading;

namespace MountSheetSync
{
    static class LocalHost
    {
        static LocalBook Fresh(string file)
        {
            GameSnapshot game = new GameSnapshot();
            GameCharacter c = new GameCharacter();
            c.Name = "Эйра";
            c.Realm = "Ревущий фьорд";
            game.Characters.Add(c);
            return LocalBook.Create(file, Program.PlanFor(game, "Тест", "ru"));
        }

        static SheetEntry Sheet(IBook book, string name)
        {
            return book.Entries.First(e => e.Name == name);
        }

        static int Main(string[] args)
        {
            Tr.Use("ru");
            AppPaths.Init(args[0]);
            Log.Init(AppPaths.LogFile, false);
            string file = Path.Combine(args[0], "data.json");
            Dictionary<string, object> r = new Dictionary<string, object>();

            // пустые данные: ничего не пишут и не живут дольше одного вызова
            LocalBook empty = LocalBook.Empty(file);
            empty.Flush();
            r["emptySheets"] = empty.Entries.Count;
            r["emptyReusable"] = empty.Reusable;
            r["emptyWroteFile"] = File.Exists(file);

            // создание и чтение обратно
            LocalBook made = Fresh(file);
            r["madeReusable"] = made.Reusable;
            r["creator"] = made.CreatorApp;
            r["langAfterLoad"] = LocalBook.Load(file).Lang.Code;
            r["titleAfterLoad"] = LocalBook.Load(file).Title;
            r["layout"] = LocalBook.Load(file).GetProperty(SheetUpgrade.Property);
            // когда создано — в списке для аддона; без даты (данные прежних версий) и у выгруженных — ничего
            Dictionary<string, object> born = SheetLogic.Status(LocalBook.Load(file));
            LocalBook undated = LocalBook.Load(file);
            undated.ReadOnly = true;
            undated.SetProperty(SheetLogic.BornProperty, "0");
            r["born"] = (born.ContainsKey("born") && Math.Abs(Convert.ToDouble(born["born"]) - Epoch.Now) < 60
                && SheetData.Build(born).Contains("born =")) + "|" + SheetLogic.Status(undated).ContainsKey("born");
            SheetEntry raid = Sheet(made, "Рейды Эйра");
            r["sameShapeAfterLoad"] = Sheet(LocalBook.Load(file), "Рейды Эйра").Data.Count == raid.Data.Count
                && Sheet(LocalBook.Load(file), "Рейды Эйра").Data[1].Length == raid.Data[1].Length;
            r["typesKept"] = Sheet(LocalBook.Load(file), "Рейды Эйра").Data[1].Last() is bool;

            // копия в памяти устаревает, когда файл изменили
            LocalBook a = LocalBook.Load(file);
            LocalBook b = LocalBook.Load(file);
            Thread.Sleep(20);
            b.Set(Sheet(b, "Рейды Эйра"), 1, 0, "Да");
            r["dirtyNotReusable"] = !b.Reusable;
            b.Flush();
            r["writerReusable"] = b.Reusable;
            r["otherCopyStale"] = !a.Reusable;
            r["valueSaved"] = SheetLogic.CellText(Sheet(LocalBook.Load(file), "Рейды Эйра").Data[1][0]);

            // проба: правит только память
            LocalBook trial = LocalBook.Load(file);
            trial.ReadOnly = true;
            trial.Set(Sheet(trial, "Рейды Эйра"), 1, 0, "Нет");
            trial.Flush();
            trial.SetProperty("trial", "1");
            r["trialValueOnDisk"] = SheetLogic.CellText(Sheet(LocalBook.Load(file), "Рейды Эйра").Data[1][0]);
            r["trialPropertyOnDisk"] = LocalBook.Load(file).GetProperty("trial") ?? "";
            r["trialNotReusable"] = !trial.Reusable;

            // служебные значения, колонка с формулой, удаление строк
            LocalBook c = LocalBook.Load(file);
            c.SetProperty("key", "значение");
            r["propertySaved"] = LocalBook.Load(file).GetProperty("key");
            SheetEntry e = Sheet(c, "Рейды Эйра");
            int rows = e.Data.Count;
            int width = e.Data[0].Length;
            List<object> col = new List<object> { "Новая", new SheetBuilder.Formula("=1+1") };
            c.AppendColumn(e, col, true);
            r["columnWaits"] = Sheet(LocalBook.Load(file), "Рейды Эйра").Data[0].Length == width && !c.Reusable;
            c.Flush();
            SheetEntry saved = Sheet(LocalBook.Load(file), "Рейды Эйра");
            r["columnSaved"] = SheetLogic.CellText(saved.Data[0][width]);
            r["formulaCellEmpty"] = SheetLogic.CellText(saved.Data[1][width]) == "" && saved.Formulas.Contains(SheetLogic.Key(1, width));
            Dictionary<SheetEntry, List<int>> gone = new Dictionary<SheetEntry, List<int>>();
            gone[e] = new List<int> { 1 };
            c.DeleteRows(gone);
            saved = Sheet(LocalBook.Load(file), "Рейды Эйра");
            r["rowDeleted"] = saved.Data.Count == rows - 1;
            r["formulaGoneWithRow"] = !saved.Formulas.Contains(SheetLogic.Key(1, width));

            // запросы листов: новый лист, ячейки, удаление колонки со сдвигом формул, удаление листа
            LocalBook d = LocalBook.Load(file);
            d.Run(new List<object>
            {
                SheetBuilder.O("addSheet", SheetBuilder.O("properties", SheetBuilder.O("sheetId", 900, "title", "Новый", "index", 0))),
                SheetBuilder.UpdateCells(900, 0, 0, new List<object[]>
                {
                    new object[] { "A", "B", "C" },
                    new object[] { 1.0, new SheetBuilder.Formula("=1"), true },
                }),
                SheetBuilder.O("updateCells", SheetBuilder.O("range", SheetBuilder.O("sheetId", 900), "rows", new List<object>(), "fields", "userEnteredFormat")),
                SheetBuilder.O("deleteDimension", SheetBuilder.O("range", SheetBuilder.O("sheetId", 900, "dimension", "COLUMNS", "startIndex", 0, "endIndex", 1))),
            });
            d.Flush();
            SheetEntry added = LocalBook.Load(file).Entries[0];
            r["addedFirst"] = added.Name;
            r["columnRemoved"] = SheetLogic.CellText(added.Data[0][0]);
            r["formulaShifted"] = added.Formulas.Contains(SheetLogic.Key(1, 0));
            r["boolKept"] = added.Data[1][1] is bool;
            d.Run(new List<object> { SheetBuilder.O("deleteSheet", SheetBuilder.O("sheetId", 900)) });
            d.Flush();
            r["sheetRemoved"] = !LocalBook.Load(file).Entries.Any(x => x.Name == "Новый");

            // очередь: второй писатель ждёт первого
            bool secondIn = false;
            bool inWhileHeld;
            using (LocalBook.Exclusive(file))
            {
                Thread other = new Thread(delegate()
                {
                    using (LocalBook.Exclusive(file))
                    {
                        secondIn = true;
                    }
                });
                other.Start();
                Thread.Sleep(400);
                inWhileHeld = secondIn;
                using (LocalBook.Exclusive(file))
                {
                    r["sameThreadAgain"] = true;
                }
                Thread.Sleep(10);
                ThreadPool.QueueUserWorkItem(delegate { });
                inWhileHeld = inWhileHeld || secondIn;
                exclusiveThread = other;
            }
            exclusiveThread.Join(5000);
            r["secondWaited"] = !inWhileHeld;
            r["secondGotIn"] = secondIn;

            // повреждённый файл: копия становится основной, повреждённый отложен, копия не затирается
            File.WriteAllText(file, "{ битый", new UTF8Encoding(false));
            LocalBook healed = LocalBook.Load(file);
            r["healedFromBackup"] = healed.Entries.Count > 0;
            r["damagedKept"] = File.ReadAllText(file + ".damaged").StartsWith("{ битый", StringComparison.Ordinal);
            healed.SetProperty("after", "1");
            r["backupGood"] = !File.ReadAllText(file + ".bak").StartsWith("{ битый", StringComparison.Ordinal);
            // целый файл, но без единого листа: сама программа такого не пишет — данные из копии, и следующая запись её не затирает
            File.WriteAllText(file, "{\"format\":1,\"sheets\":[]}", new UTF8Encoding(false));
            healed = LocalBook.Load(file);
            r["emptyHealed"] = healed.Entries.Count > 0;
            healed.SetProperty("after", "1");
            r["emptyBackupGood"] = LocalBook.Load(file + ".bak").Entries.Count > 0;
            // лист есть, а строк в нём нет — то же самое; пуста и копия — брать её незачем, файл остаётся как есть
            string bare = "{\"format\":1,\"sheets\":[{\"name\":\"Рейды\",\"id\":1,\"formulas\":[],\"rows\":[]}]}";
            string good = File.ReadAllText(file + ".bak");
            File.WriteAllText(file, bare, new UTF8Encoding(false));
            r["bareHealed"] = LocalBook.Load(file).Entries.Any(sheet => sheet.Data.Count > 0);
            File.Delete(file + ".damaged");
            File.WriteAllText(file, bare, new UTF8Encoding(false));
            File.WriteAllText(file + ".bak", bare, new UTF8Encoding(false));
            r["bareBoth"] = LocalBook.Load(file).Entries.Count + "|" + File.Exists(file + ".damaged");
            File.WriteAllText(file, good, new UTF8Encoding(false));
            File.WriteAllText(file + ".bak", good, new UTF8Encoding(false));
            // дневные копии: одна за сегодня, сколько бы раз ни писали; старше семи — убираются
            string backups = Path.Combine(Path.GetDirectoryName(file), "backups");
            r["dailyToday"] = Directory.GetFiles(backups).Length;
            for (int day = 1; day <= 9; day++)
            {
                File.WriteAllText(Path.Combine(backups, Path.GetFileNameWithoutExtension(file) + "-2020-01-0" + day + ".json"), "{}");
            }
            File.Delete(Directory.GetFiles(backups).OrderBy(x => x, StringComparer.Ordinal).Last());   // сегодняшней нет — запись сделает новую
            healed.SetProperty("after", "2");
            string[] kept = Directory.GetFiles(backups).OrderBy(x => x, StringComparer.Ordinal).ToArray();
            r["dailyKept"] = kept.Length;
            r["dailyOldestGone"] = !kept.Any(x => x.EndsWith("-2020-01-01.json", StringComparison.Ordinal));

            // вернуть данные из дневной копии: нынешние остаются рядом, испорченную копию не берём
            string today = LocalBook.DailyCopies(file)[0].Value;
            r["copiesNewestFirst"] = LocalBook.DailyCopies(file).Count == 7
                && string.CompareOrdinal(LocalBook.DailyCopies(file)[0].Key, LocalBook.DailyCopies(file)[1].Key) > 0;
            string wasNow = File.ReadAllText(file), wasCopy = File.ReadAllText(today);
            LocalBook.Restore(file, today);
            r["restored"] = File.ReadAllText(file) == wasCopy && wasCopy != wasNow;
            r["restoreKeptCurrent"] = File.ReadAllText(LocalBook.BeforeRestoreFile(file)) == wasNow;
            r["restoreNotACopy"] = LocalBook.DailyCopies(file).Count == 7;
            bool refused = false;
            try
            {
                LocalBook.Restore(file, LocalBook.DailyCopies(file)[1].Value);   // «{}» — не данные
            }
            catch (Exception)
            {
                refused = true;
            }
            r["restoreBadRefused"] = refused && File.ReadAllText(file) == wasCopy;

            // статистика использования: что попадает в сообщение
            string sv = Path.Combine(args[0], "MountSheetSync.lua");
            string yesterday = DateTime.Now.AddDays(-1).ToString("yyyy-MM-dd"), todayDay = DateTime.Now.ToString("yyyy-MM-dd");
            File.WriteAllText(sv, "MountSheetSyncDB = {\n[\"addonVersion\"] = \"3.0.7\",\n[\"chars\"] = {\n[\"Тайное Имя-Сервер\"] = { [\"name\"] = \"Тайное Имя\" },\n"
                + "[\"Б-Сервер\"] = { [\"name\"] = \"Б\" },\n},\n[\"collection\"] = { [\"locale\"] = \"ruRU\" },\n[\"usage\"] = { [\"mapzeroth\"] = true, [\"days\"] = {\n"
                + "[\"" + yesterday + "\"] = { [\"tab_left\"] = 3, [\"route\"] = 2, [\"Имя\"] = 1, [\"note\"] = \"текст\" },\n"
                + "[\"" + todayDay + "\"] = { [\"tab_left\"] = 9 },\n} },\n}\n", new UTF8Encoding(false));
            Settings statsSettings = new Settings();
            statsSettings.StatsChoice = "yes";
            statsSettings.InstallId = Stats.NewId();
            string sent = Stats.Text(Stats.Build(statsSettings, new string[] { sv }));
            r["statsSent"] = sent;
            r["statsId"] = statsSettings.InstallId.Length == 32 && sent.Contains(statsSettings.InstallId);
            r["statsNoNames"] = !sent.Contains("Имя") && !sent.Contains("Сервер") && !sent.Contains("текст");
            r["statsBuckets"] = Stats.Bucket(0) + " " + Stats.Bucket(1) + " " + Stats.Bucket(5) + " " + Stats.Bucket(6) + " " + Stats.Bucket(40);
            r["statsOffByDefault"] = new Settings().StatsChoice == "" && !Stats.Available && Stats.Url.StartsWith("https://script.google.com/macros/s/");

            // «Скрыть» в меню «Осталось на неделе» (2.10.2): только счёт и строки меню, остальное не трогается
            Dictionary<string, object> st = new Dictionary<string, object>();
            List<object> its = new List<object>();
            foreach (string[] it in new string[][] { new string[] { "raid", "Рагнарос", "" }, new string[] { "dungeon", "Скади", "" },
                new string[] { "dungeon", "Принц Кель'тас", "y" }, new string[] { "rare", "Исхак", "" } })
            {
                Dictionary<string, object> one = new Dictionary<string, object>();
                one["kind"] = it[0];
                one["boss"] = it[1];
                one["y"] = it[2] == "y";
                its.Add(one);
            }
            Dictionary<string, object> ch1 = new Dictionary<string, object>();
            ch1["name"] = "Эйлс";
            ch1["items"] = its;
            st["chars"] = new List<object> { ch1 };
            CharLeft cl = SheetData.Summarize(st)[0];
            int vt, va;
            SheetData.Visible(cl, new List<string>(), out vt, out va);
            r["hideNone"] = vt + "/" + va + " " + cl.Total + "/" + cl.All;
            List<string> vl = SheetData.Visible(cl, new List<string> { "dungeon", "rare" }, out vt, out va);
            r["hideSome"] = vt + "/" + va + " " + string.Join(";", vl.ToArray());
            Settings hs = new Settings();
            hs.HiddenKinds.Add("dungeon");
            string hf = Path.Combine(args[0], "hide-settings.json");
            hs.Save(hf);
            r["hideSaved"] = string.Join(",", Settings.Load(hf).HiddenKinds.ToArray()) + "|" + new Settings().HiddenKinds.Count;

            // 2.10.6: занятый файл игры — помечен непрочитанным; сброс недели ждёт его, остальное — нет
            string svA = Path.Combine(args[0], "a.lua"), svB = Path.Combine(args[0], "b.lua");
            string svText = "MountSheetSyncDB = { [\"kills\"] = { { [\"id\"] = \"@\", [\"kind\"] = \"$\", [\"boss\"] = \"Б\", [\"char\"] = \"Эйра\", [\"time\"] = "
                + Epoch.Now + ", [\"weekEnd\"] = " + (Epoch.Now + 1000) + " } } }";
            File.WriteAllText(svA, svText.Replace("@", "R-1").Replace("$", "reset"));
            File.WriteAllText(svB, svText.Replace("@", "K-1").Replace("$", "world"));
            SyncEngine busy = new SyncEngine(new Settings(), new SentLedger(Path.Combine(args[0], "busy-sent.txt")));
            using (new FileStream(svB, FileMode.Open, FileAccess.Read, FileShare.None))
            {
                r["busyRead"] = busy.ReadAllRecords(new[] { svA, svB }).Count + "|" + busy.Unread.Contains(svB) + "|" + busy.Unread.Contains(svA);
                try
                {
                    busy.SyncAll(new[] { svA, svB });
                    r["busyReset"] = "sent";
                }
                catch (SyncException ex)
                {
                    r["busyReset"] = ex.Message;
                }
            }
            r["freeRead"] = busy.ReadAllRecords(new[] { svA, svB }).Count + "|" + busy.Unread.Count;
            // 2.11.0: игра ещё пишет файл — он пуст или без закрывающей скобки и только что изменён: не прочитан. Давний такой же — повреждён
            string whole = File.ReadAllText(svB);
            List<string> partly = new List<string>();
            foreach (string piece in new[] { "", "\r\nMountSheetSyncDB = {\r\n", whole.Substring(0, whole.Length - 2) + ",\r\n", whole + "\r\n\r\n",
                whole.Substring(0, whole.Length - 2), whole.Substring(0, whole.IndexOf("\"Б\"")) + "\"{Б}", "MountSheetSyncDB = nil\r\n", whole + " -- {конец\r\n" })
            {
                File.WriteAllText(svB, piece);
                string fresh = busy.ReadAllRecords(new[] { svA, svB }).Count + "/" + busy.Unread.Count;
                File.SetLastWriteTimeUtc(svB, DateTime.UtcNow.AddMinutes(-5));
                partly.Add(fresh + " " + busy.ReadAllRecords(new[] { svA, svB }).Count + "/" + busy.Unread.Count);
            }
            r["partRead"] = string.Join("|", partly.ToArray());
            File.WriteAllText(svB, "");
            try
            {
                busy.SyncAll(new[] { svA, svB });
                r["partReset"] = "sent";
            }
            catch (SyncException ex)
            {
                r["partReset"] = ex.Message;
            }
            File.WriteAllText(svB, whole);

            // сменилась таблица — список прежней аддону больше не пишется; другие настройки той же таблицы его не трогают
            SyncWorker worker = new SyncWorker(Path.Combine(args[0], "worker-state.json"));
            BindingFlags inner = BindingFlags.NonPublic | BindingFlags.Instance;
            FieldInfo list = typeof(SyncWorker).GetField("sheetLua", inner);
            List<string> lists = new List<string>();
            foreach (string id in new[] { "first", "first", "second" })
            {
                Settings chosen = new Settings();
                chosen.Mode = Settings.ModeGoogle;
                chosen.SpreadsheetId = id;
                typeof(SyncWorker).GetMethod("UseLedger", inner).Invoke(worker, new object[] { chosen });
                lists.Add(list.GetValue(worker) == null ? "-" : "+");
                list.SetValue(worker, "MountSheetSyncSheet = {}");
            }
            r["oldList"] = string.Join("", lists.ToArray());

            // просьба отметить заново ждёт занятый файл; список отправленного, который заменили на диске, перечитывается
            Settings rs = new Settings();
            string replayFile = AppPaths.SentFileFor(rs) + ".replay";
            string ledger = Path.Combine(args[0], "ledger.txt");
            SentLedger mine = new SentLedger(ledger);
            mine.Mark("A", Epoch.Now);
            mine.Save();
            mine.Refresh();
            string same = mine.Contains("A") + "";
            Program.TakeSent(new UTF8Encoding(false).GetBytes("B\t" + Epoch.Now + "\r\nCC\t" + Epoch.Now + "\r\n"), ledger);
            using (new FileStream(ledger, FileMode.Open, FileAccess.Read, FileShare.None))
            {
                try
                {
                    mine.Refresh();
                }
                catch (IOException)
                {
                    same += "!";
                }
            }
            mine.Refresh();
            r["ledgerSwapped"] = same + "|" + mine.Contains("A") + "|" + mine.Contains("B");
            Program.TakeSent(null, ledger);
            mine.Refresh();
            r["ledgerDropped"] = mine.Contains("B") + "";
            // отметка «программа запущена»: файл заменили обновлением аддона — вернуть сразу, свой не трогать.
            // Папки игры — только эта временная (поле, а не поиск: настоящую игру тест не трогает).
            string game = Path.Combine(args[0], "mark-game");
            string markFile = Path.Combine(SheetData.AddonDir(game), ProgramMark.FileName);
            Directory.CreateDirectory(Path.GetDirectoryName(markFile));
            ProgramMark beat = new ProgramMark();
            Settings bs = new Settings();
            BindingFlags hidden = BindingFlags.NonPublic | BindingFlags.Instance;
            typeof(ProgramMark).GetField("dirs", hidden).SetValue(beat, new List<string> { game });
            typeof(ProgramMark).GetField("wowPath", hidden).SetValue(beat, bs.WowPath);
            typeof(ProgramMark).GetField("nextRescan", hidden).SetValue(beat, DateTime.MaxValue);
            beat.Beat(bs);
            string marks = File.ReadAllText(markFile).Contains("seen = 1") + "";
            DateTime first = File.GetLastWriteTimeUtc(markFile);
            Thread.Sleep(30);
            beat.Beat(bs);
            marks += "|" + (File.GetLastWriteTimeUtc(markFile) == first);
            File.WriteAllText(markFile, "MountSheetSyncProgram = nil\r\n");
            beat.Beat(bs);
            r["markReplaced"] = marks + "|" + File.ReadAllText(markFile).Contains("seen = 1");
            SyncEngine.AskReplay(rs, new[] { "Эйра" });
            SyncEngine waits = new SyncEngine(rs, new SentLedger(Path.Combine(args[0], "waits-sent.txt")));
            File.WriteAllText(svA, "MountSheetSyncDB = { [\"kills\"] = { } }");
            using (new FileStream(svB, FileMode.Open, FileAccess.Read, FileShare.None))
            {
                r["replayWaits"] = waits.SyncAll(new[] { svA, svB }).NothingToSend + "|" + File.Exists(replayFile);
            }
            File.WriteAllText(svB, "MountSheetSyncDB = { [\"kills\"] = { } }");
            waits.SyncAll(new[] { svA, svB });
            r["replayDone"] = File.Exists(replayFile) + "";

            // список отправленного при переносе данных: свой — переезжает, нет его — прежний убран, но сохранён рядом
            string led = Path.Combine(args[0], "sent-test.txt");
            File.WriteAllText(led, "old");
            Program.TakeSent(new UTF8Encoding(false).GetBytes("new"), led);
            r["sentTaken"] = File.ReadAllText(led);
            Program.TakeSent(null, led);
            r["sentDropped"] = File.Exists(led) + "|" + File.ReadAllText(led + ".before-import");

            // 2.10.7: кто в списке — решает последнее изменение, в программе или в игре
            string rosterFile = Path.Combine(args[0], "roster.json");
            Settings plain = new Settings();
            Func<string, bool?, long, bool, string> login = delegate(string name, bool? listed, long at, bool autoAdd)
            {
                GameSnapshot g = new GameSnapshot();
                g.Characters.Add(new GameCharacter { Name = "Эйра", Realm = "Ревущий фьорд" });
                g.Characters.Add(new GameCharacter { Name = name, Realm = "Ревущий фьорд", Listed = listed, ListedAt = at });
                return string.Join(",", new LocalSheetService(rosterFile, plain).AddNewCharacters(g, autoAdd));
            };
            Func<string> roster = delegate
            {
                return string.Join(";", Roster.Read(LocalBook.Load(rosterFile)).OrderBy(x => x.Name, StringComparer.Ordinal).Select(x => x.Name + (x.Listed ? "+" : "-") + (x.At == 0 ? "0" : Math.Abs(x.At - Epoch.Now) < 60 ? "now" : "?")));
            };
            Action<string[]> window = delegate(string[] names)
            {
                LocalBook book = LocalBook.Load(rosterFile);
                SheetCreator.UpdateCharacters(book, names.Select(n => new BuildCharacter(n, true, true, true)).ToList(), delegate { });
                book.Flush();
            };
            Fresh(rosterFile).Flush();
            r["rosterAuto"] = login("Бета", null, 0, true) + "|" + roster() + "|" + login("Гамма", null, 0, false) + "|" + login("Гамма", false, 5, true) + "|" + login("Гамма", true, 5, false);
            window(new[] { "Эйра", "Гамма" });
            r["rosterRemoved"] = roster() + "|" + login("Бета", null, 0, true) + "|" + login("Бета", true, Epoch.Now - 1000, true);
            Dictionary<string, object> told = SheetLogic.Status(LocalBook.Load(rosterFile));
            r["rosterTold"] = SheetData.Build(told).Contains("roster = {") && J.Arr(told["roster"]).Count == 1;
            r["rosterBack"] = login("Бета", true, Epoch.Now + 5, true) + "|" + roster();
            window(new[] { "Эйра" });
            window(new[] { "Эйра", "Бета" });
            r["rosterWindow"] = roster();
            LocalBook part = LocalBook.Load(rosterFile);
            part.SetProperty(Roster.Property, "");
            SheetCreator.UpdateCharacters(part, new List<BuildCharacter> { new BuildCharacter("Эйра", true, true, true), new BuildCharacter("Бета", true, false, false) }, delegate { });
            SheetCreator.UpdateCharacters(part, new List<BuildCharacter> { new BuildCharacter("Эйра", true, true, true), new BuildCharacter("Бета", true, true, true) }, delegate { });
            part.Flush();
            r["rosterGroup"] = roster();
            LocalBook old = LocalBook.Load(rosterFile);
            old.SetProperty(Roster.Property, "");
            old.SetProperty("skippedCharacters", "Гамма");
            r["rosterUndated"] = roster() + "|" + login("Гамма", null, 0, true) + "|" + login("Гамма", true, 1700000000, false) + "|" + roster();

            // старый рейд: босс «Да» на одной сложности закрыт до сброса и на остальных, в новом сохранения раздельные
            Func<string, string> closed = delegate(string mount)
            {
                LocalBook week = Fresh(Path.Combine(args[0], "locks.json"));
                SheetEntry own = Sheet(week, "Рейды Эйра");
                int status = Array.FindIndex(own.Data[0], h => (h + "").ToLowerInvariant().Contains("пытался"));
                int name = Array.FindIndex(own.Data[0], h => (h + "").ToLowerInvariant().StartsWith("маунт"));
                foreach (object[] row in own.Data.Skip(1).Where(x => x[name] + "" == mount))
                {
                    row[status] = "Да";
                }
                CharLeft left = SheetData.Summarize(SheetLogic.Status(week))[0];
                return string.Join(", ", left.Rows.Where(x => x.Done).Select(x => x.Text.Split('—').Last().Trim())) + ":" + (left.All - left.Total)
                    + ":" + own.Data.Skip(1).Count(x => x[status] + "" == "Да");
            };
            r["oneLock"] = string.Join(" | ", new[] { "Черный дракон", "Пылающий дракон", "Служанка Хранительницы жизни", "Непобедимый", "Инфернал адского пламени" }.Select(closed));

            // ни файла, ни копии: понятная ошибка
            string missing = Path.Combine(args[0], "none.json");
            try
            {
                LocalBook.Load(missing);
                r["missing"] = "loaded";
            }
            catch (SyncException ex)
            {
                r["missing"] = ex.Message;
            }
            Console.OutputEncoding = new UTF8Encoding(false);
            Console.WriteLine(Json.Write(r, false));
            return 0;
        }

        static Thread exclusiveThread;
    }
}
