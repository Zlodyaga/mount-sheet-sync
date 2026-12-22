"""Blizzard's own Premade Groups window (LFGList, PVEFrame) inside our imitation of the game.

Its code is not ours and is not in the repository: files() downloads the four files of one fixed version from
github.com/Gethe/wow-ui-source, checks their sums and keeps them in the tests' scratch folder.

load(env) reads the XML the way the game does (templates, parentKey, scripts, OnLoad from the inside out) on top of
wow_mock.lua and runs the Lua files. What Blizzard's code takes from the rest of its interface is answered by the
smallest stand-in: an unknown function does nothing, an unknown TEXT is its own name.
"""
import hashlib
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
import lua_globals
import paths

COMMIT = "1b7e7107d1f403ecbffa334516e711861f8eb15e"   # the same as in tools/catalog/wow_api.py
FOLDER = "Interface/AddOns/Blizzard_GroupFinder/Mainline/"
SUMS = {
    "LFGList.lua": "ef7e7384b913cc0209b4d960f61b0c1b7690fd4188cc70282644b12fc920dde1",
    "LFGList.xml": "82bd204e6cc51e26cd0cd51c1d9c01f068f240ea438d886e08ecec77d321bd79",
    "PVEFrame.lua": "6203cdc048933dcc8d6d385c3088e125df1d33198342728ed8320a9c03f2fc37",
    "PVEFrame.xml": "6ff434e9cc30025ff2859afa9fbea49ed9a092ded8388f88747fe54c5fe3bf9e",
}


def files():
    """{name: text}; an OSError when there is no network and no copy yet."""
    folder = paths.work("wow-ui-" + COMMIT[:8])
    os.makedirs(folder, exist_ok=True)
    out = {}
    for name, want in SUMS.items():
        path = os.path.join(folder, name)
        data = open(path, "rb").read() if os.path.exists(path) else b""
        if hashlib.sha256(data).hexdigest() != want:
            url = "https://raw.githubusercontent.com/Gethe/wow-ui-source/%s/%s%s" % (COMMIT, FOLDER, name)
            with urllib.request.urlopen(url, timeout=30) as r:
                data = r.read()
            if hashlib.sha256(data).hexdigest() != want:
                raise ValueError("%s is not the file of the fixed version" % name)
            with open(path + ".new", "wb") as f:
                f.write(data)
            os.replace(path + ".new", path)
        out[name] = data.decode("utf-8")
    return out


FRAMES = {"Frame", "Button", "CheckButton", "EditBox", "ScrollFrame", "DropdownButton", "EventFrame", "Slider", "StatusBar", "Cooldown", "AnimationGroup"}
TEXTURES = {"NormalTexture": "Texture", "PushedTexture": "Texture", "HighlightTexture": "Texture", "CheckedTexture": "Texture",
            "DisabledCheckedTexture": "Texture", "DisabledTexture": "Texture", "ButtonText": "FontString", "Texture": "Texture",
            "FontString": "FontString", "MaskTexture": "Texture"}
ARGS = {"OnEvent": "self, event, ...", "OnClick": "self, button, down", "OnTextChanged": "self, userInput", "OnUpdate": "self, elapsed",
        "OnMouseDown": "self, button", "OnMouseUp": "self, button", "OnEnter": "self, motion", "OnLeave": "self, motion", "OnChar": "self, text"}
# The parts of outside templates Blizzard's finder reaches for.
OUTSIDE = """<Ui>
<Frame name="InputBoxInstructionsTemplate"><Layers><Layer><FontString parentKey="Instructions"/></Layer></Layers></Frame>
<Frame name="SearchBoxTemplate"><Layers><Layer><FontString parentKey="Instructions"/></Layer></Layers><Frames><Button parentKey="clearButton"/></Frames></Frame>
<Frame name="InputScrollFrameTemplate"><Layers><Layer><FontString parentKey="CharCount"/></Layer></Layers>
  <Frames><EditBox parentKey="EditBox"><Layers><Layer><FontString parentKey="Instructions"/></Layer></Layers></EditBox></Frames></Frame>
<Frame name="SpinnerTemplate"/>
<Frame name="MagicButtonTemplate"/>
<Frame name="PanelTabButtonTemplate"><Layers><Layer><FontString parentKey="Text"/></Layer></Layers></Frame>
<Frame name="PortraitFrameTemplate"><Frames><Frame parentKey="TitleContainer"/><Frame parentKey="PortraitContainer"/><Button parentKey="CloseButton"/></Frames></Frame>
</Ui>"""

