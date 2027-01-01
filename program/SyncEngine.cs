using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;

namespace MountSheetSync
{
    class SyncException : Exception
    {
        public SyncException(string message) : base(message)
        {
        }
    }

    /// <summary>Скрипт в таблице старше 1.4: нет списка «Осталось» и отметок «Собрано?».</summary>
    sealed class OldScriptException : SyncException
    {
        public OldScriptException()
            : base(Tr._("скрипт в таблице старой версии — вставьте Code.gs из архива заново и опубликуйте новую версию (раздел «Своя таблица со скриптом» в README)"))
        {
        }
    }

    /// <summary>Запросы к веб-приложению Google Apps Script (Code.gs).</summary>
    static class SheetClient
    {
        const int TimeoutMs = 90000;

        public static Dictionary<string, object> Call(string url, Dictionary<string, object> payload)
        {
            byte[] body = FileUtil.Utf8NoBom.GetBytes(Json.Write(payload, false));
            HttpWebRequest request;
            try
            {
                request = (HttpWebRequest)WebRequest.Create(url);
            }
            catch (Exception ex)
            {
                throw new SyncException(Tr.F("неверный адрес веб-приложения ({0})", ex.Message));
            }
            request.Method = "POST";
            request.ContentType = "application/json; charset=utf-8";
            request.Accept = "application/json";
            request.UserAgent = "MountSheetSync/" + Program.Version;
            // Google отвечает на POST переадресацией (302) на страницу с результатом — она загружается сама.
            request.AllowAutoRedirect = true;
            request.MaximumAutomaticRedirections = 10;
            request.AutomaticDecompression = DecompressionMethods.GZip | DecompressionMethods.Deflate;
            request.Timeout = TimeoutMs;
            request.ReadWriteTimeout = TimeoutMs;
            request.ContentLength = body.Length;

            string text;
            try
            {
                using (Stream stream = request.GetRequestStream())
                {
                    stream.Write(body, 0, body.Length);
                }
                using (HttpWebResponse response = (HttpWebResponse)request.GetResponse())
                {
                    text = ReadText(response);
                }
            }
            catch (WebException ex)
            {
                HttpWebResponse response = ex.Response as HttpWebResponse;
                if (response != null)
                {
                    int code = (int)response.StatusCode;
                    response.Close();
                    if (code == 404)
                    {
                        throw new SyncException(Tr._("адрес не найден (404). Проверьте адрес веб-приложения в настройках."));
                    }
                    if (code == 401 || code == 403)
                    {
                        throw new SyncException(Tr.F("нет доступа ({0}). В развертывании нужно «У кого есть доступ: Все».", code));
                    }
                }
                throw new SyncException(Tr.F("нет связи с таблицей: {0}", ex.Message));
            }
            catch (IOException ex)
            {
                throw new SyncException(Tr.F("нет связи с таблицей: {0}", ex.Message));
            }
            catch (ProtocolViolationException ex)
            {
                throw new SyncException(Tr.F("нет связи с таблицей: {0}", ex.Message));
            }

            Dictionary<string, object> resp = null;
            if (text.StartsWith("{", StringComparison.Ordinal))
            {
                try
                {
                    resp = Json.Parse(text) as Dictionary<string, object>;
                }
                catch (FormatException)
                {
                    resp = null;
                }
                catch (OverflowException)
                {
                    resp = null;
                }
            }
            if (resp == null || !resp.ContainsKey("ok"))
            {
                throw new SyncException(Tr._("Google вернул страницу вместо ответа скрипта. Проверьте развертывание: тип «Веб-приложение», доступ «Все»."));
            }
            if (!J.Truthy(resp, "ok"))
            {
                throw new SyncException(Tr.F("таблица ответила ошибкой: {0}", J.Str(resp, "error")));
            }
            return resp;
        }

        static string ReadText(HttpWebResponse response)
        {
            using (Stream stream = response.GetResponseStream())
            using (MemoryStream ms = new MemoryStream())
            {
                stream.CopyTo(ms);
                // Ответ скрипта всегда в UTF-8 — не полагаемся на заголовки.
                string text = FileUtil.Utf8NoBom.GetString(ms.ToArray());
                return text.TrimStart((char)0xFEFF, ' ', '\r', '\n', '\t');
            }
        }
    }

    sealed class PingInfo
    {
        public string Spreadsheet = "";
        public string Url = "";
        public List<string> Found = new List<string>();
        public List<string> Missing = new List<string>();
    }

