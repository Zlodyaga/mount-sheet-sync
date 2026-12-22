"""Global names a Lua 5.1 file reads and sets, taken from its compiled form: no guessing from the text."""
import struct
from lupa import lua51

_dump = lua51.LuaRuntime(encoding=None).eval(b"function(s, n) return string.dump(assert(loadstring(s, n))) end")


def names(src, name="file"):
    """(read, set) - two sets of names."""
    b = _dump(src.encode("utf-8"), name.encode("utf-8"))
    pos = [12]
    size_t = b[8]
    read, written = set(), set()

    def take(n):
        pos[0] += n
        return b[pos[0] - n:pos[0]]

    def integer():
        return struct.unpack("<i", take(4))[0]

    def string():
        n = int.from_bytes(take(size_t), "little")
        return take(n)[:-1] if n else None

    def function():
        string(); integer(); integer(); take(4)
        ops = struct.unpack("<%dI" % (n := integer()), take(4 * n))
        consts = []
        for _ in range(integer()):
            t = take(1)[0]
            consts.append(string() if t == 4 else take(8) if t == 3 else take(1) if t == 1 else None)
        for op in ops:
            if op & 63 in (5, 7):   # GETGLOBAL, SETGLOBAL
                (read if op & 63 == 5 else written).add(consts[op >> 14].decode("utf-8"))
        for _ in range(integer()): function()
        take(4 * integer())
        for _ in range(integer()): string(); take(8)
        for _ in range(integer()): string()
    function()
    return read, written