PRELUDE = r"""
local methods, texts, functions, mixins = ...
-- Widgets of Blizzard's window: the strict widgets of wow_mock.lua, but a method nobody described does nothing.
local base = getmetatable(UIParent).__index
local nothing = function() end
local Soft = { __index = function(self, key)
  local ok, v = pcall(base, self, key)
  if ok and v ~= nil then return v end
  if methods[key] then return nothing end
end }
local extra = {}
function extra:SetSecureTextLocked() self._secure = true end
function extra:SetEnabled(on) self._enabled = not not on end
function extra:IsVisible() local r = self while r do if not r._shown then return false end r = r._parent end return true end
function extra:SetParent(p) self._parent = p end
function extra:SetFormattedText(fmt, ...) self._text = fmt end
function extra:GetText() return self._text or "" end
function extra:GetMaxLetters() return self._maxLetters or 0 end
function extra:GetFontString() return MockNewRegion("FontString", nil, self) end
function extra:IsMouseOver() return false end
function extra:SetText(t)
  if self._locked_text and not PLAYER_TYPES then error("SetText on a protected title field: only the player types there") end
  self._text = t and tostring(t) or ""
  if self._scripts.OnTextChanged then self._scripts.OnTextChanged(self, PLAYER_TYPES) end
end
function extra:GetDerivedScrollRange() return 0 end
function extra:GetExtent() return 0 end
function extra:GetNumLetters() return #self:GetText() end
-- dropdowns: the menu is built by Blizzard's generator, the test picks an entry
function extra:SetupMenu(make) self._menu = make end
function extra:SetSelectionText(fn) self._selection = fn end
function extra:SetDefaultText(t) self._default = t end
function extra:Entries()
  local out, root = {}, {}
  setmetatable(root, { __index = function(_, k)
    return function(_, text, isSelected, setSelected, data)
      local e = setmetatable({}, getmetatable(root))
      if k == "CreateRadio" or k == "CreateCheckbox" then out[#out + 1] = { text = text, on = isSelected, pick = setSelected, data = data } end
      return e
    end
  end })
  if self._menu then self._menu(self, root) end
  return out
end
function SOFT(kind, name, parent)
  local f = MockNewRegion(kind, name, parent)
  for k, v in pairs(extra) do f[k] = v end
  f.numLetters = nil
  if kind ~= "Texture" and kind ~= "FontString" then FRAMES[#FRAMES + 1] = f end
  return setmetatable(f, Soft)
end
function SCRIPT(f, event, fn, how)
  local old = how and f._scripts[event]
  f._scripts[event] = old and (how == "prepend" and function(...) fn(...) old(...) end or function(...) old(...) fn(...) end) or fn
end
for name in pairs(texts) do if rawget(_G, name) == nil then _G[name] = name:find("^LE_") and 1 or name end end
for name in pairs(functions) do if rawget(_G, name) == nil then _G[name] = nothing end end
local Empty = { __index = function(_, k) if type(k) == "string" and k:find("^%u") then return nothing end end }
for name in pairs(mixins) do if rawget(_G, name) == nil then _G[name] = name:find("Mixin$") and {} or setmetatable({}, Empty) end end
function Mixin(t, ...) for i = 1, select("#", ...) do for k, v in pairs((select(i, ...)) or {}) do t[k] = v end end return t end
function CreateFromMixins(...) return Mixin({}, ...) end
nop = nothing
-- Lists: Blizzard's use more of ScrollBox than ours, and what they draw does not matter here.
local list = function() return setmetatable({}, { __index = function(_, k) if type(k) == "string" and k:find("^%u") then return nothing end end }) end
BLIZZARD = setmetatable({ ScrollUtil = list(), CreateScrollBoxListLinearView = list, CreateDataProvider = list,
  CreateDataProviderWithAssignedKey = list, CreateFrame = function(...) return FROM_TEMPLATE(...) end }, { __index = _G, __newindex = _G })
"""


def _tag(e):
    return e.tag.split("}")[-1]


