"""T07. Проверяем реальные записи движка и привязку листов."""
import json
import os
from pathlib import Path
import subprocess

host = Path(__file__).resolve().parents[1] / "cs_host" / "EngineHost.exe"
cmd = ([] if os.name == "nt" else ["mono"]) + [str(host)]
short = "Рейды Мирна"
full = short + "-Гордунни"
rows = [["Пытался на этой неделе?", "Дополнение", "Рейд", "Маунт", "Босс", "Сложность", "Собран", "Фармлю"],
        ["Нет", "SL", "Замок", "Конь", "Страж", "Mythic", "Нет", True]]


def run(names, **body):
    job = dict(workbook=dict(sheets=[dict(name=n, values=rows) for n in names]), body=json.dumps(body))
    return json.loads(subprocess.check_output(cmd, input=json.dumps(job).encode()))


if __name__ == "__main__":
    for names, realm, expected in [([short, full], "Гордунни", full), ([full, short], "Гордунни", full),
                                   ([full, short], "Азурегос", short), ([short], "Гордунни", short)]:
        who = dict(char="Мирна", realm=realm)
        for event in [dict(kind="raid", difficultyID=16), dict(kind="plan", scope="row", farm=False,
                                                              list="raid", mount="Конь", diff="Mythic", place="Замок")]:
            kill = dict(who, id="T07", time=1, boss="Страж", **event)
            result = run(names, action="kills", client="exe-test", kills=[kill])
            assert [w["sheet"] for w in result["writes"]] == [expected], result
        checked = run(names, action="ping", chars=[who])["reply"]["checked"]
        assert checked[0]["sheets"] == [expected], checked
    print("T07 OK")
