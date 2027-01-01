// Test host (2.11.0): what the player keeps in the table himself - own columns, formulas, notes - survives the program's work, and the
// copy of the local data into a new Google table loses nothing. args[0] is an empty folder; prints JSON.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;

namespace MountSheetSync
{
    static class OwnDataHost
    {
        static SheetEntry Add(MemoryBook book, string name, object[] header, params object[][] rows)
        {
            SheetEntry e = new SheetEntry { Name = name, SheetId = book.Entries.Count + 1 };
            e.Data.Add(header);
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

        static int Main(string[] args)
        {
            Tr.Use("ru");
            Log.Init(Path.Combine(args[0], "test.log"), false);
            Dictionary<string, object> r = new Dictionary<string, object>();
            string[] head = SheetBuilder.CharHeader(true);

            // сброс недели и убийство: формула игрока в «Пытался…» остаётся формулой
            MemoryBook b = new MemoryBook();
            SheetEntry own = Add(b, "Рейды Эйра", head, new object[] { "Да", "x", "Рейд", "Маунт", "Босс", "Mythic", "Нет", true },
                new object[] { "Да", "x", "Рейд", "Маунт 2", "Босс 2", "Mythic", "Нет", true });
            own.Formulas.Add(SheetLogic.Key(1, 0));
            SheetLogic.ProcessKill(b, Rec("kind", "reset", "id", "1", "char", "Эйра", "boss", "reset"), "2.11.0", new List<object>());
            r["resetKeepsFormula"] = own.Data[1][0];
            r["resetClearsMark"] = own.Data[2][0];
            own.Data[1][0] = "Нет";
            Dictionary<string, object> kill = SheetLogic.ProcessKill(b, Rec("kind", "raid", "id", "2", "char", "Эйра", "boss", "Босс", "difficultyID", 16d), "2.11.0", new List<object>());
            r["killKeepsFormula"] = own.Data[1][0];
            r["killFound"] = kill["status"];

            // своя колонка с похожим именем левее нашей
            SheetEntry farm = Add(b, "Рейды Мирна", new object[] { "Маунт", "Босс", "Фармлю с другом", "Фармлю" }, new object[] { "Маунт", "Босс", true, true });
            SheetLogic.ProcessKill(b, Rec("kind", "plan", "char", "Мирна", "id", "p", "boss", "Босс", "mount", "Маунт", "farm", false), "2.11.0", new List<object>());
            r["farmColumn"] = farm.Data[1][2] + "|" + farm.Data[1][3];
            object[] renamed = { "Маунт", "Фармлю?" };
            r["renamedColumn"] = SheetLogic.FindCol(renamed, "^фармлю", -1);

            // обновление вида: своя «частота» и своя формула шанса
            b = new MemoryBook();
            b.SetProperty(SheetUpgrade.Property, "10");
            SheetEntry rare = Add(b, "Редкие монстры", new object[] { "Моя частота", "Сброс / частота", "ID в игре" }, new object[] { "Ежедневно", "Ежедневно", 1173d });
            SheetUpgrade.Ensure(b);
            r["resetColumn"] = rare.Data[1][0] + "|" + rare.Data[1][1];
            foreach (object total in new object[] { "мой текст", "" })
            {
                b = new MemoryBook();
                SheetEntry m = Add(b, "Рейды", new object[] { "Маунт", "ID в игре", "Шанс выпадения", "Попыток", "Шанс за все попытки" },
                    new object[] { "Порождение Хорридона", 531d, "1%", 20d, total });
                m.Formulas.Add(SheetLogic.Key(1, 4));
                List<object> req = new List<object>();
                typeof(SheetUpgrade).GetMethod("FixChances", BindingFlags.NonPublic | BindingFlags.Static).Invoke(null, new object[] { b, req });
                r[total.ToString().Length > 0 ? "ownChance" : "ourChance"] = req.Count;
            }

            // США и Европа в одной таблице: сброс одного региона не открывает убитое в другом
            SentLedger ledger = new SentLedger(null);
            ledger.Mark("us", Epoch.Now);
            List<Dictionary<string, object>> queue = new SyncEngine(null, ledger).GetSendList(new List<Dictionary<string, object>>
            {
                Rec("kind", "raid", "char", "Мирна", "id", "us", "boss", "Босс", "weekEnd", (double)Epoch.Now + 500000),
                Rec("kind", "raid", "char", "Мирна", "id", "old", "boss", "Босс", "weekEnd", (double)Epoch.Now - 100, "time", (double)Epoch.Now - 5000),
                Rec("kind", "reset", "char", "Эйра", "id", "eu", "boss", "reset", "weekEnd", (double)Epoch.Now + 580000),
            });
            b = new MemoryBook();
            SheetEntry us = Add(b, "Рейды Мирна", head, new object[] { "Да", "x", "Рейд", "Маунт", "Босс", "Mythic", "Нет", true });
            foreach (Dictionary<string, object> k in queue)
            {
                SheetLogic.ProcessKill(b, k, "2.11.0", new List<object>());
            }
            r["otherRegion"] = queue.Count + "|" + us.Data[1][0] + "|" + (queue.Any(k => J.Str(k, "id") == "us" && k.ContainsKey("again")) ? "again" : "new");

            // новый персонаж: заметки без заголовка справа от галочек остаются на месте
            LocalBook local = LocalBook.Empty(Path.Combine(args[0], "own.json"));
            SheetEntry world = Add(new MemoryBook(), SheetLogic.WorldSheet, new object[] { "Собрано?", "Аддон", "Локация", "Маунт", "Источник", "Эйра", "" },
                new object[] { "Нет", "x", "Место", "Маунт", "x", true, "моя заметка" });
            local.Entries.Add(world);
            SheetCreator.UpdateCharacters(local, new[] { new BuildCharacter("Эйра", false, false, true), new BuildCharacter("Мирна", false, false, true) }, s => { });
            r["notes"] = string.Join("|", world.Data[0].Skip(5).Select(v => SheetLogic.CellText(v)).ToArray()) + "|" + world.Data[1][6];

            // выгрузка в новую таблицу: сложности, «Фармлю» и выпавшие маунты
            b = new MemoryBook();
            b.SetProperty(SheetUpgrade.Property, SheetUpgrade.Current.ToString());
            MemoryBook to = new MemoryBook();
            object[] row = { "Нет", "x", "Рейд", "Маунт", "Босс", "Normal/Heroic/Mythic", "Нет", true };
            SheetEntry src = Add(b, "Рейды Эйра", head, (object[])row.Clone()), dst = Add(to, "Рейды Эйра", head, (object[])row.Clone());
            b.AppendColumn(src, new List<object> { SheetLogic.PartsColumn, "N" }, true);
            src.Data[1][7] = false;
            Add(b, SheetBuilder.DropsSheet, SheetBuilder.DropsHeader, new object[] { "2026-01-01", "Маунт 2", "Босс 2", 23d, 0.2d }, new object[] { "", "Маунт 3", "", "", "" });
            SheetEntry drops = Add(to, SheetBuilder.DropsSheet, SheetBuilder.DropsHeader);
            SheetLogic.CopyState(b, to, new[] { "Эйра" });
            r["exportParts"] = SheetLogic.CellText(dst.Data[0].Last()) + "|" + dst.Data[1].Last() + "|" + dst.Data[1][7];
            r["exportDrops"] = (drops.Data.Count - 1) + "|" + string.Join("|", drops.Data[1].Select(v => SheetLogic.CellText(v)).ToArray());
            SheetLogic.CopyState(b, to, new[] { "Эйра" });
            r["exportTwice"] = drops.Data.Count - 1;

            // данные прежнего вида: сложность Головы Мимирона с тех пор исправлена; кого убрали из списка — тоже переносится
            string old = Path.Combine(args[0], "old.json");
            File.WriteAllText(old, "{\"format\":1,\"properties\":{\"layout\":\"11\"},\"sheets\":[{\"name\":\"Рейды Мирна\",\"id\":1,\"rows\":["
                + "[\"Пытался на этой неделе?\",\"Маунт\",\"Босс / достижение / сундук\",\"Сложность / режим\",\"Фармлю\"],"
                + "[\"Да\",\"Голова Мимирона\",\"Йогг-Сарон\",\"25-player loot table / no Keepers\",false]]}]}");
            LocalBook before = LocalBook.Load(old);
            before.ReadOnly = true;
            Roster.Note(before, new[] { "Анна" }, new string[0], true);
            to = new MemoryBook();
            dst = Add(to, "Рейды Мирна", new object[] { "Пытался на этой неделе?", "Маунт", "Босс / достижение / сундук", "Сложность / режим", "Фармлю" },
                new object[] { "Нет", "Голова Мимирона", "Йогг-Сарон", "Normal", true });
            string kept = File.ReadAllText(old);
            SheetLogic.CopyState(before, to, new[] { "Мирна" });
            r["exportOld"] = dst.Data[1][0] + "|" + dst.Data[1][4] + "|" + (File.ReadAllText(old) == kept);
            GameCharacter anna = new GameCharacter { Name = "Анна", Realm = "Мир", Listed = true, ListedAt = Epoch.Now - 1000 };
            r["exportRoster"] = Roster.Read(to).Count + "|" + Roster.Wanted(to, anna, false);

            // файл данных без листов — повреждён: читаем копию, а не пустоту
            string hurt = Path.Combine(args[0], "hurt.json");
            File.WriteAllText(hurt, "{\"format\":1}");
            File.Copy(old, hurt + ".bak");
            r["hurtFile"] = LocalBook.Load(hurt).Entries.Count + "|" + File.Exists(hurt + ".damaged");

            // своя колонка точно перед нашей, с пометкой в скобках
            r["notedColumn"] = SheetLogic.FindCol(new object[] { "Маунт", "Фармлю (с другом)", "Фармлю" }, "^фармлю", -1) + "|"
                + SheetLogic.FindCol(new object[] { "Маунт", "Фармлю (да / нет)" }, "^фармлю", -1) + "|"
                + SheetLogic.FindCol(new object[] { "Маунт", "Попыток (всего)", "Шанс за все попытки" }, SheetLogic.AttemptsPattern, -1);

            // «Заметки» на «Мировых боссах» — не персонаж; формула в колонке без заголовка — занятое место
            local = LocalBook.Empty(Path.Combine(args[0], "own2.json"));
            world = Add(new MemoryBook(), SheetLogic.WorldSheet, new object[] { "Собрано?", "Аддон", "Локация", "Маунт", "Источник", "Эйра", "Заметки", "" },
                new object[] { "Нет", "x", "Место", "Маунт", "x", true, "у входа", "" });
            world.Formulas.Add(SheetLogic.Key(1, 7));
            local.Entries.Add(world);
            r["worldCharacters"] = string.Join(",", SheetCreator.TableCharacters(local).Select(c => c.Name).ToArray());
            SheetCreator.UpdateCharacters(local, new[] { new BuildCharacter("Эйра", false, false, true), new BuildCharacter("Мирна", false, false, true) }, s => { });
            r["worldColumns"] = string.Join("|", world.Data[0].Skip(5).Select(v => SheetLogic.CellText(v)).ToArray());

            // окно «Персонажи…» открыто, а на другом компьютере тем временем добавили Торвина: его листы не удаляем
            local = LocalBook.Empty(Path.Combine(args[0], "own3.json"));
            Action<string> sheet = delegate(string name)
            {
                SheetEntry e = Add(new MemoryBook(), name, head);
                e.SheetId = 100 + local.Entries.Count;
                local.Entries.Add(e);
            };
            sheet("Рейды Эйра");
            sheet("Рейды Мирна");
            BuildCharacter[] wanted = { new BuildCharacter("Эйра", true, false, false) };
            CharacterChanges shown = SheetCreator.Diff(local, wanted);
            sheet("Рейды Торвин");
            SheetCreator.UpdateCharacters(local, wanted, s => { }, shown);
            r["otherComputer"] = string.Join(",", local.Entries.Select(e => e.Name).Where(n => n.StartsWith("Рейды ", StringComparison.Ordinal)).ToArray());

            // окно «Попытки…» открыто, а программа посчитала ещё одно убийство
            b = new MemoryBook();
            SheetEntry raids = Add(b, "Рейды", new object[] { "Маунт", "Босс / достижение / сундук", "Шанс выпадения", "Попыток" }, new object[] { "Маунт", "Босс", "1%", 10d });
            List<AttemptRow> edit = AttemptsEdit.Rows(b);
            edit[0].N = 20;
            raids.Data[1][3] = 11d;
            AttemptsEdit.Save(b, edit);
            r["attemptsMeanwhile"] = raids.Data[1][3];

            // повреждённый файл сохранений: число, которого не бывает, не мешает прочитать остальное
            string sv = Path.Combine(args[0], "sv.lua");
            File.WriteAllText(sv, "MountSheetSyncDB = {\n[\"kills\"] = {\n{\n[\"id\"] = \"a\",\n[\"boss\"] = \"Босс\",\n[\"char\"] = \"Эйра\",\n[\"weekEnd\"] = 1e999,\n},\n},\n}\n", new UTF8Encoding(false));
            List<Dictionary<string, object>> records = SavedVariables.ParseRecords(File.ReadAllText(sv));
            r["damagedNumber"] = records.Count + "|" + J.Long(records[0], "weekEnd") + "|" + J.Long(Rec("x", 1e300), "x");

            // удаление программы: в выбранной папке остаётся всё чужое
            string usual = Path.Combine(args[0], "usual"), mine = Path.Combine(args[0], "mine");
            Environment.SetEnvironmentVariable("MSS_DEFAULT_DATA", usual);
            Directory.CreateDirectory(Path.Combine(usual, "backups"));
            Directory.CreateDirectory(Path.Combine(mine, "photos"));
            foreach (string f in new[] { "settings.json", "local-data.json", "local-data.json.bak", "sync.log", "google-token.dat", Path.Combine("backups", "local-data-2026-12-01.json") })
            {
                File.WriteAllText(Path.Combine(usual, f), "{}");
            }
            File.WriteAllText(Path.Combine(mine, "диплом.docx"), "x");
            File.WriteAllText(Path.Combine(mine, "local-data-budget.xlsx"), "x");
            File.WriteAllText(Path.Combine(mine, "sync.logger.txt"), "x");
            File.WriteAllText(Path.Combine(mine, "settings.json.old"), "x");              // похоже на наше, но программа таких не пишет
            File.WriteAllText(Path.Combine(mine, "local-data.json.notes.txt"), "x");
            File.WriteAllText(Path.Combine(usual, "local-data.before-import.json"), "{}");
            File.WriteAllText(Path.Combine(Path.Combine(mine, "photos"), "1.jpg"), "x");
            DataFolder.Move(usual, mine);
            r["folderMoved"] = File.Exists(Path.Combine(mine, "local-data.json.bak")) && File.Exists(Path.Combine(Path.Combine(mine, "backups"), "local-data-2026-12-01.json"));
            string second = Path.Combine(args[0], "second");
            DataFolder.Move(mine, second);
            r["folderSecond"] = File.Exists(Path.Combine(second, "settings.json")) + "|" + File.Exists(Path.Combine(second, "диплом.docx")) + "|" + Directory.Exists(Path.Combine(second, "photos"));
            DataFolder.Remove(mine);   // папка больше не выбрана: обычную это не касается
            r["folderRemoved"] = string.Join(",", Directory.GetFileSystemEntries(mine).Select(f => Path.GetFileName(f)).OrderBy(f => f, StringComparer.Ordinal).ToArray()) + "|" + Directory.Exists(usual);
            DataFolder.Remove(second);
            r["folderAllGone"] = !Directory.Exists(second) && !Directory.Exists(usual);
            string nested = Path.Combine(usual, "мои данные");
            Directory.CreateDirectory(nested);
            File.WriteAllText(Path.Combine(usual, "settings.json"), "{}");
            File.WriteAllText(Path.Combine(nested, "диплом.docx"), "x");
            DataFolder.Move(usual, nested);
            DataFolder.Remove(nested);
            r["folderNested"] = File.Exists(Path.Combine(nested, "диплом.docx")) + "|" + File.Exists(Path.Combine(nested, "settings.json")) + "|" + File.Exists(Path.Combine(usual, "settings.json"));

            Stream o = Console.OpenStandardOutput();
            byte[] bytes = new UTF8Encoding(false).GetBytes(Json.Write(r, false));
            o.Write(bytes, 0, bytes.Length);
            return 0;
        }
    }
}
