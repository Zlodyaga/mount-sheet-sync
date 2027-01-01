// Счётчик попыток (2.8): на общих листах «Рейды», «Подземелья» и «Мировые боссы» колонки «Попыток» и
// «Шанс за все попытки» рядом с «Шансом выпадения». «Попыток» — сколько раз этого босса убили (все персонажи вместе)
// с подходящей сложностью, пока маунт не собран; программа прибавляет по одной за убийство, число можно поправить
// руками. «Шанс за все попытки» — формула 1 − (1 − шанс)^попыток. Строки без случайного шанса (достижения,
// гарантированные, покупки) — пустые, их программа не считает. Список «Осталось» для аддона получает эти строки
// («mounts»): аддон пишет попытку в чат при убийстве и показывает её в подсказке босса.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;

namespace MountSheetSync
{
    static partial class SheetLogic
    {
        public const string AttemptsPattern = "^попыток$";
        public const string ChancePattern = "^шанс за все попытки";
        public const string DropPattern = "^шанс выпадения";
        /// <summary>«Источник» — последняя общая колонка «Мировых боссов», за ней колонки персонажей.</summary>
        public const string SourcePattern = "^источник$";

        static readonly Regex ChanceText = new Regex(@"^\s*[~≈<]?\s*(\d+(?:[.,]\d+)?)\s*%");

        /// <summary>Шанс выпадения за одну попытку (0 &lt; p &lt; 1); 0 — не случайный (достижение, 100 %, покупка…).</summary>
        public static double DropChance(object cell)
        {
            if (cell is double)
            {
                double d = (double)cell;
                return d > 0 && d < 1 ? d : 0;
            }
            Match m = ChanceText.Match(JsString(cell));
            if (!m.Success)
            {
                return 0;
            }
            double v;
            if (!double.TryParse(m.Groups[1].Value.Replace(',', '.'), NumberStyles.Float, CultureInfo.InvariantCulture, out v))
            {
                return 0;
            }
            return v > 0 && v < 100 ? v / 100 : 0;
        }

        /// <summary>Шанс дробью из целых чисел («1/100», «1/1000»): формула тогда не зависит от десятичного знака локали.</summary>
        public static string Fraction(double p)
        {
            decimal d = Math.Round((decimal)p, 8);
            long den = 1;
            while (d != decimal.Floor(d) && den < 100000000)
            {
                d *= 10;
                den *= 10;
            }
            return ((long)d).ToString(CultureInfo.InvariantCulture) + "/" + den.ToString(CultureInfo.InvariantCulture);
        }

        /// <summary>«Шанс за все попытки» строки r (с 0): =IF(N(P5)>0, 1-(1-1/100)^P5, "").</summary>
        public static string ChanceFormula(int attemptsCol, int r, double p)
        {
            string a = SheetBuilder.ColumnName(attemptsCol) + (r + 1).ToString(CultureInfo.InvariantCulture);
            return "=IF(N(" + a + ")>0, 1-(1-" + Fraction(p) + ")^" + a + ", \"\")";
        }

        /// <summary>1 − (1 − p)^n в процентах, как ns.FormatChance аддона (MSS-01, 2.10.4): «31,1%», «99,5%»; края не
        /// округляются в ложные 0 % и 100 % — «&lt;0,1%», «&gt;99,99%»; от 99 % — до сотых. n = 0 или p = 0 — «0%», p = 1 — «100%»,
        /// неверные числа (NaN, p вне 0..1, дробное или отрицательное n) — «-». Половины вверх на double (floor(v·10 + 0,5)) —
        /// те же операции, что в Attempts.lua; примеры общие с аддоном (tools/tests/chance_vectors.json).</summary>
        public static string ChancePercent(double n, double p)
        {
            if (double.IsNaN(n) || double.IsNaN(p) || double.IsInfinity(n) || p < 0 || p > 1 || n < 0 || n != Math.Floor(n))
            {
                return "-";
            }
            if (n == 0 || p == 0)
            {
                return "0%";
            }
            if (p == 1)
            {
                return "100%";
            }
            const double eps = 1e-10;   // погрешность double у порогов 0,1 и 99,99
            double v = n == 1 ? p * 100 : ChanceValue(n, p) * 100;
            string sep = CultureInfo.CurrentCulture.NumberFormat.NumberDecimalSeparator;
            if (v < 0.1 - eps)
            {
                return "<0" + sep + "1%";
            }
            if (v > 99.99 + eps)
            {
                return ">99" + sep + "99%";
            }
            double tenths = Math.Floor(v * 10 + 0.5), hundredths = Math.Floor(v * 100 + 0.5);
            string text = tenths >= 990
                ? ((long)hundredths / 100) + "." + ((long)hundredths % 100).ToString("00", CultureInfo.InvariantCulture)
                : ((long)tenths / 10) + "." + ((long)tenths % 10);
            return text.TrimEnd('0').TrimEnd('.').Replace(".", sep) + "%";
        }

