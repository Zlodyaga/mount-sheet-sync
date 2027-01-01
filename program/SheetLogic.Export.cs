// Перенос состояния между двумя книгами одного устройства (данные «на этом компьютере» → новая таблица Google):
// отметки недели, «Фармлю», «Попыток», «Собрано?», раздельные сохранения, галочки персонажей на общих листах и выпавшие маунты.
// Тексты каталога не трогаем: новая таблица уже создана по свежему каталогу.

using System;
using System.Collections.Generic;
using System.Linq;

namespace MountSheetSync
{
    static partial class SheetLogic
    {
        static readonly string[] StateColumns = { "пытался", "^фармлю", AttemptsPattern, "собрано", PartsPattern };

        static string RowKey(object[] row, int cMount, int cBoss, int cDiff)
        {
            return Norm(At(row, cMount)) + "|" + Norm(At(row, cBoss)) + "|" + (cDiff >= 0 ? Norm(At(row, cDiff)) : "");
        }

        /// <summary>
        /// Для каждой строки нового листа — строка прежнего (-1 — нет). Обычно узнаём по маунту, боссу и сложности. Клиент на другом языке
        /// называет маунта и босса иначе: оставшиеся — по mountID и сложности, по порядку, если их поровну (у маунта бывает два источника).
        /// </summary>
        static int[] SameRows(List<object[]> from, List<object[]> to)
        {
            Func<List<object[]>, int, string> byName = (d, r) =>
                RowKey(d[r], FindCol(d[0], "маунт", -1), FindCol(d[0], "босс", -1), FindCol(d[0], "сложност|режим", -1));
            Func<List<object[]>, int, string> byId = (d, r) =>
            {
                int cId = FindCol(d[0], "^id в игре$", -1), cDiff = FindCol(d[0], "сложност|режим", -1);
                long id = cId >= 0 ? MountIndex.IdOf(At(d[r], cId)) : 0;
                id = id > 0 ? id : SheetLang.MountByName(At(d[r], FindCol(d[0], "маунт", -1)));
                return id > 0 ? id + "|" + (cDiff >= 0 ? Norm(At(d[r], cDiff)) : "") : "";
            };
            int[] same = Enumerable.Repeat(-1, to.Count).ToArray();
            Dictionary<string, int> rows = new Dictionary<string, int>();
            for (int r = from.Count - 1; r > 0; r--)
            {
                rows[byName(from, r)] = r;
            }
            for (int r = 1; r < to.Count; r++)
            {
                int sr;
                same[r] = rows.TryGetValue(byName(to, r), out sr) ? sr : -1;
            }
            ILookup<string, int> left = Enumerable.Range(1, from.Count - 1).Except(same).ToLookup(r => byId(from, r));
            foreach (IGrouping<string, int> g in Enumerable.Range(1, to.Count - 1).Where(r => same[r] < 0).GroupBy(r => byId(to, r)).ToList())
            {
                int[] want = g.ToArray(), have = left[g.Key].ToArray();
                for (int i = 0; g.Key.Length > 0 && want.Length == have.Length && i < want.Length; i++)
                {
                    same[want[i]] = have[i];
                }
            }
            return same;
        }