    sealed class SyncSummary
    {
        public bool NothingToSend;
        /// <summary>Данные на компьютере: новые персонажи, которых программа добавила сама.</summary>
        public List<string> AddedCharacters = new List<string>();
        public int SentRecords;
        /// <summary>«Не фармлю» из игры: «Имя: что».</summary>
        public List<string> Planned = new List<string>();
        public int MarkedCells;
        public List<string> Marked = new List<string>();
        public int Already;
        public int WrongDifficulty;
        public int NotFound;
        public int Stale;
        public List<string> Warnings = new List<string>();
        public string ResetMessage;
        public string ResetBy;
        /// <summary>Новые маунты, у которых «Собрано?» стало «Да».</summary>
        public List<string> Collected = new List<string>();
        /// <summary>Новые маунты, которых нет в колонке «Маунт».</summary>
        public List<string> MountsNotFound = new List<string>();
    }

    /// <summary>
    /// Что и как отправлять в таблицу. Перенос логики MountSheetSync.ps1 1.2:
    /// записи всех WoW-аккаунтов, без повторов, по времени; «Сброс недели» — первым,
    /// а за ним заново все убийства той же недели.
    /// </summary>
    sealed class SyncEngine
    {
        public const int BatchSize = 40;

        readonly SentLedger sent;
        public Settings Settings;

        public SyncEngine(Settings settings, SentLedger sent)
        {
            Settings = settings;
            this.sent = sent;
        }

        // Один проход цикла — одна загрузка таблицы: отправка, сверка и список берут её из памяти.
        bool sessionOpen;
        ISheetService session;
        Settings sessionFor;

        public void BeginSession()
        {
            sessionOpen = true;
            session = null;
        }

        public void EndSession()
        {
            sessionOpen = false;
            session = null;
        }

        ISheetService Service()
        {
            if (sessionOpen && session != null && sessionFor == Settings)
            {
                return session;
            }
            ISheetService made = Settings.CreateService();
            BookSheetService own = made as BookSheetService;
            if (own != null)
            {
                own.KeepBook = sessionOpen;
                own.BeforeWrite = RememberSending;
            }
            if (sessionOpen)
            {
                session = made;
                sessionFor = Settings;
            }
            return made;
        }

        /// <summary>Данные, которые ведёт программа (Settings.HasOwnBook), в рамках этого прохода.</summary>
        public BookSheetService BookService()
        {
            return (BookSheetService)Service();
        }

        static string Id(Dictionary<string, object> r)
        {
            return J.Str(r, "id");
        }

        static bool IsReset(Dictionary<string, object> r)
        {
            return J.Str(r, "kind") == "reset";
        }

        static bool IsMount(Dictionary<string, object> r)
        {
            return J.Str(r, "kind") == "mount";
        }

        public bool IsSent(Dictionary<string, object> r)
        {
            return sent.Contains(Id(r));
        }

        /// <summary>MSS-02 (2.10.4): запись старше срока памяти SentLedger. Её номер программа могла уже забыть: старый
        /// файл SavedVariables иначе ушёл бы в таблицу второй раз и удвоил попытки.</summary>
        static bool TooOld(Dictionary<string, object> r, long now)
        {
            long t = J.Long(r, "time");
            return t > 0 && t < now - SentLedger.KeepDays * 86400L;
        }

        /// <summary>
        /// MSS-02 (2.10.4): номера записей из файлов игры, которые программа уже обработала (есть в SentLedger этой
        /// таблицы), — в SheetData.lua как seen. Аддон чистит журнал по сроку (3 недели, 400) только у них; остальные
        /// держит, пока программа их не заберёт.
        /// С 2.10.5 — все номера реестра, а не только те, что ещё есть в файлах (MSS-03): аддон 3.0.15 прибавляет к числу
        /// из таблицы всё, чего нет в seen, и файл, прочитанный посреди записи игрой или недоступный, дал бы неполный seen
        /// и двойной счёт.
        /// Отправленные раньше чем 60 дней назад — если запись ещё есть в файлах игры. Записи старше срока памяти (TooOld)
        /// — тоже: программа их уже не отправит, а номера могла забыть — без этого аддон после долгого перерыва назвал бы
        /// засчитанные убийства потерянными.
        /// </summary>
        public Dictionary<string, object> SeenIds(IEnumerable<string> files)
        {
            Dictionary<string, object> seen = new Dictionary<string, object>(StringComparer.Ordinal);
            long now = Epoch.Now;
            // все отправленные — из реестра, а не из прочитанных файлов: файл, прочитанный посреди записи игрой, дал бы
            // неполный seen, и аддон посчитал бы его отправленные записи второй раз (ревью Codex, MSS-03)
            foreach (string id in sent.RecentIds)
            {
                seen[id] = true;
            }
            // из файлов — давно отправленные и слишком старые; недоступный файл их не даст, и только (аддон удалил бы такие записи как потерянные)
            foreach (Dictionary<string, object> r in ReadAllRecords(files))
            {
                string id = Id(r);
                if (id.Length > 0 && (sent.Contains(id) || TooOld(r, now)))
                {
                    seen[id] = true;
                }
            }
            return seen;
        }