        /// <summary>1 − (1 − p)^n без потери точности при крошечном p и огромном n (как ChanceValue в Attempts.lua).</summary>
        internal static double ChanceValue(double n, double p)
        {
            double lg = p < 1e-4 ? -(p + p * p / 2 + p * p * p / 3) : Math.Log(1 - p);
            double x = n * lg;
            return x > -1e-5 ? -(x + x * x / 2 + x * x * x / 6) : 1 - Math.Exp(x);
        }

        /// <summary>Число попыток в ячейке (пустая ячейка — строка без счётчика).</summary>
        public static bool AttemptCount(object value, out double n)
        {
            n = 0;
            if (value is double)
            {
                n = (double)value;
                return !double.IsNaN(n) && !double.IsInfinity(n);
            }
            string s = value as string;
            if (s == null || s.Trim().Length == 0)
            {
                return false;
            }
            return double.TryParse(s.Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out n)
                && !double.IsNaN(n) && !double.IsInfinity(n);   // «NaN» и «Infinity» — тоже текст числа
        }

        /// <summary>Общие листы, на которых убийство этого вида считается попыткой.</summary>
        static string MasterFor(string kind)
        {
            if (kind == "raid")
            {
                return SheetBuilder.RaidsSheet;
            }
            if (kind == "party" || kind == "scenario")
            {
                return SheetBuilder.DungeonsSheet;
            }
            if (kind == "world" || kind == "manual")
            {
                return SheetBuilder.WorldSheet;   // отметка вручную — без сложности: только мировые боссы
            }
            return null;
        }

        /// <summary>
        /// Убийство → +1 в «Попыток» у несобранных маунтов этого босса (сложность подходит). Повтор той же записи прибавил бы ещё
        /// одну, поэтому отправка, на которую не пришёл ответ, сначала сверяется с таблицей (Recall).
        /// </summary>
        static void CountAttempts(IBook book, Dictionary<string, object> kill, string kind, List<string> names, Dictionary<string, object> o)
        {
            if (Truthy(J.Get(kill, "again")))
            {
                return;   // повтор уже отправленного убийства после «Сброса недели»
            }
            List<object> counted = new List<object>();
            CountIn(book, MasterFor(kind), kill, kind, names, counted);
            if (kind == "world" || kind == "manual")
            {
                CountIn(book, RareSheet, kill, kind, names, counted);   // рар приходит из игры как мировой босс
            }
            if (counted.Count > 0)
            {
                o["attempts"] = counted;
            }
        }

        /// <summary>
        /// Ответа на прошлую отправку не было: связь оборвалась или компьютер выключился сразу после записи. results — что она
        /// записывала (Handle, beforeWrite). Дошла до таблицы — тот же ответ, что потерялся; нет — null, и записи уходят ещё раз.
        /// Видно по «Попыток» её строк: там уже новое число или ещё прежнее.
        /// </summary>
        public static Dictionary<string, object> Recall(IBook book, List<object> results)
        {
            Dictionary<string, double[]> cells = new Dictionary<string, double[]>(StringComparer.Ordinal);
            Dictionary<string, Dictionary<string, object>> first = new Dictionary<string, Dictionary<string, object>>(StringComparer.Ordinal);
            foreach (object o in results)
            {
                foreach (object ao in J.Arr(J.Get(J.Obj(o), "attempts")))
                {
                    Dictionary<string, object> a = J.Obj(ao);
                    string key = J.Str(a, "sheet") + "\n" + J.Str(a, "row");
                    double[] was;
                    if (!cells.TryGetValue(key, out was))
                    {
                        cells[key] = was = new[] { Number(J.Get(a, "was")), 0 };
                        first[key] = a;
                    }
                    was[1] = Number(J.Get(a, "n"));   // два убийства одной строки в одной отправке — важно последнее число
                }
            }
            int written = 0, not = 0;
            foreach (KeyValuePair<string, double[]> kv in cells)
            {
                double now;
                if (AttemptsNow(book, first[kv.Key], out now))
                {
                    written += now == kv.Value[1] ? 1 : 0;
                    not += now == kv.Value[0] ? 1 : 0;
                }
            }
            if (written <= not)
            {
                return null;
            }
            if (results.Any(o => J.Str(J.Obj(o), "status") == "reset"))
            {
                RememberReset(book);
            }
            return Reply(results);
        }

        /// <summary>«Попыток» этой строки сейчас. Строки могли сдвинуться: маунт на месте другой — ищем его по названию.</summary>
        static bool AttemptsNow(IBook book, Dictionary<string, object> a, out double n)
        {
            n = 0;
            SheetEntry entry = ByName(book, J.Str(a, "sheet"));
            if (entry == null || entry.Data.Count < 2)
            {
                return false;
            }
            int cAttempts = FindCol(entry.Data[0], AttemptsPattern, -1), cMount = FindCol(entry.Data[0], "маунт", 3);
            string mount = J.Str(a, "mount");
            int r = (int)Number(J.Get(a, "row")) - 1;
            if (r < 1 || r >= entry.Data.Count || CellText(At(entry.Data[r], cMount)) != mount)
            {
                r = Enumerable.Range(1, entry.Data.Count - 1).FirstOrDefault(i => CellText(At(entry.Data[i], cMount)) == mount);
            }
            return r > 0 && cAttempts >= 0 && AttemptCount(At(entry.Data[r], cAttempts), out n);
        }

