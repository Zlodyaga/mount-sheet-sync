// Готовая таблица программы — к виду новой версии (один раз, свойство таблицы «layout»):
//   2 — «Да»/«Нет» цветом в «Собрано?» и «Пытался на этой неделе?», колонка «Фармлю» на листах персонажей,
//       «Осталось попыток выбить» без строк, которые персонаж не фармит.
//   3 — счётчик попыток: «Попыток» и «Шанс за все попытки» справа от «Шанса выпадения» на общих листах (2.8).
//   5 — рары из каталога (Исхак) — с «Мировых боссов» на отдельный лист «Редкие монстры» (2.9.2).
//   6 — рары, которых нет на листе «Редкие монстры», дописываются из каталога; нет листа — он создаётся (2.10.1).
//   9 — уточнённые шансы выпадения (2.10.5).
//   10 — маунты, которых ловят и кормят; какое нападение Н'Зота нужно рару (2.10.6).
//   11 — рары фронтов: добыча раз в цикл фронта, а не в день (2.11.0).
//   12 — то же с остальной неправдой каталога: откаты, сложность Ульдуара, шанс маунта Мехагона; «Недоступно» подземелий в «Сводке» (2.11.0).
// Колонку «ID в игре» добавляет CollectionSync — ей нужна коллекция из игры.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

namespace MountSheetSync
{
    static class SheetUpgrade
    {
        public const int Current = 13;
        public const string Property = "layout";

        /// <summary>Вид 10 (2.10.6): маунты, которых не выбивают, а ловят, кормят или фотографируют (FRIENDLY в rare_rows.py).</summary>
        static readonly long[] Friendly = { 682, 802, 1201, 1258, 1307, 1311, 1324, 1329, 1414, 1507, 1511, 2749 };

        /// <summary>Вид 13 (2.11.0): пять маунтов с раров Темных Земель, которых не было в каталоге (SHADOWLANDS в rare_rows.py).</summary>
        static readonly long[] Shadowlands = { 803, 1449, 1487, 1493, 1584 };

        /// <summary>Вид 11: рары Нагорья Арати и Тёмных берегов — добыча раз в цикл фронта (FRONTS в rare_rows.py, Warfronts.lua аддона).</summary>
        static readonly HashSet<long> FrontRares = new HashSet<long> { 1173, 1174, 1180, 1182, 1183, 1185, 1199, 1200, 1203, 1205 };

        sealed class CellFix
        {
            public readonly long Id;
            public readonly string Column, Old, New;

            public CellFix(long id, string column, string old, string fresh)
            {
                Id = id;
                Column = column;
                Old = old;
                New = fresh;
            }
        }

        const string Every = "сброс|частота";
        const string KeysWeekly = "Еженедельно / M+ по сезону", KeysDaily = "Ежедневно / M+ по сезону";

        /// <summary>Вид 12 (2.11.0): сверка каталога с таблицами игры. Эпохальные подземелья из набора ключей сбрасываются каждый день,
        /// героические с Shadowlands — без отката; Ульдуар — одна сложность на 10–30 игроков.</summary>
        static readonly CellFix[] CellFixes =
        {
            new CellFix(1040, Every, "Еженедельно", KeysDaily), // Погребальный ящер
            new CellFix(3058, Every, KeysWeekly, KeysDaily), // Извивающийся выводок
            new CellFix(2817, Every, KeysWeekly, KeysDaily), // Светоносный крылобег
            new CellFix(2805, Every, KeysWeekly, KeysDaily), // Призрачный крылобег
            new CellFix(2119, Every, KeysWeekly, KeysDaily), // Мехакостюм из Каменного Свода
            new CellFix(1481, Every, "Еженедельно / daily зависит от режима", "Героический — сколько угодно раз; эпохальный — раз в неделю"), // Техноглайдер главы картеля
            new CellFix(1304, Every, "Ежедневно", "Еженедельно"), // Верный Утробе ловец душ
            new CellFix(304, "сложност|режим", "25-player loot table / no Keepers", "Normal"), // Голова Мимирона
            // Воздушное судно R-21/X. Шанс словами, а не числом впереди: усложнённый бой по событиям игры не отличить от обычного, попыток не считаем
            new CellFix(1227, SheetLogic.DropPattern, "Гарантированно", "В усложнённом бою: 20% на игрока без маунта (до 100% группой из 5)"),
            new CellFix(2607, SheetLogic.DropPattern, "3 за килл (пока Midnight актуален)", "3 за убийство (пока Midnight актуален)"),
            new CellFix(3030, SheetLogic.DropPattern, "3 за килл (пока Midnight актуален)", "3 за убийство (пока Midnight актуален)"),
            new CellFix(3045, SheetLogic.DropPattern, "Несколько за килл (пока Midnight актуален)", "Несколько за убийство (пока Midnight актуален)"),
        };

        static readonly string[] Masters = { SheetBuilder.RaidsSheet, SheetBuilder.DungeonsSheet, SheetBuilder.WorldSheet };

        /// <summary>Вид таблицы по свойству (0 — таблица версии 2.0/2.1).</summary>
        public static int LayoutOf(IBook book)
        {
            int n;
            string v = null;
            try
            {
                v = book.GetProperty(Property);
            }
            catch (Exception swallowed)
            {
                Log.Quiet("SheetUpgrade: read the layout", swallowed);
            }
            return int.TryParse(v ?? "", NumberStyles.Integer, CultureInfo.InvariantCulture, out n) ? n : 0;
        }

        /// <summary>Лист персонажа «Рейды &lt;Имя&gt;» / «Подземелья &lt;Имя&gt;» с колонкой «Пытался…».</summary>
        public static bool IsCharacterSheet(SheetEntry e)
        {
            if (e.Data.Count == 0)
            {
                return false;
            }
            if (SheetLogic.SheetOwner(e.Name, SheetLogic.RaidPrefix) == null && SheetLogic.SheetOwner(e.Name, SheetLogic.DungeonPrefix) == null)
            {
                return false;
            }
            object[] header = e.Data[0];
            return SheetLogic.FindCol(header, "пытался", -1) >= 0 && SheetLogic.FindCol(header, "собрано", -1) < 0;
        }