class Loader(object):
    def __init__(self, env):
        self.L = env.L
        self.templates, self.n = {}, 0
        for e in ET.fromstring(OUTSIDE):
            self.templates[e.get("name")] = e

    def script(self, f, e):
        for s in e:
            event, how = _tag(s), s.get("inherit")
            if s.get("method"):
                fn = "function(self, ...) return self['%s'](self, ...) end" % s.get("method")
            elif s.get("function"):
                fn = "function(...) return %s(...) end" % s.get("function")
            else:
                fn = "function(%s) %s\nend" % (ARGS.get(event, "self, ..."), s.text or "")
            self.L.eval("function(f, how) SCRIPT(f, '%s', %s, how) end" % (event, fn))(f, how)

    def fill(self, f, e, loads):
        """The attributes and children of one element (first those of its templates)."""
        L, g = self.L, self.L.globals()
        for name in (e.get("inherits") or "").replace(" ", "").split(","):
            if name in self.templates: self.fill(f, self.templates[name], loads)
        for name in (e.get("mixin") or "").replace(" ", "").split(","):
            if name: g.Mixin(f, g[name])
        if e.get("hidden") == "true": f._shown = False
        if e.get("id"): f._id = int(e.get("id"))
        if e.get("letters"): f._maxLetters = int(e.get("letters"))
        if e.get("text"): f._text = g[e.get("text")] or e.get("text")
        if e.get("securityDisableSetText") == "true": f._locked_text = True
        for c in e:
            tag = _tag(c)
            if tag == "KeyValues":
                for kv in c:
                    v, t = kv.get("value"), kv.get("type")
                    f[kv.get("key")] = (float(v) if t == "number" else v == "true" if t == "boolean" else g[v] if t == "global" else v)
            elif tag == "Layers":
                for layer in c:
                    for r in layer: self.create(r, f, loads)
            elif tag in ("Frames", "Animations"):
                for r in c: self.create(r, f, loads)
            elif tag == "Scripts":
                self.script(f, c)
            elif tag in TEXTURES:
                self.create(c, f, loads)

    def create(self, e, parent, loads=None):
        tag = _tag(e)
        kind = tag if tag in FRAMES else TEXTURES.get(tag)
        if not kind: return
        L, g = self.L, self.L.globals()
        if e.get("parent"): parent = g[e.get("parent")]
        name = e.get("name")
        if name and "$parent" in name:
            p = parent
            while p is not None and not p._name: p = p._parent
            name = name.replace("$parent", p._name if p is not None else "")
        f = g.SOFT(kind, name, parent)
        if name: g[name] = f
        if e.get("parentKey") and parent is not None: parent[e.get("parentKey")] = f
        if e.get("parentArray") and parent is not None:
            L.eval("function(p, k, f) local t = rawget(p, k) or {} p[k] = t t[#t + 1] = f end")(parent, e.get("parentArray"), f)
        self.fill(f, e, loads)
        L.eval("function(f) if f._scripts.OnLoad then f._scripts.OnLoad(f) end end")(f)   # the children have loaded already
        return f

    def from_template(self, kind, name=None, parent=None, template=None):
        """CreateFrame of Blizzard's own code."""
        kind = next(k for k in FRAMES if k.lower() == kind.lower())
        return self.create(ET.Element(kind, {"inherits": template or "", **({"name": name} if name else {})}), parent)

    def xml(self, text):
        for e in ET.fromstring(text):
            if e.get("virtual") == "true":
                self.templates[e.get("name")] = e
            elif _tag(e) in FRAMES:
                self.create(e, None)


def load(env, before="", src=None):
    src = src or files()
    lua = {n: t for n, t in src.items() if n.endswith(".lua")}
    code = "\n".join(src.values())
    read, own = set(), set()
    for n, t in lua.items():
        r, w = lua_globals.names(t, n)
        read |= r
        own |= w
    for n, t in src.items():
        if n.endswith(".xml"):
            for e in ET.fromstring(t).iter():
                if _tag(e).startswith("On") and (e.text or "").strip(): read |= lua_globals.names(e.text)[0]
    read |= set(re.findall(r'(?:text|value)="([A-Z][A-Z0-9_]+)"', code))
    read |= set(re.findall(r'(?:function)="(\w+)"', code))
    read -= own
    L = env.L
    true = lambda names: L.table_from({n: True for n in names})
    texts = {n for n in read if re.fullmatch(r"[A-Z][A-Z0-9_]+", n) and not n.startswith("C_")}
    mixins = {n for n in read if n.startswith("C_") or n.endswith(("Mixin", "Util", "Info", "Tip", "Registry"))}
    L.eval("function(src, ...) assert(loadstring(src, '@blizzard_ui'))(...) end")(
        PRELUDE, true(set(re.findall(r":(\w+)\(", code))), true(texts),
        true({n for n in re.findall(r"(?<![\w.:])([A-Z]\w+)\(", code) if n in read} - mixins - texts), true(mixins))
    L.execute(before)
    run = L.eval("function(src, name) setfenv(assert(loadstring(src, '@' .. name)), BLIZZARD)() end")
    loader = Loader(env)
    L.globals().FROM_TEMPLATE = loader.from_template
    for part in ("PVEFrame", "LFGList"):
        run(src[part + ".lua"], part + ".lua")
    for part in ("PVEFrame", "LFGList"):
        loader.xml(src[part + ".xml"])
    return loader