        /// <summary>
        /// Сложности, на которых маунт тоже падает, хотя в «Сложности» строки их нет: таблица игры JournalItemXDifficulty (30.12.2026).
        /// Это попытка, но не отметка недели: у путешествия во времени и поиска рейда сохранения свои. У коня Ривендера сложность
        /// в таблице не ограничена. 24 и 33 — путешествие во времени, 17 — поиск рейда, 23 и 8 — эпохальное подземелье и ключ.
        /// </summary>
        static readonly Dictionary<long, int[]> AlsoDrops = new Dictionary<long, int[]>
        {
            { 69, new[] { 24 } },        // Конь смерти Ривендера
            { 213, new[] { 24 } },       // Стремительный белый крылобег
            { 264, new[] { 24 } },       // Синий протодракон
            { 304, new[] { 33 } },       // Голова Мимирона
            { 395, new[] { 8, 24 } },    // Дракон северного ветра
            { 397, new[] { 23, 24 } },   // Камнешкурый дракон
            { 415, new[] { 33 } },       // Чистокровный огнеястреб
            { 425, new[] { 33 } },       // Пламенное Крыло Алисразор
            { 899, new[] { 17 } },       // Червь бездны
            { 971, new[] { 17 } },       // Огнедышащая гончая из Анторуса
            { 1500, new[] { 17 } },      // Темный скакун из Святилища
        };

        /// <summary>
        /// В поиске рейда маунта даёт другой босс: ГМЖС там у Джайны, а на обычной, героической и эпохальной — у Меггакрута (исправление
        /// Blizzard от 26.02.2019; таблицы игры JournalEncounterItem и JournalItemXDifficulty). Номер маунта → номер боя. То же — Gives в Match.lua.
        /// </summary>
        static readonly Dictionary<long, long> RaidFinderBoss = new Dictionary<long, long> { { 1217, 2281 } };

        /// <summary>Сколько убийств в записи: у фарма обычных мобов аддон 3.3.0 пишет одну запись на 15 минут (count).</summary>
        static double KillCount(Dictionary<string, object> kill)
        {
            double n = Number(J.Get(kill, "count"));
            return n > 1 && n < 100000 ? Math.Floor(n) : 1;
        }

        /// <summary>
        /// Добыча с рара («D-персонаж-существо-время»): у двух строк одной зоны название одно, а существа не все общие (Харандар).
        /// Номера нет в записи или в каталоге — судим по названию, как раньше. То же — IsAttempt в Attempts.lua.
        /// </summary>
        static bool SameCreature(Dictionary<string, object> kill, long mount)
        {
            Match m = Regex.Match(JsString(J.Get(kill, "id")), @"^D-.*-(\d+)-\d+$");
            List<object> npcs;
            if (!m.Success || mount <= 0 || !RareNpcs().TryGetValue(mount, out npcs))
            {
                return true;
            }
            return npcs.Any(n => Number(n) == Number(m.Groups[1].Value));
        }

        static bool AlsoDropsOn(long id, object difficulty)
        {
            int[] list;
            return id > 0 && AlsoDrops.TryGetValue(id, out list) && list.Any(d => d == Number(difficulty));
        }