        /// <summary>
        /// Новые строки каталога нужны и листу персонажа, где «Пытался…» переименовали: второй раз их не дописывают. Узнаём его по «Фармлю»;
        /// пустая отметка — то же, что «Нет».
        /// </summary>
        static bool TakesRows(SheetEntry e)
        {
            return IsCharacterSheet(e) || e.Data.Count > 0 && SheetLogic.FarmCol(e.Data[0]) >= 0 && SheetLogic.FindCol(e.Data[0], "собрано", -1) < 0;
        }

        /// <summary>Буквы колонок «Фармлю» листов «Рейды &lt;Имя&gt;» (для формулы «Осталось попыток»).</summary>
        public static Dictionary<string, string> RaidFarmColumns(IBook book)
        {
            Dictionary<string, string> cols = new Dictionary<string, string>();
            foreach (SheetEntry e in book.Entries)
            {
                if (SheetLogic.SheetOwner(e.Name, SheetLogic.RaidPrefix) == null || !IsCharacterSheet(e))
                {
                    continue;
                }
                int c = SheetLogic.FindCol(e.Data[0], "^фармлю", -1);
                cols[e.Name] = c >= 0 ? SheetBuilder.ColumnName(c) : "";
            }
            return cols;
        }

        /// <summary>Обновить таблицу до текущего вида. true — что-то поменялось.</summary>
        public static bool Ensure(IStructuredBook book)
        {
            int layout = LayoutOf(book);
            if (layout >= Current)
            {
                return false;
            }
            List<object> req = new List<object>();
            List<Action> memory = new List<Action>();
            List<string> done = new List<string>();
            int chances = FixChances(book, req);   // первым: колонки ещё там, где в памяти
            if (layout < 2)
            {
                done.Add(Layout2(book, req, memory));
            }
            int attempts = AttemptColumns(book, req, memory);
            if (attempts > 0)
            {
                done.Add(Tr.L("счётчик попыток на общих листах ({0})", attempts));
            }
            else if (layout == 3)
            {
                int fixedSheets = AttemptFormatsAgain(book, req);
                if (fixedSheets > 0)
                {
                    done.Add(Tr.L("формат «Попыток» и «Шанса за все попытки» в строках, скрытых фильтром ({0})", fixedSheets));
                }
            }
            string moved = null, rares = null;
            if (layout < 5)
            {
                moved = MoveRares(book, req, memory);
                if (moved != null)
                {
                    done.Add(moved);
                }
            }
            if (layout < 6 && moved == null)   // перенос уже взял весь нынешний каталог рар
            {
                rares = AddRares(book, req, memory, null);
                if (rares != null)
                {
                    done.Add(rares);
                }
            }
            if (layout < 6)
            {
                // листы в памяти — как после запросов выше: «Фармлю» вида 2 уже на листах персонажей, и новые строки получат галочку
                foreach (Action a in memory)
                {
                    a();
                }
                memory.Clear();
                string raids = AddRaidRows(book, req, memory);
                if (raids != null)
                {
                    done.Add(raids);
                }
            }
            if (layout < 7)
            {
                foreach (Action a in memory)
                {
                    a();   // новый лист встаёт после уже добавленных выше: их номера и места должны быть в памяти
                }
                memory.Clear();
                string drops = AddDrops(book, req, memory);
                if (drops != null)
                {
                    done.Add(drops);
                }
                int texts = RefreshTexts(book);
                if (texts > 0)
                {
                    done.Add(Tr.L("тексты каталога на русском без английских слов ({0})", texts));
                }
            }
            if (layout < 8)
            {
                int sheets = ChanceFormats(book, req);
                if (sheets > 0)
                {
                    done.Add(Tr.L("формат шанса без ложных 0 % и 100 % ({0})", sheets));
                }
            }
            if (layout >= 6 && layout < 13)
            {
                foreach (Action a in memory)
                {
                    a();
                }
                memory.Clear();
                // только новые: убранное игроком не возвращаем
                string later = AddRares(book, req, memory, layout < 10 ? Friendly.Concat(Shadowlands).ToArray() : Shadowlands);
                if (later != null)
                {
                    rares = later;
                    done.Add(later);
                }
            }
            if (layout < 12)   // 11 был только в альфе 2.11.0: шаги повторять можно, а советы с тех пор уточнились
            {
                int texts = layout >= 7 ? RefreshTexts(book) : 0;   // видам до 7 тексты уже обновил шаг вида 7
                if (texts > 0)
                {
                    done.Add(Tr.L("уточнённые советы по фарму ({0})", texts));
                }
                int cells = FixCells(book);
                if (cells > 0)
                {
                    done.Add(Tr.L("уточнённые откаты и сложности ({0})", cells));
                }
                if (FixSummary(book, req))
                {
                    done.Add(Tr.L("недоступные маунты подземелий на листе «Сводка»"));
                }
            }
            if ((moved != null || rares != null) && book.GetProperty(CollectionSync.CheckedProperty) != null)
            {
                // у новых строк «Собрано?» — «Нет»: с этой коллекцией таблицу надо сверить ещё раз
                book.SetProperty(CollectionSync.CheckedProperty, "0");
            }
            book.Apply(req, Property, Current.ToString(CultureInfo.InvariantCulture));
            foreach (Action a in memory)
            {
                a();
            }
            book.Flush();
            if (chances > 0)
            {
                done.Add(Tr.L("уточнённый шанс выпадения ({0})", chances));
            }
            if (done.Count > 0)
            {
                Log.Write(Tr.L("Таблица обновлена: {0}.", string.Join("; ", done.ToArray())));
            }
            return true;
        }

