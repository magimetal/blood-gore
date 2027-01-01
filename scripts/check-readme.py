"""Run the committed gore example in an independent Blood project."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile


URL = "https://github.com/magimetal/blood-gore.git"
ROOT = Path(__file__).resolve().parents[1]


def block(readme, heading):
    section = re.search(rf"(?ms)^## {heading}$\n(.*?)(?=^## |\Z)", readme)
    blocks = re.findall(r"(?ms)^\x60{3}blood\n(.*?)^\x60{3}$", section[1]) if section else []
    if len(blocks) != 1:
        raise SystemExit(f"Expected one Blood block under ## {heading}")
    return blocks[0]


def check_lock(locked, url, pin):
    # Blood 0.0.30 omits the root path and empty grants from this record.
    expected = r'''Lock \{
  deps: \[
    LockedDep \{
      name: "gore"
      url: "''' + re.escape(url) + r'''"
      version: "0\.1\.0"
      commit: "''' + pin + r'''"
      hash: "blake3:[0-9a-f]{64}"
    \}
  \]
\}
'''
    if not re.fullmatch(expected, locked):
        raise SystemExit(f"Expected only the pinned root gore 0.1.0 with no grants:\n{locked}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--local", action="store_true", help="use a disposable Git copy of HEAD")
    mode.add_argument("--public", action="store_true", help="fetch HEAD from the public GitHub URL")
    args = parser.parse_args()

    # Keep the selected compiler, but exclude Git URL remaps, credentials and other Blood overrides.
    allowed = ("PATH", "TMPDIR", "SDKROOT", "SYSTEMROOT", "BLOOD_CC")
    env = {k: os.environ[k] for k in allowed if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
               GIT_ALLOW_PROTOCOL="file" if args.local else "https", BLOOD_TOOLCHAIN_AUTO="0")

    def git(*argv):
        return subprocess.check_output(["git", *argv], cwd=ROOT, env=env, text=True)

    with tempfile.TemporaryDirectory(prefix="gore-readme-") as scratch:
        folder = Path(scratch).resolve()
        if any((p / name).exists() for p in folder.parents
               for name in (".git", "package.blood", "workspace.blood")):
            raise SystemExit("Set TMPDIR outside any Git checkout or Blood workspace")
        home = folder / "home"
        home.mkdir()
        env.update(HOME=str(home), BLOOD_PKG_CACHE=str(folder / "cache"))

        pin = git("rev-parse", "HEAD").strip()
        readme = git("show", f"{pin}:README.md")
        manifest = block(readme, "Install")
        # An empty dependency grant alone does not prove the demo's own caps are empty.
        expected = f'''Package {{
    name: "demo"
    entry: "demo.main"
    toolchain: "0.0.30"
    caps: []
    deps: [Dep {{ name: "gore", source: .Git {{
        url: "{URL}"
        rev: "FULL_COMMIT_SHA"
    }}, caps: [] }}]
}}'''
        if manifest.strip() != expected:
            raise SystemExit("Install must pin only root gore from GitHub with no grants")
        manifest = manifest.replace("FULL_COMMIT_SHA", pin)
        url = URL
        if args.local:
            bare = folder / "source.git"
            url = bare.as_uri()
            if "%" in url:
                raise SystemExit("Blood 0.0.30 needs a local Git URL without percent escapes")
            git("clone", "--quiet", "--bare", "--no-local", str(ROOT), str(bare))
            manifest = manifest.replace(URL, url)
            env["BLOOD_PKG_ALLOW_LOCAL"] = "1"

        demo = folder / "demo"
        demo.mkdir()
        package = demo / "package.blood"
        package.write_text(manifest, encoding="utf-8")
        (demo / "main.blood").write_text(block(readme, "Example"), encoding="utf-8")
        print(f"README consumer: {url} @ {pin}; project: {demo}; fresh package cache", flush=True)

        def blood(*argv, **kwargs):
            return subprocess.run(["blood", *argv], cwd=demo, env=env, check=True,
                                  stdin=subprocess.DEVNULL, **kwargs)

        blood("pkg", "lock")
        lock = demo / "package.lock"
        locked = lock.read_text(encoding="utf-8")
        check_lock(locked, url, pin)
        print(locked, end="", flush=True)

        # A source-free unknown dependency must not resolve from this project.
        extra = 'deps: [Dep { name: "gore_readme_missing_dependency" }, '
        package.write_text(manifest.replace("deps: [", extra, 1), encoding="utf-8")
        try:
            blood("pkg", "lock", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        except subprocess.CalledProcessError as error:
            print(f"Unknown-dependency negative control (exit {error.returncode}): {error.output}", flush=True)
            if "gore_readme_missing_dependency" not in error.output:
                raise
        else:
            raise SystemExit("Unexpectedly resolved gore_readme_missing_dependency in the independent project")
        package.write_text(manifest, encoding="utf-8")
        blood("pkg", "lock")
        if lock.read_text(encoding="utf-8") != locked:
            raise SystemExit("Consumer lock changed after removing the negative control")
        blood("check", "--frozen")
        blood("run", "--release", "--frozen")


if __name__ == "__main__":
    main()
