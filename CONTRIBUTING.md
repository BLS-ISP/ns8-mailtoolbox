# Contributing to NS8 Mail Toolbox

Thank you for your interest in contributing to **NS8 Mail Toolbox (`ns8-mail-toolbox`)**!

---

## Architectural & Code Standards

1. **Strict LF (`\n`) Line Endings:** Every script, systemd unit, JSON schema, Vue/JS file, and Markdown document in this repository MUST use Unix LF (`\n`) line endings (`0` `\r` bytes). `.gitattributes` enforces `eol=lf`, and `tests/verify_ns8_rules.py` fails CI on any stray `\r` byte.
2. **SPDX License Headers:** Source scripts and code files carry `# SPDX-License-Identifier: GPL-3.0-or-later` (or `//` / `<!-- ... -->` in JS/Vue files) in accordance with NethServer 8 licensing conventions.
3. **NethServer 8 Rootless Rules (`imageroot/` & `ui/`):**
   - Never create a custom `imageroot/actions/get-status` action (NS8 Core provides `get-status` natively for rootless modules).
   - Persist module environment variables exclusively via `agent.set_env(...)` (never call deprecated `dump_env` helpers).
   - Always pass `extra={"isNotificationHidden": True}` on internal `agent.tasks.run(...)` calls in `imageroot/` and `isNotificationHidden: true` on read/background/inline-handled tasks in `ui/src/**`.
   - Use `%E/state` in `imageroot/systemd/user/*.service` units, `--pull=missing` (never `--pull=always`), and bind ports strictly to `127.0.0.1` (or `${MILTER_BIND_HOST}` for cross-node WireGuard Milter traffic).
   - Maintain 100% key parity between `en` (default) and `de` translations in both `ui/public/i18n/{en,de}/translation.json` and `app/frontend/src/i18n/messages.js`, and keep all repository `.md` documentation 100% English-only.

---

## Pull Request Checklist

Before opening a pull request against `main`:

1. Build the Secretariat Web Portal:
   ```bash
   npm --prefix app/frontend ci
   npm --prefix app/frontend run build
   ```
2. Lint and build the NS8 Cockpit Admin UI:
   ```bash
   npm --prefix ui ci --legacy-peer-deps
   npm --prefix ui run lint
   npm --prefix ui run build
   ```
3. Run the full offline backend, static NS8 architecture, JSON Schema Draft-07, and wire-protocol E2E test suites:
   ```bash
   pip install -r app/backend/requirements-dev.txt
   pytest app/backend/tests tests -v
   ```
4. If adding or modifying user-facing features, update [`CHANGELOG.md`](./CHANGELOG.md) and the relevant component `README.md`.

See [`TESTING.md`](./TESTING.md) and [`tests/README.md`](./tests/README.md) for offline `pytest` and live NS8 QEMU / Robot Framework integration testing instructions.