        /// <summary>
        /// Вид 12: «Сводка» таблиц, созданных с версии 2.9.0, искала недоступные маунты подземелий не в «Статусе»: «Попыток» и «Шанс
        /// за все попытки» его сдвинули, а буква в формуле осталась. В таблицах старше ссылку сдвинул сам Google, когда колонки
        /// вставлялись. Не наша формула (или уже что-то нашла) — не трогаем.
        /// </summary>
        static bool FixSummary(IStructuredBook book, List<object> req)
        {
            SheetEntry summary = SheetLogic.ByName(book, SheetBuilder.SummarySheet), dungeons = SheetLogic.ByName(book, SheetBuilder.DungeonsSheet);
            int cStatus = dungeons != null && dungeons.Data.Count > 1 ? SheetLogic.FindCol(dungeons.Data[0], "^статус$", -1) : -1;
            if (summary == null || cStatus < 0 || Updater.IsNewer("2.9.0", book.CreatorApp))
            {
                return false;
            }
            for (int r = 1; r < summary.Data.Count; r++)
            {
                object[] row = summary.Data[r];
                string name = SheetLogic.CellText(SheetLogic.At(row, 0));
                if ((name == SheetBuilder.DungeonsSheet || name == book.Lang.SheetName(SheetBuilder.DungeonsSheet))
                    && summary.Formulas.Contains(SheetLogic.Key(r, 3)) && summary.Formulas.Contains(SheetLogic.Key(r, 4)) && SheetLogic.CellText(SheetLogic.At(row, 4)) == "0")
                {
                    req.Add(SheetBuilder.UpdateCells((int)summary.SheetId, r, 3, new List<object[]> { SheetBuilder.SummaryLeft(SheetBuilder.DungeonsSheet, cStatus) }));
                    return true;
                }
            }
            return false;
        }

        /// <summary>
        /// Вид 8 (2.10.5; MSS-01 в таблице): формат «0.0%» показывал «0,0%» у одной попытки рара с шансом 0,03 % и «100,0%»
        /// от 99,95 %. Накопленный шанс (общие листы, «Редкие монстры», «Выпавшие маунты») — ChancePattern, шанс за попытку
        /// («Мировые боссы», «Редкие монстры») — DropPattern. Только формат: числа и формулы те же; строки, скрытые
        /// фильтром, — тоже (по ячейкам). Лист без нужной колонки (переделан руками) пропускается.
        /// </summary>
        static int ChanceFormats(IStructuredBook book, List<object> req)
        {
            int count = 0;
            List<string> withAttempts = new List<string>(Masters);
            withAttempts.Add(SheetBuilder.RareSheet);
            foreach (string name in withAttempts)
            {
                SheetEntry e = SheetLogic.ByName(book, name);
                if (e == null || e.Data.Count < 2)
                {
                    continue;
                }
                int c = SheetLogic.FindCol(e.Data[0], "^шанс за все попытки$", -1);   // по заголовку: колонку могли переставить
                if (c >= 0)
                {
                    req.Add(SheetBuilder.PercentFormat((int)e.SheetId, c, e.Data.Count, SheetBuilder.ChancePattern));
                    count++;
                }
            }
            foreach (string name in new[] { SheetBuilder.WorldSheet, SheetBuilder.RareSheet })
            {
                SheetEntry e = SheetLogic.ByName(book, name);
                int c = e != null && e.Data.Count > 1 ? SheetLogic.FindCol(e.Data[0], "^шанс выпадения$", -1) : -1;
                if (c >= 0)
                {
                    req.Add(SheetBuilder.PercentFormat((int)e.SheetId, c, e.Data.Count, SheetBuilder.DropPattern));
                }
            }
            SheetEntry drops = SheetLogic.ByName(book, SheetBuilder.DropsSheet);
            int dc = drops != null && drops.Data.Count > 1 ? SheetLogic.FindCol(drops.Data[0], "^шанс за все попытки$", -1) : -1;
            if (dc >= 0)
            {
                req.Add(SheetBuilder.PercentFormat((int)drops.SheetId, dc, drops.Data.Count, SheetBuilder.ChancePattern));
                count++;
            }
            return count;
        }

        /// <summary>Вид 7: лист «Выпавшие маунты» (пока только заголовок) — в конец таблицы. Лист с таким именем есть — не трогаем.</summary>
        static string AddDrops(IStructuredBook book, List<object> req, List<Action> memory)
        {
            if (SheetLogic.ByName(book, SheetBuilder.DropsSheet) != null || book.Entries.Count == 0)
            {
                return null;
            }
            string[] header = SheetBuilder.DropsHeader;
            long sheetId = book.Entries.Max(e => e.SheetId) + 1;
            int index = book.Entries.Count;
            SheetBuilder.AddDrops(req, (int)sheetId, index);
            memory.Add(() =>
            {
                SheetEntry entry = new SheetEntry { Name = SheetBuilder.DropsSheet, SheetId = sheetId, GridColumns = header.Length };
                entry.Data.Add(header.Cast<object>().ToArray());
                book.Entries.Add(entry);
            });
            return Tr.L("лист «Выпавшие маунты»");
        }

        /// <summary>
        /// Вид 9 (2.10.5): уточнённые шансы каталога — и в готовой таблице. База Rarity, откуда они взяты, поправилась (восемь маунтов
        /// с раров Midnight — 1 из 500, было 1 из 100), остальные сверены с ней и с Wowhead 23.12.2026. Маунт — по «ID в игре», а где его ещё нет
        /// (колонку добавляет CollectionSync, позже) — по названию и боссу. Меняется только ячейка с прежним числом каталога:
        /// поправленное игроком остаётся. «Попыток» не трогаем, «Шанс за все попытки» — заново от нового числа, если там
        /// наша формула (её значение — ровно от прежнего шанса).
        /// </summary>
        sealed class ChanceFix
        {
            public readonly long Id;
            public readonly double Old;
            public readonly object New;

            public ChanceFix(long id, double old, object fresh)
            {
                Id = id;
                Old = old;
                New = fresh;
            }
        }

