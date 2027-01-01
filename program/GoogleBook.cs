// Таблица через Google Sheets API для SheetLogic (та же логика, что в Code.gs, но без скрипта в таблице)
// и выбор, куда программа отправляет записи: в таблицу через вход Google или в скрипт Code.gs.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

namespace MountSheetSync
{
    /// <summary>Куда уходят запросы ping / status / kills — ответ одинаковый.</summary>
    interface ISheetService
    {
        Dictionary<string, object> Call(Dictionary<string, object> payload);
    }

    /// <summary>Старый способ: веб-приложение Apps Script (Code.gs) в таблице.</summary>
    sealed class ScriptSheetService : ISheetService
    {
        readonly string url;

        public ScriptSheetService(string url)
        {
            this.url = url;
        }

        public Dictionary<string, object> Call(Dictionary<string, object> payload)
        {
            return SheetClient.Call(url, payload);
        }
    }

    /// <summary>Данные, которые ведёт сама программа (в Google или на этом компьютере): читаем, решаем всё здесь и пишем обратно.</summary>
    abstract class BookSheetService : ISheetService
    {
        IStructuredBook kept;

        /// <summary>Загруженную таблицу — и на следующие вызовы (один проход цикла, SyncEngine.BeginSession).</summary>
        public bool KeepBook;

        /// <summary>Получает ответ до записи в таблицу (SyncEngine.RememberSending).</summary>
        public Action<List<object>> BeforeWrite;

        protected abstract IStructuredBook Load();

        /// <summary>Загрузка для пробы: она ничего не записывает.</summary>
        protected virtual IStructuredBook LoadForTrial()
        {
            return Load();
        }

        protected IStructuredBook Book()
        {
            if (kept != null && kept.Reusable)
            {
                return kept;
            }
            IStructuredBook book = Load();
            kept = KeepBook ? book : null;
            return book;
        }

        public virtual Dictionary<string, object> Call(Dictionary<string, object> payload)
        {
            // Тот же вид, что получает скрипт: через JSON (числа — double, списки — List<object>).
            Dictionary<string, object> request = (Dictionary<string, object>)Json.Parse(Json.Write(payload, false));
            bool dry = J.Truthy(request, "dryRun");
            // проба ничего не записывает, но меняет таблицу в памяти — ей отдельная загрузка
            IStructuredBook book = dry ? LoadForTrial() : Book();
            Dictionary<string, object> resp;
            try
            {
                if (!dry)
                {
                    Upgrade(book);
                    RemoveCollected(book);   // «Да» поставили руками — список «Осталось» уже без этих строк
                }
                resp = SheetLogic.Handle(book, request, BeforeWrite);
                if (!dry)
                {
                    RemoveCollected(book);   // новые маунты из этой отправки
                }
                book.Lang.Response(resp);   // названия листов — как в таблице
            }
            catch (SyncException)
            {
                throw;
            }
            catch (Exception ex)
            {
                Log.Write(Tr.L("Ошибка при разборе таблицы: {0}", ex));
                throw new SyncException(Tr.F("внутренняя ошибка при работе с таблицей: {0}", ex.Message));
            }
            if (resp == null || !J.Truthy(resp, "ok"))
            {
                throw new SyncException(Tr.F("таблица не приняла запрос: {0}", J.Str(resp, "error")));
            }
            return resp;
        }

        /// <summary>Ответ на отправку, которого не дождались: дошла ли она до таблицы (SheetLogic.Recall). null — нет.</summary>
        public virtual Dictionary<string, object> Recall(List<object> results)
        {
            IStructuredBook book = Book();
            Dictionary<string, object> resp = SheetLogic.Recall(book, results);
            book.Lang.Response(resp);
            return resp;
        }

        /// <summary>Таблица прошлой версии — к нынешнему виду. Ошибка здесь не мешает отправке записей.</summary>
        public static void Upgrade(IStructuredBook book)
        {
            try
            {
                SheetUpgrade.Ensure(book);
            }
            catch (SyncException ex)
            {
                Log.Write(Tr.L("Обновить вид таблицы не получилось: {0}. Попробую в следующий раз.", ex.Message));
                Reread(book);
            }
        }

        /// <summary>
        /// Запись не удалась, а работать дальше: выполнил ли её Google — неизвестно, и копия в памяти могла разойтись с таблицей. По ней
        /// отметки ушли бы не в те строки, а повторное удаление убрало бы чужую. Файл на компьютере пишется целиком — ему это не нужно.
        /// </summary>
        static void Reread(IStructuredBook book)
        {
            GoogleBook google = book as GoogleBook;
            if (google != null)
            {
                google.Read();
            }
        }

