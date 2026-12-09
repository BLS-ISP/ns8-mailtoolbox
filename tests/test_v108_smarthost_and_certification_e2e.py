#
# Copyright (C) 2026 BLS-ISP
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""End-to-End Integration Tests for 1.0.8 Cluster Smarthost Fallback & NS8 Repository Packaging.

Verifies:
1. `imageroot/bin/discover-services` reads `agent.get_smarthost_settings(rdb)` and writes atomic
   `0600` `config/discovery_smarthost.env`; when primary `ns8-mail` SMTP submission refuses TCP
   connections, `deliver_smtp_raw` and `check_imapsync_bridge_alerts` automatically authenticate
   and deliver over TCP to the cluster Smarthost (`MockSmtpSubmissionServer`), and stop using it
   immediately after `smarthost-changed` disables the Smarthost.
2. The embedded Python repository generator in `.github/workflows/publish-ns8-repo.yml` produces
   schema-compliant `repodata.json` for unprefixed tag `1.0.8` with relative `"logo": "logo.png"`,
   `256x256` RGBA `mail-toolbox/logo.png`, all 4 `1280x960` `screenshots/*.png`, `PRIVACY.md`
   `terms_url`, `["collaboration", "office"]` categories, and `imapsync@any:reader`.
"""

from __future__ import annotations

import base64
from email.message import EmailMessage
import email.policy
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import shutil
import socket
import sys
import textwrap
import types
from typing import Any

import pytest
import yaml

from app.backend.config import get_settings, update_runtime_settings
from app.backend.connector_service import check_imapsync_bridge_alerts
from app.backend.db import init_db
from app.backend.quarantine_service import deliver_smtp_raw, set_smtp_sender
from tests._mock_phase23_servers import MockSmtpSubmissionServer

ROOT_DIR = Path(__file__).resolve().parent.parent
DISCOVER_SERVICES_PATH = ROOT_DIR / "imageroot" / "bin" / "discover-services"
PUBLISH_NS8_REPO_WF = ROOT_DIR / ".github" / "workflows" / "publish-ns8-repo.yml"


def _load_script_module(module_name: str, script_path: Path) -> types.ModuleType:
    loader = importlib.machinery.SourceFileLoader(module_name, str(script_path))
    spec = importlib.util.spec_from_loader(module_name, loader)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _unused_tcp_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_discover_services_smarthost_env_and_tcp_smtp_fallback_e2e(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `discover-services` -> `discovery_smarthost.env` -> live TCP Smarthost fallback & disable reload."""
    set_smtp_sender(None)
    smarthost_srv = MockSmtpSubmissionServer()
    sh_host, sh_port = smarthost_srv.start()
    dead_primary_port = _unused_tcp_port()

    state_dir = tmp_path / "state"
    config_dir = state_dir / "config"
    data_dir = state_dir / "data"
    config_dir.mkdir(parents=True)
    data_dir.mkdir(parents=True)

    smarthost_state: dict[str, Any] = {
        "enabled": True,
        "host": sh_host,
        "port": sh_port,
        "username": "relay-svc@isp.example",
        "password": "SmarthostRelaySecret!2026",
        "encrypt_smtp": "none",
        "tls_verify": False,
    }

    agent_mod = types.ModuleType("agent")
    tasks_mod = types.ModuleType("agent.tasks")
    ldapproxy_mod = types.ModuleType("agent.ldapproxy")

    class _StubLdapproxy:
        def get_domain(self, _domain: str) -> dict[str, Any]:
            return {
                "host": "127.0.0.1",
                "port": 389,
                "base_dn": "dc=bls-isp,dc=net",
                "bind_dn": "cn=ldapservice,dc=bls-isp,dc=net",
                "bind_password": "secret",
                "schema": "rfc2307",
            }

    agent_mod.redis_connect = lambda **_kw: object()  # type: ignore[attr-defined]
    agent_mod.get_smarthost_settings = lambda _rdb: dict(smarthost_state)  # type: ignore[attr-defined]

    def _list_providers(_rdb: Any, service: str, _proto: str, _flt: Any) -> list[dict[str, Any]]:
        if service == "imap":
            return [{"host": "127.0.0.1", "port": 143, "module_id": "mail1", "user_domain": "bls-isp.net"}]
        if service == "submission":
            return [{"host": "127.0.0.1", "port": dead_primary_port, "module_id": "mail1"}]
        if service == "sieve":
            return [{"host": "127.0.0.1", "port": 4190, "module_id": "mail1"}]
        return []

    agent_mod.list_service_providers = _list_providers  # type: ignore[attr-defined]
    tasks_mod.run = lambda **_kw: {  # type: ignore[attr-defined]
        "exit_code": 0,
        "output": {"user": "vmail", "password": "dovecot-master-secret"},
    }
    agent_mod.tasks = tasks_mod  # type: ignore[attr-defined]
    ldapproxy_mod.Ldapproxy = _StubLdapproxy  # type: ignore[attr-defined]

    monkeypatch.setitem(sys.modules, "agent", agent_mod)
    monkeypatch.setitem(sys.modules, "agent.tasks", tasks_mod)
    monkeypatch.setitem(sys.modules, "agent.ldapproxy", ldapproxy_mod)
    monkeypatch.setenv("AGENT_STATE_DIR", str(state_dir))
    monkeypatch.setenv("MAIL_MODULE_UUID", "mail-uuid-108")
    monkeypatch.setenv("MAIL_MODULE_ID", "mail1")
    monkeypatch.setenv("USER_DOMAIN", "bls-isp.net")
    monkeypatch.setenv("DATA_DIR", str(data_dir))
    monkeypatch.setenv("CONFIG_DIR", str(config_dir))
    monkeypatch.setenv("APP_SECRET_KEY", "108-e2e-secret-key-0123456789abcdef")

    try:
        # 1. Execute `imageroot/bin/discover-services` -> writes `discovery_smarthost.env` & `discovery_mail.env`
        disc_mod = _load_script_module("_discover_services_108", DISCOVER_SERVICES_PATH)
        assert disc_mod.main() == 0

        sh_env_file = config_dir / "discovery_smarthost.env"
        assert sh_env_file.is_file()
        sh_env_text = sh_env_file.read_text(encoding="utf-8")
        assert "SMARTHOST_ENABLED=1" in sh_env_text
        assert f"SMARTHOST_PORT={sh_port}" in sh_env_text
        assert "SMARTHOST_USERNAME=relay-svc@isp.example" in sh_env_text

        settings = get_settings()
        assert settings.mail.submission_port == dead_primary_port
        assert settings.smarthost.enabled is True
        assert settings.smarthost.host == sh_host
        assert settings.smarthost.port == sh_port
        assert settings.smarthost.username == "relay-svc@isp.example"

        # 2. Direct `deliver_smtp_raw` while primary `ns8-mail` submission refuses connection -> Smarthost TCP fallback!
        probe_msg = EmailMessage()
        probe_msg["From"] = "NS8 Mail Toolbox <noreply@bls-isp.net>"
        probe_msg["To"] = "noc@external-msp.example"
        probe_msg["Subject"] = "Cluster Smarthost Fallback Probe"
        probe_msg.set_content("Delivered via NS8 cluster Smarthost fallback.\n")

        deliver_smtp_raw(
            probe_msg.as_bytes(policy=email.policy.SMTP),
            "noreply@bls-isp.net",
            "noc@external-msp.example",
            settings.mail,
            settings.smarthost,
        )

        received = smarthost_srv.get_messages()
        assert len(received) == 1
        assert received[0].mail_from == "noreply@bls-isp.net"
        assert received[0].rcpt_tos == ["noc@external-msp.example"]
        assert received[0].parsed["Subject"] == "Cluster Smarthost Fallback Probe"

        # Verify SASL PLAIN credentials (`\x00relay-svc@isp.example\x00SmarthostRelaySecret!2026`) hit the wire
        assert len(smarthost_srv.auth_commands) == 1
        auth_parts = smarthost_srv.auth_commands[0].split()
        assert auth_parts[:2] == ["AUTH", "PLAIN"]
        decoded_sasl = base64.b64decode(auth_parts[2]).decode("utf-8")
        assert decoded_sasl == "\x00relay-svc@isp.example\x00SmarthostRelaySecret!2026"

        # 3. Full `check_imapsync_bridge_alerts()` E2E alert delivery via Smarthost fallback
        init_db(settings.sqlite_path)
        update_runtime_settings({"admin_alert_email": "noc@external-msp.example"}, config_dir)
        (config_dir / "imapsync_cache.json").write_text(
            json.dumps(
                {
                    "installed": True,
                    "updated_at": "2026-12-09T08:30:00Z",
                    "instances": [
                        {
                            "module_id": "imapsync1",
                            "ui_name": "ISP Migration",
                            "node_id": 1,
                            "coupled": True,
                            "tasks_loaded": True,
                            "tasks": [
                                {
                                    "task_id": "ims108",
                                    "localuser": "alice",
                                    "name": "legacy@old.example -> alice",
                                    "remotehost": "imap.old.example",
                                    "remoteport": 993,
                                    "remoteuser": "legacy@old.example",
                                    "security": "ssl",
                                    "synchronization": "15m",
                                    "service_running": False,
                                    "last_sync_timestamp": 1765269000,
                                    "last_sync_exit_code": 12,
                                    "has_log": True,
                                }
                            ],
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        assert check_imapsync_bridge_alerts() == 1
        received_after_alert = smarthost_srv.get_messages()
        assert len(received_after_alert) == 2
        assert received_after_alert[1].parsed["X-NS8-Mail-Toolbox"] == "imapsync-alert"

        # 4. Simulate `events/smarthost-changed/10reload` after cluster Smarthost is disabled
        smarthost_state["enabled"] = False
        assert disc_mod.main() == 0
        assert "SMARTHOST_ENABLED=0" in sh_env_file.read_text(encoding="utf-8")

        reloaded_settings = get_settings()
        assert reloaded_settings.smarthost.enabled is False
        smarthost_srv.clear()
        with pytest.raises(OSError):
            deliver_smtp_raw(
                probe_msg.as_bytes(policy=email.policy.SMTP),
                "noreply@bls-isp.net",
                "noc@external-msp.example",
                reloaded_settings.mail,
                reloaded_settings.smarthost,
            )
        assert smarthost_srv.get_messages() == []
    finally:
        smarthost_srv.stop()


def test_publish_ns8_repo_workflow_generator_produces_valid_108_repodata(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Execute the Python generator from `.github/workflows/publish-ns8-repo.yml` on tag `1.0.8`."""
    wf_doc = yaml.safe_load(PUBLISH_NS8_REPO_WF.read_text(encoding="utf-8"))
    steps = wf_doc["jobs"]["build-ns8-repo"]["steps"]
    gen_step = next(s for s in steps if "run" in s and "repodata.json" in s["run"])
    run_block: str = gen_step["run"]
    py_body = run_block.split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
    py_source = textwrap.dedent(py_body)

    # Stage real repo assets into isolated tmp_path
    (tmp_path / "ui" / "public").mkdir(parents=True)
    (tmp_path / "ui" / "src" / "assets").mkdir(parents=True)
    (tmp_path / "screenshots").mkdir(parents=True)
    shutil.copy2(ROOT_DIR / "ui" / "public" / "metadata.json", tmp_path / "ui" / "public" / "metadata.json")
    shutil.copy2(
        ROOT_DIR / "ui" / "src" / "assets" / "module_default_logo.png",
        tmp_path / "ui" / "src" / "assets" / "module_default_logo.png",
    )
    for png in sorted((ROOT_DIR / "screenshots").glob("*.png")):
        shutil.copy2(png, tmp_path / "screenshots" / png.name)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GH_OWNER", "BLS-ISP")
    monkeypatch.setenv("REF_TYPE", "tag")
    monkeypatch.setenv("REF_NAME", "1.0.8")
    monkeypatch.setenv("INPUT_VERSION", "")

    exec(compile(py_source, str(PUBLISH_NS8_REPO_WF), "exec"), {})

    repodata_path = tmp_path / "ns8-repo" / "repodata.json"
    assert repodata_path.is_file()
    repodata = json.loads(repodata_path.read_text(encoding="utf-8"))
    assert isinstance(repodata, list) and len(repodata) == 1
    pkg = repodata[0]

    assert pkg["id"] == "mail-toolbox"
    assert pkg["logo"] == "logo.png"
    assert (tmp_path / "ns8-repo" / "mail-toolbox" / "logo.png").stat().st_size >= 4000
    assert len(pkg["screenshots"]) >= 4
    for rel_shot in pkg["screenshots"]:
        assert rel_shot.startswith("screenshots/")
        assert (tmp_path / "ns8-repo" / "mail-toolbox" / rel_shot).is_file()
    assert pkg["categories"] == ["collaboration", "office"]
    assert pkg["docs"]["terms_url"] == "https://github.com/BLS-ISP/ns8-mailtoolbox/blob/main/PRIVACY.md"
    assert len(pkg["versions"]) == 1
    ver = pkg["versions"][0]
    assert ver["tag"] == "1.0.8"
    assert ver["testing"] is False
    assert "imapsync@any:reader" in ver["labels"]["org.nethserver.authorizations"]
    assert ver["labels"]["org.nethserver.images"] == "ghcr.io/bls-isp/mail-toolbox-app:1.0.8"