        public List<Dictionary<string, object>> ReadRecords(string file)
        {
            return SavedVariables.ParseRecords(SavedVariables.ReadShared(file));
        }

        /// <summary>Файлы, которые последний ReadAllRecords прочитать не смог (заняты другой программой).</summary>
        public readonly HashSet<string> Unread = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        readonly HashSet<string> unreadSaid = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

        public List<Dictionary<string, object>> ReadAllRecords(IEnumerable<string> files)
        {
            Unread.Clear();
            HashSet<string> seen = new HashSet<string>(StringComparer.Ordinal);
            List<Dictionary<string, object>> list = new List<Dictionary<string, object>>();
            foreach (string f in files)
            {
                List<Dictionary<string, object>> records;
                try
                {
                    string text = SavedVariables.ReadShared(f);
                    if (SavedVariables.Unfinished(f, text))
                    {
                        throw new IOException(Tr._("игра ещё записывает этот файл"));
                    }
                    records = SavedVariables.ParseRecords(text);
                    unreadSaid.Remove(f);
                }
                catch (Exception ex)
                {
                    if (!(ex is IOException) && !(ex is UnauthorizedAccessException))
                    {
                        throw;
                    }
                    Unread.Add(f);
                    if (unreadSaid.Add(f))   // занятый файл пробуем снова на каждом проходе — в журнал один раз
                    {
                        Log.Write(Tr.L("Не удалось прочитать {0}: {1}", f, ex.Message));
                    }
                    continue;
                }
                foreach (Dictionary<string, object> r in records)
                {
                    if (seen.Add(Id(r)))
                    {
                        list.Add(r);
                    }
                }
            }
            // OrderBy сохраняет порядок записей с одинаковым временем
            return list.OrderBy(r => J.Long(r, "time")).ToList();
        }

        Dictionary<string, object> Request(string action)
        {
            Dictionary<string, object> payload = new Dictionary<string, object>();
            payload["secret"] = Settings.Secret;
            payload["action"] = action;
            return payload;
        }

        public PingInfo Ping(IList<string> files)
        {
            List<object> chars = new List<object>();
            HashSet<string> seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (Dictionary<string, object> r in ReadAllRecords(files))
            {
                string name = J.Str(r, "char");
                if (seen.Add(name))
                {
                    Dictionary<string, object> c = new Dictionary<string, object>();
                    c["char"] = name;
                    c["realm"] = J.Str(r, "realm");
                    chars.Add(c);
                }
            }
            Dictionary<string, object> payload = Request("ping");
            payload["chars"] = chars;
            Dictionary<string, object> resp = Service().Call(payload);

            PingInfo info = new PingInfo();
            info.Spreadsheet = J.Str(resp, "spreadsheet");
            info.Url = J.Str(resp, "url");
            Log.Write(Tr.L("Таблица «{0}» — связь есть.", info.Spreadsheet));
            List<string> names = new List<string>();
            foreach (object o in J.Arr(J.Get(resp, "characters")))
            {
                string name = J.Str(J.Obj(o), "name");
                if (name.Length > 0)
                {
                    names.Add(name);
                }
            }
            // состав персонажей и листов — в журнал, только когда он изменился с прошлой проверки связи (2.10.1): за три недели
            // у пользователя это было 300 одинаковых строк из 1800
            List<string> roster = new List<string>();
            if (names.Count > 0)
            {
                roster.Add(Tr.L("Персонажи в таблице: {0}", string.Join(", ", names)));
            }
            foreach (object o in J.Arr(J.Get(resp, "checked")))
            {
                Dictionary<string, object> c = J.Obj(o);
                string who = J.Str(c, "char");
                if (J.Truthy(c, "found"))
                {
                    List<string> sheets = new List<string>();
                    foreach (object sheet in J.Arr(J.Get(c, "sheets")))
                    {
                        sheets.Add(Convert.ToString(sheet, CultureInfo.InvariantCulture));
                    }
                    roster.Add(Tr.L("  {0} — листы: {1}", who, string.Join(", ", sheets)));
                    info.Found.Add(who);
                }
                else
                {
                    roster.Add(Tr.L("  {0} ({1}) — в таблице нет его листов, отметки для него сохраняться не будут",
                        who, J.Str(c, "realm")));
                    info.Missing.Add(who);
                }
            }
            string rosterText = string.Join("\n", roster.ToArray());
            if (rosterText != lastRoster)
            {
                lastRoster = rosterText;
                foreach (string line in roster)
                {
                    Log.Write(line);
                }
            }
            return info;
        }

