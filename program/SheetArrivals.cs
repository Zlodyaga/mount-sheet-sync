// Маунты следующего обновления игры («upcoming» в catalog.json): на тестовом сервере они уже есть, у игроков — ещё нет. Их строки
// ждут, пока маунт не появится в журнале маунтов игрока (снимок аддона), и тогда один раз дописываются в готовую таблицу. В новой
// таблице они есть, только если игра их уже знает (SheetBuilder.MasterRows). Умеет рейды, подземелья и редких монстров.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

namespace MountSheetSync
{
    static class SheetArrivals
    {
        /// <summary>Какие из этих маунтов таблица уже получила («3045/3079»): строку, убранную игроком, второй раз не дописываем.</summary>
        public const string Property = "arrived";

        /// <summary>Дописать строки маунтов, которые появились в игре. true — таблица изменилась.</summary>
        public static bool Ensure(IStructuredBook book, GameSnapshot game)
        {
            Catalog catalog = Catalog.Embedded();
            HashSet<long> known = game.MountIds();
            HashSet<long> had = new HashSet<long>(Encounters.Ids(book.GetProperty(Property)));
            long[] fresh = catalog.Upcoming.Where(id => known.Contains(id) && !had.Contains(id)).OrderBy(id => id).ToArray();
            if (fresh.Length == 0)
            {
                return false;
            }
            BuildPlan plan = new BuildPlan
            {
                Catalog = catalog, Lang = book.Lang ?? SheetLang.Russian, Game = GameNames.From(game), GameMounts = known,
                CollectedIds = game.CollectedIds, CollectedMounts = game.CollectedMounts,
            };
            List<object> req = new List<object>();
            List<Action> memory = new List<Action>();
            List<string> names = new List<string>();
            HashSet<long> waiting = new HashSet<long>();   // лист есть, но пока не похож на наш (колонку переименовали): в другой раз
            foreach (bool raid in new[] { true, false })
            {
                string[] header = SheetBuilder.MasterHeader(raid);
                int cId = Array.IndexOf(header, SheetBuilder.IdColumn);
                List<object[]> rows = SheetBuilder.MasterRows(plan, raid).Where(r => fresh.Contains(MountIndex.IdOf(r[cId]))).ToList();
                if (rows.Count > 0 && !AddMasterRows(book, req, memory, header, rows, raid))
                {
                    SheetEntry sheet = SheetLogic.ByName(book, raid ? SheetBuilder.RaidsSheet : SheetBuilder.DungeonsSheet);
                    if (sheet != null && sheet.Data.Count > 0)   // листа нет совсем — игрок его убрал, ждать нечего
                    {
                        waiting.UnionWith(rows.Select(r => MountIndex.IdOf(r[cId])));
                    }
                }
                else if (rows.Count > 0)
                {
                    SheetUpgrade.AddCharacterRows(book, req, memory, SheetBuilder.CharacterRows(header, rows, raid), raid);
                    int cMount = Array.IndexOf(header, "Маунт");
                    names.AddRange(rows.Select(r => SheetLogic.CellText(r[cMount])));
                }
            }
            string rares = SheetUpgrade.AddRares(book, req, memory, fresh, plan);
            if (rares != null)
            {
                names.Add(rares);
            }
            string arrived = string.Join("/", had.Union(fresh.Where(id => !waiting.Contains(id))).OrderBy(id => id).Select(id => id.ToString(CultureInfo.InvariantCulture)).ToArray());
            if (req.Count == 0)
            {
                if (arrived != (book.GetProperty(Property) ?? ""))
                {
                    book.SetProperty(Property, arrived);   // новая таблица: строки в ней с самого начала
                    book.Flush();
                }
                return false;
            }
            if (book.GetProperty(CollectionSync.CheckedProperty) != null)
            {
                book.SetProperty(CollectionSync.CheckedProperty, "0");   // новые строки надо сверить с коллекцией и статистикой
            }
            book.Apply(req, Property, arrived);
            foreach (Action a in memory)
            {
                a();
            }
            book.Flush();
            Log.Write(Tr.L("Маунты нового обновления игры добавлены в таблицу: {0}.", string.Join(", ", names.ToArray())));
            return true;
        }

        /// <summary>
        /// Строки в конец «Рейдов» или «Подземелий», по названиям колонок: их могли переставить. false — листа нет или он не похож
        /// на наш; true — строки на листе есть, добавленные сейчас или бывшие там раньше.
        /// </summary>
        static bool AddMasterRows(IStructuredBook book, List<object> req, List<Action> memory, string[] header, List<object[]> rows, bool raid)
        {
            SheetEntry master = SheetLogic.ByName(book, raid ? SheetBuilder.RaidsSheet : SheetBuilder.DungeonsSheet);
            if (master == null || master.Data.Count == 0)
            {
                return false;
            }
            object[] h = master.Data[0];
            int cMount = SheetLogic.FindCol(h, "маунт", -1);
            if (cMount < 0)
            {
                return false;
            }
            int cId = SheetLogic.FindCol(h, "^id в игре$", -1);
            int cDrop = SheetLogic.FindCol(h, "^шанс выпадения$", -1);
            int cAttempts = SheetLogic.FindCol(h, SheetLogic.AttemptsPattern, -1);
            int cChance = SheetLogic.FindCol(h, "^шанс за все попытки$", -1);
            int cLeft = SheetLogic.FindCol(h, "^осталось попыток", -1);
            int start = 1;
            HashSet<long> ids = new HashSet<long>();
            HashSet<string> names = new HashSet<string>();
            for (int r = 1; r < master.Data.Count; r++)
            {
                object[] row = master.Data[r];
                ids.Add(cId >= 0 ? MountIndex.IdOf(SheetLogic.At(row, cId)) : 0);
                names.Add(SheetLogic.Norm(SheetLogic.At(row, cMount)));
                for (int c = 0; c < row.Length; c++)
                {
                    if (c != cLeft && SheetLogic.CellText(row[c]).Length > 0)   // «Осталось попыток» — одна формула на всю колонку, она растекается до конца листа
                    {
                        start = r + 1;
                        break;
                    }
                }
            }
            int iId = Array.IndexOf(header, SheetBuilder.IdColumn), iMount = Array.IndexOf(header, "Маунт");
            List<object[]> add = new List<object[]>();
            foreach (object[] row in rows)
            {
                if (ids.Contains(MountIndex.IdOf(row[iId])) || names.Contains(SheetLogic.Norm(row[iMount])))
                {
                    continue;
                }
                object[] cells = new object[h.Length];
                for (int c = 0; c < h.Length; c++)
                {
                    int i = Array.FindIndex(header, x => SheetLogic.Norm(x) == SheetLogic.Norm(h[c]));
                    cells[c] = i >= 0 ? row[i] ?? "" : null;   // null - колонка игрока: её не пишем
                }
                if (cDrop >= 0 && cAttempts >= 0 && cChance >= 0)
                {
                    object[] attempt = SheetLogic.AttemptCells(cells[cDrop], cAttempts, start + add.Count);
                    cells[cAttempts] = attempt[0];
                    cells[cChance] = attempt[1];
                }
                add.Add(cells);
            }
            if (add.Count > 0)
            {
                SheetBuilder.AppendMaster(req, (int)master.SheetId, start, add, h.Select(x => SheetLogic.CellText(x)).ToArray(), raid);
                memory.Add(() =>
                {
                    master.Data.RemoveRange(start, master.Data.Count - start);   // только пустые строки под таблицей
                    SheetUpgrade.AddRows(master, add, cChance);
                });
            }
            return true;
        }
    }
}
