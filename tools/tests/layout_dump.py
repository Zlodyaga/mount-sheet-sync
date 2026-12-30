"""The window of the WoW imitation as a file the picture tools can draw (tools/screens). Used by test_addon_left.py and gallery.py."""
import json


def dump(L, g, root, path):
    """The frame `root` and everything under it as JSON for tools/screens/render.html."""
    LUA_RAWGET = L.eval("rawget")
    regions = [g.ALL_REGIONS[i] for i in range(1, len(g.ALL_REGIONS) + 1)]
    def under(x):
        p = x._parent
        while p is not None:
            if p._uid == root._uid:
                return True
            p = p._parent
        return False
    export = [x for x in regions if under(x)]

    indices = {region._uid: i for i, region in enumerate(export, 1)}

    def ref(x):
        if x is None:
            return None
        if x._uid == root._uid:
            return 0
        return indices.get(x._uid, "UIParent")

    def numbers(t, n=4):
        return [t[k] for k in range(1, n + 1)] if t is not None else None

    def rgba(c):
        return [c.r, c.g, c.b, c.a]

    def font(x):
        """The font a text is drawn with: the one set last (SetFontObject), not only the one it was created with."""
        if x._type != "FontString":
            return None
        f = x._fontObject if x._fontObject is not None else x._font
        return g[f] if isinstance(f, str) else f

    layout = []
    for i, x in enumerate([root] + export):
        pts, look = [], font(x)
        for j in range(1, len(x._points) + 1):
            p = x._points[j]
            pts.append({"point": p.point, "rel": ref(p.rel), "relPoint": p.relPoint, "x": p.x, "y": p.y})
        layout.append({"i": i, "type": x._type, "template": x._template, "font": x._font if x._type == "FontString" else None,
                       "text": str(x._text) if x._text is not None else None, "w": x._w, "h": x._h, "shown": x._shown,
                       "checked": bool(x._checked) if x._type == "CheckButton" else None,
                       "title": str(x._title) if x._title is not None else None,
                       "radio": x._type == "CheckButton" and (LUA_RAWGET(x, "view") or LUA_RAWGET(x, "mode")) is not None,
                       "layer": x._layer if x._type == "Texture" else None,
                       "texture": str(x._texture) if x._type == "Texture" and x._texture is not None else None,
                       "color": numbers(x._color) if x._type == "Texture" else None,
                       "vertex": numbers(x._vertex),
                       "gradient": [rgba(x._gradient[2]), rgba(x._gradient[3])] if x._gradient is not None else None,
                       "isTab": bool(x._isTab), "sublevel": x._sublevel, "level": x._level, "texcoord": numbers(x._texcoord),
                       "checkedMark": x._parent is not None and x._parent._checkedTexture is not None and x._parent._checkedTexture._uid == x._uid,
                       "hasFontString": x._fs is not None, "extent": x._parent._view._extent if x._parent is not None and x._parent._view is not None else None,
                       "justify": x._justify, "wrap": x._wrap, "textColor": numbers(x._color) if x._type == "FontString" else None,
                       "fontFile": str(look._file) if look is not None else None,
                       "fontSize": look._size if look is not None else None,
                       "fontColor": numbers(look._color) if look is not None else None,
                       "alpha": x._alpha, "gray": bool(x._desaturated),
                       "parent": ref(x._parent) if i else "UIParent", "points": pts, "scrollChildOf": None})
    for i, x in enumerate(export):
        if x._type == "ScrollFrame" and x._scrollChild is not None:
            layout[ref(x._scrollChild)]["scrollChildOf"] = i + 1
    json.dump(layout, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
