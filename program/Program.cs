// Mount Sheet Sync — программа в трее Windows: следит за файлом сохранений аддона
// MountSheetSync и отправляет убитых боссов в Google-таблицу маунтов. С версии 2.0 программа
// сама создаёт таблицу и ведёт её через вход Google; таблица со скриптом Code.gs тоже работает.
//
// Сборка: build.cmd рядом с исходниками (компилятор C# уже есть в Windows, в .NET Framework 4.8).
//
// Параметры запуска (обычно не нужны):
//   --autostart   так программу запускает Windows (без окна настроек, с паузой на старте);
//   --once        один проход синхронизации и выход;
//   --test        только проверить связь с таблицей;
//   --google-login  войти через Google без окна настроек;
//   --create-sheet [название]  создать таблицу для всех персонажей из аддона;
//   --sheet-lang <ru|en|de|fr|es|pt>  язык новой таблицы (по умолчанию — язык игры, иначе язык программы);
//   --add-chars   добавить в таблицу персонажей, которых в ней ещё нет;
//   --sync-collection  сверить таблицу с коллекцией маунтов из игры;
//   --create-local [название]  создать данные на этом компьютере (без Google) и перейти на них;
//   --import-local [--yes]  перенести таблицу из Google на этот компьютер и перейти на копию (с --yes — поверх
//                   прежних данных, они остаются рядом: local-data.before-import.json);
//   --storage <local|google>  где вести данные: на этом компьютере или в таблице Google (данные должны уже быть);
//   --set-chars <файл.json>  персонажи таблицы как в файле: [{"name":"Эйра","raids":true,"dungeons":false,"world":true}, …];
//   --install     установить программу в %LOCALAPPDATA%\Programs\MountSheetSync (ярлык, «Установленные приложения»);
//   --uninstall [--yes]  удалить её (с --yes — без вопросов, настройки остаются);
//   --check-update  проверить, есть ли новая версия на GitHub;
//   --update      скачать и поставить новую версию (и аддон, если его ставили из архива), без перезапуска;
//   --data <папка>  хранить настройки и журнал в другой папке (вместо %APPDATA%\MountSheetSync).

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;

namespace MountSheetSync
{
    static class Program
    {
        public const string Version = "2.11.0";
        /// <summary>Пробная сборка: «alpha1», «beta2» (подставляет release.yml по тегу v2.8.0-alpha1); "" — обычная.</summary>
        public const string Prerelease = "";
        /// <summary>
        /// Аддон, которого хватает этой программе. Программа и аддон выходят отдельно: аддон старше — подсказка
        /// «обновите аддон» (меню и уведомление), а в Program.lua — это же число, и аддон напишет то же у себя.
        /// </summary>
        public const string MinAddon = "3.0.5";

        /// <summary>Версия с пометкой пробной сборки: «2.8.0-alpha1» или просто «2.8.0».</summary>
        public static string FullVersion
        {
            get
            {
                string pre = Prerelease;
#if TESTS
                pre = Environment.GetEnvironmentVariable("MSS_TEST_PRERELEASE") ?? pre;   // как сборка по тегу v…-alpha1
#endif
                return pre.Length > 0 ? Version + "-" + pre : Version;
            }
        }
        public const string Title = "Mount Sheet Sync";

