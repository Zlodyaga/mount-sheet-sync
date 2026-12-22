"""What the game says about the functions and events the addon uses -> tools/tests/wow_api.json.

    python3 tools/catalog/wow_api.py --write            # downloads Blizzard's interface code of the game version below
    python3 tools/catalog/wow_api.py --write <folder>   # or takes an unpacked copy (the one with Interface/AddOns)

Source: Blizzard_APIDocumentationGenerated, the description the game itself ships with, as published in
github.com/Gethe/wow-ui-source. The repository gets only facts about what we call: names, order and kinds of arguments and
results, and which other names of ours the game's own interface knows ("known"). Run it after a game patch (raise COMMIT and VERSION) and after the addon starts to use a new function:
tools/tests/test_addon_api.py fails for a call that is not in the file.
"""
import glob
import io
import json
import os
import re
import sys
import tarfile
import urllib.request
from lupa import lua51

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "tests"))
import lua_globals  # noqa: E402

OUT = os.path.join(ROOT, "tools", "tests", "wow_api.json")
VERSION = "12.1.7.71586"
COMMIT = "1b7e7107d1f403ecbffa334516e711861f8eb15e"
DOCS = "Interface/AddOns/Blizzard_APIDocumentationGenerated/"
DATA = ("Locale", "Catalog.lua", "Tips.lua", "Statistics.lua", "Entrances.lua", "Routes.lua", "GroupMaps.lua", "SheetData.lua", "Program.lua")
# How the documentation calls plain Lua values; its own enumerations are numbers, its structures are tables.
NUMBERS = """number fraction luaIndex time_t time_t_seconds BigInteger BigUInteger fileID FileAsset uiMapID WeaponEnchantID
    normalizedValue SingleColorValue uiFontHeight uiUnit textureKit SimpleButtonStateToken""".split()
STRINGS = "string cstring stringView WOWGUID UnitToken UnitTokenVariant WowLocale textureAtlas kstringClubMessage".split()


def code():
    """The addon's own Lua: {file: text}."""
    out = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "*.lua"))):
        name = os.path.basename(path)
        if not name.startswith(DATA):
            out[name] = open(path, encoding="utf-8").read()
    return out


def used(sources=None):
    """Names of the game's functions and events in the addon's code."""
    names, events, own = set(), set(), set()
    sources = sources or code()
    for file, text in sources.items():
        read, written = lua_globals.names(text, file)
        names |= read
        own |= written
    for text in sources.values():
        text = re.sub(r"--\[\[.*?\]\]|--[^\n]*", "", text, flags=re.S)
        names.update(".".join(m) for m in re.findall(r"\b(C_\w+)\.(\w+)", text))
        for left, right in re.findall(r"\blocal ([\w, ]+?)\s*=\s*(C_\w+[^\n]*)", text):
            for alias, value in zip(left.split(","), right.split(",")):
                space = re.match(r"\s*(C_\w+)\s*(?:$|and\b)", value)
                if space:   # a.Search(…) and pcall(a.Search, …): capital letter only, others are fields of our tables
                    names.update(space.group(1) + "." + m for m in re.findall(r"\b%s\.([A-Z]\w+)" % alias.strip(), text))
        events.update(e for e in re.findall(r"\"([A-Z][A-Z0-9_]+)\"", text))
    return {n for n in names - own if not n.startswith(("MountSheetSync", "SLASH_"))}, events


def interface(folder):
    """(path, text) of every file of Blizzard's interface."""
    if folder:
        for base, _, files in os.walk(os.path.join(folder, "Interface")):
            for f in files:
                if f.endswith((".lua", ".xml")):
                    path = os.path.join(base, f)
                    yield path.replace("\\", "/"), open(path, encoding="utf-8", errors="replace").read()
        return
    url = "https://codeload.github.com/Gethe/wow-ui-source/tar.gz/" + COMMIT
    with urllib.request.urlopen(url, timeout=120) as r:
        with tarfile.open(fileobj=io.BytesIO(r.read()), mode="r:gz") as tar:
            for m in tar:
                if m.isfile() and m.name.endswith((".lua", ".xml")):
                    yield m.name, tar.extractfile(m).read().decode("utf-8", "replace")