        static void CountIn(IBook book, string masterName, Dictionary<string, object> kill, string kind, List<string> names, List<object> counted)
        {
            SheetEntry entry = masterName != null ? ByName(book, masterName) : null;
            if (entry == null || entry.Data.Count < 2)
            {
                return;
            }
            object[] header = entry.Data[0];
            int cAttempts = FindCol(header, AttemptsPattern, -1);
            int cCollected = FindCol(header, "собрано", -1);
            if (cAttempts < 0)
            {
                return;   // таблица без счётчика (скрипт Code.gs, своя таблица)
            }
            int cBoss = FindCol(header, "босс", 4);
            int cDiff = FindCol(header, "сложност|режим", -1);
            int cMount = FindCol(header, "маунт", 3);
            int cPlace = FindCol(header, "^рейд|подземел|локац", 2);
            int cDrop = FindCol(header, DropPattern, -1);
            int cId = FindCol(header, "^id в игре$", -1);
            bool world = masterName == SheetBuilder.WorldSheet || masterName == RareSheet;
            bool loose = kind == "manual";
            for (int r = 1; r < entry.Data.Count; r++)
            {
                object[] row = entry.Data[r];
                double n;
                if (!AttemptCount(At(row, cAttempts), out n) || entry.Formulas.Contains(Key(r, cAttempts)))
                {
                    continue;
                }
                if (cCollected >= 0 && IsYes(At(row, cCollected)))
                {
                    continue;   // маунт уже собран — счёт остаётся каким был
                }
                bool hit;
                if (world)
                {
                    string text = JsString(At(row, cBoss));
                    hit = text.Trim().Length > 0 && text.Split('/').Any(alt => names.Any(nm => NameMatches(nm, alt, loose)));
                    if (hit && masterName == RareSheet && cId >= 0)
                    {
                        hit = SameCreature(kill, MountIndex.IdOf(At(row, cId)));
                    }
                }
                else
                {
                    Match3 match = RowMatch(kill, names, At(row, cBoss), cDiff >= 0 ? At(row, cDiff) : "", At(row, cPlace));
                    hit = match == Match3.Yes;
                    bool finder = Number(J.Get(kill, "difficultyID")) == 17;
                    if (match == Match3.Difficulty || match == Match3.No && finder)
                    {
                        long id = cId >= 0 ? MountIndex.IdOf(At(row, cId)) : 0;
                        if (id <= 0)
                        {
                            id = CatalogIndex().Find(MountIndex.KindOfSheet(masterName), At(row, cMount), JsString(At(row, cBoss)));
                        }
                        long other;
                        hit = finder && RaidFinderBoss.TryGetValue(id, out other) ? Number(J.Get(kill, "encounterID")) == other
                            : match == Match3.Difficulty && AlsoDropsOn(id, J.Get(kill, "difficultyID"));
                    }
                }
                if (!hit)
                {
                    continue;
                }
                Dictionary<string, object> a = new Dictionary<string, object>();
                a["was"] = n;
                n = Math.Max(0, Math.Floor(n)) + KillCount(kill);
                book.Set(entry, r, cAttempts, n);
                a["mount"] = CellText(At(row, cMount));
                a["n"] = n;
                a["p"] = cDrop >= 0 ? DropChance(At(row, cDrop)) : 0.0;
                a["sheet"] = entry.Name;
                a["row"] = (double)(r + 1);
                counted.Add(a);
            }
        }

