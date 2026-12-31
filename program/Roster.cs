// Когда персонажа добавили в список или убрали из него в окне программы (2.10.7). Аддон ставит такую же дату своей галочке
// (chars[…].listed / listedAt), и решает последнее изменение, где бы оно ни было сделано.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

namespace MountSheetSync
{
    sealed class RosterChange
    {
        public string Name = "";
        public long At;
        public bool Listed;
    }

    static class Roster
    {
        /// <summary>Служебное значение таблицы: строки «1|0, дата, имя».</summary>
        public const string Property = "roster";
        const int MaxChanges = 500;

        public static List<RosterChange> Read(IBook book)
        {
            List<RosterChange> list = new List<RosterChange>();
            foreach (string line in (book.GetProperty(Property) ?? "").Split('\n'))
            {
                string[] p = line.Split(new[] { ' ' }, 3);
                long at;
                if (p.Length == 3 && long.TryParse(p[1], NumberStyles.None, CultureInfo.InvariantCulture, out at))
                {
                    list.Add(new RosterChange { Listed = p[0] == "1", At = at, Name = p[2] });
                }
            }
            LocalBook local = book as LocalBook;
            if (local != null)
            {
                // убраны до 2.10.7, даты нет
                foreach (string name in local.Skipped().Where(n => !list.Any(c => Same(c.Name, n))))
                {
                    list.Add(new RosterChange { Name = name });
                }
            }
            return list;
        }

        /// <summary>by hand — человек в окне программы; сама программа добавляет без даты: её «добавлен» не новее галочки в игре.</summary>
        public static void Note(IBook book, IEnumerable<string> removed, IEnumerable<string> added, bool byHand)
        {
            List<string> gone = removed.Select(Plain).ToList(), come = added.Select(Plain).ToList();
            // убранные без даты: у данных на диске — в своём списке (Skipped), в таблице — здесь же
            List<RosterChange> was = Read(book).Where(c => c.At > 0 || !(book is LocalBook)).ToList();
            List<RosterChange> now = was.Where(c => !gone.Concat(come).Any(n => Same(n, c.Name))).ToList();
            if (byHand)
            {
                now.AddRange(gone.Select(n => new RosterChange { Name = n, At = Epoch.Now }));
                now.AddRange(come.Where(n => !gone.Any(g => Same(g, n))).Select(n => new RosterChange { Name = n, At = Epoch.Now, Listed = true }));
            }
            Write(book, now);
        }

        /// <summary>Выгрузка в новую таблицу: кого и когда убрали — тоже, иначе убранный вернулся бы.</summary>
        public static void Copy(IBook from, IBook to)
        {
            Write(to, Read(from));
        }

        static void Write(IBook book, IEnumerable<RosterChange> changes)
        {
            string text = string.Join("\n", changes.OrderByDescending(c => c.At).Take(MaxChanges)
                .Select(c => (c.Listed ? "1 " : "0 ") + c.At.ToString(CultureInfo.InvariantCulture) + " " + c.Name));
            if (text == (book.GetProperty(Property) ?? ""))
            {
                return;
            }
            try
            {
                book.SetProperty(Property, text);
            }
            catch (SyncException ex)
            {
                Log.Quiet("Roster: keep the dates", ex);   // персонажи уже поменялись, без даты решит сам список
            }
        }

        /// <summary>Для SheetData.lua.</summary>
        public static List<object> ForAddon(IBook book)
        {
            return Read(book).Select(c => (object)new Dictionary<string, object>
            {
                { "name", c.Name }, { "at", (double)c.At }, { "listed", c.Listed }
            }).ToList();
        }

        /// <summary>
        /// Добавить ли персонажа, которого в списке нет: убранного — только если галочку в игре поставили позже; снятого в
        /// игре — нет; остальных — если новые добавляются сами.
        /// </summary>
        public static bool Wanted(IBook book, GameCharacter c, bool autoAdd)
        {
            RosterChange last = Read(book).FirstOrDefault(r => !r.Listed && Same(r.Name, c.Name));
            if (last != null)
            {
                return c.Listed == true && c.ListedAt > last.At;
            }
            return c.Listed ?? autoAdd;
        }

        static string Plain(string name)
        {
            return SheetLogic.StripNote(name).Trim();
        }

        static bool Same(string a, string b)
        {
            return SheetLogic.Norm(a) == SheetLogic.Norm(b);
        }
    }
}
