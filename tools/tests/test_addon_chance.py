"""MSS-01 (3.0.14): the chance over all attempts never rounds into a false 0 % or 100 %. ns.FormatChance on the edges,
in Russian (comma) and English (point), bad input as «-», ns.FormatDropChance keeps nil for an unknown chance.

    python3 test_addon_chance.py
"""
from addon_env import start

env = start()
L, g, ns, check = env.L, env.g, env.ns, env.check

NAN = float("nan")
RU = [
    (0, 0.01, "0%"), (0, 1, "0%"), (1, 0, "0%"),
    (1, 0.0001, "<0,1%"), (1, 0.001, "0,1%"), (1, 0.01, "1%"),
    (50, 0.01, "39,5%"), (100, 0.01, "63,4%"),
    (1, 0.9896, "98,96%"), (1, 0.9894, "98,9%"), (2, 0.9, "99%"),
    (527, 0.01, "99,5%"), (528, 0.01, "99,5%"), (2, 0.99, "99,99%"),
    (1, 0.99996, ">99,99%"), (1000, 0.01, ">99,99%"), (10000, 0.01, ">99,99%"),
    (1, 1, "100%"), (5, 1, "100%"),
    (1, 1.01, "-"), (1, -0.1, "-"), (1.5, 0.01, "-"), (-1, 0.01, "-"), (1, NAN, "-"), (NAN, 0.01, "-"), (None, 0.01, "-"),
]
got = [(n, p, ns.FormatChance(n, p)) for n, p, _ in RU]
bad = [(n, p, want, have) for (n, p, want), (_, _, have) in zip(RU, got) if want != have]
check("ruRU: edges are «<0,1%» / «>99,99%», never a rounded 0 % or 100 %; tenths, hundredths from 99 %; bad input «-»",
      not bad, bad)

ns.SetLanguage("enUS")
EN = [(1, 0.0001, "<0.1%"), (50, 0.01, "39.5%"), (528, 0.01, "99.5%"), (2, 0.99, "99.99%"), (1000, 0.01, ">99.99%")]
bad = [(n, p, want, ns.FormatChance(n, p)) for n, p, want in EN if ns.FormatChance(n, p) != want]
check("enUS: the same with a point", not bad, bad)
ns.SetLanguage("ruRU")

drop = [ns.FormatDropChance(x) for x in (None, 0, -1, NAN)]
check("FormatDropChance: no chance, zero, negative or NaN is nil (the caller shows «?» or nothing), not «0%»",
      all(x is None for x in drop), drop)
check("…and a tiny one-kill chance is «<0,1%», a sure one «100%»",
      ns.FormatDropChance(0.00005) == "<0,1%" and ns.FormatDropChance(1) == "100%",
      (ns.FormatDropChance(0.00005), ns.FormatDropChance(1)))

env.finish()
