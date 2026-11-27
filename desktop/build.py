"""Build the FORGE desktop app for the computer this runs on.

    python3 desktop/build.py [--build-dir DIR] [--skip-frontend] [--no-archive]

What it makes (in DIR, default desktop/build; keep it outside iCloud on a Mac):
  macOS    FORGE.app, then FORGE-<version>-macos-<arch>.dmg
  Windows  FORGE\\ (FORGE.cmd + python\\ + app\\), then FORGE-<version>-windows-x64.zip
  Linux    forge/ (./forge + python/ + app/), then FORGE-<version>-linux-x64.tar.gz

How: the frontend is exported as static files (FORGE_DESKTOP=1), a relocatable CPython from
python-build-standalone (pinned release, SHA-256 checked) gets the backend's runtime requirements
(not the dev tools), and desktop/launcher.py starts it all on one localhost port. A real
interpreter, not a frozen one, because the backend starts worker processes with
multiprocessing "spawn" and runs gmsh as `python _gmsh_worker.py`.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import platform
import plistlib
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "1.0.0"
PBS_TAG = "20261124"  # https://github.com/astral-sh/python-build-standalone/releases
PY_VERSION = "3.12.16"  # the Docker image uses Python 3.12 too
PBS_URL = "https://github.com/astral-sh/python-build-standalone/releases/download/" + PBS_TAG
TARGETS = {  # (sys.platform, machine) -> (python-build-standalone triple, archive name suffix)
    ("darwin", "arm64"): ("aarch64-apple-darwin", "macos-arm64"),
    ("darwin", "x86_64"): ("x86_64-apple-darwin", "macos-x64"),
    ("win32", "amd64"): ("x86_64-pc-windows-msvc", "windows-x64"),
    ("linux", "x86_64"): ("x86_64-unknown-linux-gnu", "linux-x64"),
}
# in backend/requirements.txt for the tests only; the app doesn't need them
DEV_ONLY = {"pytest", "pypdfium2", "httpx"}


def log(msg: str) -> None:
    print(f"[build] {msg}", flush=True)


def run(cmd: list[str], **kw) -> None:
    log(" ".join(cmd))
    subprocess.run(cmd, check=True, **kw)


def du(path: str) -> int:
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for d, _, files in os.walk(path):
        for f in files:
            p = os.path.join(d, f)
            if not os.path.islink(p):
                total += os.path.getsize(p)
    return total


def mb(n: int) -> str:
    return f"{n / 1e6:.0f} MB"


def build_frontend(build_dir: str) -> str:
    """Static export of the frontend, built on a copy of frontend/ in the build folder: an export
    always goes through `.next`, which would break a dev server running in frontend/."""
    src = os.path.join(ROOT, "frontend")
    if not os.path.isdir(os.path.join(src, "node_modules")):
        sys.exit("frontend/node_modules missing: run `npm ci` in frontend first")
    npx = shutil.which("npx")
    if not npx:
        sys.exit("npx not found: install Node.js 20+ to build the frontend")
    fe = os.path.join(build_dir, "frontend-src")
    shutil.rmtree(fe, ignore_errors=True)
    shutil.copytree(src, fe, ignore=shutil.ignore_patterns(
        "node_modules", ".next*", "out", "test-results*", "playwright-report", "*.tsbuildinfo"))
    if sys.platform == "win32":  # a junction needs no special rights, unlike a symlink
        subprocess.run(["cmd", "/c", "mklink", "/J", os.path.join(fe, "node_modules"),
                        os.path.join(src, "node_modules")], check=True, stdout=subprocess.DEVNULL)
    else:
        os.symlink(os.path.join(src, "node_modules"), os.path.join(fe, "node_modules"))
    run([npx, "next", "build"], cwd=fe, env={**os.environ, "FORGE_DESKTOP": "1"})
    return os.path.join(fe, "out")


def fetch(url: str, dest: str) -> str:
    if not os.path.exists(dest):
        log(f"download {url}")
        tmp = dest + ".part"
        curl = shutil.which("curl")  # uses the system's certificates (python.org builds may have none)
        if curl:
            run([curl, "-fsSL", "--retry", "3", "-o", tmp, url])
        else:
            with urllib.request.urlopen(url) as r, open(tmp, "wb") as fh:
                shutil.copyfileobj(r, fh)
        os.replace(tmp, dest)
    return dest


def get_python(triple: str, downloads: str) -> str:
    name = f"cpython-{PY_VERSION}+{PBS_TAG}-{triple}-install_only.tar.gz"
    os.makedirs(downloads, exist_ok=True)
    tarball = fetch(f"{PBS_URL}/{name.replace('+', '%2B')}", os.path.join(downloads, name))
    sums = fetch(f"{PBS_URL}/SHA256SUMS", os.path.join(downloads, f"SHA256SUMS-{PBS_TAG}"))
    want = next((line.split()[0] for line in open(sums) if line.strip().endswith(name)), None)
    h = hashlib.sha256()
    with open(tarball, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    if want is None or h.hexdigest() != want:
        os.remove(tarball)
        sys.exit(f"SHA-256 of {name} does not match the release's SHA256SUMS; deleted it, try again")
    log(f"{name}: SHA-256 matches the release")
    return tarball


def runtime_requirements(dest: str) -> str:
    keep, dropped = [], set()
    for line in open(os.path.join(ROOT, "backend", "requirements.txt")):
        name = line.split("#")[0].strip().split(";")[0]
        pkg = name.split("[")[0].split("=")[0].split(">")[0].split("<")[0].strip().lower()
        if pkg in DEV_ONLY:
            dropped.add(pkg)
            continue
        keep.append(line)
    if dropped != DEV_ONLY:  # requirements.txt changed: decide again what the app needs
        sys.exit(f"expected dev-only requirements {sorted(DEV_ONLY)}, found {sorted(dropped)}")
    with open(dest, "w") as fh:
        fh.writelines(keep)
    return dest


def python_exe(pydir: str) -> str:
    return os.path.join(pydir, "python.exe") if sys.platform == "win32" else os.path.join(pydir, "bin", "python3")


def stage(res: str, triple: str, web: str, build_dir: str, reuse_python: bool = False) -> None:
    """Fill `res` with python/ (interpreter + packages) and app/ (backend, frontend, launcher)."""
    py = python_exe(os.path.join(res, "python"))
    if not (reuse_python and os.path.exists(py)):
        shutil.rmtree(res, ignore_errors=True)
        os.makedirs(res)
        safe = {"filter": "data"} if hasattr(tarfile, "data_filter") else {}  # Python 3.12+/backports
        with tarfile.open(get_python(triple, os.path.join(build_dir, "downloads"))) as t:
            t.extractall(res, **safe)
        reqs = runtime_requirements(os.path.join(build_dir, "requirements-app.txt"))
        run([py, "-m", "pip", "install", "--disable-pip-version-check", "--no-warn-script-location", "-r", reqs])
    app = os.path.join(res, "app")
    shutil.rmtree(app, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "backend", "forge"), os.path.join(app, "forge"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(web, os.path.join(app, "web"))
    shutil.copy2(os.path.join(ROOT, "desktop", "launcher.py"), os.path.join(app, "launcher.py"))
    shutil.copy2(os.path.join(ROOT, "LICENSE"), os.path.join(res, "LICENSE"))
    run([py, "-m", "compileall", "-q", app])  # the app may run from a read-only place


def package_macos(build_dir: str, triple: str, web: str, reuse_python: bool) -> str:
    app = os.path.join(build_dir, "FORGE.app")
    contents = os.path.join(app, "Contents")
    if not reuse_python:
        shutil.rmtree(app, ignore_errors=True)
    stage(os.path.join(contents, "Resources"), triple, web, build_dir, reuse_python)
    os.makedirs(os.path.join(contents, "MacOS"), exist_ok=True)
    exe = os.path.join(contents, "MacOS", "FORGE")
    with open(exe, "w") as fh:
        fh.write('#!/bin/sh\nR="$(cd "$(dirname "$0")/../Resources" && pwd)"\n'
                 'exec "$R/python/bin/python3" -I "$R/app/launcher.py" "$@"\n')
    os.chmod(exe, 0o755)
    with open(os.path.join(contents, "Info.plist"), "wb") as fh:
        plistlib.dump({
            "CFBundleName": "FORGE", "CFBundleDisplayName": "FORGE", "CFBundleExecutable": "FORGE",
            "CFBundleIdentifier": "io.github.fink827.forge", "CFBundlePackageType": "APPL",
            "CFBundleShortVersionString": VERSION, "CFBundleVersion": VERSION,
            "LSMinimumSystemVersion": "11.0", "NSHighResolutionCapable": True,
        }, fh)
    return app


def package_folder(build_dir: str, triple: str, web: str, name: str, reuse_python: bool) -> str:
    top = os.path.join(build_dir, name)
    stage(top, triple, web, build_dir, reuse_python)
    if sys.platform == "win32":
        with open(os.path.join(top, "FORGE.cmd"), "w") as fh:
            fh.write('@echo off\r\nstart "" "%~dp0python\\pythonw.exe" -I "%~dp0app\\launcher.py"\r\n')
    else:
        exe = os.path.join(top, "forge")
        with open(exe, "w") as fh:
            fh.write('#!/bin/sh\nR="$(cd "$(dirname "$0")" && pwd)"\n'
                     'exec "$R/python/bin/python3" -I "$R/app/launcher.py" "$@"\n')
        os.chmod(exe, 0o755)
    return top


def archive(build_dir: str, built: str, suffix: str) -> str:
    dist = os.path.join(build_dir, "dist")
    os.makedirs(dist, exist_ok=True)
    base = os.path.join(dist, f"FORGE-{VERSION}-{suffix}")
    if sys.platform == "darwin":
        src = os.path.join(build_dir, "dmg-root")
        shutil.rmtree(src, ignore_errors=True)
        os.makedirs(src)
        run(["ditto", built, os.path.join(src, "FORGE.app")])
        os.symlink("/Applications", os.path.join(src, "Applications"))
        out = base + ".dmg"
        if os.path.exists(out):
            os.remove(out)
        run(["hdiutil", "create", "-volname", "FORGE", "-srcfolder", src, "-format", "UDZO", "-ov", out])
        shutil.rmtree(src)
    elif sys.platform == "win32":
        out = base + ".zip"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for d, _, files in os.walk(built):
                for f in files:
                    p = os.path.join(d, f)
                    z.write(p, os.path.relpath(p, build_dir))
    else:
        out = base + ".tar.gz"
        with tarfile.open(out, "w:gz") as t:
            t.add(built, arcname=os.path.basename(built))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--build-dir", default=os.path.join(ROOT, "desktop", "build"))
    ap.add_argument("--skip-frontend", action="store_true", help="reuse the frontend from an earlier build")
    ap.add_argument("--no-archive", action="store_true", help="stop before making the .dmg/.zip/.tar.gz")
    ap.add_argument("--reuse-python", action="store_true",
                    help="keep the bundled Python and packages from an earlier build; refresh only the app files")
    a = ap.parse_args()
    key = (sys.platform, platform.machine().lower())
    if key not in TARGETS:
        sys.exit(f"no desktop build for {key}; supported: {sorted(TARGETS)}")
    triple, suffix = TARGETS[key]
    build_dir = os.path.abspath(a.build_dir)
    os.makedirs(build_dir, exist_ok=True)

    web = os.path.join(build_dir, "frontend-src", "out") if a.skip_frontend else build_frontend(build_dir)
    if not os.path.exists(os.path.join(web, "index.html")):
        sys.exit(f"{web}/index.html missing: build the frontend first")
    if sys.platform == "darwin":
        built = package_macos(build_dir, triple, web, a.reuse_python)
    else:
        built = package_folder(build_dir, triple, web, "FORGE" if sys.platform == "win32" else "forge",
                               a.reuse_python)
    log(f"built {built} ({mb(du(built))} on disk)")
    if not a.no_archive:
        out = archive(build_dir, built, suffix)
        log(f"download: {out} ({mb(du(out))})")


if __name__ == "__main__":
    main()