        static readonly ChanceFix[] ChanceFixes =
        {
            new ChanceFix(531, 0.01, "1.5%"), // Порождение Хорридона
            new ChanceFix(543, 0.01, "2%"), // Дитя Цзи-Кунь
            new ChanceFix(2219, 0.01, "0.7%"), // Суреки – рассекатель небес
            new ChanceFix(185, 0.01, "~1.5%"), // Повелитель воронов
            new ChanceFix(213, 0.04, "~3%"), // Стремительный белый крылобег
            new ChanceFix(264, 0.01, "~1.3%"), // Синий протодракон
            new ChanceFix(1040, 0.01, "~0.5%"), // Погребальный ящер
            new ChanceFix(1053, 0.01, "~0.5%"), // Крог из Подгнилья
            new ChanceFix(995, 0.01, "~0.5%"), // Живец
            new ChanceFix(1252, 0.01, "~0.5%"), // Мехагонский миротворец
            new ChanceFix(1481, 0.01, "~2%"), // Техноглайдер главы картеля
            new ChanceFix(2204, 0.01, "~3%"), // Фитиль
            new ChanceFix(2817, 0.01, "~2%"), // Светоносный крылобег
            new ChanceFix(2805, 0.01, "~2%"), // Призрачный крылобег
            new ChanceFix(1018, 0.0003, 0.00025), // Испуганный вьючный мул
            new ChanceFix(2762, 0.01, 0.002), // Лазурный крылобег
            new ChanceFix(2758, 0.01, 0.002), // Кобальтовый дракондор
            new ChanceFix(2708, 0.01, 0.002), // Красочный перецветник
            new ChanceFix(2615, 0.01, 0.002), // Корнеловчая мракорысь
            new ChanceFix(2827, 0.01, 0.002), // Кровавый боронитель
            new ChanceFix(2751, 0.01, 0.002), // Усиленный штормовой скат
            new ChanceFix(2760, 0.01, 0.002), // Аманийский острокоготь
            new ChanceFix(2775, 0.01, 0.002), // Панго Сухокожих
        };

        static readonly System.Text.RegularExpressions.Regex PlainChance =
            new System.Text.RegularExpressions.Regex(@"^\s*~?\s*\d+(?:[.,]\d+)?\s*%\s*$");

        /// <summary>В ячейке прежнее число каталога: 0,01, «1%», «~1%»; «&lt;1%» и «1% (моя оценка)» — слова игрока.</summary>
        static bool IsOldChance(object cell, double old)
        {
            string text = cell as string;
            return (text == null || PlainChance.IsMatch(text)) && Math.Abs(SheetLogic.DropChance(cell) - old) <= old * 0.001;
        }

        /// <summary>Значение «Шанса за все попытки» — от нашей формулы с прежним шансом (на компьютере значения формул нет).</summary>
        static bool IsOurTotal(object total, object attempts, double old)
        {
            double n;
            if (!(total is double) || !SheetLogic.AttemptCount(attempts, out n) || n <= 0)
            {
                return SheetLogic.CellText(total).Length == 0;   // текст — от формулы игрока
            }
            return Math.Abs((double)total - SheetLogic.ChanceValue(n, old)) < 1e-6;
        }

        /// <summary>Запросы — первыми в пакете: колонки ещё там, где в памяти. Возвращает, сколько строк поправлено.</summary>
        static int FixChances(IStructuredBook book, List<object> req)
        {
            Dictionary<long, ChanceFix> fixes = ChanceFixes.ToDictionary(f => f.Id);
            MountIndex index = MountIndex.For(Catalog.Embedded());
            int count = 0;
            List<string> sheets = new List<string>(Masters);
            sheets.Add(SheetBuilder.RareSheet);
            foreach (string name in sheets)
            {
                SheetEntry e = SheetLogic.ByName(book, name);
                if (e == null || e.Data.Count < 2)
                {
                    continue;
                }
                int cDrop = SheetLogic.FindCol(e.Data[0], "^шанс выпадения$", -1);
                int cId = SheetLogic.FindCol(e.Data[0], "^id в игре$", -1);
                int cAttempts = SheetLogic.FindCol(e.Data[0], SheetLogic.AttemptsPattern, -1);
                int cChance = SheetLogic.FindCol(e.Data[0], "^шанс за все попытки$", -1);
                int cMount = SheetLogic.FindCol(e.Data[0], "маунт", -1);
                int cBoss = SheetLogic.FindCol(e.Data[0], "босс", -1);
                string kind = MountIndex.KindOfSheet(e.Name);
                if (cDrop < 0)
                {
                    continue;
                }
                for (int r = 1; r < e.Data.Count; r++)
                {
                    object[] row = e.Data[r];
                    long id = cId >= 0 && cId < row.Length ? MountIndex.IdOf(row[cId]) : 0;
                    if (id <= 0 && cMount >= 0 && cMount < row.Length)
                    {
                        id = index.Find(kind, row[cMount], cBoss >= 0 && cBoss < row.Length ? row[cBoss] : "");
                    }
                    ChanceFix fix;
                    if (row.Length <= cDrop || !fixes.TryGetValue(id, out fix)
                        || e.Formulas.Contains(SheetLogic.Key(r, cDrop)) || !IsOldChance(row[cDrop], fix.Old))
                    {
                        continue;
                    }
                    req.Add(SheetBuilder.UpdateCells((int)e.SheetId, r, cDrop, new List<object[]> { new[] { fix.New } }));
                    if (cAttempts >= 0 && cChance >= 0 && row.Length > Math.Max(cAttempts, cChance)
                        && e.Formulas.Contains(SheetLogic.Key(r, cChance)) && IsOurTotal(row[cChance], row[cAttempts], fix.Old))
                    {
                        object formula = new SheetBuilder.Formula(SheetLogic.ChanceFormula(cAttempts, r, SheetLogic.DropChance(fix.New)));
                        req.Add(SheetBuilder.UpdateCells((int)e.SheetId, r, cChance, new List<object[]> { new[] { formula } }));
                    }
                    row[cDrop] = fix.New;
                    count++;
                }
            }
            return count;
        }

