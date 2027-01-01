// Test host (2.11.0): what a function-by-function review of every program file found (test_program_each_file.py). args[0] is an empty
// folder, MSS_GOOGLE_TEST - the test server of that script; prints JSON.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;

namespace MountSheetSync
{
    static class EachFileHost
    {
        static SheetEntry Add(MemoryBook book, string name, object[] header, params object[][] rows)
        {
            SheetEntry e = new SheetEntry { Name = name, SheetId = book.Entries.Count + 1 };
            e.Data.Add(header.Cast<object>().ToArray());
            e.Data.AddRange(rows);
            book.Entries.Add(e);
            return e;
        }

        static Dictionary<string, object> Rec(params object[] v)
        {
            Dictionary<string, object> r = new Dictionary<string, object>();
            for (int i = 0; i < v.Length; i += 2)
            {
                r[(string)v[i]] = v[i + 1];
            }
            return r;
        }

        static string File_(string dir, string name, string text)
        {
            string f = Path.Combine(dir, name);
            File.WriteAllText(f, text, new UTF8Encoding(false));
            return f;
        }

        static string Error(Action a)
        {
            try
            {
                a();
                return "";
            }
            catch (Exception ex)
            {
                return ex.GetType().Name + ": " + ex.Message;
            }
        }

        static int Main(string[] args)
        {
            Tr.Use("ru");
            string dir = args[0];
            AppPaths.Init(dir);
            Log.Init(Path.Combine(dir, "test.log"), false);
            Dictionary<string, object> r = new Dictionary<string, object>();
            string[] raids = SheetBuilder.MasterHeader(true), own = SheetBuilder.CharHeader(true);
            int cId = Array.IndexOf(raids, SheetBuilder.IdColumn), cMount = Array.IndexOf(raids, "Маунт"), cBoss = Array.IndexOf(raids, "Босс / достижение / сундук"),
                cTries = Array.IndexOf(raids, SheetBuilder.AttemptsColumn);

            // собственные листы игрока с похожими колонками
            MemoryBook b = new MemoryBook();
            SheetEntry common = Add(b, "Рейды", new object[] { "Маунт", "Собрано?", "ID в игре" }, new object[] { "Синий дракон", "Нет", 247d });
            SheetEntry archive = Add(b, "Архив", new object[] { "Маунт", "Собрано?" }, new object[] { "Синий дракон", "Да" });
            SheetEntry friends = Add(b, "Подарки друзьям", new object[] { "Маунт", "Собрано для друга" }, new object[] { "Синий дракон", "Нет" });
            SheetEntry nova = Add(b, "Рейды Nova", new object[] { "Маунт", "Пытался", "Заметки" }, new object[] { "Синий дракон", "Нет", "memo" });
            CollectionSync.RemoveCollected(b);
            r["archive"] = nova.Data.Count - 1;
            archive.Data[1][1] = "Нет";
            SheetLogic.ProcessKill(b, Rec("id", "m1", "kind", "mount", "char", "Nova", "boss", "Синий дракон", "mount", "Синий дракон", "mountID", 247d), "", new List<object>());
            r["collected"] = common.Data[1][1] + "|" + archive.Data[1][1] + "|" + friends.Data[1][1];
            common.Data[1][1] = archive.Data[1][1] = "Нет";
            GameSnapshot game = new GameSnapshot();
            game.CollectedIds.Add(247);
            CollectionSync.Run(b, game, MountIndex.For(Catalog.Embedded()));
            r["compared"] = common.Data[1][1] + "|" + archive.Data[1][1] + "|" + friends.Data[1][1] + "|" + (nova.Data.Count - 1);

            SheetEntry mine1 = Add(b, "Друзья", new object[] { "Маунт друга", "Собрано?" }, new object[] { "Синий дракон", "Нет" });
            SheetLogic.ProcessKill(b, Rec("id", "m2", "kind", "mount", "char", "Nova", "boss", "Синий дракон", "mount", "Синий дракон", "mountID", 247d), "", new List<object>());
            CollectionSync.Run(b, game, MountIndex.For(Catalog.Embedded()));
            r["friend"] = mine1.Data[1][1];

            // только новое выпадение — тоже изменение
            b = new MemoryBook();
            Add(b, SheetBuilder.RaidsSheet, new object[] { "Маунт", "Босс", "ID в игре", "Собрано?" }, new object[] { "Синий дракон", "Малигос", 247d, "Да" });
            Add(b, SheetBuilder.DropsSheet, SheetBuilder.DropsHeader);
            game = new GameSnapshot();
            game.Dropped[247] = new DroppedMount { Id = 247, Time = 1700000000, Attempts = 4 };
            CollectionResult res = CollectionSync.Run(b, game, MountIndex.For(Catalog.Embedded()));
            r["dropIsChange"] = res.DropsAdded + "|" + res.Changed;

            // персонаж сменил имя; названия маунтов — из самого свежего файла
            string renamed = File_(dir, "renamed.lua", "MountSheetSyncDB={chars={[\"Nova-Realm\"]={name=\"Nova\",realm=\"Realm\",guid=\"Player-1-ABC\"}},kills={"
                + "{id=\"1\",char=\"Vera\",realm=\"Realm\",charKey=\"Player-1-ABC\",boss=\"Boss\",time=1700000000},"
                + "{id=\"2\",char=\"Old\",realm=\"Realm\",charKey=\"Player-1-DEF\",boss=\"Boss\",time=1700000000}}}");
            r["renamed"] = string.Join(",", GameData.Read(new[] { renamed }).Characters.Select(c => c.Name).ToArray());
            Func<int, string, string> snap = (t, name) => File_(dir, "snap" + t + ".lua",
                "MountSheetSyncDB={collection={updated=" + t + ",locale=\"x\",mounts={{id=247,name=\"" + name + "\",from=\"" + name + "!\",type=1}}}}");
            string en = snap(2, "Blue Drake"), ru = snap(3, "Синий дракон");
            r["names"] = string.Join("|", new[] { new[] { en, ru }, new[] { ru, en } }.Select(f => GameData.Read(f).Mounts[0]).Select(m => m.Name + m.From).ToArray());

            // скобки в названии, вписанном игроком; повреждённая запись теряется одна
            Func<string, string> kill = boss => "{\n[\"id\"] = \"" + boss + "\",\n[\"char\"] = \"Nova\",\n[\"boss\"] = \"" + boss + "\",\n[\"time\"] = 1,\n},\n";
            string text = "MountSheetSyncDB = {\n[\"kills\"] = {\n" + kill("Босс {10%}") + kill("Босс \\\"x\\\" }") + "{\n[\"id\"] = \"bad,\n},\n" + kill("Третий") + kill("Четвёртый") + "},\n}\n";
            r["braces"] = string.Join(";", SavedVariables.ParseRecords(text).Select(x => J.Str(x, "boss")).ToArray());

            // «Обновите аддон» в меню значка
            SyncWorker worker = new SyncWorker(null);
            int told = 0;
            worker.StatusChanged += s => told++;
            BindingFlags hidden = BindingFlags.Instance | BindingFlags.NonPublic;
            MethodInfo publish = typeof(SyncWorker).GetMethod("Publish", hidden);
            publish.Invoke(worker, null);
            publish.Invoke(worker, null);
            ((WorkerStatus)typeof(SyncWorker).GetField("status", hidden).GetValue(worker)).AddonNote = "old";
            publish.Invoke(worker, null);
            r["addonNote"] = told;

            // «Мировые боссы»: формулы игрока и персонажи с именами-словами
            b = new MemoryBook();
            SheetEntry world = Add(b, "Мировые боссы", new object[] { "Собрано?", "Маунт", "Босс", "Источник", "Эйра", "Собрано" }, new object[] { "Нет", "Змей", "Ша Злости", "link", false, false });
            world.Formulas.Add(SheetLogic.Key(1, 4));
            object found = SheetLogic.ProcessKill(b, Rec("id", "1", "char", "Эйра", "kind", "world", "boss", "Ша Злости"), "", new List<object>())["status"];
            r["worldFormula"] = found + "|" + world.Data[1][4];
            SheetLogic.ProcessKill(b, Rec("id", "2", "char", "Собрано", "kind", "world", "boss", "Ша Злости"), "", new List<object>());
            r["wordName"] = world.Data[1][0] + "|" + world.Data[1][5];
            Add(b, "Рейды Собрано", new object[] { "Пытался на этой неделе?" }, new object[] { "Нет" });
            world.Data[1][0] = "Да";
            SheetLogic.ProcessKill(b, Rec("id", "3", "char", "Собрано", "kind", "reset", "boss", "reset"), "2.11.0", new List<object>());
            r["wordReset"] = world.Data[1][0] + "|" + world.Data[1][5];
            world.Data[0][3] = "Ссылка";   // и когда игрок переименовал «Источник»
            SheetLogic.ProcessKill(b, Rec("id", "3b", "char", "Собрано", "kind", "reset", "boss", "reset"), "2.11.0", new List<object>());
            r["wordReset2"] = world.Data[1][0];
            SheetEntry rare = Add(b, "Редкие монстры", new object[] { "Маунт", "Босс", "Последнее убийство" }, new object[] { "Аэонакс", "Аэонакс", "своё" });
            rare.Formulas.Add(SheetLogic.Key(1, 2));
            SheetLogic.ProcessKill(b, Rec("id", "4", "char", "Эйра", "kind", "world", "boss", "Аэонакс", "time", 1700000000d), "", new List<object>());
            r["rareFormula"] = rare.Data[1][2];
            SheetLang english = SheetLang.Get("en");
            b = new MemoryBook { Language = english };
            world = Add(b, "Мировые боссы", new object[] { english.Word("Собрано?"), english.Word("Маунт"), english.Word("Босс / достижение / сундук"), english.Word("Источник"), "Mount", "Status" },
                new object[] { "No", "Serpent", "Sha of Anger", "link", false, false });
            english.ToRussian(world);
            foreach (string name in new[] { "Mount", "Status" })
            {
                SheetLogic.ProcessKill(b, Rec("id", name, "char", name, "kind", "world", "boss", "Sha of Anger"), "", new List<object>());
            }
            r["englishName"] = string.Join("|", world.Data[0].Skip(1).Concat(world.Data[1].Skip(4)).Select(v => v.ToString()).ToArray());

            // колонку «Пытался…» убрали: первая колонка — заметки игрока
            b = new MemoryBook();
            SheetEntry notes = Add(b, "Рейды Эйра", new object[] { "Заметки", "Рейд", "Маунт", "Босс", "Сложность / режим" }, new object[] { "", "Ульдуар", "Голова Мимирона", "Йогг-Сарон", "25" });
            Dictionary<string, object> reply = SheetLogic.ProcessKill(b, Rec("id", "1", "char", "Эйра", "kind", "raid", "boss", "Йогг-Сарон", "difficultyID", 14d), "", new List<object>());
            r["noColumn"] = notes.Data[1][0] + "|" + reply["status"] + "|" + reply["message"];

            // новый маунт обновления игры — и персонажу, у которого «Пытался…» переименована
            BuildPlan plan = new BuildPlan { Catalog = Catalog.Embedded() };
            plan.GameMounts.Add(3045);
            Func<long, object[]> master = id => SheetBuilder.MasterRows(plan, true).First(x => MountIndex.IdOf(x[cId]) == id);
            object[] mimiron = master(304);
            b = new MemoryBook();
            Add(b, "Рейды", raids, mimiron);
            object[] head = own.Cast<object>().ToArray();
            head[0] = "Убито?";
            SheetEntry eira = Add(b, "Рейды Эйра", head, SheetBuilder.CharacterRows(raids, new[] { mimiron }, true)[0]);
            game = new GameSnapshot();
            game.Mounts.Add(new GameDrop { Id = 3045 });
            SheetArrivals.Ensure(b, game);
            r["arrived"] = eira.Data.Count - 1 + "|" + (eira.Data.Count > 2 && eira.Data[2][0] == null);

            // переименованная колонка общего листа: понятная ошибка вместо падения и пустого листа
            b = new MemoryBook { Language = english };
            object[] edited = raids.Cast<object>().ToArray();
            edited[Array.IndexOf(raids, "Тип источника")] = "Тип";
            Add(b, "Рейды", edited, mimiron);
            r["noType"] = Error(() => SheetCreator.AddCharacters(b, new[] { new BuildCharacter("Эйра", true, false, false) }, s => { }));

            // выгрузка после смены языка игры: строки узнаются по номеру маунта
            plan.Lang = SheetLang.Get("de");
            plan.Game = new GameNames { MountLang = "de" };
            plan.Game.Mounts[304] = "Mimirons Kopf";
            b = new MemoryBook();
            b.SetProperty(SheetUpgrade.Property, SheetUpgrade.Current.ToString());
            List<object[]> german = SheetBuilder.MasterRows(plan, true), lines = SheetBuilder.CharacterRows(raids, german, true);
            plan.Game = new GameNames();
            List<object[]> other = SheetBuilder.MasterRows(plan, true), lines2 = SheetBuilder.CharacterRows(raids, other, true);
            object[] was = german.First(x => MountIndex.IdOf(x[cId]) == 304), now = other.First(x => MountIndex.IdOf(x[cId]) == 304);
            was[cTries] = 42d;
            object[] mine = lines.First(x => x[3].Equals(was[cMount])), yours = lines2.First(x => x[3].Equals(now[cMount]));
            mine[0] = "Да";
            mine[own.Length - 1] = false;
            // у одного маунта два источника: имена и боссы другие, порядок тот же
            object[] first = (object[])mimiron.Clone(), second = (object[])mimiron.Clone(), to1 = (object[])mimiron.Clone(), to2 = (object[])mimiron.Clone();
            foreach (object[] x in new[] { first, second, to1, to2 })
            {
                x[cId] = 247d;
            }
            first[cMount] = second[cMount] = "Blauer Drache";
            to1[cMount] = to2[cMount] = "Blue Drake";
            first[cBoss] = "eins";
            second[cBoss] = "zwei";
            to1[cBoss] = "one";
            to2[cBoss] = "two";
            first[cTries] = 7d;
            second[cTries] = 9d;
            Add(b, "Рейды", raids, german.Concat(new[] { first, second }).ToArray());
            Add(b, "Рейды Эйра", own, lines.ToArray());
            MemoryBook fresh = new MemoryBook();
            Add(fresh, "Рейды", raids, other.Concat(new[] { to1, to2 }).ToArray());
            Add(fresh, "Рейды Эйра", own, lines2.ToArray());
            SheetLogic.CopyState(b, fresh, new[] { "Эйра" });
            r["exportLanguage"] = was[cMount] + "|" + now[cMount] + "|" + now[cTries] + "|" + yours[0] + "|" + yours[own.Length - 1];
            r["exportSources"] = to1[cTries] + "|" + to2[cTries];
            b = new MemoryBook();
            fresh = new MemoryBook();
            object[] worldHead = { "Собрано?", "Маунт", "Босс", "Источник", "Собрано" };
            Add(b, "Мировые боссы", worldHead, new object[] { "Нет", "Змей", "Ша Злости", "link", true });
            SheetEntry moved = Add(fresh, "Мировые боссы", worldHead, new object[] { "Нет", "Змей", "Ша Злости", "link", false });
            SheetLogic.CopyState(b, fresh, new[] { "Собрано" });
            r["exportWord"] = moved.Data[1][0] + "|" + moved.Data[1][4];
            r["mountByName"] = SheetLang.MountByName("Mimirons Kopf") + "|" + SheetLang.MountByName("Голова Мимирона") + "|" + SheetLang.MountByName("нет такого");

            // ошибка Google без ответа, выполнен ли запрос
            GoogleConfig.ApplyTestOverride();
            System.Net.WebRequest.DefaultWebProxy = null;
            SessionCache.Set("test", 3600);
            Func<string, int, Dictionary<string, object>> cut = (what, n) => SheetBuilder.O(what,
                SheetBuilder.O("range", SheetBuilder.O("sheetId", 1, "dimension", "ROWS", "startIndex", 1, "endIndex", 2)));
            r["delete504"] = Error(() => GoogleSheets.BatchUpdate("delete504", new List<object> { cut("deleteDimension", 1) })).Split(':')[0];
            r["delete429"] = Error(() => GoogleSheets.BatchUpdate("delete429", new List<object> { cut("deleteDimension", 1) }));
            r["insert503"] = Error(() => GoogleSheets.BatchUpdate("insert503", new List<object> { cut("insertDimension", 1) })).Split(':')[0];
            r["format503"] = Error(() => GoogleSheets.BatchUpdate("format503", new List<object> { cut("updateDimensionProperties", 1) }));
            r["sheet503"] = Error(() => GoogleSheets.BatchUpdate("sheet503", new List<object> { cut("deleteDimension", 1), SheetBuilder.O("deleteSheet", SheetBuilder.O("sheetId", 5)) }));
            GoogleBook twice = GoogleBook.Load("twice");
            r["property"] = twice.GetProperty("resetAt") + "|" + twice.Reusable;
            r["propertyError"] = (Error(() => twice.SetProperty("fail", "1")).Length > 0) + "|" + twice.Reusable;

            // --set-attempts: строка без числа не обнуляет счётчик
            BuildPlan data = new BuildPlan { Catalog = Catalog.Embedded(), Title = "x" };
            data.Characters.Add(new BuildCharacter("Эйра", true, true, true));
            LocalBook.Create(AppPaths.LocalBookFile, data);
            Settings local = new Settings { Mode = Settings.ModeLocal };
            local.Save(AppPaths.SettingsFile);
            Func<string, string> set = json =>
            {
                MethodInfo run = typeof(Program).GetMethod("RunSetAttempts", BindingFlags.NonPublic | BindingFlags.Static);
                object code = run.Invoke(null, new object[] { File_(dir, "attempts.json", json) });
                return code + ":" + AttemptsEdit.Rows(LocalBook.Load(AppPaths.LocalBookFile)).Where(x => x.Mount == "Голова Мимирона").Sum(x => x.N);
            };
            r["setAttempts"] = set("[{\"mount\":\"Голова Мимирона\",\"n\":42}]") + "|" + set("[{\"mount\":\"Голова Мимирона\"}]") + "|" + set("[{\"mount\":\"Голова Мимирона\",\"n\":\"\"}]")
                + "|" + set("[{\"mount\":\"Голова Мимирона\",\"n\":\"43\"}]") + "|" + set("[{\"mount\":\"Голова Мимирона\",\"n\":\"NaN\"}]");

            // копия за день, в которой вместо листов пустые места
            string before = File.ReadAllText(AppPaths.LocalBookFile), copies = Path.Combine(dir, "backups");
            Directory.CreateDirectory(copies);
            List<string> refused = new List<string>();
            foreach (string bad in new[] { "{\"format\":1,\"sheets\":[{}]}", "{\"format\":1,\"sheets\":[{\"name\":\"Рейды\",\"rows\":[[],[]]}]}", "{\"format\":1,\"sheets\":[]}" })
            {
                refused.Add(Error(() => LocalBook.Restore(AppPaths.LocalBookFile, File_(copies, "local-data-2026-01-01.json", bad))).Split(':')[0]);
            }
            r["badCopy"] = string.Join("|", refused.ToArray()) + "|" + (File.ReadAllText(AppPaths.LocalBookFile) == before);
            LocalBook.Restore(AppPaths.LocalBookFile, File_(copies, "local-data-2026-01-02.json", before));
            r["goodCopy"] = LocalBook.Load(AppPaths.LocalBookFile).Entries.Count > 3;

            // копий хранится семь, а чужой файл рядом с ними — не копия
            string budget = File_(copies, "local-data-000-budget.json", "mine");
            for (int i = 1; i <= 7; i++)
            {
                File_(copies, "local-data-2025-01-0" + i + ".json", "{}");
            }
            File.Delete(Path.Combine(copies, "local-data-" + DateTime.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture) + ".json"));
            typeof(LocalBook).GetMethod("KeepDaily", BindingFlags.NonPublic | BindingFlags.Static).Invoke(null, new object[] { AppPaths.LocalBookFile });
            r["copies"] = File.Exists(budget) + "|" + LocalBook.DailyCopies(AppPaths.LocalBookFile).Count;

