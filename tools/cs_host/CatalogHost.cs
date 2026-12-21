using System;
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
            LocalBook book = LocalBook.Create(args[0], Program.PlanFor(game, "Catalog", "ru"));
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