        /// <summary>
        /// Скопировать состояние из from в to: строки ищутся по маунту, боссу и сложности (SameRows) на листах с тем же именем.
        /// characters — имена персонажей (их колонки на «Мировых боссах» и «Редких монстрах» — тоже состояние).
        /// from прежнего вида сначала обновляется: в новой таблице сложности и названия уже нынешние. Возвращает число
        /// изменённых ячеек; Flush — за вызывающим.
        /// </summary>
        public static int CopyState(IStructuredBook from, IBook to, IEnumerable<string> characters)
        {
            SheetUpgrade.Ensure(from);
            Roster.Copy(from, to);
            HashSet<string> names = new HashSet<string>(characters.Select(c => Norm(c)));
            int written = CopyDrops(from, to);
            foreach (SheetEntry dest in to.Entries)
            {
                SheetEntry src = ByName(from, dest.Name);
                if (src == null || src.Data.Count < 2 || dest.Data.Count < 2)
                {
                    continue;
                }
                object[] sh = src.Data[0];
                IStructuredBook structured = to as IStructuredBook;
                if (structured != null && FindCol(sh, PartsPattern, -1) >= 0 && FindCol(dest.Data[0], PartsPattern, -1) < 0)
                {
                    // убитые сложности: в новой таблице скрытой колонки ещё нет, без неё они снова доступны
                    structured.AppendColumn(dest, new object[] { PartsColumn }.Concat(Enumerable.Repeat((object)"", dest.Data.Count - 1)).ToList(), true);
                }
                object[] dh = dest.Data[0];
                if (new[] { dh, sh }.Any(h => FindCol(h, "маунт", -1) < 0 || FindCol(h, "босс", -1) < 0))
                {
                    continue;
                }
                // колонки состояния: по заголовку — и на этом листе, и на исходном
                List<KeyValuePair<int, int>> pairs = new List<KeyValuePair<int, int>>();
                HashSet<int> stateCols = new HashSet<int>();
                foreach (string pattern in StateColumns)
                {
                    int c = FindCol(dh, pattern, -1);
                    if (c >= 0)
                    {
                        stateCols.Add(c);
                    }
                }
                for (int c = 0; c < dh.Length; c++)
                {
                    string head = Norm(StripNote(dh[c]));
                    if (!stateCols.Contains(c) && !(head.Length > 0 && names.Contains(head)))
                    {
                        continue;
                    }
                    int sc = Array.FindIndex(sh, x => Norm(StripNote(x)) == head);
                    if (sc >= 0 && dest.Name == WorldSheet && names.Contains(head))
                    {
                        // персонажа зовут как нашу колонку («Собрано»): его галочка и «Собрано?» — не одно и то же
                        bool service = ServiceColumn(dh, c);
                        sc = Enumerable.Range(0, sh.Length).Where(i => Norm(StripNote(sh[i])) == head && ServiceColumn(sh, i) == service)
                            .DefaultIfEmpty(-1).First();
                    }
                    if (sc >= 0)
                    {
                        pairs.Add(new KeyValuePair<int, int>(c, sc));
                    }
                }
                if (pairs.Count == 0)
                {
                    continue;
                }
                int[] same = SameRows(src.Data, dest.Data);
                for (int r = 1; r < dest.Data.Count; r++)
                {
                    int sr = same[r];
                    if (sr < 0)
                    {
                        continue;
                    }
                    foreach (KeyValuePair<int, int> p in pairs)
                    {
                        if (dest.Formulas.Contains(Key(r, p.Key)) || src.Formulas.Contains(Key(sr, p.Value)))
                        {
                            continue;
                        }
                        object have = At(dest.Data[r], p.Key);
                        object want = At(src.Data[sr], p.Value);
                        if (want == null || CellText(want).Length == 0 || CellText(have) == CellText(want))
                        {
                            continue;
                        }
                        to.Set(dest, r, p.Key, want);
                        written++;
                    }
                }
            }
            return written;
        }

        /// <summary>Лист «Выпавшие маунты»: в новой таблице он пуст, строки — памятка игрока, больше их взять неоткуда. Сколько перенесено.</summary>
        static int CopyDrops(IBook from, IBook to)
        {
            SheetEntry src = ByName(from, SheetBuilder.DropsSheet), dest = ByName(to, SheetBuilder.DropsSheet);
            IStructuredBook structured = to as IStructuredBook;
            string[] want = SheetBuilder.DropsHeader;
            Func<SheetEntry, bool> fits = e => e != null && e.Data.Count > 0 && e.Data[0].Length >= want.Length
                && !want.Where((h, i) => Norm(StripNote(e.Data[0][i])) != Norm(h)).Any();
            if (structured == null || !fits(src) || !fits(dest))
            {
                return 0;
            }
            int cMount = Array.IndexOf(want, "Маунт");
            HashSet<string> have = new HashSet<string>(dest.Data.Skip(1).Select(r => Norm(At(r, cMount))));
            List<object> req = new List<object>();
            List<object[]> rows = new List<object[]>();
            foreach (object[] r in src.Data.Skip(1))
            {
                if (CellText(At(r, cMount)).Length == 0 || !have.Add(Norm(At(r, cMount))))
                {
                    continue;
                }
                object[] row = Enumerable.Repeat((object)"", dest.Data[0].Length).ToArray();
                for (int c = 0; c < want.Length; c++)
                {
                    row[c] = At(r, c) ?? "";
                }
                SheetBuilder.AppendDrop(req, (int)dest.SheetId, dest.Data.Count + rows.Count, row);
                rows.Add(row);
            }
            if (rows.Count > 0)
            {
                structured.Apply(req, null, null);
                dest.Data.AddRange(rows);
            }
            return rows.Count * want.Length;
        }
    }
}
