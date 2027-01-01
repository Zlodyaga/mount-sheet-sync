"""tools/release_plan.sh: which tags a release run makes (program / addon / both, release / alpha / beta).

  python3 test_release_plan.py
"""
import os, re, shutil, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
checks = []


def check(name, cond, extra=None):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or extra is None else "\n     " + repr(extra)[:1200]))


# on Windows a bare «bash» may be WSL's: it gets neither Windows paths nor the environment — take Git's bash
GIT_BASH = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Git", "bin", "bash.exe")
BASH = GIT_BASH if os.name == "nt" and os.path.exists(GIT_BASH) else "bash"
# CurseForge draws a list with one empty line between its items "loose": every dot on a line of its own (seen by the player in alpha 2)
for name in ("CHANGELOG-addon.md", "CHANGELOG.md"):
    text = open(os.path.join(ROOT, name), encoding="utf-8").read().replace("\r\n", "\n")
    check(name + ": no empty line inside a list", not re.search(r"\n[-*] [^\n]*(\n +[^\n]+)*\n\n+ *[-*] ", text))
# a test build of the addon names itself (release.yml, "Mark a test build"): the line it changes is there, once
flow = open(os.path.join(ROOT, ".github", "workflows", "release.yml"), encoding="utf-8").read()
step = flow.split("  addon:")[-1].split("- name: Mark a test build")[1].split("run: |")[1].split("- uses:")[0]
step = "\n".join(x.strip() for x in step.split("\n") if x.strip() and not x.strip().startswith("#"))
mark = tempfile.mkdtemp(prefix="mss-mark-")
shutil.copy(os.path.join(ROOT, "MountSheetSync.lua"), mark)
before = open(os.path.join(mark, "MountSheetSync.lua"), "rb").read()
done = subprocess.run([BASH, "-c", step], cwd=mark, env=dict(os.environ, SUFFIX="alpha2"), capture_output=True)
after = open(os.path.join(mark, "MountSheetSync.lua"), "rb").read()
check("the release writes the number of the alpha into the addon, and only that", done.returncode == 0 and after != before
      and after.replace(b' .. "-alpha2"', b"") == before and b'\nns.BUILD = VERSION .. "-alpha2"   -- ' in after, done.stderr)
shutil.rmtree(mark)
repo = tempfile.mkdtemp(prefix="mss-plan-")
os.makedirs(os.path.join(repo, "program"))
os.makedirs(os.path.join(repo, "tools"))
shutil.copy(os.path.join(ROOT, "tools", "release_plan.sh"), os.path.join(repo, "tools"))
open(os.path.join(repo, "program", "Program.cs"), "w").write('        public const string Version = "2.9.3";\n')
open(os.path.join(repo, "MountSheetSync.toc"), "w").write("## Title: x\r\n## Version: 2.9.0\r\n")


def git(*a):
    subprocess.run(["git", "-C", repo] + list(a), check=True, capture_output=True,
                   env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t"))


git("init", "-q")
git("add", "-A")
git("commit", "-q", "-m", "x")
for t in ("v2.9.3-alpha1", "v2.9.3-alpha2", "addon-v2.9.0-beta1", "addon-v2.8.0"):
    git("tag", t)


def plan(**env):
    out = os.path.join(repo, "out.txt")
    open(out, "w").close()
    e = dict(os.environ, GITHUB_OUTPUT=out, **env)
    e.pop("GITHUB_EVENT_NAME", None) if "GITHUB_EVENT_NAME" not in env else None
    p = subprocess.run([BASH, os.path.join(repo, "tools", "release_plan.sh").replace("\\", "/")], env=e, capture_output=True, text=True)
    vals = dict(line.split("=", 1) for line in open(out).read().splitlines() if "=" in line)
    return p.returncode, vals, p.stdout + p.stderr


code, v, _ = plan(GITHUB_EVENT_NAME="workflow_dispatch", WHAT="program", KIND="release")
check("program release: v2.9.3, no addon, not a pre-release", code == 0 and v["program"] == "true" and v["addon"] == "false"
      and v["program_tag"] == "v2.9.3" and v["prerelease"] == "false" and v["suffix"] == "", v)
code, v, _ = plan(GITHUB_EVENT_NAME="workflow_dispatch", WHAT="addon", KIND="release")
check("addon release: addon-v2.9.0 only (versions from the toc)", code == 0 and v["program"] == "false" and v["addon_tag"] == "addon-v2.9.0", v)
code, v, _ = plan(GITHUB_EVENT_NAME="workflow_dispatch", WHAT="both", KIND="alpha")
check("both, alpha: the next free numbers — v2.9.3-alpha3 and addon-v2.9.0-alpha1, pre-release", code == 0
      and v["program_tag"] == "v2.9.3-alpha3" and v["addon_tag"] == "addon-v2.9.0-alpha1" and v["suffix"] == "alpha3" and v["prerelease"] == "true", v)
code, v, _ = plan(GITHUB_EVENT_NAME="workflow_dispatch", WHAT="addon", KIND="beta")
check("addon beta after beta1: beta2", code == 0 and v["addon_tag"] == "addon-v2.9.0-beta2", v)
git("tag", "v2.9.3")
code, v, out = plan(GITHUB_EVENT_NAME="workflow_dispatch", WHAT="program", KIND="release")
check("program 2.9.3 already released: refused, asks to raise the version", code != 0 and "raise Program.Version" in out, out)
code, v, _ = plan(GITHUB_EVENT_NAME="push", GITHUB_REF_NAME="addon-v2.9.0-alpha2")
check("pushed addon tag by hand: addon only", code == 0 and v["addon"] == "true" and v["program"] == "false" and v["addon_tag"] == "addon-v2.9.0-alpha2", v)
code, v, _ = plan(GITHUB_EVENT_NAME="push", GITHUB_REF_NAME="v2.9.3-beta1")
check("pushed program test tag: program only, suffix beta1, pre-release", code == 0 and v["program"] == "true" and v["addon"] == "false"
      and v["suffix"] == "beta1" and v["prerelease"] == "true", v)
code, v, out = plan(GITHUB_EVENT_NAME="push", GITHUB_REF_NAME="addon-v2.8.5")
check("a tag that does not match the toc: refused", code != 0 and "MountSheetSync.toc has 2.9.0" in out, out)
code, v, out = plan(GITHUB_EVENT_NAME="push", GITHUB_REF_NAME="v2.9.3-rc1")
check("an unknown suffix: refused", code != 0, out)

shutil.rmtree(repo, ignore_errors=True)
failed = [n for n, ok in checks if not ok]
print("%d/%d checks passed" % (len(checks) - len(failed), len(checks)))
raise SystemExit(1 if failed else 0)