        /// <summary>Маунты нового обновления игры — в готовую таблицу. Ошибка здесь не мешает сверке с коллекцией.</summary>
        static void Arrive(IStructuredBook book, GameSnapshot game)
        {
            try
            {
                SheetArrivals.Ensure(book, game);
            }
            catch (SyncException ex)
            {
                Log.Write(Tr.L("Добавить в таблицу маунты нового обновления не получилось: {0}. Попробую в следующий раз.", ex.Message));
                Reread(book);
            }
        }

        /// <summary>Строки собранных маунтов — с листов персонажей. Ошибка здесь не мешает отправке записей.</summary>
        static void RemoveCollected(IStructuredBook book)
        {
            try
            {
                CollectionSync.RemoveCollected(book);
            }
            catch (SyncException ex)
            {
                Log.Write(Tr.L("Убрать строки собранных маунтов с листов персонажей не получилось: {0}. Попробую в следующий раз.", ex.Message));
                Reread(book);
            }
        }

        /// <summary>
        /// «Сверить с коллекцией». force = false — только если снимок коллекции новее того, с которым
        /// таблица уже сверялась (свойство таблицы). null — сверять не понадобилось.
        /// </summary>
        public virtual CollectionResult SyncCollection(GameSnapshot game, bool force)
        {
            if (game.CollectionUpdated <= 0)
            {
                return null;
            }
            IStructuredBook book = Book();
            Upgrade(book);   // до проверки: новые строки каталога тоже надо сверить с коллекцией
            Arrive(book, game);
            string stamp = game.CollectionUpdated.ToString(CultureInfo.InvariantCulture);
            if (!force && book.GetProperty(CollectionSync.CheckedProperty) == stamp)
            {
                return null;
            }
            CollectionResult res;
            try
            {
                res = CollectionSync.Run(book, game, MountIndex.For(Catalog.Embedded()));
            }
            catch (SyncException)
            {
                throw;
            }
            catch (Exception ex)
            {
                Log.Write(Tr.L("Ошибка при сверке с коллекцией: {0}", ex));
                throw new SyncException(Tr.F("внутренняя ошибка при сверке с коллекцией: {0}", ex.Message));
            }
            book.SetProperty(CollectionSync.CheckedProperty, stamp);
            return res;
        }
    }

    /// <summary>Таблица, созданная программой в Google.</summary>
    sealed class GoogleSheetService : BookSheetService
    {
        readonly string spreadsheetId;

        public GoogleSheetService(string spreadsheetId)
        {
            this.spreadsheetId = spreadsheetId;
        }

        protected override IStructuredBook Load()
        {
            return GoogleBook.Load(spreadsheetId);
        }
    }

    /// <summary>IBook поверх Google Sheets API: все листы в память, изменения — одним запросом.</summary>
    sealed class GoogleBook : IStructuredBook
    {
        public const string PropertyPrefix = "mountSheetSync.";

        readonly string id;
        string title = "";
        string url = "";
        string locale = "";
        string creatorApp = "";
        SheetLang lang = SheetLang.Russian;
        /// <summary>Настоящие названия листов нерусской таблицы (в Entries — русские, см. SheetLang).</summary>
        readonly Dictionary<SheetEntry, string> realNames = new Dictionary<SheetEntry, string>();
        readonly List<SheetEntry> entries = new List<SheetEntry>();
        readonly List<CellRun.Cell> pending = new List<CellRun.Cell>();
        /// <summary>Запросы новых колонок, которых в таблице ещё нет (AppendColumn).</summary>
        readonly List<object> columns = new List<object>();
        readonly Dictionary<string, KeyValuePair<long, string>> properties =
            new Dictionary<string, KeyValuePair<long, string>>(StringComparer.Ordinal);

        /// <summary>Сколько запросов на запись ушло (для журнала и проверок).</summary>
        public int WriteCalls;

        bool inSync = true;
        Bands bands = new Bands();

        /// <summary>
        /// Таблица в памяти совпадает с Google: всё записано, запись не сорвалась и не было правок вида (Apply),
        /// которые здесь не отражаются. Иначе следующему вызову нужна новая загрузка.
        /// </summary>
        public bool Reusable { get { return inSync && pending.Count == 0 && columns.Count == 0; } }

