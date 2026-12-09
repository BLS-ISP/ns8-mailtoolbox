# Changelog

All notable changes to **NS8 Mail Toolbox (`ns8-mail-toolbox`)** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.9] - 2026-12-09

### Security
- **Debian 13 Trixie Multi-Stage Runtime & OS CVE Remediation (`app/Containerfile`):**
  - Migrated `mail-toolbox-app` from Debian 12 Bookworm (`python:3.12-slim-bookworm`) to a hardened multi-stage **Debian 13 Trixie (`docker.io/library/python:3.12-slim-trixie`)** image running `apt-get dist-upgrade -y` during assembly, remediating fixable Debian OS package advisories and eliminating legacy Bookworm unfixable library CVEs (`zlib1g` `CVE-2023-45853`, `libsqlite3-0` `CVE-2025-7458`).
- **Zero-`pip` Production Image & Upgraded Python Dependencies (`app/backend/requirements.txt`):**
  - Isolated wheel/dependency installation into a dedicated `/opt/venv` builder stage and stripped `pip`, `setuptools`, `wheel`, and `ensurepip` from both `/opt/venv` and system Python in the final runtime layer (eliminating `pip` package CVEs in production), while upgrading pinned runtime libraries including `cryptography >= 50.0.0` (remediating `CVE-2026-69247`).

### Added
- **Live OCI Image Trivy Vulnerability Audit in CI (`.github/workflows/build-images.yml`):**
  - Added automated Aquasecurity Trivy (`v0.35.0`) OCI container image scanning (`scan-type: "image"`) against `mail-toolbox-app:<tag>` right after Buildah pushes, emitting both a `CRITICAL,HIGH` table report and a machine-parsed JSON posture summary (`CRITICAL` / `HIGH` / `MEDIUM` / `LOW` / `Fixable` counts + GitHub Actions Step Summary table + downloadable JSON artifact) alongside CycloneDX SBOM release attachments.
- **Explicit Image-Pull Guard on In-Place Upgrades (`imageroot/update-module.d/20restart`):**
  - Added an idempotent `podman image exists "${MAIL_TOOLBOX_APP_IMAGE}" || podman pull "${MAIL_TOOLBOX_APP_IMAGE}"` verification step in `update-module.d/20restart` so `--pull=missing` systemd restarts always switch cleanly to the upgraded runtime container while preserving existing SQLite WAL databases and `0600` secrets.

---

## [1.0.8] - 2026-12-09

### Added
- **High-DPI App Icons, Multi-Size Favicon & Software Center Gallery (`screenshots/`):**
  - Synced the `256x256` RGBA Mail Toolbox icon into `ui/src/assets/module_default_logo.png`, generated a multi-resolution (`16x16`–`64x64`) `ui/public/favicon.ico`, and added 4 high-DPI `1280x960` Software Center feature screenshots (`screenshots/01..04.png`).
- **NS8 Global Search, Source Package Metadata & Weblate Dynamic Locale Support:**
  - Populated `ui/public/shortcuts.json` (`en`/`de`) for NS8 Global Search (`Ctrl+Shift+F`), added the `software_center.source_package` row in `ui/src/views/About.vue`, updated `ui/public/metadata.json` (`categories: ["collaboration", "office"]` and `terms_url` pointing to `PRIVACY.md`), and enabled dynamic `loadLanguage()` loading in `ui/src/App.vue` for future Weblate locales.
- **Cluster SMTP Smarthost Discovery & Fallback (`smarthost-changed`):**
  - Extended `imageroot/bin/discover-services` to discover cluster SMTP Smarthost settings via `agent.get_smarthost_settings(rdb)` (`config/discovery_smarthost.env`, `0600`), added `imageroot/events/smarthost-changed/10reload`, and added automatic cluster Smarthost fallback in `deliver_smtp_raw` when primary `ns8-mail` submission is unavailable.