        [STAThread]
        static int Main(string[] args)
        {
            Options opts = Options.Parse(args);
            try
            {
                AppPaths.Init(opts.DataDir);
            }
            catch (Exception ex)
            {
                Tr.Use("auto");
                MessageBox.Show(Tr.F("Не удалось создать папку для настроек: {0}", ex.Message), Title,
                    MessageBoxButtons.OK, MessageBoxIcon.Error);
                return 1;
            }
            bool console = opts.Once || opts.Test || opts.GoogleLogin || opts.CreateSheet || opts.AddChars || opts.SyncCollection
                || opts.CreateLocal || opts.ImportLocal || opts.ExportGoogle || opts.Storage != null || opts.DataFolder != null || opts.SetAttemptsFile != null || opts.Unknown != null
                || opts.SetCharsFile != null || opts.CheckUpdate || opts.Update || opts.Install || (opts.Uninstall && opts.Yes);
            Tr.Use(Settings.Load(AppPaths.SettingsFile).Language);
            Log.Init(AppPaths.LogFile, console);
            ConfigureNetwork();
            GoogleConfig.ApplyTestOverride();

            if (opts.Unknown != null)
            {
                Log.Write(Tr.L("Неизвестный параметр запуска: {0}. Программа не запущена.", opts.Unknown));
                return 2;
            }
            if (opts.Test)
            {
                return RunTest();
            }
            if (opts.GoogleLogin)
            {
                return RunGoogleLogin();
            }
            if (opts.CreateSheet)
            {
                return RunCreateSheet(opts.SheetTitle, opts.SheetLang);
            }
            if (opts.CreateLocal)
            {
                return RunCreateLocal(opts.SheetTitle, opts.SheetLang);
            }
            if (opts.ImportLocal)
            {
                return RunImportLocal(opts.Yes);
            }
            if (opts.ExportGoogle)
            {
                return RunExportGoogle();
            }
            if (opts.Storage != null)
            {
                return RunStorage(opts.Storage);
            }
            if (opts.DataFolder != null)
            {
                return RunDataFolder(opts.DataFolder);
            }
            if (opts.SetAttemptsFile != null)
            {
                return RunSetAttempts(opts.SetAttemptsFile);
            }
            if (opts.AddChars)
            {
                return RunAddChars();
            }
            if (opts.SyncCollection)
            {
                return RunSyncCollection();
            }
            if (opts.SetCharsFile != null)
            {
                return RunSetChars(opts.SetCharsFile);
            }
            if (opts.CheckUpdate || opts.Update)
            {
                return RunUpdate(opts.Update);
            }
            // Отдельные папки данных (для проверок) — отдельные экземпляры.
            string suffix = opts.DataDir == null ? "" : "." + ShortHash(AppPaths.DataDir);
            if (opts.Install)
            {
                try
                {
                    Installer.Install();
                    return 0;
                }
                catch (Exception ex)
                {
                    Log.Write(Tr.L("Установка не удалась: {0}", ex.Message));
                    return 1;
                }
            }
            if (opts.Uninstall)
            {
                return Installer.Uninstall(opts.Yes, suffix);
            }
            if (!opts.Once && !opts.Autostart && opts.WaitPid == 0 && !opts.WaitInstance && Installer.ShouldOffer())
            {
                // первый запуск из «Загрузок»: установиться и запуститься из своей папки
                Application.EnableVisualStyles();
                if (Installer.OfferAndInstall(suffix))
                {
                    return 0;
                }
            }
            if (opts.WaitPid > 0)
            {
                Updater.WaitFor(opts.WaitPid);   // перезапуск после обновления: прежний экземпляр ещё выходит
            }

            using (Mutex mutex = new Mutex(false, MutexName(suffix)))
            {
                bool owned;
                try
                {
                    // после установки: прежний экземпляр (из «Загрузок» или старая установленная копия) ещё выходит
                    owned = mutex.WaitOne(opts.WaitInstance ? 20000 : 0);
                }
                catch (AbandonedMutexException)
                {
                    owned = true;
                }
                if (!owned)
                {
                    if (opts.Once)
                    {
                        Log.Write(Tr.L("Синхронизация уже запущена (значок в трее) — второй экземпляр не нужен."));
                        return 2;
                    }
                    SingleInstance.SignalFirst(suffix);
                    return 2;
                }
                try
                {
                    return opts.Once ? RunOnce() : RunTray(opts.Autostart, suffix, opts.UpdatedFrom);
                }
                finally
                {
                    mutex.ReleaseMutex();
                }
            }
        }

        public static string MutexName(string suffix)
        {
            return "Local\\MountSheetSync.WoW" + suffix;
        }

        static int RunTray(bool autostart, string suffix, string updatedFrom)
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
            DateTime lastShown = DateTime.MinValue;
            Application.ThreadException += delegate(object sender, ThreadExceptionEventArgs e)
            {
                Log.Write(Tr.L("Ошибка: {0}", e.Exception));
                // кнопка, которая молча ничего не делает, хуже сообщения; но не чаще раза в полминуты
                if ((DateTime.Now - lastShown).TotalSeconds > 30)
                {
                    lastShown = DateTime.Now;
                    MessageBox.Show(Tr.F("Что-то пошло не так: {0}\n\nПодробности — в журнале работы (меню значка → «Журнал работы»). Программа продолжает работать.",
                        e.Exception.Message), Title, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                }
            };
            AppDomain.CurrentDomain.UnhandledException += delegate(object sender, UnhandledExceptionEventArgs e)
            {
                Log.Write(Tr.L("Необработанная ошибка: {0}", e.ExceptionObject));
            };
            using (TrayApp app = new TrayApp(autostart, suffix, updatedFrom))
            {
                Application.Run(app);
            }
            return 0;
        }

        static int RunUpdate(bool install)
        {
            UpdateInfo info;
            try
            {
                info = Updater.Check(Settings.Load(AppPaths.SettingsFile).TestVersions);
            }
            catch (SyncException ex)
            {
                Log.Write(Tr.L("Проверить обновления не получилось: {0}", ex.Message));
                return 1;
            }
            if (info == null)
            {
                Log.Write(Tr.L("Обновлений нет: {0} — последняя версия.", FullVersion));
                return 0;
            }
            Log.Write(Tr.L("Есть новая версия: {0} ({1}).", info.Version, info.PageUrl));
            if (!install)
            {
                return 0;
            }
            try
            {
                Settings settings = Settings.Load(AppPaths.SettingsFile);
                UpdateResult r = Updater.Install(info, WowLocator.FindRetailDirs(settings.WowPath), Log.Write);
                LogUpdate(info, r);
                return 0;
            }
            catch (SyncException ex)
            {
                Log.Write(Tr.L("Обновление не установлено: {0}", ex.Message));
                return 1;
            }
        }

