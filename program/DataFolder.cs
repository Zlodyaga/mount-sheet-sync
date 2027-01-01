// Папка данных по выбору игрока: настройки, список «на этом компьютере», копии, журнал. Обычная папка —
// %APPDATA%\MountSheetSync; в ней же лежит указатель data-folder.txt с путём выбранной. Ключ --data главнее указателя.

using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;

namespace MountSheetSync
{
    static class DataFolder
    {
        public const string PointerName = "data-folder.txt";
        const string UnfinishedName = "data-folder.unfinished";

        public static string DefaultDir
        {
            get
            {
#if TESTS
                // сборка для тестов не трогает настоящую папку пользователя
                string test = Environment.GetEnvironmentVariable("MSS_DEFAULT_DATA");
                if (!string.IsNullOrEmpty(test))
                {
                    return Path.GetFullPath(test);
                }
#endif
                return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "MountSheetSync");
            }
        }

        public static string PointerFile
        {
            get { return Path.Combine(DefaultDir, PointerName); }
        }

        /// <summary>Папка из указателя; null — указателя нет или папка пропала (тогда работаем в обычной).</summary>
        public static string Chosen()
        {
            try
            {
                if (!File.Exists(PointerFile))
                {
                    return null;
                }
                string dir = File.ReadAllText(PointerFile, FileUtil.Utf8NoBom).Trim();
                return dir.Length > 0 && Directory.Exists(dir) ? Path.GetFullPath(dir) : null;
            }
            catch (Exception)
            {
                return null;
            }
        }

        static bool Same(string a, string b)
        {
            return string.Equals(Path.GetFullPath(a).TrimEnd('\\', '/'), Path.GetFullPath(b).TrimEnd('\\', '/'), StringComparison.OrdinalIgnoreCase);
        }

        /// <summary>В папке уже есть данные программы (тогда их берём как есть, ничего не копируя). Начатая и сорвавшаяся копия — ещё не данные.</summary>
        public static bool HasData(string dir)
        {
            return !File.Exists(Path.Combine(dir, UnfinishedName))
                && (File.Exists(Path.Combine(dir, "settings.json")) || File.Exists(Path.Combine(dir, "local-data.json")));
        }

        /// <summary>
        /// Перейти в другую папку: файлы нынешней копируются туда (если там ещё нет данных программы), прежние остаются
        /// на месте. Возвращает false, если это та же папка. Действует со следующего запуска.
        /// </summary>
        public static bool Move(string from, string to)
        {
            to = Path.GetFullPath(to);
            if (Same(from, to))
            {
                return false;
            }
            Directory.CreateDirectory(to);
            if (!HasData(to))
            {
                string unfinished = Path.Combine(to, UnfinishedName);
                File.WriteAllText(unfinished, "");   // копирование сорвётся посередине — в следующий раз начнём его заново, а не примем часть за целое
                Copy(from, to);
                File.Delete(unfinished);
            }
            Directory.CreateDirectory(DefaultDir);
            if (Same(to, DefaultDir))
            {
                File.Delete(PointerFile);
            }
            else
            {
                File.WriteAllText(PointerFile, to, FileUtil.Utf8NoBom);
            }
            return true;
        }

        // Файлы программы — по точным именам и только с теми добавками, которые она сама и ставит: игрок мог выбрать папку, где лежит
        // и своё, в том числе похожее, — «local-data-budget.xlsx», «settings.json.old».
        static readonly Regex OurNames = new Regex(
            @"^((settings|state|stats)\.json(\.tmp)?|google-token\.dat(\.tmp)?|data-folder\.(txt|unfinished)|sync\.log(\.old)?"
            + @"|local-data\.json(\.tmp|\.bak|\.damaged)?|local-data\.before-import\.json"
            + @"|sent-ids(-local|-google-[a-z0-9_-]+)?\.txt(\.tmp|\.replay|\.before-import|\.sending(\.tmp)?)?)$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        static readonly Regex CopyNames = new Regex(
            @"^(local-data-\d{4}-\d\d-\d\d|before-restore)\.json$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        const string Backups = "backups";

        static string[] Ours(string dir, Regex names)
        {
            return !Directory.Exists(dir) ? new string[0] : Directory.GetFiles(dir).Where(f => names.IsMatch(Path.GetFileName(f))).ToArray();
        }

        static bool Inside(string dir, string parent)
        {
            return Path.GetFullPath(dir).StartsWith(Path.GetFullPath(parent).TrimEnd('\\', '/') + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase);
        }

        static void DeleteOurs(string dir)
        {
            foreach (string file in Ours(dir, OurNames).Concat(Ours(Path.Combine(dir, Backups), CopyNames)))
            {
                try
                {
                    File.Delete(file);
                }
                catch (Exception swallowed)
                {
                    Log.Quiet("DataFolder.Remove", swallowed);
                }
            }
            DeleteIfEmpty(Path.Combine(dir, Backups));
            DeleteIfEmpty(dir);
        }

        static void Copy(string from, string to)
        {
            foreach (string file in Ours(from, OurNames))
            {
                string name = Path.GetFileName(file);
                if (name != PointerName && name != UnfinishedName)
                {
                    File.Copy(file, Path.Combine(to, name), true);
                }
            }
            string[] copies = Ours(Path.Combine(from, Backups), CopyNames);
            if (copies.Length > 0)
            {
                Directory.CreateDirectory(Path.Combine(to, Backups));
            }
            foreach (string file in copies)
            {
                File.Copy(file, Path.Combine(Path.Combine(to, Backups), Path.GetFileName(file)), true);
            }
        }

        /// <summary>
        /// Удаление программы вместе с данными. Выбранная игроком папка — его: уходят только файлы программы, сама папка — если опустела.
        /// Обычная папка — программы, она удаляется целиком; данные по ключу --data её не касаются.
        /// </summary>
        public static void Remove(string dir)
        {
            if (!Same(dir, DefaultDir))
            {
                string chosen = Chosen();
                DeleteOurs(dir);
                if (chosen == null || !Same(chosen, dir))
                {
                    return;
                }
                if (Directory.Exists(dir) && Inside(dir, DefaultDir))
                {
                    DeleteOurs(DefaultDir);   // выбранная папка внутри обычной, и в ней осталось чужое
                    return;
                }
            }
            if (Directory.Exists(DefaultDir))
            {
                Directory.Delete(DefaultDir, true);
            }
        }

        static void DeleteIfEmpty(string dir)
        {
            if (Directory.Exists(dir) && !Directory.EnumerateFileSystemEntries(dir).Any())
            {
                Directory.Delete(dir);
            }
        }
    }
}