            // перенос данных в другую папку сорвался посередине
            string usual = Path.Combine(dir, "usual"), target = Path.Combine(dir, "target");
            Environment.SetEnvironmentVariable("MSS_DEFAULT_DATA", usual);
            Directory.CreateDirectory(Path.Combine(usual, "backups"));
            foreach (string f in new[] { "settings.json", "local-data.json", "sync.log", Path.Combine("backups", "local-data-2026-12-01.json") })
            {
                File.WriteAllText(Path.Combine(usual, f), "{}");
            }
            Directory.CreateDirectory(Path.Combine(target, Path.Combine("sync.log", "sync.log")));   // файл сюда не скопируется (mono кладёт его внутрь папки, поэтому две)
            r["moveFails"] = (Error(() => DataFolder.Move(usual, target)).Length > 0) + "|" + File.Exists(DataFolder.PointerFile) + "|" + DataFolder.HasData(target);
            Directory.Delete(Path.Combine(target, "sync.log"), true);
            File.WriteAllText(Path.Combine(target, "settings.json"), "{}");   // успело скопироваться
            File.WriteAllText(Path.Combine(usual, "settings.json"), "{\"now\":1}");
            DataFolder.Move(usual, target);
            r["moveAgain"] = File.ReadAllText(Path.Combine(target, "settings.json")) + "|" + File.Exists(Path.Combine(target, "sync.log")) + "|"
                + File.Exists(Path.Combine(Path.Combine(target, "backups"), "local-data-2026-12-01.json")) + "|" + Directory.GetFiles(target, "*unfinished*").Length;
            File.WriteAllText(Path.Combine(target, "settings.json"), "{\"own\":1}");
            File.Delete(DataFolder.PointerFile);
            DataFolder.Move(usual, target);
            r["moveKeeps"] = DataFolder.HasData(target) + File.ReadAllText(Path.Combine(target, "settings.json"));

