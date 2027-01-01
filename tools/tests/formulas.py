"""Does every formula of a spreadsheet point to the column it speaks of? Letters in a formula are easy to leave behind when a column is added:
from 2.9.0 on «Сводка» looked for the dungeon mounts no longer available in «Шанс за все попытки». Used by the e2e tests on ready tables."""
import re

MASTERS = ("Рейды", "Подземелья", "Мировые боссы", "Редкие монстры")


def letter(n):
    s = ""
    while n >= 0:
        s, n = chr(65 + n % 26) + s, n // 26 - 1
    return s


def wrong(book, characters):
    """Formulas with a wrong reference: (sheet, cell, formula, what it must point to). characters - their columns on «Мировые боссы»."""
    heads, out = {}, []
    for s in book["sheets"]:
        heads[s["title"]] = {v.get("stringValue"): letter(int(k.split(",")[1])) for k, v in s["cells"].items() if k.startswith("0,")}
    for s in book["sheets"]:
        title, head = s["title"], heads[s["title"]]
        for k, v in s["cells"].items():
            f = v.get("formulaValue")
            if not f:
                continue
            r, c = k.split(",")
            if "#REF" in f:
                want = "a cell that is there"
            elif title in MASTERS and letter(int(c)) == head.get("Шанс за все попытки"):
                want = [head["Попыток"] + str(int(r) + 1)] * 2
                want = None if re.findall(r"[A-Z]+\d+", f) == want else want
            elif title == "Мировые боссы":      # «Осталось попыток»: the mounts, the collected ones, every character
                want = [head["Маунт"], head["Собрано?"]] + sorted((head[n] for n in characters if n in head), key=lambda x: (len(x), x))
                want = None if re.findall(r"([A-Z]+)2:", f) == want else want
            else:                               # «Сводка» and «Осталось попыток» of the raids: columns of other sheets
                names = {(q, col): {x: n for n, x in heads.get(q, {}).items()}.get(col) for q, col in re.findall(r"'([^']+)'!([A-Z]+)\d*:", f)}
                want = {q: n for (q, col), n in names.items() if n not in ("Собрано?", "Маунт", "Статус", "Пытался на этой неделе?", "Фармлю")} or None
            if want:
                out.append((title, k, f[:200], want))
    return out