        /// <summary>Что сделало обновление — в журнал.</summary>
        public static void LogUpdate(UpdateInfo info, UpdateResult r)
        {
            Log.Write(Tr.L("Программа обновлена до {0}: {1}", info.Version, r.ExePath));
            foreach (string d in r.AddonsUpdated)
            {
                Log.Write(Tr.L("Аддон обновлён: {0} (в игре — /reload).", d));
            }
            foreach (string d in r.AddonsLeft)
            {
                Log.Write(Tr.L("Аддон в {0} поставлен не из архива (CurseForge?) — его обновляет CurseForge.", d));
            }
        }

        static int RunOnce()
        {
            Settings settings = Settings.Load(AppPaths.SettingsFile);
            if (!settings.IsConfigured)
            {
                Log.Write(Tr.L("{0}: запустите программу без параметров и заполните настройки.", settings.MissingText));
                return 1;
            }
            SyncWorker worker = new SyncWorker(AppPaths.StateFile);
            worker.RunOnce(settings);
            return 0;
        }

        static int RunTest()
        {
            Settings settings = Settings.Load(AppPaths.SettingsFile);
            if (!settings.IsConfigured)
            {
                Log.Write(Tr.L("{0}: запустите программу без параметров и заполните настройки.", settings.MissingText));
                return 1;
            }
            SentLedger sent = new SentLedger(AppPaths.SentFileFor(settings));
            SyncEngine engine = new SyncEngine(settings, sent);
            var dirs = WowLocator.FindRetailDirs(settings.WowPath);
            foreach (string d in dirs)
            {
                Log.Write(Tr.L("Папка игры: {0}", d));
            }
            var files = WowLocator.GetAddonFiles(dirs);
            try
            {
                engine.Ping(files);
            }
            catch (SyncException ex)
            {
                Log.Write(Tr.L("Проверка связи не прошла: {0}", ex.Message));
                return 1;
            }
            if (dirs.Count == 0)
            {
                Log.Write(Tr.L("Не нашёл папку World of Warcraft — укажите её в настройках."));
            }
            else if (files.Count == 0)
            {
                Log.Write(Tr.L("Файл аддона пока не найден (он появится после первого выхода из игры с аддоном)."));
            }
            foreach (string f in files)
            {
                var records = engine.ReadRecords(f);
                int pending = 0;
                foreach (var r in records)
                {
                    if (!engine.IsSent(r))
                    {
                        pending++;
                    }
                }
                Log.Write(Tr.L("{0}: записей {1}, ещё не отправлено {2}", f, records.Count, pending));
            }
            return 0;
        }

        static int RunGoogleLogin()
        {
            try
            {
                GoogleToken token = GoogleAuth.SignIn(Browser.Open, CancellationToken.None, delegate(string text) { Log.Write(Tr.L("Вход в Google: {0}", text)); });
                GoogleSession.Set(token);
            }
            catch (SyncException ex)
            {
                Log.Write(Tr.L("Вход в Google не выполнен: {0}", ex.Message));
                return 1;
            }
            Settings settings = Settings.Load(AppPaths.SettingsFile);
            settings.Mode = Settings.ModeGoogle;
            settings.Save(AppPaths.SettingsFile);
            return 0;
        }

        /// <summary>Персонажи и коллекция из файлов аддона всех WoW-аккаунтов.</summary>
        public static GameSnapshot ReadGame(Settings settings)
        {
            return GameData.Read(WowLocator.GetAddonFiles(WowLocator.FindRetailDirs(settings.WowPath)));
        }

        static int RunCreateSheet(string title, string lang)
        {
            Settings settings = Settings.Load(AppPaths.SettingsFile);
            GameSnapshot game = ReadGame(settings);
            if (game.Characters.Count == 0)
            {
                Log.Write(Tr.L("Аддон пока не знает ни одного персонажа: зайдите в игру с аддоном Mount Sheet Sync и выйдите (или /reload)."));
                return 1;
            }
            BuildPlan plan = PlanFor(game, title, lang);
            try
            {
                CreatedSheet sheet = SheetCreator.Create(plan, Log.Write);
                UseNewSheet(settings, sheet);
                Log.Write(Tr.L("Готово: {0}", sheet.Url));
                return 0;
            }
            catch (Exception ex)
            {
                if (!(ex is SyncException) && !(ex is ArgumentException))
                {
                    throw;
                }
                Log.Write(Tr.L("Таблица не создана: {0}", ex.Message));
                return 1;
            }
        }

        /// <summary>Новые листы для всех персонажей из аддона.</summary>
        public static BuildPlan PlanFor(GameSnapshot game, string title, string lang)
        {
            BuildPlan plan = new BuildPlan();
            plan.Lang = string.IsNullOrWhiteSpace(lang) ? SheetLang.DefaultFor(game) : SheetLang.Get(lang);
            plan.Game = GameNames.From(game);
            plan.Title = string.IsNullOrWhiteSpace(title) ? plan.Lang.Title : title.Trim();
            foreach (GameCharacter c in game.Characters)
            {
                plan.Characters.Add(new BuildCharacter(c.Name, true, true));
            }
            plan.CollectedMounts = game.CollectedMounts;
            plan.CollectedIds = game.CollectedIds;
            plan.GameMounts = game.MountIds();
            plan.CollectionStamp = game.CollectionUpdated;
            return plan;
        }

