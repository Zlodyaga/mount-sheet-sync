"""Checks calls of the game's functions in the imitation against the game's own description (wow_api.json,
made by tools/catalog/wow_api.py): how many arguments, of which kind, and whether our imitation answers the way the game does.

    guard = Guard(env.L)      # wraps every described function that exists now; again after a test replaced some
    guard.wrap()
    ... the scenario ...
    guard.errors()            # ["C_LFGList.Search: argument 2 «filter» is nil", …]
"""
import json
import os

DATA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wow_api.json"), encoding="utf-8"))

LUA = r"""
local add, structs = ...
local issecretvalue = issecretvalue   -- the unwrapped one
local wrapped = setmetatable({}, { __mode = "k" })
local function fits(v, kind, optional)
  if kind == "any" then return true end
  if v == nil then return optional end
  if issecretvalue and issecretvalue(v) then return true end
  if structs[kind] then return type(v) == "table" end
  return type(v) == kind
end
local function fields(name, v, kind)
  local s = structs[kind]
  if not s or type(v) ~= "table" then return end
  for k, x in pairs(v) do
    if s[k] == nil then add(name .. ": the game's " .. kind .. " has no field «" .. tostring(k) .. "»")
    elseif not fits(x, s[k], true) then add(name .. ": " .. kind .. "." .. k .. " must be " .. s[k] .. ", not " .. type(x)) end
  end
end
return function(called, owner, key, name, args, returns, nothing, list)
  local f = owner[key]
  if type(f) ~= "function" or wrapped[f] or f == issecretvalue then return end
  local function check(...)
    local n = select("#", ...)
    if n == 0 and nothing then return ... end
    local all = true
    for i = 1, n do if select(i, ...) ~= nil then all = false end end
    if all and nothing then return ... end
    if list then return ... end
    if n > #returns then add(name .. ": the game returns " .. #returns .. " values, the imitation " .. n) end
    for i, r in ipairs(returns) do
      local v = select(i, ...)
      if i <= n and not fits(v, r[2], true) then
        add(name .. ": result " .. i .. " «" .. r[1] .. "» must be " .. r[2] .. ", the imitation gives " .. type(v))
      end
      if i <= n then fields(name, v, r[2]) end
    end
    return ...
  end
  local new = function(...)
    called(name)
    local n = select("#", ...)
    while n > 0 and select(n, ...) == nil do n = n - 1 end
    if n > #args then add(name .. ": called with " .. n .. " arguments, the game takes " .. #args) end
    for i, a in ipairs(args) do
      local v = select(i, ...)
      if not fits(v, a[2], a[3] ~= nil) then add(name .. ": argument " .. i .. " «" .. a[1] .. "» must be " .. a[2] .. ", not " .. type(v)) end
    end
    return check(f(...))
  end
  wrapped[new] = true
  owner[key] = new
end
"""


class Guard(object):
    def __init__(self, lua):
        self.L, self.found, self.calls = lua, [], set()
        to = lambda rows: lua.table_from([lua.table_from(r) for r in rows])
        structs = lua.table_from({n: lua.table_from({r[0]: r[1] for r in rows}) for n, rows in DATA["structures"].items()})
        self.put = lua.eval("function(src, ...) return assert(loadstring(src, '@api_guard'))(...) end")(LUA, self.add, structs)
        self.to = to

    def add(self, text):
        if text not in self.found:
            self.found.append(text)

    def wrap(self):
        g = self.L.globals()
        for name, f in DATA["functions"].items():
            space, _, key = name.rpartition(".")
            owner = g[space] if space else g
            if owner is not None:
                self.put(self.calls.add, owner, key, name, self.to(f["args"]), self.to(f["returns"]), "nothing" in f, "list" in f)

    def errors(self):
        return list(self.found)