        /// <summary>
        /// Вид 7: русские тексты каталога, переписанные без английских слов (советы, пропуски боссов, пути) — и в готовой
        /// таблице, на листах персонажей (там копия «Скип / маршрут») тоже. Меняется только ячейка, где текст в точности старый: поправленное игроком остаётся. В таблице на другом
        /// языке ячейку узнаём по переводу старого текста: он остаётся в sheet_content.txt, если с русским сменился и перевод.
        /// </summary>
        static int RefreshTexts(IStructuredBook book)
        {
            Dictionary<string, string> renamed = SheetLang.RenamedTexts;
            if (book.Lang != null && !book.Lang.IsRussian)
            {
                Dictionary<string, string> own = new Dictionary<string, string>(StringComparer.Ordinal);
                foreach (KeyValuePair<string, string> kv in renamed)
                {
                    string old = book.Lang.Content(kv.Key), now = book.Lang.Content(kv.Value);
                    if (old != kv.Key && now != kv.Value && old != now)
                    {
                        own[old] = now;
                    }
                }
                renamed = own;
            }
            if (renamed.Count == 0)
            {
                return 0;
            }
            int changed = 0;
            string[] sheets = { SheetBuilder.RaidsSheet, SheetBuilder.DungeonsSheet, SheetBuilder.WorldSheet, SheetBuilder.RareSheet };
            foreach (SheetEntry e in book.Entries.Where(x => (sheets.Any(n => SheetLogic.Norm(n) == SheetLogic.Norm(x.Name)) || IsCharacterSheet(x)) && x.Data.Count > 0))
            {
                // только колонки текстов каталога: свои заметки игрока на других колонках и листах не трогаем
                HashSet<int> cols = new HashSet<int>();
                for (int c = 0; c < e.Data[0].Length; c++)
                {
                    string head = SheetLogic.Norm(SheetLogic.StripNote(e.Data[0][c]));
                    if (head == SheetLogic.Norm("Совет по фарму") || head == SheetLogic.Norm("Как работает скип") || head == SheetLogic.Norm("Скип / маршрут"))
                    {
                        cols.Add(c);
                    }
                }
                for (int r = 1; r < e.Data.Count; r++)
                {
                    object[] row = e.Data[r];
                    foreach (int c in cols.Where(x => x < row.Length))
                    {
                        string text = row[c] as string;
                        string fresh;
                        if (text != null && text.Length > 0 && renamed.TryGetValue(text, out fresh) && !e.Formulas.Contains(SheetLogic.Key(r, c)))
                        {
                            book.Set(e, r, c, fresh);
                            changed++;
                        }
                    }
                }
            }
            return changed;
        }

        /// <summary>
        /// Виды 11 и 12: ячейки каталога, где стояла неправда, — номер маунта, колонка, что стояло, что теперь (CellFixes). Меняется только
        /// то, что стоит в точности: другой текст в ячейке — игрока, его не трогаем. Листы персонажей — тоже: сложность у них своя копия, её
        /// и читает аддон. Возвращает, сколько ячеек поправлено.
        /// </summary>
        static int FixCells(IStructuredBook book)
        {
            ILookup<long, CellFix> fixes = CellFixes.Concat(FrontRares.Select(i => new CellFix(i, Every, "Ежедневно", "Раз в цикл фронта")))
                .ToLookup(f => f.Id);
            MountIndex index = MountIndex.For(Catalog.Embedded());
            int changed = 0;
            foreach (SheetEntry e in Masters.Concat(new[] { SheetBuilder.RareSheet }).Select(n => SheetLogic.ByName(book, n))
                .Concat(book.Entries.Where(x => IsCharacterSheet(x))).ToList())
            {
                if (e == null || e.Data.Count < 2)
                {
                    continue;
                }
                object[] header = e.Data[0];
                int cId = SheetLogic.FindCol(header, "^id в игре$", -1);
                int cMount = SheetLogic.FindCol(header, "маунт", -1);
                int cBoss = SheetLogic.FindCol(header, "босс", -1);
                string kind = MountIndex.KindOfSheet(e.Name) ?? (SheetLogic.SheetOwner(e.Name, SheetLogic.RaidPrefix) != null ? "raids" : "dungeons");
                for (int r = 1; r < e.Data.Count; r++)
                {
                    object[] row = e.Data[r];
                    long id = cId >= 0 ? MountIndex.IdOf(SheetLogic.At(row, cId)) : 0;
                    if (id <= 0 && cMount >= 0)
                    {
                        id = index.Find(kind, SheetLogic.At(row, cMount), cBoss >= 0 ? SheetLogic.At(row, cBoss) : "");
                    }
                    foreach (CellFix fix in fixes[id])
                    {
                        int c = SheetLogic.FindCol(header, fix.Column, -1);
                        string text = c >= 0 ? SheetLogic.CellText(SheetLogic.At(row, c)) : "";
                        if (text.Length > 0 && (text == fix.Old || text == Local(book, fix.Old)) && !e.Formulas.Contains(SheetLogic.Key(r, c)))
                        {
                            book.Set(e, r, c, Local(book, fix.New));
                            changed++;
                        }
                    }
                }
            }
            return changed;
        }

        /// <summary>Текст каталога на языке таблицы; слова («Ежедневно») переводит сама запись в таблицу.</summary>
        static string Local(IStructuredBook book, string ru)
        {
            return book.Lang != null ? book.Lang.Content(ru) : ru;
        }