        static int RunCreateLocal(string title, string lang)
        {
            Settings settings = Settings.Load(AppPaths.SettingsFile);
            string file = AppPaths.LocalBookFile;
            if (File.Exists(file))
            {
                Log.Write(Tr.L("Данные на этом компьютере уже есть: {0}. Чтобы не потерять их, ничего не заменяю.", file));
                return 1;
            }
            GameSnapshot game = ReadGame(settings);
            if (game.Characters.Count == 0)
            {
                Log.Write(Tr.L("Аддон пока не знает ни одного персонажа: зайдите в игру с аддоном Mount Sheet Sync и выйдите (или /reload)."));
                return 1;
            }
            try
            {
                LocalBook.Create(file, PlanFor(game, title, lang));
            }
            catch (Exception ex)
            {
                if (!(ex is SyncException) && !(ex is ArgumentException))
                {
                    throw;
                }
                Log.Write(Tr.L("Данные на этом компьютере не созданы: {0}", ex.Message));
                return 1;
            }
            settings.Mode = Settings.ModeLocal;
            settings.Save(AppPaths.SettingsFile);
            Log.Write(Tr.L("Данные программы созданы на этом компьютере: {0}", file));
            return 0;
        }

        /// <summary>Копия таблицы из Google; что уже отправлено в неё, второй раз не считается.</summary>
        static int RunImportLocal(bool replace)
        {
            Settings settings = Settings.Load(AppPaths.SettingsFile);
            string file = AppPaths.LocalBookFile;
            if (File.Exists(file) && !replace)
            {
                Log.Write(Tr.L("Данные на этом компьютере уже есть: {0}. Чтобы не потерять их, ничего не заменяю.", file));
                return 1;
            }
            if (settings.SpreadsheetId.Length == 0)
            {
                Log.Write(Tr.L("Таблица, созданная программой, не выбрана — переносить нечего."));
                return 1;
            }
            try
            {
                ImportToLocal(settings);
                settings.Save(AppPaths.SettingsFile);
            }
            catch (SyncException ex)
            {
                Log.Write(Tr.L("Перенести данные не получилось: {0}", ex.Message));
                return 1;
            }
            return 0;
        }

        /// <summary>Куда откладываются прежние данные, когда таблицу переносят поверх них.</summary>
        public static string BeforeImportFile
        {
            get { return Path.Combine(Path.GetDirectoryName(AppPaths.LocalBookFile), "local-data.before-import.json"); }
        }

        /// <summary>Копия таблицы settings.SpreadsheetId в файл на этом компьютере; settings переходит на неё. Настройки сохраняет вызывающий.</summary>
        public static void ImportToLocal(Settings settings)
        {
            string file = AppPaths.LocalBookFile;
            lock (SyncEngine.Gate)
            using (LocalBook.Exclusive(file))
            {
                GoogleBook book = GoogleBook.Load(settings.SpreadsheetId);
                GoogleSheetService.Upgrade(book);
                if (File.Exists(file))
                {
                    // поверх прежних данных: они остаются рядом, а убийства, отмеченные только в них, уйдут в копию заново
                    File.Copy(file, BeforeImportFile, true);
                    Log.Write(Tr.L("Прежние данные на этом компьютере сохранены: {0}", BeforeImportFile));
                }
                LocalBook.Import(file, book);
                settings.Mode = Settings.ModeGoogle;
                string sent = AppPaths.SentFileFor(settings);
                settings.Mode = Settings.ModeLocal;
                TakeSent(File.Exists(sent) ? File.ReadAllBytes(sent) : null, AppPaths.SentFileFor(settings), SendingOf(sent));
            }
            Log.Write(Tr.L("Данные перенесены из таблицы на этот компьютер: {0}", file));
        }

        /// <summary>
        /// Список отправленного переезжает вместе с данными. Нет его (таблицу вели не отсюда) — прежний список этих данных не
        /// годится: он от других отметок, и убийства, которых в новых данных нет, программа сочла бы отправленными.
        /// </summary>
        public static void TakeSent(byte[] sent, string target, byte[] sending = null)
        {
            // отправка, на которую не пришёл ответ, переезжает вместе со списком: в скопированных данных она видна так же (SyncEngine.FinishSending)
            if (sent != null && sending != null)
            {
                File.WriteAllBytes(target + SentLedger.SendingSuffix, sending);
            }
            else
            {
                File.Delete(target + SentLedger.SendingSuffix);
            }
            if (sent != null)
            {
                File.WriteAllBytes(target, sent);
            }
            else if (File.Exists(target))
            {
                File.Copy(target, target + ".before-import", true);
                File.Delete(target);
            }
        }

        static byte[] SendingOf(string sentFile)
        {
            string file = sentFile + SentLedger.SendingSuffix;
            return File.Exists(file) ? File.ReadAllBytes(file) : null;
        }

        static int RunExportGoogle()
        {
            Settings settings = Settings.Load(AppPaths.SettingsFile);
            try
            {
                CreatedSheet sheet = ExportToGoogle(settings, Log.Write);
                Log.Write(Tr.L("Готово: {0}", sheet.Url));
                return 0;
            }
            catch (Exception ex)
            {
                if (!(ex is SyncException) && !(ex is ArgumentException))
                {
                    throw;
                }
                Log.Write(Tr.L("Выгрузить данные в таблицу Google не получилось: {0}", ex.Message));
                return 1;
            }
        }

