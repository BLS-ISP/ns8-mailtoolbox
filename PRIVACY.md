# Data Privacy & Processing Terms (`ns8-mail-toolbox`)

**Module:** NS8 Mail Toolbox (`ghcr.io/bls-isp/mail-toolbox`)  
**License:** GNU General Public License v3.0 or later (`GPL-3.0-or-later`)  
**Controller / Self-Hosted Scope:** 100% On-Premises / Self-Hosted on the Administrator's NethServer 8 Cluster

---

## 1. Zero Cloud Telemetry & Zero Third-Party Data Transfers

`ns8-mail-toolbox` is a **100% self-hosted** NethServer 8 rootless application.

- **No External Telemetry:** The module never phones home, never collects analytics, and never transmits user names, email addresses, message metadata, or credentials to BLS-ISP or any third-party cloud service.
- **Strictly Cluster-Local & Administrator-Configured Endpoints:** Network connections occur exclusively between the module container (`mail-toolbox-app`) and:
  1. The coupled `ns8-mail` instance on the customer's NethServer 8 cluster (ManageSieve `:4190`, IMAP `:143`, SMTP Submission `:587`, and Postfix Milter).
  2. The local node `ldapproxy` (OpenLDAP or Samba Active Directory user/group directory).
  3. The coupled Rspamd controller (`/history` endpoint) and optional NS8 cluster SMTP Smarthost configured by the cluster administrator.
  4. External POP3/IMAP mailboxes **explicitly configured by the cluster administrator** under **Connectors**.

---

## 2. Categories of Data Processed Locally

To provide its mail operations features, `ns8-mail-toolbox` processes and stores the following data inside its isolated rootless module state directory (`/home/mail-toolbox<N>/.config/state/`):

1. **Out-of-Office & Deputy Forwarding Rules (`vacation_states`, `templates`, `audit_log`):**
   - Stores mailbox user identifiers, optional vacation date ranges, auto-reply subjects/bodies, deputy forwarding addresses, and an administrative audit trail (`actor`, `action`, `target_user`, `timestamp`, and rule summary) in `data/toolbox.sqlite`.
   - Manages `toolbox-vacation.sieve` via Dovecot Master-User authentication (`<user>*vmail`) while preserving personal `sogo.sieve` scripts intact.
2. **Before-DKIM Company Signatures (`signature_rules`):**
   - Reads directory attributes (`givenName`, `sn`, `displayName`, `mail`, `telephoneNumber`, `mobile`, `title`, `department`, `company`) from the bound user domain at SMTP submission time to render HTML/plaintext signatures in memory. Outbound message bodies are **not** persisted to disk by the signature Milter.
3. **Spam Quarantine Digest & Two-Step Self-Service Release (`quarantine_tokens`, `sender_allowlist`):**
   - Reads message headers (`BODY.PEEK[HEADER]`: `From`, `To`, `Subject`, `Date`, `Message-ID`, spam score) from per-user `Junk` folders to generate daily digest summaries and cryptographically random 7-day release tokens.
4. **Rspamd Mail-Tracking History Cache (`mail_history_cache`):**
   - Stores delivery metadata (`timestamp`, `sender`, `recipients`, `subject`, `action`, `score`, `symbols`, `message_id`, `client_ip`) retrieved from Rspamd `/history`.
   - When `portal_tracking_enabled` is enabled by the cluster administrator, authorized Secretariat Portal groups receive read-only search access to this delivery metadata. Administrators should ensure delegated secretariat access aligns with internal company policy and applicable workplace privacy regulations (e.g., GDPR / national telecommunications & employee privacy laws).
5. **External POP3/IMAP Connectors & Credentials (`mail_connectors`):**
   - Remote connector passwords are encrypted at rest using symmetric **Fernet (`AES-128-CBC` + `HMAC-SHA256`)** keyed by the per-instance `APP_SECRET_KEY` (`0600`).
   - Dovecot Master-User credentials (`config/master.creds`), internal agent tokens (`config/internal.token`), Rspamd settings (`config/toolbox_settings.json`), and cluster Smarthost credentials (`config/discovery_smarthost.env`) are stored with strict `0600` POSIX permissions inside the rootless module user namespace (`0700` directories).

---

## 3. Backups, Retention & Clean Uninstallation

- **Restic Cluster Backups:** When backed up via NethServer 8's Restic backup engine (`imageroot/etc/state-include.conf`), `environment`, `config/internal.token`, `config/toolbox_settings.json`, and `data/toolbox.sqlite` are included inside the administrator's encrypted Restic repository.
- **Token Expiration:** Self-service quarantine release tokens expire automatically after 7 days.
- **Clean Removal (`destroy-module`):** Uninstalling a `mail-toolbox` instance automatically deactivates active `toolbox-vacation` Sieve rules, restores prior user `sogo` scripts, removes the Traefik route, unbinds the user domain, and deletes the module's rootless Linux user home and SQLite database from the node.

---

## 4. Warranty & Liability

This software is distributed free of charge under the terms of the **GNU General Public License v3.0 or later (`GPL-3.0-or-later`)** on an *"AS IS"* basis, without warranty of any kind. See [`LICENSE`](./LICENSE) for full license terms.