            // ответа на отправку нет: дошла она до таблицы или нет, видно по «Попыток» её строк
            MemoryBook sheets = new MemoryBook();
            SheetEntry counted = Add(sheets, "Рейды", new object[] { "Маунт", "Попыток" }, new object[] { "Отмщение", 5.0 }, new object[] { "Непобедимый", 7.0 });
            List<object> batch = new List<object>
            {
                Rec("id", "K1", "status", "ok", "attempts", new List<object> { Rec("sheet", "Рейды", "row", 2.0, "mount", "Отмщение", "was", 5.0, "n", 6.0) }),
                Rec("id", "K2", "status", "reset"),
                Rec("id", "K3", "status", "ok", "attempts", new List<object> { Rec("sheet", "Рейды", "row", 2.0, "mount", "Отмщение", "was", 6.0, "n", 7.0) }),
            };
            Func<double, string> recall = n =>
            {
                counted.Data.First(row => "Отмщение".Equals(row[0]))[1] = n;
                sheets.Properties.Clear();
                Dictionary<string, object> lost = SheetLogic.Recall(sheets, batch);
                return (lost == null ? "send" : J.Arr(J.Get(lost, "results")).Count.ToString()) + sheets.Properties.Count;
            };
            r["recall"] = string.Join("|", new[] { recall(5), recall(7), recall(40) });
            counted.Data.Insert(1, new object[] { "Новый маунт", 5.0 });   // строки сдвинулись: на месте маунта — другой
            r["recallMoved"] = recall(5) + "|" + recall(7);
            counted.Data.Clear();
            counted.Data.Add(new object[] { "Маунт" });
            r["recallGone"] = SheetLogic.Recall(sheets, batch) == null;

