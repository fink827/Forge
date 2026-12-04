# FORGE: third-party software and licences

FORGE's own code is under the MIT licence ([`LICENSE`](LICENSE)). FORGE uses the open-source
software below, each under its own licence. This file lists them, says which ones a download of
FORGE contains, and where their source code is. It is not legal advice.

## What each way of getting FORGE contains

| Way | Contains third-party software? |
|---|---|
| Source code (this repository) | No. `pip` and `npm` install the libraries below on your machine. |
| Website | Nothing is distributed to visitors except the compiled web page (the frontend libraries in the second table, inside its JavaScript, and the two fonts). |
| Docker images (built by you with `docker compose`) | Yes: every backend library below, including gmsh. Built on your machine, not published by us. |
| **Desktop app (macOS download)** | **Yes: a CPython interpreter and every backend library below, including gmsh (GPL-2.0-or-later) and casadi (LGPL-3.0-or-later)**, plus the compiled web page. |

## Backend (Python)

| Library | Version (pinned in `backend/requirements.txt`, or as built) | Licence | Source |
|---|---|---|---|
| CadQuery | 2.8.0 | Apache-2.0 | <https://github.com/CadQuery/cadquery> |
| OCP (cadquery-ocp) with OpenCascade Technology 7.9 | 7.9.3.1.1 | OCP: Apache-2.0; OCCT: LGPL-2.1 with the OCCT exception | <https://github.com/CadQuery/OCP>, <https://dev.opencascade.org> |
| **gmsh** | 4.15.2 | **GPL-2.0-or-later** | <https://gmsh.info/src/gmsh-4.15.2-source.tgz> |
| casadi (loaded by CadQuery) | 3.8.2 | LGPL-3.0-or-later | <https://github.com/casadi/casadi/releases/tag/3.8.2> |
| scikit-fem | 12.0.2 | BSD-3-Clause | <https://github.com/kinnala/scikit-fem> |
| pyamg | 5.4.1 | MIT | <https://github.com/pyamg/pyamg> |
| scikit-image | 0.26.0 | BSD-3-Clause | <https://github.com/scikit-image/scikit-image> |
| NumPy, SciPy | as installed | BSD-3-Clause | <https://numpy.org>, <https://scipy.org> |
| FastAPI | 0.162.0 | MIT | <https://github.com/fastapi/fastapi> |
| Uvicorn | as installed | BSD-3-Clause | <https://github.com/encode/uvicorn> |
| Pydantic | as installed | MIT | <https://github.com/pydantic/pydantic> |
| Anthropic Python SDK | 2.6.0 | MIT | <https://github.com/anthropics/anthropic-sdk-python> |
| ReportLab | as installed | BSD-3-Clause | <https://www.reportlab.com> |
| CPython (desktop app), built by python-build-standalone | 3.12 | PSF licence (python-build-standalone: MPL-2.0 for its build scripts) | <https://github.com/astral-sh/python-build-standalone> |

Test-only, not in any download: pytest (MIT), pypdfium2 (Apache-2.0 / BSD-3-Clause), httpx
(BSD-3-Clause).

## Frontend (JavaScript), compiled into the web page

| Library | Licence |
|---|---|
| Next.js, React, React DOM | MIT |
| three.js, React Three Fiber, drei | MIT |
| Zustand, clsx | MIT |
| lucide-react (icons) | ISC |
| Tailwind CSS | MIT |
| Libre Franklin and Source Code Pro fonts (served through `next/font`) | SIL Open Font License 1.1 |

Development tools (TypeScript, ESLint, Playwright) are not part of the page.

## Deployment

The website's HTTPS proxy is the official Caddy image (`caddy:2.11.7`, Apache-2.0); the backend
image is based on `python:3.12-slim` and the frontend image on `node:22-alpine`.

## Data and dimensions

- GT2 pulley grooves use the community-measured dimensions published with droftarts' parametric
  pulley generator (credited in `backend/forge/templates/pulley.py`).
- ISO thread, nut, bolt, screw and bearing dimensions come from the published standards' tables
  (ISO 68-1, 261, 4017, 4032, 4762, 15; ISO 286 fits).

## gmsh (GPL-2.0-or-later) in the desktop app

The desktop app contains gmsh 4.15.2 as published on PyPI (the `gmsh` wheel), unmodified. FORGE
runs it for finite-element meshing. gmsh is free software under the GNU General Public License,
version 2 or (at your option) any later version; it comes with no warranty. Its complete source
code for this version is at <https://gmsh.info/src/gmsh-4.15.2-source.tgz>, and FORGE's own
source code (MIT) is in this repository. The licence text is at
<https://www.gnu.org/licenses/old-licenses/gpl-2.0.html>. MIT is compatible with the GPL, so
the download can be passed on under the GPL's terms; FORGE's own files stay MIT.

casadi (LGPL-3.0-or-later) is likewise unmodified and loaded as a separate library; its source
is at the link in the table and its licence at <https://www.gnu.org/licenses/lgpl-3.0.html>.
