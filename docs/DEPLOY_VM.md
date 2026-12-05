# Deploying FORGE on one VM (the chosen setup)

Matthew chose this setup on 2026-11-12 (why: `DEPLOY.md`, "Recommended"). Everything runs on one
x86-64 Linux machine: the backend and frontend containers from `docker-compose.yml`, and Caddy
in front for HTTPS (`docker-compose.prod.yml`, `deploy/Caddyfile`). No API key goes on the
server: visitors bring their own, or use the offline parser.

**Done on a real host on 2026-12-01**: https://34-9-229-137.sslip.io, a Google Cloud e2-standard-2
(trial credit) with the Ubuntu 24.04 LTS Minimal x86/64 image. Steps 3–7 worked as written; the first
build took about 10 minutes. What differed:

- Step 7 needs a Python that can check HTTPS certificates. The python.org Python on the Mac has none
  installed (`CERTIFICATE_VERIFY_FAILED`); this works:
  `SSL_CERT_FILE=$(backend/.venv/bin/python -c "import certifi; print(certifi.where())") backend/.venv/bin/python backend/scripts/host_timing.py …`
- The host is 3–5 times slower than the development Mac (`docs/evidence/host-timing-defaults.md`),
  so `docker-compose.prod.yml` sets the site's own limits and hints: CAD builds up to 90 s,
  generative design at Draft and Fast only, the measured times in the app, a 5-minute guided demo.
  On another host, re-time it (step 7) and set those variables in `.env`.

Steps marked **(you)** need an account, a payment or a credential: only Matthew does those.

## 1. Rent the machine (you)

- **x86-64**, not ARM (gmsh and pyamg have no ARM Linux wheels: FEA and generative design would
  switch off). At least **2 vCPU and 4 GB RAM**, 40 GB disk. Ubuntu 24.04.
- Add your SSH public key when creating it.
- Firewall: allow inbound TCP 22, 80 and 443 (and UDP 443 for HTTP/3), nothing else.
- Note the public IPv4 address.