        /// <summary>
        /// Вид 5: строки рар каталога — на свой лист, с «Собрано?» и «Попыток». Галочки персонажей этих строк не переносим:
        /// откат у рара свой, его считает аддон. Строк рар на «Мировых боссах» нет (своя таблица) — листа не будет.
        /// </summary>
        static string MoveRares(IStructuredBook book, List<object> req, List<Action> memory)
        {
            Catalog catalog = Catalog.Embedded();
            SheetEntry world = SheetLogic.ByName(book, SheetBuilder.WorldSheet);
            if (catalog.Rare == null || world == null || world.Data.Count < 2 || SheetLogic.ByName(book, SheetBuilder.RareSheet) != null)
            {
                return null;
            }
            object[] wh = world.Data[0];
            int cMount = SheetLogic.FindCol(wh, "маунт", -1);
            int cCollected = SheetLogic.FindCol(wh, "собрано", -1);
            int cAttempts = SheetLogic.FindCol(wh, SheetLogic.AttemptsPattern, -1);
            int cWorldId = SheetLogic.FindCol(wh, "^id в игре$", -1);
            int cBoss = SheetLogic.FindCol(wh, "босс", -1);
            GoogleBook google = book as GoogleBook;
            BuildPlan plan = new BuildPlan { Catalog = catalog, Lang = google != null ? google.Lang : SheetLang.Russian };
            List<object[]> rows = SheetBuilder.RareRows(plan);
            string[] header = SheetBuilder.RareMaster;
            int rMount = Array.IndexOf(header, "Маунт");
            int rBoss = Array.IndexOf(header, "Босс / достижение / сундук");
            int rCollected = Array.IndexOf(header, SheetBuilder.Collected);
            int rAttempts = Array.IndexOf(header, SheetBuilder.AttemptsColumn);
            int rChance = Array.IndexOf(header, SheetBuilder.ChanceColumn);
            int rId = Array.IndexOf(header, SheetBuilder.IdColumn);
            List<int> remove = new List<int>();
            foreach (object[] row in rows)
            {
                long id = MountIndex.IdOf(row[rId]);
                for (int r = 1; r < world.Data.Count; r++)
                {
                    object[] w = world.Data[r];
                    long known = cWorldId >= 0 ? MountIndex.IdOf(w[cWorldId]) : 0;
                    if (known == 0 && cMount >= 0)
                    {
                        known = SheetLang.MountByName(SheetLogic.CellText(w[cMount]));   // нерусская таблица: название — как в её игре
                    }
                    bool sameId = id > 0 && known == id;
                    if (remove.Contains(r) || !(sameId || (cMount >= 0 && SheetLogic.Norm(w[cMount]) == SheetLogic.Norm(row[rMount]))))
                    {
                        continue;
                    }
                    remove.Add(r);
                    // названия — как в этой таблице: нерусская могла взять их из журнала игры, а не из каталога
                    row[rMount] = cMount >= 0 ? w[cMount] : row[rMount];
                    row[rBoss] = cBoss >= 0 ? w[cBoss] : row[rBoss];
                    if (cCollected >= 0)
                    {
                        row[rCollected] = w[cCollected];
                    }
                    double n;
                    if (cAttempts >= 0 && SheetLogic.AttemptCount(w[cAttempts], out n))
                    {
                        row[rAttempts] = n;
                    }
                }
            }
            if (remove.Count == 0)
            {
                return null;
            }
            long sheetId = book.Entries.Max(e => e.SheetId) + 1;
            int index = book.Entries.IndexOf(world) + 1;
            SheetBuilder.AddRare(req, (int)sheetId, index, rows);
            req.AddRange(BookEdit.DeleteRequests(world, remove));
            memory.Add(() =>
            {
                BookEdit.DeleteRows(world, remove);
                SheetEntry entry = new SheetEntry { Name = SheetBuilder.RareSheet, SheetId = sheetId, GridColumns = header.Length };
                entry.Data.Add(header.Cast<object>().ToArray());
                foreach (object[] row in rows)
                {
                    if (row[rChance] is SheetBuilder.Formula)
                    {
                        entry.Formulas.Add(SheetLogic.Key(entry.Data.Count, rChance));
                        row[rChance] = "";
                    }
                    entry.Data.Add(row);
                }
                book.Entries.Insert(index, entry);
            });
            return Tr.L("редкие монстры перенесены на отдельный лист ({0})", remove.Count);
        }

        /// <summary>
        /// Вид 6: рары каталога, которых нет на листе «Редкие монстры» (по mountID, иначе по названию маунта), — в конец
        /// листа, с «Нет» в «Собрано?» (собранные отметит CollectionSync) и счётчиком попыток с нуля. Листа нет, а
        /// «Мировые боссы» есть (таблица программы) — лист создаётся из всех рар каталога.
        /// </summary>
        public static string AddRares(IStructuredBook book, List<object> req, List<Action> memory, long[] only, BuildPlan plan = null)
        {
            Catalog catalog = Catalog.Embedded();
            SheetEntry world = SheetLogic.ByName(book, SheetBuilder.WorldSheet);
            SheetEntry rare = SheetLogic.ByName(book, SheetBuilder.RareSheet);
            if (catalog.Rare == null || (rare == null && (world == null || only != null)))   // only: лист был — его переименовали или убрали
            {
                return null;
            }
            string[] header = SheetBuilder.RareMaster;
            List<object[]> rows = SheetBuilder.RareRows(plan ?? new BuildPlan { Catalog = catalog, Lang = book.Lang ?? SheetLang.Russian });
            int rChance = Array.IndexOf(header, SheetBuilder.ChanceColumn);
            if (rare == null)
            {
                long sheetId = book.Entries.Max(e => e.SheetId) + 1;
                int index = book.Entries.IndexOf(world) + 1;
                SheetBuilder.AddRare(req, (int)sheetId, index, rows);
                memory.Add(() =>
                {
                    SheetEntry entry = new SheetEntry { Name = SheetBuilder.RareSheet, SheetId = sheetId, GridColumns = header.Length };
                    entry.Data.Add(header.Cast<object>().ToArray());
                    AddRows(entry, rows, rChance);
                    book.Entries.Insert(index, entry);
                });
                return Tr.L("лист «Редкие монстры» ({0})", rows.Count);
            }
            if (rare.Data.Count == 0 || !SameHeader(rare.Data[0], header))
            {
                return null;   // лист с другими колонками (правили руками): строки встали бы не в свои колонки
            }
            int rId = Array.IndexOf(header, SheetBuilder.IdColumn);
            int rMount = Array.IndexOf(header, "Маунт");
            int rDrop = Array.IndexOf(header, "Шанс выпадения");
            int rAttempts = Array.IndexOf(header, SheetBuilder.AttemptsColumn);
            HashSet<long> ids = new HashSet<long>();
            HashSet<string> names = new HashSet<string>();
            for (int r = 1; r < rare.Data.Count; r++)
            {
                object[] row = rare.Data[r];
                long id = rId < row.Length ? MountIndex.IdOf(row[rId]) : 0;
                if (id > 0)
                {
                    ids.Add(id);
                }
                if (rMount < row.Length)
                {
                    names.Add(SheetLogic.Norm(row[rMount]));
                }
            }
            List<object[]> add = new List<object[]>();
            foreach (object[] row in rows)
            {
                long id = MountIndex.IdOf(row[rId]);
                if (only != null && !only.Contains(id))
                {
                    continue;
                }
                if ((id > 0 && ids.Contains(id)) || names.Contains(SheetLogic.Norm(row[rMount])))
                {
                    continue;
                }
                object[] cells = (object[])row.Clone();
                object[] attempt = SheetLogic.AttemptCells(cells[rDrop], rAttempts, rare.Data.Count + add.Count);
                cells[rAttempts] = attempt[0];
                cells[rChance] = attempt[1];
                add.Add(cells);
            }
            if (add.Count == 0)
            {
                return null;
            }
            int start = rare.Data.Count;
            SheetBuilder.AppendRare(req, (int)rare.SheetId, start, add);
            memory.Add(() => AddRows(rare, add, rChance));
            return Tr.L("новые редкие монстры из каталога ({0})", add.Count);
        }

