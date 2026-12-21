#!/usr/bin/env python3
"""Copies the app-update templates into an Android project, filled in for that project.

    python install.py PROJECT_DIR [--module app] [--repo owner/name] [--namespace com.x] [--app Name]

Everything not given is read from the project. Existing files are never overwritten without
--force. Build files, the manifest and the screens are left to you: see SKILL.md.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"


def fail(message):
    sys.exit(f"install: {message}")


def git(project, *args):
    r = subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def first(pattern, text):
    m = re.search(pattern, text)
    return m.group(1) if m else ""


def read_build_file(folder, name):
    for ext in (".gradle.kts", ".gradle"):
        f = folder / (name + ext)
        if f.is_file():
            return f.read_text(encoding="utf-8")
    return ""


def add_lines(path, lines):
    """Appends the lines a git-ignore style file does not have yet."""
    old = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [l for l in lines if l not in old.splitlines()]
    if missing:
        with path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(("" if not old or old.endswith("\n") else "\n") + "\n".join(missing) + "\n")
        print(f"  updated  {path.name}: {', '.join(missing)}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project", type=Path)
    p.add_argument("--module", default="app")
    p.add_argument("--repo", help="GitHub owner/name whose releases are the updates")
    p.add_argument("--namespace", help="package of R and BuildConfig")
    p.add_argument("--app", help="name used for the APK file and release titles")
    p.add_argument("--no-assets", action="store_true", help="leave out RemoteAssets (no big files to split off)")
    p.add_argument("--force", action="store_true", help="overwrite existing files")
    a = p.parse_args()

    project = a.project.resolve()
    module = project / a.module
    build = read_build_file(module, "build")
    if not build:
        fail(f"no build.gradle(.kts) in {module}: is --module right?")
    namespace = a.namespace or first(r"""namespace\s*=?\s*["']([\w.]+)["']""", build)
    if not namespace:
        fail("no namespace in the build file: pass --namespace")
    repo = a.repo or first(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", git(project, "remote", "get-url", "origin"))
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo or ""):
        fail("no GitHub remote called origin: pass --repo owner/name")
    app = a.app or first(r"""rootProject\.name\s*=\s*["']([^"']+)["']""", read_build_file(project, "settings")) or project.name
    app = re.sub(r"[^A-Za-z0-9._-]+", "-", app).strip("-")
    values = {
        "__NAMESPACE__": namespace, "__REPO__": repo, "__APP__": app, "__MODULE__": a.module,
        "__BRANCH__": git(project, "symbolic-ref", "--short", "HEAD") or "main",
    }

    main_src, test_src, res = module / "src/main", module / "src/test", module / "src/main/res"
    lang_dir = "kotlin" if (main_src / "kotlin").is_dir() else "java"
    package = Path(*namespace.split("."), "update")
    # Only languages the app already has: a half translated app is worse than an English one.
    app_langs = {d.name for d in res.glob("values-*") if any(d.glob("*.xml")) and "<string " in "".join(f.read_text(encoding="utf-8") for f in d.glob("*.xml"))}
    ours = {d.name for d in (TEMPLATES / "res").iterdir()}

    copies = []
    for f in sorted((TEMPLATES / "update").glob("*.kt")):
        copies.append((f, main_src / lang_dir / package / f.name))
    test_lang = "kotlin" if (test_src / "kotlin").is_dir() or lang_dir == "kotlin" else "java"
    for f in sorted((TEMPLATES / "test").glob("*.kt")):
        copies.append((f, test_src / test_lang / package / f.name))
    for d in sorted((ours & app_langs) | {"values"}):
        copies.append((TEMPLATES / "res" / d / "strings_update.xml", res / d / "strings_update.xml"))
    for f in sorted((TEMPLATES / "scripts").glob("*.sh")):
        copies.append((f, project / "scripts" / f.name))
    if a.no_assets:
        copies = [c for c in copies if c[0].name not in ("RemoteAssets.kt", "RemoteAssetsTest.kt", "host-asset.sh")]

    existing = [str(t.relative_to(project)) for _, t in copies if t.exists()]
    if existing and not a.force:
        fail("these files already exist (nothing was written; --force overwrites them):\n  " + "\n  ".join(existing))

    print("Detected: " + ", ".join(f"{k.strip('_').lower()}={v}" for k, v in values.items()))
    for source, target in copies:
        text = source.read_text(encoding="utf-8")
        for key, value in values.items():
            text = text.replace(key, value)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        print(f"  created  {target.relative_to(project).as_posix()}")
    add_lines(project / ".gitignore", ["keystore.properties", "*.jks", "*.keystore"])
    add_lines(project / ".gitattributes", ["*.sh text eol=lf"])

    untranslated = sorted(app_langs - ours)
    if untranslated:
        print("Translate strings_update.xml yourself into: " + ", ".join(untranslated))
    print("Next: the build file, the manifest and the screens (SKILL.md, step 3).")


if __name__ == "__main__":
    main()