        static string lastRoster;   // что о персонажах и листах уже записано в журнал за этот запуск

        /// <summary>Список «Осталось на этой неделе» для аддона (Code.gs 1.4+).</summary>
        public Dictionary<string, object> FetchStatus()
        {
            Dictionary<string, object> payload = Request("status");
            payload["client"] = "exe-" + Program.Version;
            Dictionary<string, object> resp = Service().Call(payload);
            if (!(J.Get(resp, "chars") is List<object>))
            {
                throw new OldScriptException();
            }
            return resp;
        }

        /// <summary>
        /// Что отправить. Обычно — новые записи по порядку. Если среди них есть «Сброс недели»,
        /// то сначала последний сброс, а за ним заново все убийства той же недели
        /// (и уже отправленные), чтобы сброс не стёр отметки этой недели.
        /// </summary>
        public List<Dictionary<string, object>> GetSendList(List<Dictionary<string, object>> records)
        {
            return GetSendList(records, new HashSet<string>());
        }

        /// <summary>
        /// replay — персонажи, у которых листы созданы заново (убрали и вернули): их уже отправленные записи этой недели
        /// уходят ещё раз, как после сброса недели — «Да» снова, попытка не считается.
        /// </summary>
        public List<Dictionary<string, object>> GetSendList(List<Dictionary<string, object>> records, HashSet<string> replay)
        {
            long nowSec = Epoch.Now;
            records = records.Where(r => !TooOld(r, nowSec)).ToList();
            List<Dictionary<string, object>> pending = records.Where(r => !sent.Contains(Id(r))).ToList();
            List<Dictionary<string, object>> resets = pending.Where(r => IsReset(r)).ToList();
            if (resets.Count == 0)
            {
                if (replay.Count > 0)
                {
                    long now = Epoch.Now;
                    foreach (Dictionary<string, object> r in records)
                    {
                        if (!IsReset(r) && sent.Contains(Id(r)) && J.Long(r, "weekEnd") > now
                            && replay.Contains(SheetLogic.Norm(SheetLogic.StripNote(J.Str(r, "char")))))
                        {
                            Dictionary<string, object> again = new Dictionary<string, object>(r);
                            again["again"] = true;
                            pending.Add(again);
                        }
                    }
                }
                return pending;
            }
            Dictionary<string, object> reset = resets[resets.Count - 1];
            List<Dictionary<string, object>> list = new List<Dictionary<string, object>>();
            list.Add(reset);
            bool hasWeek = reset.ContainsKey("weekEnd");
            long week = J.Long(reset, "weekEnd");
            foreach (Dictionary<string, object> r in records)
            {
                if (IsReset(r))
                {
                    continue;
                }
                bool isNew = !sent.Contains(Id(r));
                // и неделя, которая ещё идёт: персонажи другого региона (США и Европа сбрасываются в разные дни)
                bool sameWeek = r.ContainsKey("weekEnd") && (hasWeek && J.Long(r, "weekEnd") == week || J.Long(r, "weekEnd") > nowSec);
                if (isNew)
                {
                    list.Add(r);
                }
                else if (sameWeek)
                {
                    // уже отправлено: снова ставим «Да», но попыткой второй раз не считаем
                    Dictionary<string, object> again = new Dictionary<string, object>(r);
                    again["again"] = true;
                    list.Add(again);
                }
            }
            return list;
        }