        /// <summary>
        /// Вид 6: на листы «Рейды &lt;Имя&gt;» — рейдовая добыча «Текущий контент» и «Фармится / нужен контент-группинг»
        /// (с 2.10.1 она тоже в «Осталось»). Только строки этих статусов, которых на листе ещё нет: убранное игроком не
        /// возвращаем. Собранные маунты отсеивает SheetBuilder.CharacterRows, как и у новой таблицы.
        /// </summary>
        static string AddRaidRows(IStructuredBook book, List<object> req, List<Action> memory)
        {
            SheetEntry master = SheetLogic.ByName(book, SheetBuilder.RaidsSheet);
            if (master == null || master.Data.Count < 2)
            {
                return null;
            }
            string[] mh = master.Data[0].Select(h => SheetLogic.CellText(h)).ToArray();
            int cStatus = Array.IndexOf(mh, "Статус");
            if (cStatus < 0 || Array.IndexOf(mh, "Тип источника") < 0)
            {
                return null;
            }
            List<object[]> fresh = master.Data.Skip(1)
                .Where(m => SheetBuilder.RaidStatusesAdded.Contains(SheetLogic.CellText(SheetLogic.At(m, cStatus)))).ToList();
            int added = AddCharacterRows(book, req, memory, SheetBuilder.CharacterRows(mh, fresh, true), true);
            return added > 0 ? Tr.L("рейдовые маунты текущего контента на листах персонажей ({0})", added) : null;
        }

        /// <summary>Строки (колонки новой таблицы) — в конец листов всех персонажей, кроме тех, что там уже есть. Сколько добавлено.</summary>
        public static int AddCharacterRows(IStructuredBook book, List<object> req, List<Action> memory, List<object[]> rows, bool raid)
        {
            string[] rc = SheetBuilder.CharHeader(raid);
            int iMount = Array.IndexOf(rc, "Маунт");
            int iBoss = Array.FindIndex(rc, x => x.StartsWith("Босс", StringComparison.Ordinal));
            int iDiff = Array.IndexOf(rc, "Сложность / режим");
            int added = 0;
            foreach (SheetEntry e in book.Entries.ToList())
            {
                if (SheetLogic.SheetOwner(e.Name, raid ? SheetLogic.RaidPrefix : SheetLogic.DungeonPrefix) == null || !TakesRows(e))
                {
                    continue;
                }
                object[] h = e.Data[0];
                int cMount = SheetLogic.FindCol(h, "маунт", -1);
                int cBoss = SheetLogic.FindCol(h, "босс", -1);
                int cDiff = SheetLogic.FindCol(h, "сложност|режим", -1);
                HashSet<string> have = new HashSet<string>();
                for (int r = 1; r < e.Data.Count; r++)
                {
                    object[] row = e.Data[r];
                    have.Add(SheetLogic.Norm(SheetLogic.At(row, cMount)) + "|" + SheetLogic.Norm(SheetLogic.At(row, cBoss)) + "|"
                        + SheetLogic.Norm(SheetLogic.At(row, cDiff)));
                }
                List<object[]> add = new List<object[]>();
                int[] from = SheetLogic.HeadMap(rc, h);
                foreach (object[] row in rows)
                {
                    string key = SheetLogic.Norm(row[iMount]) + "|" + SheetLogic.Norm(row[iBoss]) + "|" + SheetLogic.Norm(row[iDiff]);
                    if (!have.Add(key))
                    {
                        continue;
                    }
                    object[] cells = new object[h.Length];
                    for (int c = 0; c < h.Length; c++)
                    {
                        cells[c] = from[c] >= 0 ? row[from[c]] ?? "" : null;   // null - колонка игрока: её не пишем
                    }
                    add.Add(cells);
                }
                if (add.Count == 0)
                {
                    continue;
                }
                SheetBuilder.AppendCharacterRows(req, (int)e.SheetId, e.Data.Count, add, h);
                SheetEntry target = e;
                memory.Add(() => target.Data.AddRange(add));
                added += add.Count;
            }
            return added;
        }

        /// <summary>Строки в копию листа в памяти: формула «Шанса за все попытки» — пустая ячейка с отметкой в Formulas.</summary>
        public static void AddRows(SheetEntry entry, List<object[]> rows, int rChance)
        {
            foreach (object[] source in rows)
            {
                object[] row = (object[])source.Clone();
                if (rChance >= 0 && row[rChance] is SheetBuilder.Formula)
                {
                    entry.Formulas.Add(SheetLogic.Key(entry.Data.Count, rChance));
                    row[rChance] = "";
                }
                entry.Data.Add(row);
            }
        }

        static bool SameHeader(object[] have, string[] want)
        {
            if (have.Length < want.Length)
            {
                return false;
            }
            for (int c = 0; c < want.Length; c++)
            {
                if (SheetLogic.Norm(have[c]) != SheetLogic.Norm(want[c]))
                {
                    return false;
                }
            }
            return true;
        }

