"""Build the FORGE desktop app for the computer this runs on.

    python3 desktop/build.py [--build-dir DIR] [--skip-frontend] [--no-archive]
                             [--sign IDENTITY [--notary-profile NAME]]   (macOS)

What it makes (in DIR, default desktop/build; keep it outside iCloud on a Mac):
  macOS    FORGE.app, then FORGE-<version>-macos-<arch>.dmg
  Windows  FORGE\\ (FORGE.cmd + python\\ + app\\), then FORGE-<version>-windows-x64.zip
  Linux    forge/ (./forge + python/ + app/), then FORGE-<version>-linux-x64.tar.gz

How: the frontend is exported as static files (FORGE_DESKTOP=1), a relocatable CPython from
python-build-standalone (pinned release, SHA-256 checked) gets the backend's runtime requirements
(not the dev tools), and desktop/launcher.py starts it all on one localhost port. A real
interpreter, not a frozen one, because the backend starts worker processes with
multiprocessing "spawn" and runs gmsh as `python _gmsh_worker.py`.

macOS signing (optional): --sign "Developer ID Application: …" signs every binary inside with
the hardened runtime and a secure timestamp (desktop/macos/entitlements.plist), then the app;
--notary-profile NAME (a `xcrun notarytool store-credentials` profile in the login keychain)
also has Apple notarize the app and the .dmg and staples the tickets, so they open with a normal
double-click. --sign - makes an ad-hoc signature for testing the signed layout without a
certificate. Without --sign the app is unsigned.
"""
from __future__ import annotations

import argparse
import hashlib
import json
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
# in backend/requirements.txt for the tests only; the app doesn't need them. (httpx was here until
# 2026-12-05: forge/llm_compat.py now imports it at start-up, and the app without it did not start.)
DEV_ONLY = {"pytest", "pypdfium2"}
# Installed as dependencies but never loaded by FORGE: numba/llvmlite and the Jupyter viewer
# (trame and its web server) come with CadQuery, matplotlib and networkx/imageio/tifffile with
# scikit-image, pip only builds the bundle. Removing them is checked by running the whole backend
# test suite on the trimmed interpreter (2026-11-29). fontTools stays: ezdxf loads it.
UNUSED = ("llvmlite", "numba", "matplotlib", "mpl_toolkits", "contourpy", "kiwisolver", "cycler",
          "trame", "trame_client", "trame_common", "trame_components", "trame_server", "trame_vtk", "trame_vuetify",
          "wslink", "aiohttp", "aiohappyeyeballs", "aiosignal", "yarl", "multidict", "frozenlist", "propcache",
          "msgpack", "networkx", "imageio", "tifffile", "pip")


def log(msg: str) -> None:
    print(f"[build] {msg}", flush=True)


def run(cmd: list[str], check: bool = True, **kw) -> subprocess.CompletedProcess:
    log(" ".join(cmd) if len(cmd) < 12 else " ".join(cmd[:10]) + f" … ({len(cmd) - 10} more)")
    return subprocess.run(cmd, check=check, **kw)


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


