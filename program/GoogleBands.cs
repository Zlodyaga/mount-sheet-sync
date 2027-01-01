using System;
using System.Collections.Generic;
using System.Linq;

namespace MountSheetSync
{
    /// <summary>
    /// Чередование цветов на листах Google. Полоса поверх другой полосы — отказ всему пакету («You cannot add alternating background
    /// colors…»), сколько раз его ни посылай: таблица навсегда осталась бы старого вида, новые маунты и персонажи — без строк. Так выходит,
    /// когда игрок раскрасил лист сам или очистил последние строки, не удаляя их. Такие полосы перед отправкой убираем: раскраска
    /// там уже есть.
    /// </summary>
    sealed class Bands
    {
        // номер листа → полосы: строки от и до, колонки от и до ("до" не входит)
        readonly Dictionary<long, List<int[]>> all = new Dictionary<long, List<int[]>>();

        List<int[]> Of(long sheet)
        {
            List<int[]> list;
            if (!all.TryGetValue(sheet, out list))
            {
                all[sheet] = list = new List<int[]>();
            }
            return list;
        }

        /// <summary>range — GridRange: без начала — с первой строки (колонки), без конца — до края листа.</summary>
        static int[] Edges(Dictionary<string, object> range)
        {
            return new[]
            {
                (int)J.Long(range, "startRowIndex"), J.Get(range, "endRowIndex") == null ? int.MaxValue : (int)J.Long(range, "endRowIndex"),
                (int)J.Long(range, "startColumnIndex"), J.Get(range, "endColumnIndex") == null ? int.MaxValue : (int)J.Long(range, "endColumnIndex"),
            };
        }

        public void Add(long sheet, Dictionary<string, object> range)
        {
            Of(sheet).Add(Edges(range));
        }

        /// <summary>Тот же пакет без полос, которые Google не примет. after — полосы листов после него.</summary>
        public List<object> Fit(List<object> requests, out Bands after)
        {
            after = new Bands();
            foreach (KeyValuePair<long, List<int[]>> kv in all)
            {
                after.all[kv.Key] = kv.Value.Select(b => (int[])b.Clone()).ToList();
            }
            List<object> kept = new List<object>();
            foreach (object o in requests)
            {
                if (after.Accept(J.Obj(o)))
                {
                    kept.Add(o);
                }
            }
            return kept;
        }

        bool Accept(Dictionary<string, object> request)
        {
            Dictionary<string, object> x = J.Obj(J.Get(request, "addBanding"));
            if (x != null)
            {
                Dictionary<string, object> range = J.Obj(J.Get(J.Obj(J.Get(x, "bandedRange")), "range"));
                int[] n = Edges(range);
                List<int[]> have = Of(J.Long(range, "sheetId"));
                if (have.Any(b => b[0] < n[1] && n[0] < b[1] && b[2] < n[3] && n[2] < b[3]))
                {
                    return false;
                }
                have.Add(n);
                return true;
            }
            x = J.Obj(J.Get(request, "deleteSheet"));
            if (x != null)
            {
                all.Remove(J.Long(x, "sheetId"));
            }
            x = J.Obj(J.Get(request, "insertDimension"));
            if (x != null)
            {
                Shift(J.Obj(J.Get(x, "range")), true);
            }
            x = J.Obj(J.Get(request, "deleteDimension"));
            if (x != null)
            {
                Shift(J.Obj(J.Get(x, "range")), false);
            }
            return true;
        }

        /// <summary>Строки или колонки вставлены либо удалены: полосы сдвигаются, растут и сжимаются вместе с ними.</summary>
        void Shift(Dictionary<string, object> range, bool insert)
        {
            int start = (int)J.Long(range, "startIndex"), end = (int)J.Long(range, "endIndex");
            int at = J.Str(range, "dimension") == "COLUMNS" ? 2 : 0;
            List<int[]> list = Of(J.Long(range, "sheetId"));
            foreach (int[] b in list)
            {
                if (insert)
                {
                    b[at] += b[at] >= start ? end - start : 0;
                    b[at + 1] += b[at + 1] > start && b[at + 1] != int.MaxValue ? end - start : 0;
                }
                else
                {
                    b[at] -= Math.Max(0, Math.Min(b[at], end) - start);
                    b[at + 1] -= b[at + 1] == int.MaxValue ? 0 : Math.Max(0, Math.Min(b[at + 1], end) - start);
                }
            }
            list.RemoveAll(b => b[0] >= b[1] || b[2] >= b[3]);
        }
    }
}
