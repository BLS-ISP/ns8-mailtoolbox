# Security Policy

## Supported Versions

Security fixes are published as stable Semantic Versioning releases in the `1.0.x` series and indexed automatically in the NS8 Software Center repository.

| Version | Supported |
| :--- | :--- |
| `1.0.x` (latest release) | Yes |
| `< 1.0.9` | Upgrade to latest `1.0.x` |

---

## Security Architecture Highlights

- **Rootless Isolation (`org.nethserver.rootfull=0`):** Runs inside an unprivileged Linux user namespace (`mail-toolbox<N>`) with zero host root privileges.
- **Localhost-Only Control Plane:** The FastAPI port (`WEB_TCP_PORT -> :8080`) binds strictly to `127.0.0.1`, while `/api/internal/*` endpoints enforce constant-time `hmac.compare_digest` verification against a 32-byte random `X-Internal-Token` (`0600`).
- **WireGuard-Scoped Milter:** The Before-DKIM Postfix Milter (`MILTER_TCP_PORT -> :8090`) binds exclusively to `127.0.0.1` (co-located `ns8-mail`) or the node's internal NS8 WireGuard VPN IP (`MILTER_BIND_HOST`) — never `0.0.0.0`.
- **Encryption at Rest:** External POP3/IMAP connector passwords are encrypted with Fernet (`APP_SECRET_KEY`), and all secret files (`internal.token`, `master.creds`, `toolbox_settings.json`, `discovery_*.env`) are written atomically with `0600` permissions inside `0700` directories.
- **Link-Scanner-Safe Quarantine Tokens:** `GET /api/quarantine/token/{token}` is strictly read-only and side-effect-free; releasing a message requires an explicit `POST /api/quarantine/action` confirmation.
- **Hardened Multi-Stage Container & Continuous Trivy Auditing:** `mail-toolbox-app` runs on a multi-stage Debian 13 Trixie (`python:3.12-slim-trixie`) image with `apt-get dist-upgrade`, `pip`/`setuptools`/`wheel` stripped from production, pinned dependencies (`cryptography >= 50.0.0`), CycloneDX SBOM generation, and automated Aquasecurity Trivy OCI image scanning in CI.

---

## Reporting a Vulnerability

Please **do not** report undisclosed security vulnerabilities in public GitHub issues.

- **Email:** Report security issues privately to **info@bls-isp.de** with `[SECURITY] ns8-mailtoolbox` in the subject line, or use GitHub's **Report a vulnerability** private security advisory tab on [`BLS-ISP/ns8-mailtoolbox`](https://github.com/BLS-ISP/ns8-mailtoolbox/security).
- **Details to Include:** Affected version/tag, reproduction steps, affected component (`imageroot`, `app/backend`, `app/frontend`, or `ui`), and potential impact.
- **Response Target:** We aim to acknowledge reports within 48 hours and publish a patched release and advisory promptly after verification.