        GoogleBook(string id)
        {
            this.id = id;
        }

        public string Title { get { return title; } }
        public string Url { get { return url; } }
        public List<SheetEntry> Entries { get { return entries; } }
        public string Id { get { return id; } }
        public string Locale { get { return locale; } }
        public string CreatorApp { get { return creatorApp; } }
        /// <summary>Язык таблицы (таблицы до 2.4 — русские).</summary>
        public SheetLang Lang { get { return lang; } }

        /// <summary>Название листа в самой таблице.</summary>
        public string RealName(SheetEntry entry)
        {
            string name;
            return realNames.TryGetValue(entry, out name) ? name : lang.SheetName(entry.Name);
        }

        public static string A1Sheet(string name)
        {
            return "'" + name.Replace("'", "''") + "'";
        }

        public static GoogleBook Load(string spreadsheetId)
        {
            GoogleBook b = new GoogleBook(spreadsheetId);
            b.Read();
            return b;
        }

        /// <summary>Вся таблица — в память. Второй раз — после сбоя записи, когда неясно, что в таблице теперь.</summary>
        public void Read()
        {
            inSync = false;
            pending.Clear();
            columns.Clear();
            entries.Clear();
            realNames.Clear();
            properties.Clear();
            bands = new Bands();
            creatorApp = "";
            // только простые пути через точку: их понимает и маска полей Sheets API, и параметр fields
            Dictionary<string, object> meta = GoogleSheets.Get(id,
                "properties.title,properties.locale,spreadsheetUrl,sheets.properties.sheetId,sheets.properties.title,"
                + "sheets.properties.sheetType,sheets.properties.gridProperties.columnCount,sheets.bandedRanges.range,"
                + "developerMetadata.metadataId,developerMetadata.metadataKey,developerMetadata.metadataValue");
            title = J.Str(J.Obj(J.Get(meta, "properties")), "title");
            locale = J.Str(J.Obj(J.Get(meta, "properties")), "locale");
            url = J.Str(meta, "spreadsheetUrl");
            string metaLang = null;
            if (url.Length == 0)
            {
                url = "https://docs.google.com/spreadsheets/d/" + id + "/edit";
            }
            foreach (object o in J.Arr(J.Get(meta, "developerMetadata")))
            {
                Dictionary<string, object> m = J.Obj(o);
                string key = J.Str(m, "metadataKey");
                if (key.StartsWith(PropertyPrefix, StringComparison.Ordinal))
                {
                    // повтор запроса после ошибки Google мог создать свойство дважды: всегда берём одно и то же, последнее
                    string name = key.Substring(PropertyPrefix.Length);
                    KeyValuePair<long, string> other;
                    if (!properties.TryGetValue(name, out other) || J.Long(m, "metadataId") > other.Key)
                    {
                        properties[name] = new KeyValuePair<long, string>(J.Long(m, "metadataId"), J.Str(m, "metadataValue"));
                    }
                }
                else if (key == SheetBuilder.MetadataKey)
                {
                    try
                    {
                        Dictionary<string, object> mark = Json.Parse(J.Str(m, "metadataValue")) as Dictionary<string, object>;
                        creatorApp = J.Str(mark, "app");
                        if (J.Get(mark, "lang") != null)
                        {
                            metaLang = J.Str(mark, "lang");
                        }
                    }
                    catch (Exception)
                    {
                    }
                }
            }
            foreach (object o in J.Arr(J.Get(meta, "sheets")))
            {
                Dictionary<string, object> p = J.Obj(J.Get(J.Obj(o), "properties"));
                string type = J.Str(p, "sheetType");
                if (type.Length > 0 && type != "GRID")
                {
                    continue;
                }
                SheetEntry e = new SheetEntry();
                e.Name = J.Str(p, "title");
                e.SheetId = J.Long(p, "sheetId");
                e.GridColumns = (int)J.Long(J.Obj(J.Get(p, "gridProperties")), "columnCount");
                entries.Add(e);
                foreach (object band in J.Arr(J.Get(J.Obj(o), "bandedRanges")))
                {
                    bands.Add(e.SheetId, J.Obj(J.Get(J.Obj(band), "range")));
                }
            }
            if (entries.Count == 0)
            {
                lang = SheetLang.Detect(metaLang, new string[0]);
                inSync = true;
                return;
            }
            List<string> ranges = entries.Select(e => A1Sheet(e.Name)).ToList();
            List<object> values = GoogleSheets.BatchGetValues(id, ranges, "UNFORMATTED_VALUE");
            List<object> formulas = GoogleSheets.BatchGetValues(id, ranges, "FORMULA");
            for (int i = 0; i < entries.Count; i++)
            {
                List<object> rows = i < values.Count ? J.Arr(J.Get(J.Obj(values[i]), "values")) : new List<object>();
                List<object> frows = i < formulas.Count ? J.Arr(J.Get(J.Obj(formulas[i]), "values")) : new List<object>();
                Fill(entries[i], rows, frows);
            }
            lang = SheetLang.Detect(metaLang, entries.Select(e => e.Name));
            if (!lang.IsRussian)
            {
                // внутри программы таблица «русская»: названия листов, заголовки и значения списков
                foreach (SheetEntry e in entries)
                {
                    realNames[e] = e.Name;
                    e.Name = lang.SheetNameToRu(e.Name);
                    lang.ToRussian(e);
                }
            }
            inSync = true;
        }

