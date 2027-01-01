using System;
using System.Collections.Generic;
using System.Text;

namespace MountSheetSync
{
    static class CatalogHost
    {
        static void Main(string[] args)
        {
            Tr.Use("ru");
            Console.OutputEncoding = new UTF8Encoding(false);
            GameSnapshot game = new GameSnapshot();
            game.Characters.Add(new GameCharacter { Name = "Example", Realm = "Realm" });
            foreach (long id in Catalog.Embedded().Upcoming)
            {
                game.Mounts.Add(new GameDrop { Id = id });   // the addon has these rows too, they wait there (ns.InGame)
            }
            LocalBook book = LocalBook.Create(args[0], Program.PlanFor(game, "Catalog", "ru"));
            if (args.Length == 6)
            {
                if (!SheetLogic.SetAttemptsFor(book, args[1], args[2], 168, 12)) throw new Exception(args[1]);
                SheetLogic.ProcessKill(book, SheetBuilder.O("id", "off", "kind", "plan", "char", "Example",
                    "mount", args[1], "boss", args[2], "diff", args[3], "list", "raid", "farm", false), "test", new List<object>());
                SheetLogic.ProcessKill(book, SheetBuilder.O("id", "got", "kind", "mount", "char", "Example",
                    "boss", args[4], "mount", args[4], "mountID", 473.0), "test", new List<object>());
                SheetLogic.ProcessKill(book, SheetBuilder.O("id", "reward", "kind", "mount", "char", "Example",
                    "boss", args[5], "mount", args[5], "mountID", 307.0), "test", new List<object>());
                book.Flush();
                book = LocalBook.Load(args[0]);
            }
            var status = SheetLogic.Status(book);
            var index = MountIndex.For(Catalog.Embedded());
            foreach (var value in J.Arr(status["mounts"]))
            {
                var row = J.Obj(value);
                string kind = J.Str(row, "kind");
                if (kind == "raid" || kind == "dungeon")
                {
                    kind += "s";
                }
                var ids = index.StatisticsOf(kind, J.Long(row, "id"));
                if (ids.Count > 0)
                {
                    row["stats"] = ids.ConvertAll<object>(id => (double)id);
                }
            }
            Console.Write(SheetData.Build(status));
        }
    }
}
