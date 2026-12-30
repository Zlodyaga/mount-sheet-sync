"""Where things are in the repository, and where the tests put their scratch files (MSS_TEST_TMP)."""
import locale
import os
import re
import tempfile

# Lua's string.lower works byte by byte through the C locale. Python on Windows switches LC_CTYPE to the system
# code page (cp1251 on a Russian Windows), where UTF-8 bytes of Cyrillic count as letters and get "lowered" into
# garbage. The game runs Lua in the "C" locale — so do the tests (every addon test imports this module first).
# Windows only: on Linux the locale is UTF-8 (Lua leaves those bytes alone), and "C" there would make Python's
# default encoding ASCII — the UI tests that read Russian output broke on it.
if os.name == "nt":
    locale.setlocale(locale.LC_CTYPE, "C")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ADDON_DIR = ROOT                                   # the addon lives at the repository root (MountSheetSync.toc)
PROGRAM = os.path.join(ROOT, "program")
CODE_GS = os.path.join(ROOT, "script", "Code.gs")
HOSTS = os.path.join(ROOT, "tools", "cs_host")
FIXTURES = os.path.join(HERE, "fixtures")
# the layout number the program gives a table now (SheetUpgrade.Current), as the table keeps it
with open(os.path.join(PROGRAM, "SheetUpgrade.cs"), encoding="utf-8") as source:
    LAYOUT = re.search(r"const int Current = (\d+);", source.read()).group(1)


def work(name):
    return os.path.join(os.environ.get("MSS_TEST_TMP") or os.path.join(tempfile.gettempdir(), "mss-tests"), name)


def out_text(data):
    """What the program printed. Under mono it is UTF-8; the Windows exe (winexe, no console) writes in the ANSI
    code page (cp1251 on a Russian Windows), and decoding that as UTF-8 turned every Russian log line into «���»."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("mbcs" if os.name == "nt" else "utf-8", "replace")