        /// <summary>
        /// Данные «на этом компьютере» → новая таблица Google: таблица создаётся по свежему каталогу для тех же
        /// персонажей, потом в неё переносятся отметки, «Фармлю», попытки и «Собрано?» (SheetLogic.CopyState).
        /// settings переходит на новую таблицу; файл на компьютере остаётся как был.
        /// </summary>
        public static CreatedSheet ExportToGoogle(Settings settings, Action<string> progress)
        {
            string file = AppPaths.LocalBookFile;
            if (!File.Exists(file))
            {
                throw new SyncException(Tr._("данных на этом компьютере нет — выгружать нечего"));
            }
            LocalBook local;
            byte[] sentLocal = null, sendingLocal = null;
            lock (SyncEngine.Gate)
            using (LocalBook.Exclusive(file))
            {
                local = LocalBook.Load(file);
                local.ReadOnly = true;   // CopyState обновляет вид прежних данных — только в памяти
                // список отправленного — этих данных (выгружают и из режима Google) и на тот же момент: убийство, записанное, пока таблица
                // создаётся, в неё уйдёт само
                string sentFile = AppPaths.LocalSentFile;
                sentLocal = File.Exists(sentFile) ? File.ReadAllBytes(sentFile) : null;
                sendingLocal = SendingOf(sentFile);
            }
            List<CharacterInTable> chars = SheetCreator.TableCharacters(local);
            if (chars.Count == 0)
            {
                throw new SyncException(Tr._("данных на этом компьютере нет — выгружать нечего"));
            }
            GameSnapshot game = ReadGame(settings);
            BuildPlan plan = PlanFor(game, local.Title, null);
            plan.Lang = local.Lang ?? plan.Lang;
            plan.Characters.Clear();
            foreach (CharacterInTable c in chars)
            {
                plan.Characters.Add(new BuildCharacter(c.Name, c.RaidSheet != null, c.DungeonSheet != null, c.WorldColumn >= 0));
            }
            CreatedSheet sheet = SheetCreator.Create(plan, progress);
            GoogleBook book = GoogleBook.Load(sheet.Id);
            int copied = SheetLogic.CopyState(local, book, chars.Select(c => c.Name));
            book.Flush();
            try
            {
                // отметки «Фармлю» перенесены — для аддона это прежняя таблица, а не новая пустая
                book.SetProperty(SheetLogic.BornProperty, local.GetProperty(SheetLogic.BornProperty) ?? "0");
            }
            catch (Exception swallowed)
            {
                Log.Quiet("ExportToGoogle: keep the date of the data", swallowed);
            }
            // что уже учтено в данных на компьютере, новой таблице заново не шлём (иначе попытки посчитаются дважды)
            // и список — раньше настроек: не записался — программа остаётся на прежних данных
            Settings next = settings.Clone();
            next.Mode = Settings.ModeGoogle;
            next.SpreadsheetId = sheet.Id;
            TakeSent(sentLocal, AppPaths.SentFileFor(next), sendingLocal);
            UseNewSheet(settings, sheet);
            progress(Tr.L("Данные с этого компьютера выгружены в таблицу «{0}»: перенесено ячеек — {1}. Файл на компьютере остался.", sheet.Title, copied));
            return sheet;
        }

        /// <summary>--data-folder &lt;папка&gt;: перенести данные программы в другую папку (то же, что «Папка данных…» в меню).</summary>
        static int RunDataFolder(string dir)
        {
            try
            {
                if (!DataFolder.Move(AppPaths.DataDir, dir))
                {
                    Log.Write(Tr.L("Данные уже в папке {0}.", AppPaths.DataDir));
                    return 0;
                }
            }
            catch (Exception ex)
            {
                Log.Write(Tr.L("Не удалось перенести данные: {0}", ex.Message));
                return 1;
            }
            Log.Write(Tr.L("Данные теперь в папке {0}; прежние файлы остались в {1}.", dir, AppPaths.DataDir));
            return 0;
        }

        /// <summary>
        /// --set-attempts &lt;файл.json&gt;: [{ "mount": "…", "boss": "…", "n": 12 }, …] — поставить число попыток, как окно
        /// «Попытки» (для проверок и для тех, кому удобнее файлом).
        /// </summary>
        static int RunSetAttempts(string file)
        {
            try
            {
                Settings settings = Settings.Load(AppPaths.SettingsFile);
                List<object> want = J.Arr(Json.Parse(File.ReadAllText(file, FileUtil.Utf8NoBom)));
                using (settings.ExclusiveBook())
                {
                    IStructuredBook book = settings.OpenBook();
                    List<AttemptRow> rows = AttemptsEdit.Rows(book);
                    List<AttemptRow> changed = new List<AttemptRow>();
                    foreach (object o in want)
                    {
                        Dictionary<string, object> w = J.Obj(o);
                        AttemptRow row = rows.FirstOrDefault(r => SheetLogic.Norm(r.Mount) == SheetLogic.Norm(J.Str(w, "mount"))
                            && (J.Str(w, "boss").Length == 0 || SheetLogic.Norm(r.Boss) == SheetLogic.Norm(J.Str(w, "boss"))));
                        if (row == null)
                        {
                            Log.Write(Tr.L("Попытки: маунта «{0}» со счётчиком нет.", J.Str(w, "mount")));
                            continue;
                        }
                        double n;
                        if (!SheetLogic.AttemptCount(J.Get(w, "n"), out n))
                        {
                            Log.Write(Tr.L("Попытки: у маунта «{0}» в файле нет числа n.", J.Str(w, "mount")));
                            continue;
                        }
                        row.N = Math.Max(0, Math.Floor(n));
                        changed.Add(row);
                    }
                    int written = AttemptsEdit.Save(book, changed);
                    book.Flush();
                    Log.Write(Tr.L("Попытки: изменено маунтов — {0}.", written));
                }
                return 0;
            }
            catch (Exception ex)
            {
                Log.Write(Tr.L("Попытки: {0}", ex.Message));
                return 1;
            }
        }