        /// <summary>Вид 2: «Да»/«Нет» цветом, «Фармлю» на листах персонажей, новая «Осталось попыток выбить».</summary>
        static string Layout2(IStructuredBook book, List<object> req, List<Action> memory)
        {
            int farmAdded = 0;
            foreach (SheetEntry e in book.Entries)
            {
                if (e.Data.Count == 0)
                {
                    continue;
                }
                object[] header = e.Data[0];
                int sid = (int)e.SheetId;
                if (Masters.Any(m => SheetLogic.Norm(m) == SheetLogic.Norm(e.Name)))
                {
                    req.AddRange(SheetBuilder.YesNoColors(sid, SheetLogic.FindCol(header, "собрано", -1)));
                    continue;
                }
                if (!IsCharacterSheet(e))
                {
                    continue;
                }
                req.AddRange(SheetBuilder.YesNoColors(sid, SheetLogic.FindCol(header, "пытался", -1)));
                if (SheetLogic.FindCol(header, "^фармлю", -1) >= 0)
                {
                    continue;
                }
                int col = header.Length;
                int grid = e.GridColumns > 0 ? e.GridColumns : col;
                int cMount = SheetLogic.FindCol(header, "маунт", 3);
                int cBoss = SheetLogic.FindCol(header, "босс", 4);
                List<object> values = new List<object> { SheetBuilder.FarmColumn };
                for (int r = 1; r < e.Data.Count; r++)
                {
                    bool filled = SheetLogic.CellText(e.Data[r].Length > cMount ? e.Data[r][cMount] : "").Length > 0
                        || SheetLogic.CellText(e.Data[r].Length > cBoss ? e.Data[r][cBoss] : "").Length > 0;
                    values.Add(filled ? (object)true : "");
                }
                req.AddRange(SheetBuilder.FarmColumnRequests(sid, col, grid, e.Data.Count - 1, values));
                SheetEntry entry = e;
                memory.Add(delegate
                {
                    BookEdit.AppendColumn(entry, values);
                    if (col >= grid)
                    {
                        entry.GridColumns = col + 1;
                    }
                });
                farmAdded++;
            }
            // «Осталось попыток выбить» — только по строкам, которые персонажи фармят
            Dictionary<string, string> farmCols = RaidFarmColumns(book);
            foreach (SheetEntry e in book.Entries)
            {
                if (SheetLogic.SheetOwner(e.Name, SheetLogic.RaidPrefix) != null && IsCharacterSheet(e)
                    && SheetLogic.FindCol(e.Data[0], "^фармлю", -1) < 0)
                {
                    farmCols[e.Name] = SheetBuilder.ColumnName(e.Data[0].Length);   // колонка появится в этом же пакете
                }
            }
            Dictionary<string, object> leftFormula = RaidLeftRequest(book, farmCols);
            if (leftFormula != null)
            {
                req.Add(leftFormula);
            }
            return farmAdded > 0
                ? Tr.L("«Да»/«Нет» цветом, колонка «Фармлю» на листах персонажей ({0})", farmAdded)
                : Tr.L("«Да»/«Нет» цветом");
        }

        /// <summary>
        /// Вид 3: на «Рейдах», «Подземельях» и «Мировых боссах» две колонки сразу за «Шансом выпадения» (на «Мировых
        /// боссах» — перед колонками персонажей, как в новой таблице). Возвращает, на скольких листах они появились.
        /// </summary>
        static int AttemptColumns(IStructuredBook book, List<object> req, List<Action> memory)
        {
            int count = 0;
            foreach (string name in Masters)
            {
                SheetEntry e = SheetLogic.ByName(book, name);
                if (e == null || e.Data.Count == 0)
                {
                    continue;
                }
                object[] header = e.Data[0];
                int cDrop = SheetLogic.FindCol(header, "^шанс выпадения", -1);
                if (cDrop < 0 || SheetLogic.FindCol(header, SheetLogic.AttemptsPattern, -1) >= 0)
                {
                    continue;
                }
                int at = cDrop + 1;
                int sid = (int)e.SheetId;
                int cMount = SheetLogic.FindCol(header, "маунт", 3);
                List<object[]> values = new List<object[]> { new object[] { SheetBuilder.AttemptsColumn, SheetBuilder.ChanceColumn } };
                for (int r = 1; r < e.Data.Count; r++)
                {
                    object[] row = e.Data[r];
                    bool filled = SheetLogic.CellText(row.Length > cMount ? row[cMount] : "").Length > 0;
                    values.Add(filled ? SheetLogic.AttemptCells(row[cDrop], at, r) : new object[] { "", "" });
                }
                req.Add(SheetBuilder.O("insertDimension", SheetBuilder.O(
                    "range", SheetBuilder.O("sheetId", sid, "dimension", "COLUMNS", "startIndex", at, "endIndex", at + 2),
                    "inheritFromBefore", true)));
                req.Add(SheetBuilder.UpdateCells(sid, 0, at, values));
                req.AddRange(SheetBuilder.AttemptFormats(sid, at, e.Data.Count, name == SheetBuilder.RaidsSheet));
                req.AddRange(SheetBuilder.ColumnWidths(sid, at, new[] { 90, 110 }));
                SheetEntry entry = e;
                memory.Add(delegate { BookEdit.InsertColumns(entry, at, values); });
                count++;
            }
            return count;
        }

        /// <summary>
        /// Вид 4: таблица, получившая счётчик в 2.8, оформила его через repeatCell — строки, скрытые фильтром (собранные
        /// маунты), остались без формата (шанс дробью 0,0394 вместо 3,9 %). Оформить ещё раз, по ячейкам.
        /// </summary>
        static int AttemptFormatsAgain(IStructuredBook book, List<object> req)
        {
            int count = 0;
            foreach (string name in Masters)
            {
                SheetEntry e = SheetLogic.ByName(book, name);
                if (e == null || e.Data.Count < 2)
                {
                    continue;
                }
                int at = SheetLogic.FindCol(e.Data[0], SheetLogic.AttemptsPattern, -1);
                if (at < 0)
                {
                    continue;
                }
                req.AddRange(SheetBuilder.AttemptFormats((int)e.SheetId, at, e.Data.Count, name == SheetBuilder.RaidsSheet));
                count++;
            }
            return count;
        }

        /// <summary>Новая формула «Осталось попыток выбить» на «Рейдах» (null — формулы там нет).</summary>
        public static Dictionary<string, object> RaidLeftRequest(IBook book, IDictionary<string, string> farmCols)
        {
            SheetEntry raids = SheetLogic.ByName(book, SheetBuilder.RaidsSheet);
            if (raids == null || raids.Data.Count < 2)
            {
                return null;
            }
            int cLeft = SheetLogic.FindCol(raids.Data[0], "^осталось попыток", -1);
            if (cLeft < 0 || (!raids.Formulas.Contains(SheetLogic.Key(1, cLeft)) && SheetLogic.CellText(raids.Data[1][cLeft]).Length > 0))
            {
                return null;   // там не наша формула, а что-то своё — не трогаем
            }
            List<string> sheets = book.Entries.Where(e => farmCols.ContainsKey(e.Name)).Select(e => e.Name).ToList();
            string f = SheetBuilder.RaidLeftFormulaForSheets(sheets, farmCols);
            if (f == null)
            {
                return SheetBuilder.UpdateCells((int)raids.SheetId, 1, cLeft, new List<object[]> { new object[] { "" } });
            }
            return SheetBuilder.UpdateCells((int)raids.SheetId, 1, cLeft, new List<object[]> { new object[] { new SheetBuilder.Formula(f) } });
        }
    }
}