        static void Fill(SheetEntry e, List<object> rows, List<object> frows)
        {
            int width = 0;
            foreach (object r in rows)
            {
                width = Math.Max(width, J.Arr(r).Count);
            }
            foreach (object r in rows)
            {
                List<object> src = J.Arr(r);
                object[] row = new object[width];
                for (int c = 0; c < width; c++)
                {
                    object v = c < src.Count ? src[c] : null;
                    row[c] = v ?? "";
                }
                e.Data.Add(row);
            }
            for (int r = 0; r < frows.Count && r < e.Data.Count; r++)
            {
                List<object> src = J.Arr(frows[r]);
                for (int c = 0; c < src.Count && c < width; c++)
                {
                    string f = src[c] as string;
                    if (f == null || !f.StartsWith("=", StringComparison.Ordinal))
                    {
                        continue;
                    }
                    // текст «=…» (введённый с апострофом) — не формула: значение то же самое
                    string v = e.Data[r][c] as string;
                    if (v != null && v == f)
                    {
                        continue;
                    }
                    e.Formulas.Add(SheetLogic.Key(r, c));
                }
            }
        }

        public void Set(SheetEntry entry, int r, int c, object value)
        {
            entry.Data[r][c] = value;
            pending.Add(new CellRun.Cell(entry, r, c));
        }

        public void Flush()
        {
            if (columns.Count > 0)
            {
                bool was = inSync;
                List<object> req = new List<object>(columns);
                columns.Clear();
                Send(req);
                inSync = was;
            }
            if (pending.Count == 0)
            {
                return;
            }
            List<object> data = new List<object>();
            foreach (CellRun run in CellRun.Group(pending))
            {
                string col = SheetBuilder.ColumnName(run.Col);
                string range = A1Sheet(RealName(run.Entry)) + "!" + col + (run.Row + 1).ToString(CultureInfo.InvariantCulture)
                    + ":" + col + (run.Row + run.Rows).ToString(CultureInfo.InvariantCulture);
                List<object> rows = new List<object>();
                for (int i = 0; i < run.Rows; i++)
                {
                    rows.Add(new List<object> { lang.ValueOut(run.Entry.Data[run.Row + i][run.Col]) });
                }
                Dictionary<string, object> d = new Dictionary<string, object>();
                d["range"] = range;
                d["majorDimension"] = "ROWS";
                d["values"] = rows;
                data.Add(d);
            }
            pending.Clear();
            inSync = false;
            GoogleSheets.BatchUpdateValues(id, data);
            inSync = true;
            WriteCalls++;
        }

        /// <summary>
        /// Пакет правок вида. Пока ответа нет, копия в памяти под вопросом (Reusable); после Apply она под вопросом и с ответом —
        /// правит её вызывающий.
        /// </summary>
        public Dictionary<string, object> Send(List<object> requests)
        {
            Bands after;
            List<object> req = bands.Fit(requests, out after);
            inSync = false;
            Dictionary<string, object> resp = GoogleSheets.BatchUpdate(id, req);
            bands = after;
            WriteCalls++;
            return resp;
        }

        /// <summary>
        /// Новая колонка: в копии — сразу, в таблице — вместе с ячейками (Flush). Раньше она тянула за собой уже разобранные убийства
        /// того же пакета, и после обрыва связи программа считала их второй раз.
        /// </summary>
        public void AppendColumn(SheetEntry entry, List<object> values, bool hidden)
        {
            int col = entry.Data.Count > 0 ? entry.Data[0].Length : 0;
            int grid = entry.GridColumns > 0 ? entry.GridColumns : col;
            List<object> req = SheetBuilder.AppendColumnRequests((int)entry.SheetId, col, grid, values, hidden);
            lang.Outgoing(req);
            columns.AddRange(req);
            if (col >= grid)
            {
                entry.GridColumns = col + 1;
            }
            BookEdit.AppendColumn(entry, values);
        }