- **Certification Governance, CycloneDX SBOM, Trivy & Official NS8 QEMU Test Workflow:**
  - Added [`PRIVACY.md`](./PRIVACY.md) (GDPR / self-hosted data processing terms), [`SECURITY.md`](./SECURITY.md), [`CONTRIBUTING.md`](./CONTRIBUTING.md), [`TESTING.md`](./TESTING.md), [`renovate.json`](./renovate.json), `app/backend/requirements-dev.txt`, Aquasecurity Trivy scanning + CycloneDX SBOM (`mail-toolbox-sbom.cdx.json`) generation & release attachment in `.github/workflows/build-images.yml`, and on-demand NS8 QEMU + Robot Framework live cluster testing in `.github/workflows/test-module.yml`.

### Changed
- Adopted standard NethServer 8 **unprefixed SemVer git tags (`1.0.8`)** matching `repodata.json` OCI tags so `NethServer/ns8-apps` resolves release timestamps (`released_at`) accurately (workflows continue accepting both `[0-9]*` and legacy `v*` tags).
- Replaced the short license notice with the full verbatim **GNU General Public License v3.0** text in [`LICENSE`](./LICENSE) (`spdx_id: "GPL-3.0"`) and added `SPDX-License-Identifier: GPL-3.0-or-later` headers across `build-images.sh`, `imageroot/**`, `app/backend/**`, `app/Containerfile`, `app/frontend/src/**`, and `ui/src/**`.
- Set `productionSourceMap: false` in `ui/vue.config.js` (shrinking the extracted `/ui` OCI layer by >75%), pinned `python:3.12-slim-bookworm` + `HEALTHCHECK` in `app/Containerfile`, and separated production vs test Python dependencies.

### Fixed
- Fixed the double-prefixed `"logo"` path (`"logo.png"`), dynamic `screenshots/*.png` indexing, and `imapsync@any:reader` label synchronization in `.github/workflows/publish-ns8-repo.yml`, ensuring crisp app icons across NS8 Installed Applications, the 9-dots App Launcher, `About.vue`, and Software Center repositories.

---

## [1.0.7] - 2026-11-24

### Added
- Optional `{"force_refresh": true}` input schema (`imageroot/actions/list-quarantine/validate-input.json`) and `?force_refresh=true` backend query parameter (`GET /api/internal/quarantine`), paired with a 30-second in-memory quarantine scan cache invalidated automatically on release, digest, or allowlist rescue operations.

### Changed
- **High-Throughput Multi-Mailbox Quarantine & Digest Scanning (`quarantine_service.py`):**
  - Replaced sequential N+1 per-message IMAP `FETCH` calls with chunked **batch `UID FETCH uid1,uid2,... (UID BODY.PEEK[HEADER])`** requests (50 UIDs per batch), newest-`max_uids` slicing, and `SINCE` date-window filtering (`since_days=14` for daily digests).
  - Parallelized `list_admin_quarantine` and `run_quarantine_digest` across mailboxes via `ThreadPoolExecutor(max_workers=6)` with a 20-second soft wall-clock deadline on admin scans so slow or hung mailboxes never time out the UI.
  - Lazy-loaded the Cockpit **Quarantine** tab in `ui/src/views/MailTracking.vue` so opening Tab 1 (`Mail Tracking` search) no longer triggers an eager IMAP quarantine scan, and increased `list-quarantine/20read` (`90`s) and `run-digest-now/20write` (`180`s) HTTP proxy timeouts.

### Fixed
- **Eliminated `list-quarantine` Timeouts on Active Directory / Multi-Mailbox Servers:**
  - `build_base_mailbox_map` (`app/backend/service.py`) now treats `mailboxes_cache.json` (`ns8-mail` `list-user-mailboxes`) as authoritative when populated instead of appending non-mailbox AD accounts (`Guest`, `krbtgt`, service/VPN accounts) that triggered Dovecot's 2-second authentication-failure tarpit, while `list_admin_quarantine`, `run_quarantine_digest`, and `rescue_allowlisted_junk_messages` skip disabled mailboxes (`enabled: false`) and `open_master_imap` avoids duplicate login retries on `AUTHENTICATIONFAILED`.
  - `check_and_run_scheduled_digest` (`app/backend/reconciler.py`) now records `digest_last_scheduled_date` **only after** `run_quarantine_digest()` succeeds and applies a 15-minute error retry cooldown so transient failures at the scheduled time retry automatically instead of skipping the day.
  - Guarded unconfigured module state in `imageroot/actions/run-digest-now/20write` to return an empty summary cleanly instead of raising `KeyError`.