def main():
    args = [a for a in sys.argv[1:] if a != "--write"]
    lua = lua51.LuaRuntime()
    # Only what these files need: they are data, no other function is within their reach.
    load = lua.eval("""function(src)
      local meta = { __index = function(t) return t end }
      for _, op in ipairs({ "__add", "__sub", "__mul", "__div" }) do meta[op] = function() return 0 end end
      local any = setmetatable({}, meta)
      local env = { Enum = any, Constants = any, APIDocumentation = {} }
      local out
      function env.APIDocumentation:AddDocumentationTable(t) out = t end
      setfenv(assert(loadstring(src)), env)()
      return out
    end""")
    tables, words = [], set()
    for path, text in interface(args[0] if args else None):
        if DOCS in path:
            if path.endswith(".lua"): tables.append(load(text))
        else:
            words.update(re.findall(r"[A-Za-z_]\w*(?:\.\w+)?", text))
    items = lambda t: list(t.values()) if t else []
    enums, structs = set(), {}
    for t in tables:
        for x in items(t.Tables):
            if x.Type == "Enumeration":
                enums.add(x.Name)
            elif x.Type == "Structure":
                structs[x.Name] = x

    def kind(v):
        if v.Type == "bool": return "boolean"
        if v.Type in ("table",): return "table"
        if v.Type in structs: return v.Type
        if v.Type in enums or v.Type in NUMBERS: return "number"
        if v.Type in STRINGS: return "string"
        return "any"

    def fields(t):
        out = []
        for v in items(t):
            row = [v.Name, kind(v)]
            if v.Nilable or v.Default is not None: row.append(1)   # may be left out
            out.append(row)
        return out

    names, events = used()
    funcs, evs, needed = {}, {}, set()
    for t in tables:
        for f in items(t.Functions):
            name = (t.Namespace + "." if t.Namespace else "") + f.Name
            # a method of a widget has the name of nothing global
            if name in names and (t.Namespace or t.Type == "System"):
                one = {"args": fields(f.Arguments), "returns": fields(f.Returns)}
                if f.MayReturnNothing: one["nothing"] = 1
                if f.HasRestrictions: one["restricted"] = 1
                if any(v.StrideIndex for v in items(f.Returns)): one["list"] = 1
                funcs[name] = one
                needed.update(v[1] for v in one["args"] + one["returns"] if v[1] in structs)
        for e in items(t.Events):
            if e.LiteralName in events:
                evs[e.LiteralName] = fields(e.Payload)
    known = sorted(n for n in names if n not in funcs and n in words)
    strange = sorted(n for n in names if n not in funcs and n not in words)
    data = {"version": VERSION, "functions": dict(sorted(funcs.items())), "events": dict(sorted(evs.items())),
            "structures": {n: fields(structs[n].Fields) for n in sorted(needed)}}
    lines = ["{", '"version": %s,' % json.dumps(VERSION), '"known": %s,' % json.dumps(known)]
    for key in ("functions", "events", "structures"):
        rows = ["%s: %s" % (json.dumps(n), json.dumps(v)) for n, v in data[key].items()]
        lines.append('"%s": {\n%s\n}%s' % (key, ",\n".join(rows), "" if key == "structures" else ","))
    text = "\n".join(lines + ["}"]) + "\n"
    json.loads(text)
    print("%d functions, %d events, %d structures" % (len(funcs), len(evs), len(needed)))
    print("not in the game's code:", " ".join(strange))
    if "--write" in sys.argv:
        open(OUT, "w", encoding="utf-8", newline="\n").write(text)


if __name__ == "__main__":
    main()