        /// <summary>
        /// «Сброс недели» от самой программы, если на этой неделе его ещё не было: новая неделя игры началась, а отметки
        /// в таблице прошлые. Номер записи — по неделе, так что с этого компьютера она уходит один раз; другой компьютер
        /// с той же таблицей увидит resetAt. null — сбрасывать не нужно.
        /// </summary>
        public Dictionary<string, object> WeekResetRecord(Dictionary<string, object> status, List<Dictionary<string, object>> records, DateTime utcNow)
        {
            long weekEnd = SheetData.WeekWithoutReset(status, records, utcNow);
            if (weekEnd <= 0)
            {
                return null;
            }
            string id = "R-auto-" + weekEnd.ToString(CultureInfo.InvariantCulture);
            if (sent.Contains(id))
            {
                return null;
            }
            Dictionary<string, object> reset = new Dictionary<string, object>();
            reset["id"] = id;
            reset["kind"] = "reset";
            reset["boss"] = "Сброс недели";
            reset["char"] = "Mount Sheet Sync";
            reset["time"] = (double)Epoch.Now;
            reset["weekEnd"] = (double)weekEnd;
            return reset;
        }

        /// <summary>
        /// Запись убийств и список отправленного — одно целое: перенос данных (Program.ImportToLocal, ExportToGoogle) ждёт, пока
        /// проход закончится, иначе скопировал бы таблицу и список из разных моментов — убийство потерялось бы или посчиталось дважды.
        /// Брать до LocalBook.Exclusive, не после.
        /// </summary>
        public static readonly object Gate = new object();

        public SyncSummary SyncAll(IList<string> files, Dictionary<string, object> extra = null)
        {
            lock (Gate)
            {
                try
                {
                    sent.Refresh();
                }
                catch (IOException ex)
                {
                    throw new SyncException(ex.Message);   // список отправленного занят: без него убийства ушли бы второй раз
                }
                return SyncOnce(files, extra);
            }
        }

        /// <summary>extra — запись от самой программы (автоматический «Сброс недели»), её нет в файлах игры.</summary>
        SyncSummary SyncOnce(IList<string> files, Dictionary<string, object> extra)
        {
            SyncSummary sum = new SyncSummary();
            if (Settings.IsLocal && Settings.HasOwnBook)
            {
                sum.AddedCharacters = AddNewCharacters(files);
            }
            List<Dictionary<string, object>> records = ReadAllRecords(files);
            if (extra != null)
            {
                records.Add(extra);
            }
            FinishSending(records, sum);
            HashSet<string> replay = ReadReplay(Settings);
            foreach (string name in sum.AddedCharacters)
            {
                replay.Add(SheetLogic.Norm(name));
            }
            if (Unread.Count > 0 && replay.Count > 0)
            {
                // записи этих персонажей могут быть в занятом файле: просьба ждёт, пока прочитаются все
                AskReplay(Settings, sum.AddedCharacters);
                replay.Clear();
            }
            List<Dictionary<string, object>> pending = GetSendList(records, replay);
            if (Unread.Count > 0 && pending.Count > 0 && IsReset(pending[0]))
            {
                // сброс снимает отметки всех персонажей, а убийства этой недели из непрочитанного файла заново не отметить
                throw new SyncException(Tr._("файл аддона занят другой программой — сброс недели подождёт"));
            }
            if (Settings.UsesScript)
            {
                // «Не фармлю» из игры — только для таблицы программы; скрипт Code.gs принял бы её за убийство
                List<Dictionary<string, object>> plans = pending.Where(r => J.Str(r, "kind") == "plan" || J.Str(r, "kind") == "attempts").ToList();
                if (plans.Count > 0)
                {
                    long at = Epoch.Now;
                    foreach (Dictionary<string, object> r in plans)
                    {
                        sent.Mark(Id(r), at);
                    }
                    sent.Save();
                    pending.RemoveAll(r => J.Str(r, "kind") == "plan" || J.Str(r, "kind") == "attempts");
                    Log.Write(Tr.L("«Не фармлю» из игры ({0}) в таблицу со скриптом не отправляется — снимите галочку «Фармлю» в самой таблице.", plans.Count));
                }
            }
            if (pending.Count == 0)
            {
                DropReplay();
                sum.NothingToSend = true;
                return sum;
            }
            // сброс и повторные отметки — одним запросом
            int size = IsReset(pending[0]) ? pending.Count : BatchSize;
            for (int i = 0; i < pending.Count; i += size)
            {
                List<Dictionary<string, object>> batch = pending.GetRange(i, Math.Min(size, pending.Count - i));
                Dictionary<string, object> payload = Request("kills");
                payload["client"] = "exe-" + Program.Version;
                payload["kills"] = batch;
                Accept(J.Arr(J.Get(Service().Call(payload), "results")), records, sum);
                sum.SentRecords += batch.Count;
            }
            DropReplay();
            // более ранние «Сбросы недели» перекрыты последним
            long t = Epoch.Now;
            foreach (Dictionary<string, object> r in records)
            {
                if (IsReset(r) && !sent.Contains(Id(r)))
                {
                    sent.Mark(Id(r), t);
                }
            }
            sent.Save();
            return sum;
        }

