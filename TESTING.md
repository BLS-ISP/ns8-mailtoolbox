# Testing Guide (`ns8-mail-toolbox`)

`ns8-mail-toolbox` is validated by two complementary test layers that coexist cleanly in `tests/`:

1. **Offline Unit, Static NS8 Compliance & Wire-Protocol E2E Suites (`pytest`)** — runs on every push and pull request in `.github/workflows/test.yml` with zero external services required.
2. **Live NethServer 8 Cluster Integration & Playwright UI Suites (`Robot Framework`)** — runs against a real NS8 leader node via `run-ns8-tests` (`NethServer/ns8-github-actions` `test-module.sh` / `.github/workflows/test-module.yml`).

---

## 1. Running the Offline `pytest` & UI Lint/Build Gate

```bash
# 1. Build Secretariat Web Portal (Vue 3 + Vite)
npm --prefix app/frontend ci
npm --prefix app/frontend run build

# 2. Lint & Build NS8 Cockpit Admin UI (Vue 2.7 + Carbon)
npm --prefix ui ci --legacy-peer-deps
npm --prefix ui run lint
npm --prefix ui run build

# 3. Install Python runtime + test dependencies & run all suites
pip install -r app/backend/requirements-dev.txt
pytest app/backend/tests tests -v
```

What this covers:
- **`app/backend/tests/`**: ManageSieve & non-destructive `sogo.sieve` coexistence, split 60s/300s reconciler loop, Before-DKIM binary Postfix Milter & AD placeholder engine, Carbon HTML + `quoted-printable` email templates, direct Dovecot Master-User `INBOX` `APPEND` + cluster Smarthost fallback, batch IMAP `UID FETCH` & parallel quarantine scanning, Rspamd `/history` search, and Fernet-encrypted POP3/IMAP connectors.
- **`tests/verify_ns8_rules.py`**: Static AST, Draft-07 JSON Schema (27 actions / 41 schemas), SPDX license, zero-CRLF, hidden-notification (`11/11` `imageroot` + `40/41` Cockpit UI), Carbon icon registration, `en`/`de` i18n key parity, route-contract, and Markdown link integrity checks.
- **`tests/test_*_e2e.py`**: Multi-threaded local TCP wire-protocol servers emulating Dovecot ManageSieve, Dovecot Master-User IMAP (`APPEND`, `UID SEARCH SINCE`, batch `UID FETCH`), Postfix Milter, OpenLDAP/Samba AD (`ldapproxy`), Rspamd `/history`, external POP3/IMAP servers, and `ns8-imapsync` Redis/task bridges.

For detailed test file descriptions, see [`tests/README.md`](./tests/README.md).

---

## 2. Running Live NS8 Cluster Tests (`Robot Framework` + `run-ns8-tests`)

Official NethServer 8 live integration suites (`tests/*.robot`) can be executed against any disposable NS8 leader node using the upstream `test-module.sh` runner from [`NethServer/ns8-github-actions`](https://github.com/NethServer/ns8-github-actions):

```bash
# Install the official NS8 Robot Framework runner locally (requires Podman + SSH access to leader node)
curl -fsSL -o ~/.local/bin/run-ns8-tests \
  https://raw.githubusercontent.com/NethServer/ns8-github-actions/refs/heads/v1/scripts/test-module.sh
chmod +x ~/.local/bin/run-ns8-tests

# Run backend + NS8 lifecycle Robot tests against an NS8 leader node
SSH_KEYFILE=~/.ssh/id_ecdsa run-ns8-tests <LEADER_NODE_HOST_OR_IP> ghcr.io/bls-isp/mail-toolbox:latest

# Include Playwright Cockpit UI tests (`[Tags] ui`)
SSH_KEYFILE=~/.ssh/id_ecdsa RUN_UI_TESTS=true run-ns8-tests <LEADER_NODE_HOST_OR_IP> ghcr.io/bls-isp/mail-toolbox:latest
```

On GitHub, live QEMU VM tests (`rocky9` / `debian13`, `install` and `update` scenarios) can also be triggered on demand via **Actions -> Test module -> Run workflow** (`.github/workflows/test-module.yml`).