        static int RunStorage(string storage)
        {
            Settings settings = Settings.Load(AppPaths.SettingsFile);
            if (storage != Settings.ModeLocal && storage != Settings.ModeGoogle)
            {
                Log.Write(Tr.L("Неизвестное хранилище: {0} (нужно local или google).", storage));
                return 1;
            }
            settings.Mode = storage;
            if (!settings.HasOwnBook)
            {
                Log.Write(storage == Settings.ModeLocal
                    ? Tr.L("Данные на этом компьютере ещё не созданы: сначала --create-local или --import-local.")
                    : Tr.L("Таблица, созданная программой, не выбрана — сначала --create-sheet."));
                return 1;
            }
            settings.Save(AppPaths.SettingsFile);
            Log.Write(Tr.L("Теперь данные хранятся: {0}.", storage));
            return 0;
        }

        /// <summary>Новая таблица — основная (у неё свой список отправленного, так что журнал аддона уйдёт в неё весь).</summary>
        public static void UseNewSheet(Settings settings, CreatedSheet sheet)
        {
            settings.Mode = Settings.ModeGoogle;
            settings.SpreadsheetId = sheet.Id;
            settings.SpreadsheetTitle = sheet.Title;
            settings.SpreadsheetUrl = sheet.Url;
            settings.Save(AppPaths.SettingsFile);
        }

        static int RunAddChars()
        {
            Settings settings = Settings.Load(AppPaths.SettingsFile);
            if (!settings.HasOwnBook)
            {
                Log.Write(Tr.L("Таблица, созданная программой, не выбрана — сначала --create-sheet."));
                return 1;
            }
            GameSnapshot game = ReadGame(settings);
            List<BuildCharacter> chars = new List<BuildCharacter>();
            foreach (GameCharacter c in game.Characters)
            {
                chars.Add(new BuildCharacter(c.Name, true, true));
            }
            try
            {
                int n = SheetCreator.AddCharacters(settings, chars, Log.Write);
                Log.Write(n == 0 ? Tr.L("Все персонажи уже есть в таблице.") : Tr.L("Добавлено листов: {0}.", n));
                return 0;
            }
            catch (SyncException ex)
            {
                Log.Write(Tr.L("Персонажи не добавлены: {0}", ex.Message));
                return 1;
            }
        }

        static int RunSetChars(string file)
        {
            Settings settings = Settings.Load(AppPaths.SettingsFile);
            if (!settings.HasOwnBook)
            {
                Log.Write(Tr.L("Таблица, созданная программой, не выбрана — сначала --create-sheet."));
                return 1;
            }
            List<BuildCharacter> chars = new List<BuildCharacter>();
            try
            {
                foreach (object o in J.Arr(Json.Parse(File.ReadAllText(file, Encoding.UTF8))))
                {
                    Dictionary<string, object> c = J.Obj(o);
                    chars.Add(new BuildCharacter(J.Str(c, "name"), J.Truthy(c, "raids"), J.Truthy(c, "dungeons"), J.Truthy(c, "world")));
                }
            }
            catch (Exception ex)
            {
                Log.Write(Tr.L("Не читается {0}: {1}", file, ex.Message));
                return 1;
            }
            try
            {
                CharacterChanges ch = SheetCreator.UpdateCharacters(settings, chars, Log.Write);
                Log.Write(Tr.L("Персонажи: {0}.", ch.Summary()));
                return 0;
            }
            catch (SyncException ex)
            {
                Log.Write(Tr.L("Персонажи не изменены: {0}", ex.Message));
                return 1;
            }
        }

        static int RunSyncCollection()
        {
            Settings settings = Settings.Load(AppPaths.SettingsFile);
            if (!settings.HasOwnBook)
            {
                Log.Write(Tr.L("Таблица, созданная программой, не выбрана — сверять не с чем."));
                return 1;
            }
            GameSnapshot game = ReadGame(settings);
            if (game.CollectionUpdated <= 0)
            {
                Log.Write(Tr.L("Аддон ещё не прочитал коллекцию маунтов: зайдите в игру с аддоном и сделайте /reload."));
                return 1;
            }
            try
            {
                CollectionResult res = ((BookSheetService)settings.CreateService()).SyncCollection(game, true);
                Log.Write(Tr.L("Сверка с коллекцией: {0}.", res.Summary()));
                return 0;
            }
            catch (SyncException ex)
            {
                Log.Write(Tr.L("Сверить с коллекцией не получилось: {0}", ex.Message));
                return 1;
            }
        }

