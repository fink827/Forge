# FORGE as a desktop app

The same FORGE as the website, running entirely on your own computer: nothing to install first
(no Python, no Node), no account, no API key. Your projects stay on your computer.

## Install and open

The apps are **not signed** (signing is a paid developer service), so each system asks once
before the first launch.

| System | Download | First launch |
|---|---|---|
| macOS, Apple Silicon (M1 or newer) | `FORGE-1.0.0-macos-arm64.dmg` | Open the .dmg, drag **FORGE** to **Applications**. In Applications, **right-click FORGE → Open → Open**. After that it opens normally. |
| Windows 10/11, 64-bit | `FORGE-1.0.0-windows-x64.zip` | Right-click the zip → **Extract All**. In the extracted folder, double-click **FORGE.cmd**. If Windows shows "Windows protected your PC", click **More info → Run anyway**. |
| Linux, x86-64 | `FORGE-1.0.0-linux-x64.tar.gz` | `tar xzf FORGE-1.0.0-linux-x64.tar.gz && ./forge/forge` (a desktop with X11 or Wayland and its usual GL libraries). |

A small **FORGE** window appears and FORGE opens in your web browser at
`http://127.0.0.1:47800/`. The first start takes up to a minute; later starts take seconds.
**Closing the small window (or Quit) stops FORGE.** Opening FORGE again while it runs just opens
the browser.

## Good to know

- **Size:** the macOS download is about 520–540 MB and takes 1.5 GB once installed (the build of
  `2a5cba3`, 2026-12-03: 536 MB; clean builds of nearly the same code have measured 518–536 MB,
  the disk image's compression varies, the installed size stays 1,489 MB). It carries its own Python, CAD kernel (OpenCascade with VTK, which CadQuery loads),
  meshing (gmsh) and solvers, which are most of that. Packages that come with those but that FORGE
  never loads (numba, matplotlib, CadQuery's Jupyter viewer, pip) are left out.
- **Quitting** (the Quit button, closing its window, Cmd-Q, Quit in the Dock, logging out) stops
  the server and the worker processes it started; nothing is left running.
- **Where your projects are kept:** macOS `~/Library/Application Support/FORGE`, Windows
  `%APPDATA%\FORGE`, Linux `~/.local/share/forge`. The log of the last run is `forge.log` there.
  Deleting the app does not delete them.
- **Offline:** everything works without internet. Requests are read by FORGE's offline
  interpreter; if you have your own key (Anthropic, or a free Google Gemini, Groq or OpenRouter
  key) you can paste it in **Settings**, and only then do requests go to that provider.
- **Share links** made in the desktop app point at your own computer, so they only open there.
  Use the website to share with others.
- Only your own computer can reach it (it listens on 127.0.0.1, not on your network).

## What is tested

`desktop/smoke_test.py` starts the built app the way a fresh computer would (no Python or Node
on the PATH, a new data folder) and checks: the health report (CAD kernel, FEA, generative design,
no server key), the pages served on the same port, a bracket built, an FEA run, a STEP export that
re-imports to the same volume, and a Draft generative design re-checked by the second solver.

| Build | Status |
|---|---|
| macOS, Apple Silicon | Built on an M-series Mac; rebuilt 2026-12-01 on `dd5ce4d` and the smoke test passed (started in 17 s on the first launch after the build, all checks, Draft generative 40 s, a clean stop by SIGTERM; 2026-11-28: 6 s and 30 s). The whole backend test suite passed on the app's own trimmed Python 3.12 (1072 tests on `84b230e`, 2026-11-30; 844 on `a442b90`, when it was also checked that none of the 27 removed packages was loaded by any of the 43 processes the tests started; on `84b230e` the trace again showed none of them). The UI was used from the app in a browser (a part built, a share link opened). Not yet checked: opening the downloaded .dmg by double-click on a second user account. |
| Windows x64, Linux x64 | The GitHub Actions workflow **Desktop app** (started by hand) builds each on its own runner and runs the same smoke test. Not run yet. |

## Building it yourself

Needs Python 3.9+ and Node.js 20+ (for the build only; the result needs neither).

```bash
cd frontend && npm ci && cd ..
python3 desktop/build.py --build-dir ~/forge-desktop-build
python3 desktop/smoke_test.py ~/forge-desktop-build/FORGE.app --generative
```

On a Mac, keep the build folder outside iCloud-synced folders (Desktop, Documents): it is
large.

**Signed and notarized Mac build** (needs an Apple Developer Program membership): create a
"Developer ID Application" certificate (Xcode → Settings → Accounts → Manage Certificates → +)
and store a notarization profile once with
`xcrun notarytool store-credentials forge-notary --apple-id <Apple ID> --team-id <Team ID>`
(it asks for an app-specific password). Then:

```bash
python3 desktop/build.py --build-dir ~/forge-desktop-build --sign "Developer ID Application: <Name> (<Team ID>)" --notary-profile forge-notary
```

It signs every binary in the app with the hardened runtime and a secure timestamp
(`desktop/macos/entitlements.plist`), has Apple notarize the app and the .dmg, and staples both
tickets. `--sign -` makes an ad-hoc signature, to test the signed layout without a certificate
(the smoke test passes on it, 2026-11-27). The main executable is a small compiled program
(`desktop/macos/launcher_stub.c`) that starts the bundled Python with `-I -B`: the app never
writes into itself, so its signature stays valid. The CI workflow builds unsigned Mac apps; no
certificate is stored in GitHub. How it works: `frontend` is exported as static files (`FORGE_DESKTOP=1`), a relocatable
CPython 3.12 from [python-build-standalone](https://github.com/astral-sh/python-build-standalone)
(pinned release, SHA-256 checked) gets the backend's runtime requirements, and
`desktop/launcher.py` serves the API and the pages on one localhost port
(`backend/forge/static_site.py`).
