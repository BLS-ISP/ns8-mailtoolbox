# Copyright (C) 2026 BLS-ISP
# SPDX-License-Identifier: GPL-3.0-or-later
"""1.0.8 tests: Cluster Smarthost discovery & fallback, Containerfile/requirements hardening, and SPDX headers."""

from __future__ import annotations

import logging
from pathlib import Path
import smtplib
import ssl
from typing import Any

import pytest

import app.backend.config as cfg_mod
from app.backend.config import MailSettings, SmarthostSettings, get_settings
from app.backend.quarantine_service import deliver_smtp_raw, set_smtp_sender


def test_discovery_smarthost_env_parsing_and_ephemeral_secret_warning(
    toolbox_env: dict[str, Path],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    cfg_dir = toolbox_env["config_dir"]
    (cfg_dir / "discovery_smarthost.env").write_text(
        "SMARTHOST_ENABLED=1\n"
        "SMARTHOST_HOST=127.0.0.1\n"
        "SMARTHOST_PORT=587\n"
        "SMARTHOST_USERNAME=relay-user@isp.example\n"
        "SMARTHOST_PASSWORD='relay-secret-!42'\n"
        "SMARTHOST_ENCRYPT_SMTP=starttls\n"
        "SMARTHOST_TLSVERIFY=0\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("CONTAINER_HOST_GATEWAY", "10.0.2.2")

    settings = get_settings()
    assert settings.smarthost == SmarthostSettings(
        enabled=True,
        host="10.0.2.2",
        port=587,
        username="relay-user@isp.example",
        password="relay-secret-!42",
        encrypt_smtp="starttls",
        tls_verify=False,
        timeout=10.0,
    )

    # SMTPS (`ssl` / `465`) normalization check
    (cfg_dir / "discovery_smarthost.env").write_text(
        "SMARTHOST_ENABLED=true\n"
        "SMARTHOST_HOST=smtp.relay.example\n"
        "SMARTHOST_PORT=465\n"
        "SMARTHOST_ENCRYPT_SMTP=ssl\n"
        "SMARTHOST_TLSVERIFY=true\n",
        encoding="utf-8",
    )
    settings_ssl = get_settings()
    assert settings_ssl.smarthost.enabled is True
    assert settings_ssl.smarthost.host == "smtp.relay.example"
    assert settings_ssl.smarthost.port == 465
    assert settings_ssl.smarthost.encrypt_smtp == "tls"
    assert settings_ssl.smarthost.tls_verify is True

    # Missing APP_SECRET_KEY logs a clear one-time startup warning
    monkeypatch.delenv("APP_SECRET_KEY", raising=False)
    monkeypatch.setattr(cfg_mod, "_warned_ephemeral_secret", False)
    with caplog.at_level(logging.WARNING, logger="app.backend.config"):
        s1 = get_settings()
        s2 = get_settings()
    assert s1.secret_key == s2.secret_key
    ephemeral_warnings = [
        rec.message for rec in caplog.records if "APP_SECRET_KEY is not set" in rec.message
    ]
    assert len(ephemeral_warnings) == 1


def test_deliver_smtp_raw_cluster_smarthost_fallback_modes(
    toolbox_env: dict[str, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    set_smtp_sender(None)
    events: list[dict[str, Any]] = []
    fail_primary = {"fail": False}

    class FakeSmtpClient:
        def __init__(
            self,
            host: str,
            port: int,
            timeout: float = 10.0,
            context: ssl.SSLContext | None = None,
            is_ssl: bool = False,
        ) -> None:
            if host == "10.5.4.1" and fail_primary["fail"]:
                raise ConnectionRefusedError("ns8-mail submission port unreachable")
            self.record: dict[str, Any] = {
                "host": host,
                "port": port,
                "timeout": timeout,
                "is_ssl": is_ssl,
                "ssl_verify_mode": context.verify_mode if context is not None else None,
                "starttls_called": False,
                "starttls_verify_mode": None,
                "login_user": None,
                "sent": None,
            }
            events.append(self.record)

        def __enter__(self) -> FakeSmtpClient:
            return self

        def __exit__(self, *_exc: Any) -> None:
            pass

        def ehlo_or_helo_if_needed(self) -> None:
            pass

        def ehlo(self) -> None:
            pass

        def starttls(self, *, context: ssl.SSLContext | None = None) -> None:
            self.record["starttls_called"] = True
            if context is not None:
                self.record["starttls_verify_mode"] = context.verify_mode

        def login(self, user: str, password: str) -> None:
            self.record["login_user"] = (user, password)

        def sendmail(self, mail_from: str, rcpts: list[str], raw_bytes: bytes) -> None:
            self.record["sent"] = (mail_from, list(rcpts), raw_bytes)

    monkeypatch.setattr(
        smtplib,
        "SMTP",
        lambda host, port, timeout=10.0: FakeSmtpClient(host, port, timeout=timeout, is_ssl=False),
    )
    monkeypatch.setattr(
        smtplib,
        "SMTP_SSL",
        lambda host, port, timeout=10.0, context=None: FakeSmtpClient(
            host, port, timeout=timeout, context=context, is_ssl=True
        ),
    )

    mail_cfg = MailSettings(host="10.5.4.1", submission_port=587)
    sh_starttls = SmarthostSettings(
        enabled=True,
        host="relay.isp.example",
        port=587,
        username="auth-relay",
        password="secret-password",
        encrypt_smtp="starttls",
        tls_verify=False,
    )

    # 1. Primary ns8-mail succeeds -> Smarthost is NOT contacted
    deliver_smtp_raw(b"Subject: Primary\r\n\r\nOK\r\n", "noreply@firma.de", "ops@extern.de", mail_cfg, sh_starttls)
    assert len(events) == 1
    assert events[0]["host"] == "10.5.4.1"

    # 2. Primary ns8-mail fails -> automatic fallback to STARTTLS Smarthost with CERT_NONE + AUTH LOGIN
    events.clear()
    fail_primary["fail"] = True
    deliver_smtp_raw(b"Subject: Fallback\r\n\r\nOK\r\n", "noreply@firma.de", "ops@extern.de", mail_cfg, sh_starttls)
    assert len(events) == 1
    assert events[0]["host"] == "relay.isp.example"
    assert events[0]["is_ssl"] is False
    assert events[0]["starttls_called"] is True
    assert events[0]["starttls_verify_mode"] == ssl.CERT_NONE
    assert events[0]["login_user"] == ("auth-relay", "secret-password")
    assert events[0]["sent"][0] == "noreply@firma.de"
    assert events[0]["sent"][1] == ["ops@extern.de"]

    # 3. Primary ns8-mail fails -> fallback to implicit TLS (SMTPS :465) Smarthost with verified certs & no auth
    events.clear()
    sh_smtps = SmarthostSettings(
        enabled=True,
        host="smtps.isp.example",
        port=465,
        username="",
        password="",
        encrypt_smtp="tls",
        tls_verify=True,
    )
    deliver_smtp_raw(b"Subject: SMTPS\r\n\r\nOK\r\n", "noreply@firma.de", "ops@extern.de", mail_cfg, sh_smtps)
    assert len(events) == 1
    assert events[0]["host"] == "smtps.isp.example"
    assert events[0]["port"] == 465
    assert events[0]["is_ssl"] is True
    assert events[0]["ssl_verify_mode"] == ssl.CERT_REQUIRED
    assert events[0]["starttls_called"] is False
    assert events[0]["login_user"] is None

    # 4. Primary ns8-mail fails AND Smarthost is disabled -> raises original ConnectionRefusedError
    sh_disabled = SmarthostSettings(enabled=False, host="")
    with pytest.raises(ConnectionRefusedError):
        deliver_smtp_raw(b"Subject: Fail\r\n\r\nX\r\n", "noreply@firma.de", "ops@extern.de", mail_cfg, sh_disabled)


def test_backend_requirements_split_containerfile_healthcheck_and_spdx_headers() -> None:
    app_dir = Path(__file__).resolve().parents[2]
    backend_dir = app_dir / "backend"
    containerfile = (app_dir / "Containerfile").read_text(encoding="utf-8")
    prod_reqs = (backend_dir / "requirements.txt").read_text(encoding="utf-8")
    dev_reqs = (backend_dir / "requirements-dev.txt").read_text(encoding="utf-8")

    # 1. Production requirements must be pinned (`==`), include `cryptography>=50.0.0`, and exclude `pytest`
    prod_pkg_lines = [
        ln.strip() for ln in prod_reqs.splitlines() if ln.strip() and not ln.strip().startswith("#")
    ]
    assert prod_pkg_lines
    assert all("==" in ln for ln in prod_pkg_lines), f"Unpinned prod requirements: {prod_pkg_lines}"
    assert not any(ln.lower().startswith("pytest") for ln in prod_pkg_lines)
    crypto_line = next(ln for ln in prod_pkg_lines if ln.lower().startswith("cryptography=="))
    crypto_major = int(crypto_line.split("==", 1)[1].split(".", 1)[0])
    assert crypto_major >= 50, f"Expected cryptography>=50.0.0 for CVE remediation, got {crypto_line}"

    # 2. Dev requirements inherit `-r requirements.txt` and include `pytest`, `httpx`, `jsonschema`, `pyyaml`
    assert "-r requirements.txt" in dev_reqs
    for dev_pkg in ("pytest", "httpx", "jsonschema", "pyyaml"):
        assert dev_pkg in dev_reqs.lower()

    # 3. Multi-stage Debian 13 Trixie Containerfile strips pip/setuptools/wheel & defines `/api/health` HEALTHCHECK
    assert "SPDX-License-Identifier: GPL-3.0-or-later" in containerfile
    assert "FROM docker.io/library/python:3.12-slim-trixie AS builder" in containerfile
    assert "FROM docker.io/library/python:3.12-slim-trixie" in containerfile
    assert "apt-get dist-upgrade -y" in containerfile
    assert "/opt/venv" in containerfile and 'PATH="/opt/venv/bin:${PATH}"' in containerfile
    assert "/usr/local/lib/python3.12/ensurepip" in containerfile
    assert "HEALTHCHECK" in containerfile and "http://127.0.0.1:8080/api/health" in containerfile

    # 4. Every `.py` file under `app/backend/` carries `SPDX-License-Identifier: GPL-3.0-or-later`
    py_files = [p for p in backend_dir.rglob("*.py") if "__pycache__" not in p.parts]
    assert py_files
    missing_spdx = [
        str(p.relative_to(app_dir))
        for p in py_files
        if "SPDX-License-Identifier: GPL-3.0-or-later" not in p.read_text(encoding="utf-8")
    ]
    assert not missing_spdx, f"Missing SPDX header in: {missing_spdx}"