---

## [1.0.6] - 2026-11-24

### Added
- **Unified Carbon-Inspired System Email Design (`app/backend/email_templates.py`):**
  - Responsive stacked card-row layout (`max-width: 680px`, `table-layout: fixed`) for **Spam Quarantine Digests** engineered for SOGo Webmail 3-pane views, Outlook, Apple Mail, Thunderbird, and mobile clients, featuring color-coded spam score badges, human-readable local timezone timestamps (`ZoneInfo`), a 50-item display cap with overflow summary banner, and Cockpit-only safe fallback when `portal_enabled` is disabled.
  - Multipart **Plaintext + HTML** diagnostic templates (`border-top: 4px solid #da1e28`) for **External POP3/IMAP Connector Failure Alerts** and **NS8 IMAP-Sync (`ns8-imapsync`) Task Failure Alerts**.
  - Automatic real mail domain resolution (`resolve_sender_domain`, stripping internal `ad.`/`ldap.` directory prefixes) plus standard `Date`, `Message-ID`, `Auto-Submitted: auto-generated`, `Precedence: bulk`, `X-Auto-Response-Suppress: All`, and `X-NS8-Mail-Toolbox` headers.

### Changed
- `fetch_user_junk_items` now fetches message headers via `BODY.PEEK[HEADER]` (with `(RFC822)` fallback) instead of downloading full spam MIME bodies and attachments during `Junk` folder scans.

### Fixed
- **Eliminated 998-Byte `8bit` HTML Line-Splitting Corruption:** Formatted outgoing HTML emails with clean multi-line breaks (`< 200` chars/line) and `quoted-printable` transfer encoding (`cte="quoted-printable"`) on both plaintext and HTML MIME parts so RFC 5321 line-length limits never split HTML tags, CSS attributes, or release URLs in Webmail.
- **Direct `INBOX` Delivery & Self-Digest Loop Prevention:** Quarantine Digests and local administrator failure alerts are now delivered directly into `INBOX` via Dovecot Master-User IMAP `APPEND` (with SMTP fallback for external addresses), bypassing Rspamd false-positive spam scoring on digest summaries, while `Junk` folder scans explicitly skip `X-NS8-Mail-Toolbox` system messages.

---

## [1.0.5] - 2026-11-21

### Added
- Optional `{"force_refresh": true}` input schema (`validate-input.json`) on `list-mailboxes` and `list-connectors` so manual **Refresh** clicks in NS8 Cockpit trigger an immediate live cache update while standard view loads remain zero-subtask cache hits.
- CLI flags `--min-age <seconds>` and `--skip-imapsync` on `imageroot/bin/sync-mailboxes-cache` for fine-grained TTL-gated synchronization.
- Persistent Rspamd endpoint discovery cache (`./config/discovery_cache.json`, `0600`, `3600`s TTL) shared across `get-configuration`, `discover-mail-instance`, and `configure-module`.
- Permanent AST and UI task static guards in `tests/verify_ns8_rules.py` plus end-to-end TTL caching tests in `tests/test_v105_notification_and_cache_ttl_e2e.py`.

### Changed
- **>90% Reduction in NS8 Sub-Task & `responses` Traffic:**
  - `list-mailboxes/20read` and `list-connectors/20read` now serve fresh caches (`< 300`s / 5 minutes) with **zero** child `agent.tasks.run` invocations.
  - `get-configuration/20read` performs **zero** `get-filter-configuration` sub-tasks once the module is configured or cached.
  - `toolbox_imapsync.discover_imapsync_bridge` always reads local Redis topology (`0` NS8 tasks) and only invokes `list-tasks` on coupled `ns8-imapsync` instances (`only_coupled=True`).
  - `mail-toolbox-sync.timer` interval relaxed from `10min` to `60min`, with `imageroot/update-module.d/20restart` automatically rescheduling the active user timer on in-place upgrades.
  - `app/backend/reconciler.py` splits background execution into a lightweight `60`s local SQLite tick (scheduled quarantine digest, due POP3/IMAP connectors, `ns8-imapsync` failure alerts) and a throttled `300`s network ManageSieve/IMAP reconciliation pass.
  - Cockpit `Status.vue` skips mailbox, signature, and connector queries until initial module configuration is saved.