        /// <summary>Таблица приняла записи: сообщить о них, запомнить номера.</summary>
        void Accept(List<object> results, List<Dictionary<string, object>> records, SyncSummary sum)
        {
            Report(results, sum, new HashSet<string>(records.Where(r => IsMount(r)).Select(r => Id(r)), StringComparer.Ordinal), Settings.IsLocal);
            long now = Epoch.Now;
            foreach (object o in results)
            {
                string id = J.Str(J.Obj(o), "id");
                if (id.Length > 0)
                {
                    sent.Mark(id, now);
                }
            }
            sent.Save();
            ForgetSending();
        }

        // Между записью в таблицу и списком отправленного программа может не дождаться ответа: связь оборвалась, компьютер выключился.
        // Повтор тех же убийств прибавил бы попытки второй раз, поэтому до записи ответ таблицы ложится в файл рядом со списком, а
        // следующий проход сначала смотрит, есть ли эти попытки в таблице (SheetLogic.Recall). Без попыток повтор ничего не меняет.
        void RememberSending(List<object> results)
        {
            string file = sent.SendingFile;
            if (file == null)
            {
                return;
            }
            if (!results.Any(o => J.Arr(J.Get(J.Obj(o), "attempts")).Count > 0))
            {
                ForgetSending();
                return;
            }
            try
            {
                FileUtil.WriteAtomic(file, Json.Write(results, false));
            }
            catch (IOException ex)
            {
                throw new SyncException(ex.Message);   // диск полон: и список отправленного не сохранился бы
            }
        }

        void FinishSending(List<Dictionary<string, object>> records, SyncSummary sum)
        {
            string file = sent.SendingFile;
            BookSheetService own = Service() as BookSheetService;
            if (file == null || own == null || !File.Exists(file))
            {
                return;
            }
            List<object> results;
            try
            {
                results = J.Arr(Json.Parse(File.ReadAllText(file, Encoding.UTF8)));
            }
            catch (IOException ex)
            {
                throw new SyncException(ex.Message);   // занят: без него те же убийства могли бы посчитаться дважды
            }
            catch (FormatException)
            {
                results = new List<object>();
            }
            if (results.Any(o => !sent.Contains(J.Str(J.Obj(o), "id"))))
            {
                Dictionary<string, object> resp = own.Recall(results);
                if (resp != null)
                {
                    Log.Write(Tr.L("Прошлая отправка дошла до таблицы, хотя ответ не пришёл: второй раз эти убийства не считаю."));
                    Accept(J.Arr(J.Get(resp, "results")), records, sum);
                }
            }
            ForgetSending();
        }

        void ForgetSending()
        {
            try
            {
                if (sent.SendingFile != null)
                {
                    File.Delete(sent.SendingFile);
                }
            }
            catch (IOException ex)
            {
                Log.Quiet("SyncEngine: forget the last batch", ex);   // номера уже в списке: в следующий раз файл только удалится
            }
        }

        List<string> AddNewCharacters(IList<string> files)
        {
            GameSnapshot game;
            try
            {
                game = GameData.Read(files);
            }
            catch (Exception ex)
            {
                Log.Write(Tr.L("Не удалось прочитать персонажей из файлов аддона: {0}", ex.Message));
                return new List<string>();
            }
            return ((LocalSheetService)Service()).AddNewCharacters(game, Settings.AutoAddCharacters);
        }

        static string ReplayFile(Settings settings)
        {
            return AppPaths.SentFileFor(settings) + ".replay";
        }