        static void ConfigureNetwork()
        {
            ServicePointManager.Expect100Continue = false;
            try
            {
                // В .NET Framework 4.8 по умолчанию протокол выбирает Windows (TLS 1.2/1.3).
                // Если кто-то задал версии явно — добавляем TLS 1.2. Он записан числом (3072),
                // чтобы исходники собирались и со старыми справочными сборками .NET 4.0.
                const SecurityProtocolType Tls12 = (SecurityProtocolType)3072;
                SecurityProtocolType current = ServicePointManager.SecurityProtocol;
                if (current != 0 && (current & Tls12) == 0)
                {
                    ServicePointManager.SecurityProtocol = current | Tls12;
                }
            }
            catch (NotSupportedException)
            {
            }
            try
            {
                IWebProxy proxy = WebRequest.DefaultWebProxy;
                if (proxy != null)
                {
                    proxy.Credentials = CredentialCache.DefaultCredentials;
                }
            }
            catch (Exception swallowed)
            {
                Log.Quiet("Program: proxy credentials", swallowed);
            }
        }

        static string ShortHash(string text)
        {
            using (SHA1 sha = SHA1.Create())
            {
                byte[] hash = sha.ComputeHash(Encoding.UTF8.GetBytes(text.ToLowerInvariant()));
                return BitConverter.ToString(hash, 0, 4).Replace("-", "");
            }
        }

        /// <summary>Запущено прямо из архива (Windows распаковала его во временную папку).</summary>
        public static bool RunningFromTemp
        {
            get
            {
                try
                {
                    string exe = Path.GetFullPath(Application.ExecutablePath);
                    string temp = Path.GetFullPath(Path.GetTempPath());
                    return exe.StartsWith(temp, StringComparison.OrdinalIgnoreCase);
                }
                catch (Exception)
                {
                    return false;
                }
            }
        }
    }

    sealed class Options
    {
        public bool Once;
        public bool Test;
        public bool Autostart;
        public bool GoogleLogin;
        public bool CreateSheet;
        public bool CreateLocal;
        public bool ImportLocal;
        public bool ExportGoogle;
        public string Storage;
        public string DataFolder;
        public string SetAttemptsFile;
        public string Unknown;
        public bool AddChars;
        public bool SyncCollection;
        public string SetCharsFile;
        public string SheetTitle;
        public string SheetLang;
        public string DataDir;
        public bool CheckUpdate;
        public bool Update;
        public int WaitPid;
        public string UpdatedFrom;
        public bool Install;
        public bool Uninstall;
        public bool Yes;
        public bool WaitInstance;

        public static Options Parse(string[] args)
        {
            Options o = new Options();
            for (int i = 0; i < args.Length; i++)
            {
                string a = args[i].Trim().TrimStart('-', '/').ToLowerInvariant();
                if (a == "once")
                {
                    o.Once = true;
                }
                else if (a == "test")
                {
                    o.Test = true;
                }
                else if (a == "autostart")
                {
                    o.Autostart = true;
                }
                else if (a == "google-login")
                {
                    o.GoogleLogin = true;
                }
                else if (a == "create-sheet")
                {
                    o.CreateSheet = true;
                    if (i + 1 < args.Length && !args[i + 1].StartsWith("-", StringComparison.Ordinal))
                    {
                        o.SheetTitle = args[++i];
                    }
                }
                else if (a == "create-local")
                {
                    o.CreateLocal = true;
                    if (i + 1 < args.Length && !args[i + 1].StartsWith("-", StringComparison.Ordinal))
                    {
                        o.SheetTitle = args[++i];
                    }
                }
                else if (a == "import-local")
                {
                    o.ImportLocal = true;
                }
                else if (a == "export-google")
                {
                    o.ExportGoogle = true;
                }
                else if (a == "storage" && i + 1 < args.Length)
                {
                    o.Storage = args[++i];
                }
                else if (a == "set-attempts" && i + 1 < args.Length)
                {
                    o.SetAttemptsFile = args[++i];
                }
                else if (a == "data-folder" && i + 1 < args.Length)
                {
                    o.DataFolder = Path.GetFullPath(args[++i]);
                }
                else if (a == "sheet-lang" && i + 1 < args.Length)
                {
                    o.SheetLang = args[++i];
                }
                else if (a == "add-chars")
                {
                    o.AddChars = true;
                }
                else if (a == "sync-collection")
                {
                    o.SyncCollection = true;
                }
                else if (a == "set-chars" && i + 1 < args.Length)
                {
                    o.SetCharsFile = Path.GetFullPath(args[++i]);
                }
                else if (a == "install")
                {
                    o.Install = true;
                }
                else if (a == "uninstall")
                {
                    o.Uninstall = true;
                }
                else if (a == "yes")
                {
                    o.Yes = true;
                }
                else if (a == "wait-instance")
                {
                    o.WaitInstance = true;
                }
                else if (a == "check-update")
                {
                    o.CheckUpdate = true;
                }
                else if (a == "update")
                {
                    o.Update = true;
                }
                else if (a == "wait-pid" && i + 1 < args.Length)
                {
                    int.TryParse(args[++i], System.Globalization.NumberStyles.Integer, System.Globalization.CultureInfo.InvariantCulture, out o.WaitPid);
                }
                else if (a == "updated-from" && i + 1 < args.Length)
                {
                    o.UpdatedFrom = args[++i];
                }
                else if (a == "data" && i + 1 < args.Length)
                {
                    o.DataDir = Path.GetFullPath(args[++i]);
                }
                else if (args[i].StartsWith("--", StringComparison.Ordinal) && o.Unknown == null)
                {
                    // незнакомый ключ — не повод открывать окно программы: так тест со старой сборкой показал окно
                    // настроек посреди игры (15.11.2026)
                    o.Unknown = args[i];
                }
            }
            return o;
        }
    }