def trim(pydir: str) -> int:
    """Remove the UNUSED packages (code and metadata) from the bundled interpreter; returns bytes freed."""
    import glob
    sp = (glob.glob(os.path.join(pydir, "lib", "python3*", "site-packages")) + glob.glob(os.path.join(pydir, "Lib", "site-packages")))[0]
    norm = {n.lower().replace("-", "_") for n in UNUSED}
    freed = 0
    for entry in os.listdir(sp):
        base = entry.split("-")[0] if entry.endswith(".dist-info") else entry
        if base.lower().replace("-", "_") in norm:
            path = os.path.join(sp, entry)
            freed += du(path)
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
    for script in ("pip", "pip3", "pip3.12", "numba", "pycc"):  # their command-line launchers
        for d in ("bin", "Scripts"):
            for ext in ("", ".exe"):
                f = os.path.join(pydir, d, script + ext)
                if os.path.isfile(f):
                    os.remove(f)
    left = [n for n in norm if os.path.exists(os.path.join(sp, n))]
    if left:
        sys.exit(f"trim left {left} in place")
    return freed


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
        log(f"removed packages FORGE never loads: {mb(trim(os.path.join(res, 'python')))}")
    app = os.path.join(res, "app")
    shutil.rmtree(app, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "backend", "forge"), os.path.join(app, "forge"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(web, os.path.join(app, "web"))
    shutil.copy2(os.path.join(ROOT, "desktop", "launcher.py"), os.path.join(app, "launcher.py"))
    shutil.copy2(os.path.join(ROOT, "LICENSE"), os.path.join(res, "LICENSE"))
    # third-party licences, incl. gmsh (GPL-2.0+) and casadi (LGPL-3.0+) whose wheels carry no licence file
    shutil.copy2(os.path.join(ROOT, "NOTICE.md"), os.path.join(res, "NOTICE.md"))
    # Precompile everything: the app runs with -B (never writes .pyc), because writing into a
    # signed app breaks its signature and a quarantined app may run from a read-only place.
    run([py, "-m", "compileall", "-q", app])
    # some packages ship deliberately invalid test files, so failures here are only reported
    run([py, "-m", "compileall", "-q", "-j", "0", os.path.join(res, "python")], check=False,
        stdout=subprocess.DEVNULL)


def package_macos(build_dir: str, triple: str, web: str, reuse_python: bool) -> str:
    app = os.path.join(build_dir, "FORGE.app")
    contents = os.path.join(app, "Contents")
    if not reuse_python:
        shutil.rmtree(app, ignore_errors=True)
    stage(os.path.join(contents, "Resources"), triple, web, build_dir, reuse_python)
    os.makedirs(os.path.join(contents, "MacOS"), exist_ok=True)
    exe = os.path.join(contents, "MacOS", "FORGE")
    arch = "arm64" if triple.startswith("aarch64") else "x86_64"
    run(["clang", "-O2", "-Wall", "-arch", arch, "-mmacosx-version-min=11.0", "-o", exe,
         os.path.join(ROOT, "desktop", "macos", "launcher_stub.c")])
    with open(os.path.join(contents, "Info.plist"), "wb") as fh:
        plistlib.dump({
            "CFBundleName": "FORGE", "CFBundleDisplayName": "FORGE", "CFBundleExecutable": "FORGE",
            "CFBundleIdentifier": "io.github.fink827.forge", "CFBundlePackageType": "APPL",
            "CFBundleShortVersionString": VERSION, "CFBundleVersion": VERSION,
            "LSMinimumSystemVersion": "11.0", "NSHighResolutionCapable": True,
        }, fh)
    return app


MACHO_THIN = {b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe"}
MACHO_FAT = {b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"}
MH_EXECUTE = 2


def macho_kind(path: str) -> str | None:
    """'exe' for a Mach-O executable, 'lib' for any other Mach-O file (dylib, Python extension),
    None for anything else."""
    with open(path, "rb") as fh:
        head = fh.read(32)
    if len(head) < 16:
        return None
    if head[:4] in MACHO_THIN:
        order = "little" if head[:4] in (b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe") else "big"
        return "exe" if int.from_bytes(head[12:16], order) == MH_EXECUTE else "lib"
    if head[:4] in MACHO_FAT:
        narch = int.from_bytes(head[4:8], "big")
        if not 0 < narch < 20:  # 0xcafebabe is also a Java class file, whose next field is a version
            return None
        offset = int.from_bytes(head[16:20], "big")  # the first architecture's slice
        with open(path, "rb") as fh:
            fh.seek(offset)
            sub = fh.read(16)
        order = "little" if sub[:4] in (b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe") else "big"
        return "exe" if len(sub) == 16 and int.from_bytes(sub[12:16], order) == MH_EXECUTE else "lib"
    return None


def sign_macos(app: str, identity: str) -> None:
    """Sign inside out: every Mach-O file in the bundle, then the bundle (which seals all other
    files as resources). Hardened runtime everywhere; entitlements only on executables."""
    entitlements = os.path.join(ROOT, "desktop", "macos", "entitlements.plist")
    base = ["codesign", "--force", "--options", "runtime", "--sign", identity,
            "--timestamp" if identity != "-" else "--timestamp=none"]
    libs, exes = [], []
    for d, _, files in os.walk(os.path.join(app, "Contents", "Resources")):
        for f in files:
            p = os.path.join(d, f)
            if os.path.islink(p):
                continue
            kind = macho_kind(p)
            if kind == "lib":
                libs.append(p)
            elif kind == "exe":
                exes.append(p)
    log(f"signing {len(libs)} libraries and {len(exes)} executables with {identity!r}")
    for i in range(0, len(libs), 150):
        run(base + libs[i:i + 150], stdout=subprocess.DEVNULL)
    for i in range(0, len(exes), 150):
        run(base + ["--entitlements", entitlements] + exes[i:i + 150], stdout=subprocess.DEVNULL)
    run(base + ["--entitlements", entitlements, app])
    run(["codesign", "--verify", "--deep", "--strict", "--verbose=1", app])


def notarize(path: str, profile: str) -> None:
    """Upload to Apple's notary service, wait for the verdict, and staple the ticket to `path`
    (an .app is sent as a zip; a .dmg as itself)."""
    upload = path
    if path.endswith(".app"):
        upload = path[:-4] + "-notarize.zip"
        run(["ditto", "-c", "-k", "--keepParent", path, upload])
    r = run(["xcrun", "notarytool", "submit", upload, "--keychain-profile", profile, "--wait",
             "--output-format", "json"], check=False, capture_output=True, text=True)
    try:
        result = json.loads(r.stdout)
    except ValueError:
        sys.exit(f"notarytool failed: {r.stderr.strip() or r.stdout.strip()}")
    log(f"notarization of {os.path.basename(path)}: {result.get('status')} (id {result.get('id')})")
    if result.get("status") != "Accepted":
        run(["xcrun", "notarytool", "log", result.get("id", ""), "--keychain-profile", profile], check=False)
        sys.exit("Apple did not accept the upload; the log above says which files and why")
    if upload != path:
        os.remove(upload)
    run(["xcrun", "stapler", "staple", path])


def package_folder(build_dir: str, triple: str, web: str, name: str, reuse_python: bool) -> str:
    top = os.path.join(build_dir, name)
    stage(top, triple, web, build_dir, reuse_python)
    if sys.platform == "win32":
        with open(os.path.join(top, "FORGE.cmd"), "w") as fh:
            fh.write('@echo off\r\nstart "" "%~dp0python\\pythonw.exe" -I -B "%~dp0app\\launcher.py"\r\n')
    else:
        exe = os.path.join(top, "forge")
        with open(exe, "w") as fh:
            fh.write('#!/bin/sh\nR="$(cd "$(dirname "$0")" && pwd)"\n'
                     'exec "$R/python/bin/python3" -I -B "$R/app/launcher.py" "$@"\n')
        os.chmod(exe, 0o755)
    return top


def archive(build_dir: str, built: str, suffix: str, identity: str | None = None,
            notary_profile: str | None = None) -> str:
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
        if identity and identity != "-":
            run(["codesign", "--force", "--timestamp", "--sign", identity, out])
        if notary_profile:
            notarize(out, notary_profile)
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
    ap.add_argument("--sign", metavar="IDENTITY",
                    help='macOS: codesign identity, e.g. "Developer ID Application: Name (TEAMID)"; - for ad-hoc')
    ap.add_argument("--notary-profile", metavar="NAME",
                    help="macOS: notarytool keychain profile; notarizes and staples the app and the .dmg")
    a = ap.parse_args()
    if (a.sign or a.notary_profile) and sys.platform != "darwin":
        sys.exit("--sign and --notary-profile are for macOS builds")
    if a.notary_profile and (not a.sign or a.sign == "-"):
        sys.exit("notarizing needs --sign with a Developer ID Application identity")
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
    if a.sign:
        sign_macos(built, a.sign)
        if a.notary_profile:
            notarize(built, a.notary_profile)
    log(f"built {built} ({mb(du(built))} on disk)")
    if not a.no_archive:
        out = archive(build_dir, built, suffix, a.sign, a.notary_profile)
        log(f"download: {out} ({mb(du(out))})")


if __name__ == "__main__":
    main()