**Chosen (Matthew, 2026-11-12): the Google Cloud free trial, so nothing is paid.** New accounts
get $300 of credit for 90 days; Google says the trial account is never charged unless it is
upgraded by hand, and when the credit or the 90 days run out it closes and the VM stops
([trial terms](https://docs.cloud.google.com/free/docs/free-cloud-features)). Signing up needs a
card, as a temporary hold. Estimate (third-party list prices, not checked in Google's
calculator): e2-standard-2 about $0.067/hour, so roughly $150–170 of the credit over 90 days with
the disk and the IP address. **Do not click "Upgrade" / "Activate full account"**: that is what
would allow charges.

1. An SSH key on the Mac: `ssh-keygen -t ed25519 -C "forge-vm"` (Enter for the default file,
   then a passphrase). The text after the key, `forge-vm`, becomes the user name on the VM.
   **Already done** (checked 2026-11-30): `~/.ssh/id_ed25519.pub` exists on the Mac with the
   comment `forge-vm`; skip to 2.
2. [cloud.google.com/free](https://cloud.google.com/free) → start the free trial, then create a
   project `forge` and open Compute Engine → VM instances (enable the API when asked).
3. **Create instance:**
   - Name `forge`; region `us-central1` (any zone).
   - Machine configuration: E2 → **e2-standard-2** (2 vCPU, 8 GB). Provisioning model Standard,
     not Spot (Spot VMs can be stopped at any time).
   - OS and storage → Change: **Ubuntu**, **Ubuntu 24.04 LTS, x86/64** (not Arm64), Balanced
     persistent disk, 30 GB.
   - Networking: tick **Allow HTTP traffic** and **Allow HTTPS traffic** (ports 80 and 443; SSH
     on 22 is open by default).
   - Security → Manage access → SSH keys → Add item: paste the whole of
     `~/.ssh/id_ed25519.pub` (copy it with `pbcopy < ~/.ssh/id_ed25519.pub`; never the file
     without `.pub`).
4. VPC network → IP addresses: on the `forge` VM's external address, **Promote to static IP**,
   so the address (and the site's name below) survives a restart. It is paid from the credit.

On this VM you log in as `forge-vm`, not `root`: use `ssh forge-vm@<ip>` and `sudo` below.

## 2. A host name

Caddy needs a host name for the HTTPS certificate. Either:

- **Your own domain:** add an `A` record pointing at the IP, e.g. `forge.example.org`; or
- **No DNS at all:** `<ip with dashes>.sslip.io` resolves to that IP by itself, e.g.
  `203-0-113-7.sslip.io` for 203.0.113.7. Fine for a hackathon demo link.

Below, `<host>` is that name.

## 3. Install Docker and git

```bash
ssh forge-vm@<ip>
```

(`root@<ip>` on providers that log you in as root; then leave out `sudo`.)

```bash
sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2 git && sudo usermod -aG docker $USER && docker compose version
```

`docker compose version` must be 2.24 or newer (the overlay uses `!reset`). Log out and back in
once (`exit`, then `ssh` again) so `docker` works without `sudo`.

## 3b. Harden the host (do this before step 5)

The first website VM was taken over on 2026-12-02 through a remote-code-execution hole in the
Next.js version it ran (GHSA-9qr9-h5gf-34mp, fixed in 15.5.29) and used to mine crypto-currency.
Keep the host small and patched:

- **Firewall: inbound TCP 22, 80, 443 and UDP 443 only.** On Google Cloud that is the default
  network's SSH rule plus the HTTP/HTTPS tick boxes of step 1; delete any other allow rule
  (VPC network → Firewall). Only Caddy publishes ports (`docker-compose.prod.yml`); never add a
  `ports:` entry for the backend or the frontend. (Docker bypasses `ufw` for published ports,
  so the provider's firewall is the one that counts.)
- **No cloud credentials on the VM.** Code running on a Google Cloud VM can ask the metadata
  server for its service account's token. FORGE needs none: when creating the instance, Security
  → Identity and API access → Service account: **No service account** (or, on an existing VM,
  stop it and change that under Edit). Don't put a GitHub deploy key on it either while the
  repository is public (step 4's `git clone https://…` needs none).
- **SSH with keys only.** Google's Ubuntu images already refuse passwords; check with
  `sudo sshd -T | grep -E "passwordauthentication|permitrootlogin"` (`no`, and `no` or
  `prohibit-password`).
- **Automatic security updates for the OS:**

```bash
sudo apt-get install -y unattended-upgrades && sudo dpkg-reconfigure -f noninteractive unattended-upgrades && systemctl is-enabled unattended-upgrades
```

- **Redeploy when an advisory lands.** OS updates don't touch what is inside the containers. The
  repository's CI fails on a high or critical advisory in the frontend's runtime packages and on
  any known advisory in the backend's Python packages, a daily workflow (`.github/workflows/audit.yml`)
  checks again when nobody pushes, and Dependabot opens the update pull requests. When one of
  them flags something: merge the fix, then rebuild with fresh base images (`--pull`, see
  "Updating" below). If the site can't be patched the same day, stop it (`docker compose ... down`).
- Both containers run as unprivileged users (`forge`, uid 10001, and `node`), and Caddy limits
  request bodies to 24 MB and adds the usual security headers (`deploy/Caddyfile`). A `forge-data`
  volume created by an older image (root-owned) needs, once:
  `docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm --user root backend chown -R 10001:10001 /data`.
- **Signs of a compromise:** a CPU pinned at 100% with nobody using the site, unknown processes
  in `docker top <container>` or `top`, or outbound traffic the site doesn't make. Then stop the VM,
  don't reuse it or its disk, and deploy fresh from the repository.

## 4. Get the code

**While the repository is private, the simplest way: send it from the Mac** (no GitHub key on
the server, nothing for you to add on GitHub). The images are built from `backend/`,
`frontend/`, `deploy/` and the two Compose files only (nothing reads `docs/` or `.git` at run
time), about 0.7 MB packed. From the Mac:

```bash
cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge" && git archive main backend frontend deploy docker-compose.yml docker-compose.prod.yml | ssh forge-vm@<ip> "mkdir -p forge && cd forge && rm -rf backend frontend deploy && tar -x && echo $(git rev-parse --short main) > DEPLOYED_COMMIT"
```

It sends exactly what is committed on `main` (not uncommitted edits) and writes the commit it
sent to `~/forge/DEPLOYED_COMMIT`. The same command updates the server after a merge (it keeps
`~/forge/.env`); then run step 5's `docker compose … up -d --build` again.

Or, with git on the server: give it a read-only **deploy key** (you): on the server

```bash
ssh-keygen -t ed25519 -N "" -f ~/.ssh/forge_deploy && cat ~/.ssh/forge_deploy.pub
```

then GitHub → the repo → Settings → Deploy keys → Add, paste it, leave "Allow write access"
**unticked**. Then:

```bash
GIT_SSH_COMMAND="ssh -i ~/.ssh/forge_deploy" git clone git@github.com:fink827/Forge.git forge && cd forge && git config core.sshCommand "ssh -i ~/.ssh/forge_deploy"
```

Once the repository is public, `git clone https://github.com/fink827/Forge.git forge` is enough.

## 5. Start it

```bash
cd ~/forge && echo "FORGE_DOMAIN=<host>" > .env
```

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

The first build takes a while (CadQuery, gmsh and the Next.js build; CI takes 10–20 minutes on
2 vCPU). The backend image runs its own smoke test while building, so a missing library fails
the build instead of the first request. `.env` here only holds the host name; it is git-ignored.
**Never put `ANTHROPIC_API_KEY` in it** (or in `backend/.env`).

## 6. Check it

From your Mac:

```bash
curl https://<host>/api/health
```

It must show `"cad":"ok"`, `"fea":true`, `"generative":true` and `"configured":false` (no server
key). Then open `https://<host>` and run the guided demo once.

## 7. Re-time the limits on this machine

The 45 s CAD timeout, the 52-turn thread cap and the generative time hints were measured on the
Mac (audit A7). From your Mac, with nobody else using the site:

```bash
cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge" && python3 backend/scripts/host_timing.py https://<host> --label "<provider, plan, vCPU, RAM>" --out docs/evidence/host-timing.md
```

It takes about 10 minutes (add `--skip-high` to leave out the 3–5 minute generative run). Give
the report to the next Claude session: it decides whether `FORGE_CAD_TIMEOUT`, the thread cap or
the UI hints change, and re-checks REVIEW decision 14's gear pair (the report's last build row).

## Updating after a merge

```bash
cd ~/forge && git pull && docker compose -f docker-compose.yml -f docker-compose.prod.yml build --pull && docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

(`build --pull` also fetches the newest Python, Node and Caddy base images, with their security fixes.)

(If the code was sent from the Mac, step 4's `git archive` command replaces `git pull`.)

**Then recreate Caddy if `deploy/Caddyfile` changed** (always safe; a few seconds offline):

```bash
cd ~/forge && docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --force-recreate caddy
```

`up -d` leaves the Caddy container running because its image did not change, and step 4's
`git archive` replaces the Caddyfile with a new file, while a running container keeps the old one
mounted. On 2026-12-04 the site ran the new code with the old Caddyfile (no security headers, no
body limit) until Caddy was recreated. Check with `curl -sI https://<host>/`: it must show
`strict-transport-security` and `x-content-type-options`.

Projects, share links and stored FEA runs live in the `forge-data` volume and survive this.
Generative design results are kept there too (the last 64, `generative/` beside the database), so
their download links survive a restart (audit A8, fixed 2026-11-28).

## Logs, stopping, cost

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml logs --tail 100
```

`docker compose ... down` stops it (add `-v` only to delete all projects). The VM costs money
until you delete it at the provider, after the last judging that uses the site (at least Jan 19,
2027; [`TIMELINE.md`](TIMELINE.md)).