            // список отправляемого переезжает вместе со списком отправленного, а чужой не остаётся
            string list = File_(dir, "sent-ids-x.txt", "old\t1\n"), pending = list + SentLedger.SendingSuffix;
            File.WriteAllText(pending, "old");
            Program.TakeSent(Encoding.UTF8.GetBytes("new"), list, Encoding.UTF8.GetBytes("now"));
            string taken = File.ReadAllText(list) + File.ReadAllText(pending);
            Program.TakeSent(Encoding.UTF8.GetBytes("new"), list);
            taken += "|" + File.Exists(pending);
            File.WriteAllText(pending, "old");
            Program.TakeSent(null, list, Encoding.UTF8.GetBytes("now"));
            r["sendingMoves"] = taken + "|" + File.Exists(pending) + File.Exists(list);

            // чередование цветов поверх чередования: Google отказал бы всему пакету
            Bands bands = new Bands(), after;
            Func<long, int, int, int, int, Dictionary<string, object>> area = (s, r0, r1, c0, c1) =>
                Rec("sheetId", s, "startRowIndex", (long)r0, "endRowIndex", (long)r1, "startColumnIndex", (long)c0, "endColumnIndex", (long)c1);
            Func<long, int, int, int, int, object> paint = (s, r0, r1, c0, c1) => Rec("addBanding", Rec("bandedRange", Rec("range", area(s, r0, r1, c0, c1))));
            Func<string, long, string, int, int, object> shift = (what, s, dim, from, to) =>
                Rec(what, Rec("range", Rec("sheetId", s, "dimension", dim, "startIndex", (long)from, "endIndex", (long)to)));
            bands.Add(1, area(1, 0, 10, 0, 5));
            bands.Add(2, Rec("sheetId", 2L));   // весь лист
            Func<object[], string> fit = req =>
            {
                List<object> kept = bands.Fit(req.ToList(), out after);
                return string.Concat(req.Select(x => kept.Contains(x) ? "+" : "-").ToArray());
            };
            r["bands"] = string.Join("|", new[]
            {
                fit(new[] { paint(1, 10, 12, 0, 5), paint(1, 9, 11, 0, 5), paint(1, 11, 13, 0, 5), paint(1, 0, 10, 5, 7), paint(3, 0, 10, 0, 5), paint(2, 50, 60, 0, 1) }),
                fit(new[] { shift("deleteDimension", 1, "ROWS", 7, 10), paint(1, 7, 9, 0, 5), paint(1, 6, 7, 0, 5) }),
                fit(new[] { shift("insertDimension", 1, "ROWS", 3, 5), paint(1, 11, 14, 0, 5), paint(1, 12, 14, 0, 5) }),
                fit(new[] { shift("insertDimension", 1, "COLUMNS", 0, 1), paint(1, 0, 10, 0, 1), paint(1, 0, 10, 5, 6) }),
                fit(new[] { shift("deleteDimension", 1, "ROWS", 0, 10), paint(1, 0, 4, 0, 5) }),
                fit(new[] { (object)Rec("deleteSheet", Rec("sheetId", 2L)), paint(2, 0, 4, 0, 5) }),
                fit(new[] { paint(1, 9, 11, 0, 5) }),   // пакеты выше не отправлены: полосы листов прежние
            });

            Stream o = Console.OpenStandardOutput();
            byte[] bytes = new UTF8Encoding(false).GetBytes(Json.Write(r, false));
            o.Write(bytes, 0, bytes.Length);
            return 0;
        }
    }
}