        public void DeleteRows(Dictionary<SheetEntry, List<int>> rows)
        {
            Flush();
            List<object> req = new List<object>();
            foreach (KeyValuePair<SheetEntry, List<int>> kv in rows)
            {
                if (kv.Value.Where(r => r >= 1).Distinct().Count() >= kv.Key.Data.Count - 1)
                {
                    // собран последний маунт листа, а пустые строки внизу игрок убрал: все строки под закреплённой шапкой Google
                    // удалить не даёт и отказал бы всему пакету — собранное не уходило бы ни с одного листа
                    req.Add(SheetBuilder.O("appendDimension", SheetBuilder.O("sheetId", kv.Key.SheetId, "dimension", "ROWS", "length", 1)));
                }
                req.AddRange(BookEdit.DeleteRequests(kv.Key, kv.Value));
            }
            if (req.Count == 0)
            {
                return;
            }
            Send(req);
            inSync = true;
            foreach (KeyValuePair<SheetEntry, List<int>> kv in rows)
            {
                BookEdit.DeleteRows(kv.Key, kv.Value);
            }
        }

        public void Apply(List<object> requests, string propertyKey, string propertyValue)
        {
            Flush();
            List<object> req = new List<object>(requests);
            lang.Outgoing(req);
            SheetBuilder.LocalizeFormulas(req, locale);
            if (propertyKey != null)
            {
                req.Add(PropertyRequest(propertyKey, propertyValue));
            }
            if (req.Count == 0)
            {
                return;
            }
            Dictionary<string, object> resp = Send(req);
            if (propertyKey != null)
            {
                RememberProperty(propertyKey, propertyValue, resp);
            }
        }

        Dictionary<string, object> PropertyRequest(string key, string value)
        {
            KeyValuePair<long, string> old;
            if (properties.TryGetValue(key, out old) && old.Key > 0)
            {
                return SheetBuilder.O("updateDeveloperMetadata", SheetBuilder.O(
                    "dataFilters", new List<object> { SheetBuilder.O("developerMetadataLookup", SheetBuilder.O("metadataId", old.Key)) },
                    "developerMetadata", SheetBuilder.O("metadataValue", value),
                    "fields", "metadataValue"));
            }
            return SheetBuilder.O("createDeveloperMetadata", SheetBuilder.O("developerMetadata", SheetBuilder.O(
                "metadataKey", PropertyPrefix + key,
                "metadataValue", value,
                "location", SheetBuilder.O("spreadsheet", true),
                "visibility", "DOCUMENT")));
        }

        void RememberProperty(string key, string value, Dictionary<string, object> resp)
        {
            KeyValuePair<long, string> old;
            properties.TryGetValue(key, out old);
            long newId = old.Key;
            foreach (object o in J.Arr(J.Get(resp, "replies")))
            {
                Dictionary<string, object> created = J.Obj(J.Get(J.Obj(o), "createDeveloperMetadata"));
                if (created != null)
                {
                    Dictionary<string, object> m = J.Obj(J.Get(created, "developerMetadata"));
                    if (J.Str(m, "metadataKey") == PropertyPrefix + key)
                    {
                        newId = J.Long(m, "metadataId");
                    }
                }
            }
            properties[key] = new KeyValuePair<long, string>(newId, value);
        }

        /// <summary>Все служебные значения (перенос на этот компьютер).</summary>
        public IEnumerable<KeyValuePair<string, string>> AllProperties
        {
            get { return properties.Select(p => new KeyValuePair<string, string>(p.Key, p.Value.Value)); }
        }

        public string GetProperty(string key)
        {
            KeyValuePair<long, string> v;
            return properties.TryGetValue(key, out v) ? v.Value : null;
        }

        public void SetProperty(string key, string value)
        {
            bool was = inSync;
            inSync = false;   // без ответа неясно, появилось ли свойство в таблице
            Dictionary<string, object> resp = GoogleSheets.BatchUpdate(id, new List<object> { PropertyRequest(key, value) });
            RememberProperty(key, value, resp);
            inSync = was;
        }
    }
}