### Fixed
- **Eliminated Untitled Cluster-Admin Toast Notifications:** Added `extra={"isNotificationHidden": True}` to **100% (`11/11`)** of internal `agent.tasks.run(...)` calls across `imageroot/` and `isNotificationHidden: true` to **`40/41`** Cockpit UI tasks across `ui/src/**` (leaving only `configure-module` in `Settings.vue` visible in NS8's task drawer), preventing background timer and read/row actions from broadcasting untitled completion banners across Cluster-Admin tabs.

---

## [1.0.4] - 2026-11-20

### Added
- **NS8 IMAP-Sync (`ns8-imapsync`) Sync Bridge:**
  - Added `imapsync@any:reader` to `org.nethserver.authorizations` in `build-images.sh`.
  - Added `imageroot/bin/toolbox_imapsync.py` to discover installed `imapsync*` instances from cluster Redis, resolve UI names and `ns8-mail` coupling (`MAIL_SERVER`), normalize `user_properties` sync tasks (protocol/SSL/TLS, cron schedule, folder exclusions, Sieve filter flag, remote/local deletion policies, running state, last exit code, and timestamp), and persist `./config/imapsync_cache.json` (`0600`).
  - Unified `Connectors.vue` and `Status.vue` in NS8 Cockpit (`ui/src/utils/imapsyncBridge.js` + `ui/src/components/ImapsyncLogModal.vue`) to display `ns8-imapsync` tasks alongside native POP3/IMAP connectors with direct **Run now (`start-task`)**, **Stop (`stop-task`)**, **Live Log (`get-log`)**, coupled/uncoupled filtering, and deep-link navigation to the `ns8-imapsync` app — including seamless Cockpit UI task fallback when `imapsync@any:reader` is absent after an in-place upgrade.
  - Extended `app/backend/connector_service.py` to monitor coupled `ns8-imapsync` task failures (`last_sync_exit_code != 0`) and send localized administrator alert emails to `admin_alert_email` with a 24-hour per-task cooldown.
  - Added wire-protocol and Node.js normalization E2E test suite (`tests/test_v104_imapsync_bridge_e2e.py`).

---

## [1.0.3] - 2026-11-20

### Added
- Instant **`EN | DE`** language switcher in the NS8 Cockpit side menu (`ui/src/components/AppSideMenuContent.vue`) with `localStorage` persistence (`ns8_mail_toolbox_cockpit_lang`) and live tracking of NS8 Cockpit shell language changes.
- Localized (`EN` / `DE`) HTML & plaintext system emails for the Daily Spam Quarantine Digest (`quarantine_service.py`) and Connector / IMAP-Sync Failure Alerts (`connector_service.py`).
- Dual-default out-of-office templates seeded out of the box (`default_en` as primary default alongside `default_de`).

### Changed
- Switched the default language across the NS8 Cockpit UI (`ui/`), the Secretariat Web Portal & Two-Step Quarantine Release SPA (`app/frontend/`), and backend system notifications from German (`de`) to **English (`en`)** while maintaining 100% `en`/`de` translation key parity.

---

## [1.0.2] - 2026-11-20

### Added
- Dedicated `imageroot/bin/wait-healthy` Python health-check script polling `http://127.0.0.1:${WEB_TCP_PORT}/api/health` in `ExecStartPost` without fragile systemd shell quoting.
- Automatic Podman 5 `pasta:--map-gw` (`host.containers.internal`) vs Podman 4 `slirp4netns:allow_host_loopback=true` (`10.0.2.2`) runtime detection in `imageroot/bin/discover-services` and `app/backend/config.py`.

### Fixed
- Hardened `imageroot/systemd/user/mail-toolbox.service` and `mail-toolbox-sync.service` to follow NS8 3.20+ rootless systemd conventions (`%E/state` paths, `PODMAN_SYSTEMD_UNIT=%n`, `--conmon-pidfile`, `--cidfile`, `--cgroups=no-conmon`, `Type=forking`, `Restart=always`, and removal of deprecated env-dump calls).

---

## [1.0.1] - 2026-11-20

### Added
- Live `discover-mail-instance` NS8 action (`imageroot/actions/discover-mail-instance/20read`) and shared `imageroot/bin/toolbox_discovery.py` helper to auto-discover Rspamd URLs, LDAP/AD schema, and groups (with resolved member counts and built-in Windows AD system group classification) as soon as an admin selects an `ns8-mail` server in **Settings** — even before initial configuration save.
- Optional Secretariat Web Portal toggle (`portal_enabled`) allowing Cockpit-only deployments without allocating a public Traefik hostname, plus empty `allowed_groups` support.
- Rspamd HTTP Basic Auth (`rspamd_user` + `rspamd_password` for Traefik `forward_auth`), self-signed TLS support (`rspamd_tls_verify=false` default), URL normalization, and split-DNS / hairpin-NAT local gateway fallback.
- Full Enterprise Active Directory authentication and group resolution (`app/backend/auth.py`): multi-level nested groups (`1.2.840.113556.1.4.1941` + iterative BFS), `primaryGroupID` / `objectSid` RIDs (e.g. `Domain Users`), custom `userPrincipalName` (`user@upn.domain`), and `DOMAIN\user` login formats.

---

## [1.0.0] - 2026-11-20

### Added
- Initial stable release of **NS8 Mail Toolbox (`ns8-mail-toolbox`)** published to `ghcr.io/bls-isp/mail-toolbox` / `ghcr.io/bls-isp/mail-toolbox-app` and indexed in the `BLS-ISP/ns8-nethforge` NethServer 8 Software Center repository:
  - **Delegated Sick-Leave & Forwarding Secretariat Portal** (`Vue 3 + Vite`) behind Traefik with AD/LDAP group RBAC, audit logging, and non-destructive Dovecot ManageSieve (`<user>*vmail`) coexistence with `sogo.sieve`.
  - **Central Before-DKIM Postfix Signature Milter** (`asyncio` binary Milter on `:8090`) with AD/LDAP attribute placeholders, conditional blocks, smart empty-line removal, reply-chain deduplication, attachment/`cid:` safety, and automatic multi-node NS8 WireGuard VPN IP binding.
  - **Daily Spam Quarantine Digest & Two-Step Self-Service Release** scanning Dovecot `Junk` folders via Master-User IMAP, with link-scanner-safe preview (`GET /api/quarantine/token/{token}`), explicit confirmation (`POST /api/quarantine/action`), `imapsieve` ham learning, and per-user sender allowlists.
  - **Rspamd Mail-Tracking Search** with persistent deduplicated SQLite history (`mail_history_cache`) and optional read-only Secretariat Portal access (`portal_tracking_enabled`).
  - **External POP3/IMAP Mail Connectors** with Fernet-encrypted credentials at rest, UID/UIDL deduplication, connection testing, manual sync, and failure alert emails.
  - Complete NS8 rootless lifecycle support: online SQLite Restic backups (`module-dump-state`), `restore-module`, `clone-module` (cluster node migration), `update-module.d/20restart`, cluster event handlers (`mail-settings-changed`, `user-domain-changed`), and clean Sieve restoration on `destroy-module`.

[1.0.9]: https://github.com/BLS-ISP/ns8-mailtoolbox/releases/tag/1.0.9
[1.0.8]: https://github.com/BLS-ISP/ns8-mailtoolbox/releases/tag/1.0.8
[1.0.7]: https://github.com/BLS-ISP/ns8-mailtoolbox/releases/tag/v1.0.7
[1.0.6]: https://github.com/BLS-ISP/ns8-mailtoolbox/releases/tag/v1.0.6
[1.0.5]: https://github.com/BLS-ISP/ns8-mailtoolbox/releases/tag/v1.0.5
[1.0.4]: https://github.com/BLS-ISP/ns8-mailtoolbox/releases/tag/v1.0.4
[1.0.3]: https://github.com/BLS-ISP/ns8-mailtoolbox/releases/tag/v1.0.3
[1.0.2]: https://github.com/BLS-ISP/ns8-mailtoolbox/releases/tag/v1.0.2
[1.0.1]: https://github.com/BLS-ISP/ns8-mailtoolbox/releases/tag/v1.0.1
[1.0.0]: https://github.com/BLS-ISP/ns8-mailtoolbox/releases/tag/v1.0.0