        /// <summary>У этих персонажей листы созданы заново: при следующей отправке их записи этой недели отметятся снова.</summary>
        public static void AskReplay(Settings settings, IEnumerable<string> names)
        {
            List<string> list = names.Select(n => SheetLogic.StripNote(n).Trim()).Where(n => n.Length > 0).Distinct().ToList();
            if (list.Count == 0)
            {
                return;
            }
            try
            {
                File.AppendAllText(ReplayFile(settings), string.Join("\n", list.ToArray()) + "\n", Encoding.UTF8);
            }
            catch (IOException ex)
            {
                Log.Write(Tr.L("Не удалось запомнить персонажей для повторной отметки: {0}", ex.Message));
            }
        }

        static HashSet<string> ReadReplay(Settings settings)
        {
            HashSet<string> names = new HashSet<string>(StringComparer.Ordinal);
            try
            {
                string file = ReplayFile(settings);
                if (File.Exists(file))
                {
                    foreach (string line in File.ReadAllLines(file, Encoding.UTF8))
                    {
                        if (line.Trim().Length > 0)
                        {
                            names.Add(SheetLogic.Norm(line.Trim()));
                        }
                    }
                }
            }
            catch (IOException)
            {
            }
            return names;
        }

        void DropReplay()
        {
            if (Unread.Count == 0)
            {
                ClearReplay(Settings);
            }
        }

        static void ClearReplay(Settings settings)
        {
            try
            {
                File.Delete(ReplayFile(settings));
            }
            catch (IOException)
            {
            }
        }

        static void Report(List<object> results, SyncSummary sum, HashSet<string> mountIds, bool quietNoSheet)
        {
            List<string> notFound = new List<string>();
            HashSet<string> shown = new HashSet<string>(StringComparer.Ordinal);
            int stale = 0;
            foreach (object o in results)
            {
                Dictionary<string, object> r = J.Obj(o);
                if (r == null)
                {
                    continue;
                }
                string who = J.Str(r, "char");
                string boss = J.Str(r, "boss");
                string status = J.Str(r, "status");
                string message = J.Str(r, "message");
                if (mountIds.Contains(J.Str(r, "id")))
                {
                    ReportMount(r, who, boss, status, message, sum);
                    continue;
                }
                if (J.Str(r, "kind") == "attempts")
                {
                    if (status == "attempts" || status == "already")
                    {
                        Log.Write(Tr.L("[~] {0}: «{1}» — попыток теперь {2} (поправлено в игре)", who, boss, SheetLogic.Number(J.Get(r, "n"))));
                    }
                    else
                    {
                        Log.Write(Tr.L("[!] {0}: число попыток «{1}» не изменено — такой строки со счётчиком нет", who, boss));
                    }
                    continue;
                }
                if (J.Str(r, "kind") == "plan" && J.Truthy(r, "farm") && (status == "planned" || status == "already"))
                {
                    Log.Write(Tr.L("[+] {0}: снова фармит «{1}» — галочка «Фармлю» стоит", who, boss));
                    continue;
                }
                if (J.Str(r, "kind") == "plan")
                {
                    if (status == "planned" || status == "already")
                    {
                        int n = J.Arr(J.Get(r, "cells")).Count(c => J.Truthy(J.Obj(c), "changed"));
                        Log.Write(status == "planned"
                            ? Tr.L("[-] {0}: не фармит «{1}» — галочка «Фармлю» снята (строк: {2})", who, boss, n)
                            : Tr.L("[-] {0}: не фармит «{1}» — галочка «Фармлю» уже была снята", who, boss));
                        if (status == "planned")
                        {
                            sum.Planned.Add(who + ": " + boss);
                        }
                    }
                    else
                    {
                        Log.Write(Tr.L("[!] {0}: «не фармлю» {1} — {2}", who, boss, message));
                        sum.Warnings.Add(Tr.F("{0}: «не фармлю» {1} — {2}", who, boss, message));
                    }
                    continue;
                }
                foreach (object ao in J.Arr(J.Get(r, "attempts")))
                {
                    Dictionary<string, object> a = J.Obj(ao);
                    double n = SheetLogic.Number(J.Get(a, "n"));
                    double p = SheetLogic.Number(J.Get(a, "p"));
                    Log.Write(p > 0
                        ? Tr.L("[#] {0}: {1} — попытка {2}, шанс за все попытки {3}", who, J.Str(a, "mount"), n, SheetLogic.ChancePercent(n, p))
                        : Tr.L("[#] {0}: {1} — попытка {2}", who, J.Str(a, "mount"), n));
                }
                if (status == "marked")
                {
                    bool any = false;
                    foreach (object co in J.Arr(J.Get(r, "cells")))
                    {
                        Dictionary<string, object> c = J.Obj(co);
                        if (!J.Truthy(c, "changed"))
                        {
                            continue;
                        }
                        string mount = J.Str(c, "mount");
                        Log.Write(Tr.L("[+] {0}: {1} -> «Да»  ({2}, строка {3}{4})",
                            who, boss, J.Str(c, "sheet"), J.Str(c, "row"), mount.Length > 0 ? " — " + mount : ""));
                        sum.MarkedCells++;
                        any = true;
                    }
                    if (any)
                    {
                        sum.Marked.Add(who + ": " + boss);
                    }
                }
                else if (status == "reset")
                {
                    Log.Write(Tr.L("[*] Сброс недели (нажал {0}): {1}. Заново отмечаю убийства этой недели из журнала.",
                        who, message));
                    sum.ResetMessage = message;
                    sum.ResetBy = who;
                }
                else if (status == "already")
                {
                    Log.Write(Tr.L("[=] {0}: {1} — уже «Да»", who, boss));
                    sum.Already++;
                }
                else if (status == "stale")
                {
                    stale++;
                }
                else if (status == "not_found")
                {
                    notFound.Add(string.Format("{0} ({1})", boss, who));
                }
                else if (status == "wrong_difficulty")
                {
                    // маунт с этой сложности не падает — делать ничего не нужно
                    Log.Write(Tr.L("[~] {0}: {1} — {2}", who, boss, message));
                    sum.WrongDifficulty++;
                }
                else if (status == "no_sheet" && quietNoSheet)
                {
                    // данные на компьютере: листов нет только у того, кого человек убрал сам — это не ошибка, и напоминать незачем
                    Log.Write(Tr.L("[~] {0}: {1} — {2}", who, boss, message));
                }
                else if (shown.Add(status + "|" + message))
                {
                    Log.Write(Tr.L("[!] {0}: {1} — {2}", who, boss, message));
                    sum.Warnings.Add(Tr.F("{0}: {1} — {2}", who, boss, message));
                }
            }
            if (notFound.Count > 0)
            {
                Log.Write(Tr.L("[ ] Нет на листах персонажа, пропущено: {0}", string.Join(", ", notFound)));
            }
            if (stale > 0)
            {
                Log.Write(Tr.L("[ ] Убийства прошлой недели: попытки посчитаны, отметки недели им уже не нужны: {0}", stale));
            }
            sum.NotFound += notFound.Count;
            sum.Stale += stale;
        }

