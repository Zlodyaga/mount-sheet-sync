// Test host: GameData.Read on SavedVariables files given as arguments; prints JSON. With --records prints legacy ParseRecords,
// with --chance n:p … the program's chance texts (SheetLogic.ChancePercent in SheetAttempts.cs),
// with --send <sent-ids.txt> <SavedVariables>… the send list and SheetData's seen ids (MSS-02).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

namespace MountSheetSync
{
    static class GameHost
    {
        static int Main(string[] args)
        {
            Tr.Use(Environment.GetEnvironmentVariable("MSS_HOST_LANG") ?? "ru");   // tests expect Russian texts by default
            AppPaths.Init(Path.Combine(Path.GetTempPath(), "mss-gamehost"));
            Log.Init(AppPaths.LogFile, false);
            Dictionary<string, object> outp = new Dictionary<string, object>();
            if (args.Length > 0 && args[0] == "--records")
            {
                outp["records"] = SavedVariables.ParseRecords(SavedVariables.ReadShared(args[1])).Select(r => (object)r.Keys.OrderBy(k => k).ToList<object>()).ToList();
            }
            else if (args.Length > 0 && args[0] == "--chance")
            {
                // «n:p» … → SheetLogic.ChancePercent (MSS-01); культура — инвариантная (десятичная точка)
                System.Threading.Thread.CurrentThread.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
                outp["chance"] = args.Skip(1).Select(a => (object)SheetLogic.ChancePercent(
                    double.Parse(a.Split(':')[0], System.Globalization.CultureInfo.InvariantCulture),
                    double.Parse(a.Split(':')[1], System.Globalization.CultureInfo.InvariantCulture))).ToList();
            }
            else if (args.Length > 2 && args[0] == "--send")
            {
                // MSS-02: --send <sent-ids.txt> <SavedVariables> → ids, что ушли бы в таблицу, и seen для SheetData.lua
                SyncEngine engine = new SyncEngine(new Settings(), new SentLedger(args[1]));
                string[] svs = args.Skip(2).ToArray();
                outp["send"] = engine.GetSendList(engine.ReadAllRecords(svs)).Select(r => (object)J.Str(r, "id")).ToList();
                Dictionary<string, object> seen = engine.SeenIds(svs);   // null — не все файлы прочитаны (MSS-03)
                outp["seen"] = seen == null ? null : seen.Keys.OrderBy(k => k, StringComparer.Ordinal).Cast<object>().ToList();
            }
            else if (args.Length > 0 && args[0] == "--lua")
            {
                outp["lua"] = LuaData.Parse(File.ReadAllBytes(args[1]));
            }
            else
            {
                GameSnapshot g = GameData.Read(args);
                outp["chars"] = g.Characters.Select(c => (object)new Dictionary<string, object> {
                    { "name", c.Name }, { "realm", c.Realm }, { "class", c.Class }, { "level", (double)c.Level }, { "seen", (double)c.Seen }, { "fromKills", c.FromKills },
                    { "statsAt", (double)c.StatsAt },
                    { "stats", c.Stats.ToDictionary(kv => kv.Key.ToString(), kv => (object)(double)kv.Value) } }).ToList();
                outp["mounts"] = g.CollectedMounts.Cast<object>().ToList();
                outp["drops"] = g.Drops.Select(d => (object)new Dictionary<string, object> {
                    { "id", (double)d.Id }, { "name", d.Name }, { "from", d.From }, { "got", d.Collected } }).ToList();
                outp["all"] = g.Mounts.Select(d => (object)new Dictionary<string, object> {
                    { "id", (double)d.Id }, { "name", d.Name }, { "from", d.From }, { "type", (double)d.Type }, { "got", d.Collected } }).ToList();
                outp["ids"] = g.CollectedIds.OrderBy(x => x).Select(x => (object)(double)x).ToList();
                outp["updated"] = (double)g.CollectionUpdated;
                outp["journal"] = (double)g.JournalSize;
                outp["problems"] = g.Problems.Cast<object>().ToList();
            }
            byte[] bytes = new UTF8Encoding(false).GetBytes(Json.Write(outp, false));
            Stream stdout = Console.OpenStandardOutput();
            stdout.Write(bytes, 0, bytes.Length);
            return 0;
        }
    }
}