        /// <summary>
        /// Строки со счётчиком для аддона: несобранные маунты со случайным шансом — кто их роняет (как строки
        /// «Осталось»: имена босса, сложности), сколько попыток (n) и шанс за попытку (p).
        /// </summary>
        /// <summary>«Тип источника» не про убийство босса: достижения, награды сезонов и испытаний.</summary>
        static readonly Regex RewardSource = new Regex(@"achievement|достижен|ahead of the curve|mythic\+|challenge mode|timed / chest",
            RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        /// <summary>
        /// Что окну аддона нужно о строке «Осталось», кроме самого списка: ID маунта (значок), и у строк без шанса — у достижений и
        /// гарантированной добычи; src = reward — не за убийство босса (своя группа). Из общего листа, ID ещё и из каталога.
        /// </summary>
        static readonly Regex RewardMythicPlus = new Regex(@"mythic\+|m\+|keystone|timelost|saddle|ключ", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        /// <summary>
        /// Вкладка «Достижения» в аддоне: все строки-награды общих листов «Рейды» и «Подземелья», а не только то, что можно
        /// сделать на этой неделе (у «Славы рейдеру…» сброс «Разово», в «Осталось» их нет). group — таблица на вкладке:
        /// raid, dungeon, mplus (ключи и седло), other (Торгаст); got — «Собрано?» = «Да».
        /// </summary>
        static List<object> RewardRows(IBook book)
        {
            List<object> list = new List<object>();
            foreach (string name in new[] { RaidPrefix, DungeonPrefix })
            {
                SheetEntry entry = ByName(book, name);
                if (entry == null || entry.Data.Count < 2)
                {
                    continue;
                }
                object[] header = entry.Data[0];
                int cSource = FindCol(header, "тип источника", -1);
                if (cSource < 0)
                {
                    continue;
                }
                int cId = FindCol(header, "^id в игре$", -1);
                int cMount = FindCol(header, "маунт", 3);
                int cBoss = FindCol(header, "босс", 4);
                int cDiff = FindCol(header, "сложност|режим", -1);
                int cPlace = FindCol(header, "^рейд|подземел|локац", 2);
                int cCollected = FindCol(header, "собрано", -1);
                int cStatus = FindCol(header, "^статус", -1);
                for (int r = 1; r < entry.Data.Count; r++)
                {
                    object[] row = entry.Data[r];
                    string source = CellText(At(row, cSource));
                    if (!RewardSource.IsMatch(source))
                    {
                        continue;
                    }
                    string status = cStatus >= 0 ? CellText(At(row, cStatus)) : "";
                    if (status.StartsWith("Недоступ", StringComparison.OrdinalIgnoreCase))
                    {
                        continue;   // награду больше не дают (испытания Пандарии, старые «Герой своего времени»…)
                    }
                    string mount = CellText(At(row, cMount));
                    string boss = CellText(At(row, cBoss));
                    if (mount.Length == 0 && boss.Length == 0)
                    {
                        continue;
                    }
                    string diff = cDiff >= 0 ? CellText(At(row, cDiff)) : "";
                    string place = CellText(At(row, cPlace));
                    Dictionary<string, object> item = new Dictionary<string, object>();
                    bool raid = name == RaidPrefix;
                    item["kind"] = raid ? "raid" : "dungeon";
                    item["group"] = RewardMythicPlus.IsMatch(source + " " + place + " " + diff) ? "mplus"
                        : place.IndexOf("Torghast", StringComparison.OrdinalIgnoreCase) >= 0 || place.IndexOf("Торгаст", StringComparison.OrdinalIgnoreCase) >= 0 ? "other"
                        : raid ? "raid" : "dungeon";
                    item["boss"] = boss;
                    item["mount"] = mount;
                    item["diff"] = diff;
                    item["place"] = place;
                    item["src"] = "reward";
                    long id = cId >= 0 ? MountIndex.IdOf(At(row, cId)) : 0;
                    if (id <= 0)
                    {
                        id = CatalogIndex().Find(null, mount, boss);
                    }
                    bool saddle = status.IndexOf("Saddle", StringComparison.OrdinalIgnoreCase) >= 0
                        || boss.IndexOf("Затерянное во времени седло", StringComparison.OrdinalIgnoreCase) >= 0;
                    if (id > 0)
                    {
                        item["id"] = (double)id;
                        Dictionary<string, string> titles;
                        long achievement = saddle ? 0 : SheetLang.RewardAchievement(id, out titles);
                        if (achievement > 0)
                        {
                            item["ach"] = (double)achievement;
                        }
                    }
                    if (saddle)
                    {
                        // достижение прошлого сезона уже не получить: маунт покупают за седло, а седло дают за нынешний сезон
                        item["via"] = "saddle";
                        long now = SheetLang.SaddleAchievement();
                        if (now > 0)
                        {
                            item["ach"] = (double)now;
                        }
                    }
                    if (cCollected >= 0 && IsYes(At(row, cCollected)))
                    {
                        item["got"] = true;
                    }
                    list.Add(item);
                }
            }
            return list;
        }

        static void AddRowInfo(IBook book, IEnumerable<Dictionary<string, object>> chars, List<object> mounts)
        {
            chars = chars.ToList();
            AddNumbers(book, chars, mounts);
            foreach (Dictionary<string, object> ch in chars)
            {
                CloseOneLock(((List<object>)ch["items"]).Concat(ch.ContainsKey("off") ? (List<object>)ch["off"] : new List<object>()));
            }
        }

        /// <summary>
        /// Старые рейды (10 и 25 игроков), по номеру карты: сохранение на неделю одно на все сложности — MapDifficulty.LockID
        /// у них один (таблицы игры, 12.1.7).
        /// </summary>
        static readonly HashSet<long> OneLock = new HashSet<long>
        {
            249, 533, 615, 616, 624, 631, 649, 669, 671, 724, 754, 757, 967, 996, 1008, 1009, 1098
        };

        /// <summary>
        /// Босс такого рейда «Да» на одной сложности — до сброса он убит и на остальных: Сартарион на 10 и на 25, Смертокрыл.
        /// В таблице у второго маунта остаётся «Нет» (попытки на него не было), а в «Осталось» его нет. В аддоне — Closes, Match.lua.
        /// </summary>
        static void CloseOneLock(IEnumerable<object> items)
        {
            List<Dictionary<string, object>> old = items.Select(o => (Dictionary<string, object>)o)
                .Where(i => J.Str(i, "kind") == "raid" && OneLock.Contains(J.Long(i, "im"))).ToList();
            HashSet<string> dead = new HashSet<string>(old.Where(i => J.Truthy(i, "y")).Select(i => J.Long(i, "im") + "|" + Norm(i["boss"])));
            foreach (Dictionary<string, object> item in old)
            {
                if (dead.Contains(J.Long(item, "im") + "|" + Norm(item["boss"])))
                {
                    item["y"] = true;
                }
            }
        }

        static void AddNumbers(IBook book, IEnumerable<Dictionary<string, object>> chars, List<object> mounts)
        {
            Dictionary<string, long> ids = new Dictionary<string, long>();
            HashSet<string> rewards = new HashSet<string>();
            foreach (string name in new[] { RaidPrefix, DungeonPrefix, WorldSheet, RareSheet })
            {
                SheetEntry entry = ByName(book, name);
                if (entry == null || entry.Data.Count == 0)
                {
                    continue;
                }
                object[] header = entry.Data[0];
                int cId = FindCol(header, "^id в игре$", -1);
                int cMount = FindCol(header, "маунт", 3);
                int cBoss = FindCol(header, "босс", 4);
                int cSource = FindCol(header, "тип источника", -1);
                for (int r = 1; r < entry.Data.Count; r++)
                {
                    string key = Norm(At(entry.Data[r], cMount)) + "|" + Norm(At(entry.Data[r], cBoss));
                    long id = cId >= 0 ? MountIndex.IdOf(At(entry.Data[r], cId)) : 0;
                    if (id > 0)
                    {
                        ids[key] = id;
                    }
                    if (cSource >= 0 && RewardSource.IsMatch(CellText(At(entry.Data[r], cSource))))
                    {
                        rewards.Add(key);
                    }
                }
            }
            List<object> rows = new List<object>(mounts);
            foreach (Dictionary<string, object> ch in chars)
            {
                rows.AddRange((List<object>)ch["items"]);
                if (ch.ContainsKey("off"))   // «не фармлю»: аддон показывает и их — нужны те же номера и подсказки
                {
                    rows.AddRange((List<object>)ch["off"]);
                }
            }
            foreach (object o in rows)
            {
                Dictionary<string, object> item = (Dictionary<string, object>)o;
                string key = Norm(item["mount"]) + "|" + Norm(item["boss"]);
                long id;
                if (!ids.TryGetValue(key, out id))
                {
                    id = CatalogIndex().Find(null, item["mount"], item["boss"]);
                }
                if (id > 0)
                {
                    item["id"] = (double)id;
                    long journal, place;
                    CatalogIndex().Where(J.Str(item, "kind"), id, item["boss"], out journal, out place);
                    if (journal > 0)
                    {
                        item["je"] = (double)journal;
                    }
                    if (place > 0)
                    {
                        item["im"] = (double)place;
                    }
                }
                if (rewards.Contains(key))
                {
                    item["src"] = "reward";
                    Dictionary<string, string> titles;
                    long achievement = id > 0 ? SheetLang.RewardAchievement(id, out titles) : 0;
                    if (achievement > 0)
                    {
                        item["ach"] = (double)achievement;   // щелчок по строке в окне аддона открывает это достижение
                    }
                }
            }
        }

        /// <summary>
        /// Строка маунта на общих листах по mountID: как он там назван, его босс и шанс выпадения. У маунта бывает две строки (Синий дракон: Малигос
        /// и сундук Окулуса): нужна та, которую назвал аддон (key — «mountID|босс»); не назвал — первая.
        /// </summary>
        public static bool FindMountRow(IBook book, long id, string key, out string mount, out string boss, out double p)
        {
            mount = boss = null;
            p = 0;
            foreach (string name in new[] { SheetBuilder.RaidsSheet, SheetBuilder.DungeonsSheet, SheetBuilder.WorldSheet, RareSheet })
            {
                SheetEntry entry = ByName(book, name);
                if (entry == null || entry.Data.Count < 2)
                {
                    continue;
                }
                object[] header = entry.Data[0];
                int cMount = FindCol(header, "маунт", -1), cBoss = FindCol(header, "босс", -1);
                int cId = FindCol(header, "^id в игре$", -1), cDrop = FindCol(header, DropPattern, -1);
                if (cMount < 0)
                {
                    continue;
                }
                for (int r = 1; r < entry.Data.Count; r++)
                {
                    object[] row = entry.Data[r];
                    long rowId = cId >= 0 ? MountIndex.IdOf(At(row, cId)) : 0;
                    if (rowId <= 0)
                    {
                        rowId = CatalogIndex().Find(MountIndex.KindOfSheet(name), At(row, cMount), cBoss >= 0 ? At(row, cBoss) : "");
                    }
                    if (rowId != id)
                    {
                        continue;
                    }
                    string bossCell = cBoss >= 0 ? CellText(At(row, cBoss)) : "";
                    bool named = IsNamedRow(key, id, name, bossCell);
                    if (mount != null && !named)
                    {
                        continue;
                    }
                    mount = CellText(At(row, cMount));
                    boss = bossCell;
                    p = cDrop >= 0 ? DropChance(At(row, cDrop)) : 0;
                    if (named)
                    {
                        return mount.Length > 0;
                    }
                }
            }
            return !string.IsNullOrEmpty(mount);
        }

        /// <summary>Эту строку общего листа назвал аддон (key — «mountID|босс», поле row записи о маунте)?</summary>
        static bool IsNamedRow(string key, long id, string sheetName, object bossCell)
        {
            return !string.IsNullOrEmpty(key) && CatalogIndex().IsRow(key, id, MountIndex.KindOfSheet(sheetName), bossCell);
        }

        static MountIndex catalogIndex;

        static MountIndex CatalogIndex()
        {
            if (catalogIndex == null)
            {
                catalogIndex = MountIndex.For(Catalog.Embedded());
            }
            return catalogIndex;
        }

        static Dictionary<long, List<object>> rareNpcs;

        /// <summary>
        /// Номера существ рар каталога по mountID (колонка каталога «ID существ»; на лист не пишется). По ним аддон узнаёт
        /// рара, чьё имя не говорит, какая это строка: три завоевателя Зандалари с одним именем, «любой редкий монстр» зоны.
        /// </summary>
        static Dictionary<long, List<object>> RareNpcs()
        {
            if (rareNpcs != null)
            {
                return rareNpcs;
            }
            Dictionary<long, List<object>> map = new Dictionary<long, List<object>>();
            CatalogSheet sheet = Catalog.Embedded().Rare;
            int cId = sheet != null ? sheet.Col(SheetBuilder.IdColumn) : -1;
            int cNpc = sheet != null ? sheet.Col("ID существ") : -1;
            if (cId >= 0 && cNpc >= 0)
            {
                foreach (object[] row in sheet.Rows)
                {
                    long id = MountIndex.IdOf(row[cId]);
                    List<object> npcs = Regex.Matches(JsString(row[cNpc]), @"\d+").Cast<Match>()
                        .Select(x => (object)double.Parse(x.Value, CultureInfo.InvariantCulture)).ToList();
                    if (id > 0 && npcs.Count > 0)
                    {
                        map[id] = npcs;
                    }
                }
            }
            rareNpcs = map;
            return map;
        }

        static Dictionary<long, string> rareGroups;

        /// <summary>
        /// Группа рара в окне аддона по колонке каталога «Вид» (на лист не пишется): «100» — гарантированная добыча с
        /// редко появляющегося рара ("guaranteed"), «моб» — фарм обычных мобов ("mobs"); иначе null — обычный рар.
        /// </summary>
        public static string RareGroup(long mountId)
        {
            if (rareGroups == null)
            {
                Dictionary<long, string> map = new Dictionary<long, string>();
                CatalogSheet sheet = Catalog.Embedded().Rare;
                int cId = sheet != null ? sheet.Col(SheetBuilder.IdColumn) : -1;
                int cKind = sheet != null ? sheet.Col("Вид") : -1;
                if (cId >= 0 && cKind >= 0)
                {
                    foreach (object[] row in sheet.Rows)
                    {
                        string kind = JsString(row[cKind]).Trim();
                        long id = MountIndex.IdOf(row[cId]);
                        if (id > 0 && (kind == "100" || kind == "моб"))
                        {
                            map[id] = kind == "100" ? "guaranteed" : "mobs";
                        }
                    }
                }
                rareGroups = map;
            }
            string group;
            return mountId > 0 && rareGroups.TryGetValue(mountId, out group) ? group : null;
        }

        public static List<object> StatusMounts(IBook book, HashSet<string> collected)
        {
            return StatusMounts(book, collected, null);
        }

        /// <summary>
        /// had — сюда попадают уже собранные маунты со случайным шансом (вкладка аддона «Выпавшие»: что выпало до
        /// того, как аддон начал это запоминать): маунт, босс, сколько попыток в таблице, шанс и номер.
        /// </summary>
        public static List<object> StatusMounts(IBook book, HashSet<string> collected, List<object> had)
        {
            List<object> list = new List<object>();
            foreach (string[] m in new[]
            {
                new[] { SheetBuilder.RaidsSheet, "raid" }, new[] { SheetBuilder.DungeonsSheet, "dungeon" }, new[] { SheetBuilder.WorldSheet, "world" }, new[] { RareSheet, "rare" },
            })
            {
                SheetEntry entry = ByName(book, m[0]);
                if (entry == null || entry.Data.Count < 2)
                {
                    continue;
                }
                object[] header = entry.Data[0];
                int cAttempts = FindCol(header, AttemptsPattern, -1);
                int cDrop = FindCol(header, DropPattern, -1);
                if (cAttempts < 0 || cDrop < 0)
                {
                    continue;
                }
                bool world = m[1] == "world" || m[1] == "rare";
                int cCollected = FindCol(header, "собрано", -1);
                int cBoss = FindCol(header, "босс", 4);
                int cDiff = world ? -1 : FindCol(header, "сложност|режим", 5);
                int cMount = FindCol(header, "маунт", 3);
                int cPlace = FindCol(header, world ? "локац" : "^рейд|подземел", 2);
                int cId = FindCol(header, "^id в игре$", -1);
                for (int r = 1; r < entry.Data.Count; r++)
                {
                    object[] row = entry.Data[r];
                    double n;
                    double p = DropChance(At(row, cDrop));
                    string boss = CellText(At(row, cBoss));
                    string mount = CellText(At(row, cMount));
                    if (p <= 0 || !AttemptCount(At(row, cAttempts), out n) || boss.Length == 0 || mount.Length == 0)
                    {
                        continue;
                    }
                    if ((cCollected >= 0 && IsYes(At(row, cCollected))) || collected.Contains(Norm(mount)))
                    {
                        if (had != null && p < 1)
                        {
                            Dictionary<string, object> old = new Dictionary<string, object>();
                            old["kind"] = m[1];
                            old["mount"] = mount;
                            old["boss"] = boss;
                            old["n"] = Math.Max(0, Math.Floor(n));
                            old["p"] = p;
                            long oldId = cId >= 0 ? MountIndex.IdOf(At(row, cId)) : 0;
                            if (oldId <= 0)
                            {
                                oldId = CatalogIndex().Find(MountIndex.KindOfSheet(m[0]), At(row, cMount), boss);
                            }
                            if (oldId > 0)
                            {
                                old["id"] = (double)oldId;
                            }
                            List<object> oldNpcs;
                            if (m[1] == "rare" && oldId > 0 && RareNpcs().TryGetValue(oldId, out oldNpcs))
                            {
                                old["npcs"] = oldNpcs;   // аддон 3.0.7: у тёзки-рара этот маунт уже собран
                            }
                            had.Add(old);
                        }
                        continue;
                    }
                    Dictionary<string, object> item = StatusItem(m[1], entry.Name, r, At(row, cPlace), boss, cDiff >= 0 ? At(row, cDiff) : "", mount, false);
                    item["n"] = Math.Max(0, Math.Floor(n));
                    item["p"] = p;
                    long id = cId >= 0 ? MountIndex.IdOf(At(row, cId)) : 0;
                    if (id <= 0)
                    {
                        // на «Мировых боссах» скрытой колонки нет: ID — из каталога (значок и «уже собран» в аддоне)
                        id = CatalogIndex().Find(MountIndex.KindOfSheet(m[0]), At(row, cMount), boss);
                    }
                    if (id > 0)
                    {
                        item["id"] = (double)id;
                    }
                    List<object> fits = (List<object>)item["d"];
                    int[] also;
                    if (fits.Count > 0 && AlsoDrops.TryGetValue(id, out also))
                    {
                        fits.AddRange(also.Where(d => !fits.Contains((double)d)).Select(d => (object)(double)d));
                    }
                    long finder;
                    if (RaidFinderBoss.TryGetValue(id, out finder))
                    {
                        item["lfr"] = (double)finder;   // аддон 3.3.0: в поиске рейда маунта даёт этот бой, а не босс строки
                    }
                    List<object> npcs;
                    if (m[1] == "rare" && id > 0 && RareNpcs().TryGetValue(id, out npcs))
                    {
                        item["npcs"] = npcs;   // аддон 3.0.5 узнаёт рара по номеру существа
                    }
                    list.Add(item);
                }
            }
            return list;
        }

        /// <summary>
        /// Число попыток, поправленное в игре (запись аддона kind = "attempts"): «Попыток» у строки маунта на общем
        /// листе становится равным n. Строка — по номеру маунта (или названию) и боссу.
        /// </summary>
        /// <summary>То же без записи журнала (окно «Попытки» в программе): true — число изменилось.</summary>
        public static bool SetAttemptsFor(IBook book, string mount, string boss, long id, double n)
        {
            Dictionary<string, object> kill = new Dictionary<string, object>();
            kill["mount"] = mount;
            kill["boss"] = boss;
            kill["n"] = n;
            if (id > 0)
            {
                kill["mountID"] = (double)id;
            }
            Dictionary<string, object> o = new Dictionary<string, object>();
            o["cells"] = new List<object>();
            return J.Str(SetAttempts(book, kill, o), "status") == "attempts";
        }

        static Dictionary<string, object> SetAttempts(IBook book, Dictionary<string, object> kill, Dictionary<string, object> o)
        {
            o["kind"] = "attempts";
            double want = Math.Max(0, Math.Floor(Number(J.Get(kill, "n"))));
            o["n"] = want;
            string mount = Norm(J.Get(kill, "mount"));
            string boss = Norm(J.Get(kill, "boss"));
            long wantId = MountIndex.IdOf(J.Get(kill, "mountID"));
            List<object> cells = (List<object>)o["cells"];
            foreach (string name in new[] { SheetBuilder.RaidsSheet, SheetBuilder.DungeonsSheet, SheetBuilder.WorldSheet, RareSheet })
            {
                SheetEntry entry = ByName(book, name);
                if (entry == null || entry.Data.Count < 2)
                {
                    continue;
                }
                object[] header = entry.Data[0];
                int cAttempts = FindCol(header, AttemptsPattern, -1);
                if (cAttempts < 0)
                {
                    continue;
                }
                int cBoss = FindCol(header, "босс", 4);
                int cMount = FindCol(header, "маунт", 3);
                int cId = FindCol(header, "^id в игре$", -1);
                for (int r = 1; r < entry.Data.Count; r++)
                {
                    object[] row = entry.Data[r];
                    long rowId = cId >= 0 ? MountIndex.IdOf(At(row, cId)) : 0;
                    bool same = wantId > 0 && rowId > 0 ? rowId == wantId : mount.Length > 0 && Norm(At(row, cMount)) == mount;
                    if (!same || Norm(At(row, cBoss)) != boss || entry.Formulas.Contains(Key(r, cAttempts)))
                    {
                        continue;
                    }
                    double have;
                    bool changed = !AttemptCount(At(row, cAttempts), out have) || Math.Floor(have) != want;
                    if (changed)
                    {
                        book.Set(entry, r, cAttempts, want);
                    }
                    cells.Add(CellInfo(entry, r, CellText(At(row, cMount)), changed));
                }
            }
            if (cells.Any(c => (bool)((Dictionary<string, object>)c)["changed"]))
            {
                o["status"] = "attempts";
            }
            else if (cells.Count > 0)
            {
                o["status"] = "already";
            }
            return o;
        }

        /// <summary>Значения новых колонок для строки общего листа: «Попыток» = 0 и формула шанса (или пусто).</summary>
        public static object[] AttemptCells(object dropCell, int attemptsCol, int r)
        {
            double p = DropChance(dropCell);
            if (p <= 0)
            {
                return new object[] { "", "" };
            }
            return new object[] { 0.0, new SheetBuilder.Formula(ChanceFormula(attemptsCol, r, p)) };
        }
    }
}