        /// <summary>Новый маунт: «Собрано?» в общих листах таблицы.</summary>
        static void ReportMount(Dictionary<string, object> r, string who, string mount, string status, string message, SyncSummary sum)
        {
            if (J.Str(r, "kind") != "mount")
            {
                // Code.gs до 1.4 не знает о маунтах и принял запись за убийство
                Log.Write(Tr.L("[!] {0}: маунт «{1}» — {2}", who, mount, new OldScriptException().Message));
                sum.Warnings.Add(Tr.F("маунт «{0}»: обновите Code.gs в таблице", mount));
                return;
            }
            if (status == "collected")
            {
                foreach (object co in J.Arr(J.Get(r, "cells")))
                {
                    Dictionary<string, object> c = J.Obj(co);
                    if (J.Truthy(c, "changed"))
                    {
                        Log.Write(Tr.L("[$] {0}: новый маунт «{1}» -> «Собрано?» = «Да»  ({2}, строка {3})",
                            who, mount, J.Str(c, "sheet"), J.Str(c, "row")));
                    }
                }
                if (!sum.Collected.Contains(mount))
                {
                    sum.Collected.Add(mount);
                }
            }
            else if (status == "already")
            {
                Log.Write(Tr.L("[=] {0}: маунт «{1}» — «Собрано?» уже «Да»", who, mount));
            }
            else
            {
                Log.Write(Tr.L("[?] {0}: {1}", who, message.Length > 0 ? message : Tr.F("маунт «{0}» не найден в таблице", mount)));
                if (!sum.MountsNotFound.Contains(mount))
                {
                    sum.MountsNotFound.Add(mount);
                }
            }
        }
    }
}