    static class AppPaths
    {
        /// <summary>
        /// Что уже отправлено — отдельно для каждой таблицы: новая таблица получает всё из журнала аддона,
        /// а вернувшись к старой, программа не шлёт ей записи заново.
        /// </summary>
        public static string SentFileFor(Settings s)
        {
            if (s != null && s.IsLocal)
            {
                return LocalSentFile;
            }
            if (s == null || !s.UseGoogle || string.IsNullOrEmpty(s.SpreadsheetId))
            {
                return SentFile;
            }
            StringBuilder safe = new StringBuilder();
            foreach (char c in s.SpreadsheetId)
            {
                safe.Append(char.IsLetterOrDigit(c) || c == '-' || c == '_' ? c : '_');
            }
            return Path.Combine(DataDir, "sent-ids-google-" + safe + ".txt");
        }

        /// <summary>Что уже отмечено в данных «на этом компьютере».</summary>
        public static string LocalSentFile
        {
            get { return Path.Combine(DataDir, "sent-ids-local.txt"); }
        }

        /// <summary>Данные режима «на этом компьютере».</summary>
        public static string LocalBookFile
        {
            get { return Path.Combine(DataDir, "local-data.json"); }
        }

        public static string DataDir;
        /// <summary>Папка из --data (null — обычная); её передаёт и перезапуск после обновления.</summary>
        public static string CustomDataDir;
        public static string SettingsFile;
        public static string SentFile;
        public static string StateFile;
        public static string LogFile;

        public static void Init(string overrideDir)
        {
            CustomDataDir = overrideDir;
            // без --data: папка, которую выбрал игрок (DataFolder), иначе обычная
            DataDir = overrideDir ?? DataFolder.Chosen() ?? DataFolder.DefaultDir;
            Directory.CreateDirectory(DataDir);
            SettingsFile = Path.Combine(DataDir, "settings.json");
            SentFile = Path.Combine(DataDir, "sent-ids.txt");
            StateFile = Path.Combine(DataDir, "state.json");
            LogFile = Path.Combine(DataDir, "sync.log");
        }
    }

    /// <summary>Второй запуск не создаёт второй значок, а просит первый показаться.</summary>
    static class SingleInstance
    {
        static EventWaitHandle showEvent;

        static string EventName(string suffix)
        {
            return "Local\\MountSheetSync.Show" + suffix;
        }

        public static void SignalFirst(string suffix)
        {
            try
            {
                using (EventWaitHandle e = EventWaitHandle.OpenExisting(EventName(suffix)))
                {
                    e.Set();
                }
            }
            catch (Exception)
            {
                MessageBox.Show(Tr._("Mount Sheet Sync уже запущен — его значок в трее, возле часов."),
                    Program.Title, MessageBoxButtons.OK, MessageBoxIcon.Information);
            }
        }

        static string ExitEventName(string suffix)
        {
            return "Local\\MountSheetSync.Exit" + suffix;
        }

        static EventWaitHandle exitEvent;

        /// <summary>Попросить работающий экземпляр выйти (установка, удаление). false — он не запущен.</summary>
        public static bool RequestExit(string suffix)
        {
            try
            {
                using (EventWaitHandle e = EventWaitHandle.OpenExisting(ExitEventName(suffix)))
                {
                    e.Set();
                    return true;
                }
            }
            catch (Exception)
            {
                return false;
            }
        }

        public static void ListenExit(string suffix, Action onSignal)
        {
            try
            {
                exitEvent = new EventWaitHandle(false, EventResetMode.AutoReset, ExitEventName(suffix));
            }
            catch (Exception)
            {
                return;
            }
            Thread thread = new Thread(delegate()
            {
                exitEvent.WaitOne();
                onSignal();
            });
            thread.IsBackground = true;
            thread.Name = "MountSheetSync exit";
            thread.Start();
        }

        public static void Listen(string suffix, Action onSignal)
        {
            try
            {
                showEvent = new EventWaitHandle(false, EventResetMode.AutoReset, EventName(suffix));
            }
            catch (Exception)
            {
                return;
            }
            Thread thread = new Thread(delegate()
            {
                while (true)
                {
                    showEvent.WaitOne();
                    onSignal();
                }
            });
            thread.IsBackground = true;
            thread.Name = "MountSheetSync show";
            thread.Start();
        }
    }
}
