"""
Pytest wrapper for the Maestro YAML flows (Phase 2B). One test function per TC-MOB case;
each invokes its flow file via `maestro test` and feeds the result into Allure.
"""
from __future__ import annotations

import os
import subprocess
import time

import allure
import pytest

from ai.data_generator import generate_customer_data
from mobile.conftest import FLOWS_DIR

pytestmark = pytest.mark.usefixtures("maestro_env_ready")


def _run_flow(flow_name: str, env: dict) -> subprocess.CompletedProcess:
    flow_path = FLOWS_DIR / flow_name
    cmd = ["maestro", "test", str(flow_path)]
    for key, value in env.items():
        cmd += ["-e", f"{key}={value}"]

    # TC-MOB-005's final scrollUntilVisible alone can take ~2 minutes on this account's
    # 500+-entry customer list (see the flow's own comment) - 300s cut that close.
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=480)
    allure.attach(
        f"$ {' '.join(cmd)}\n\n--- stdout ---\n{result.stdout}\n\n--- stderr ---\n"
        f"{result.stderr}",
        name=f"maestro-output-{flow_name}",
        attachment_type=allure.attachment_type.TEXT,
    )

    # Opt-in recording (MAESTRO_RECORD=1) - re-running every flow under `maestro record`
    # roughly doubles suite time, not worth it on every local run.
    if os.environ.get("MAESTRO_RECORD") == "1":
        recording_path = flow_path.with_suffix(".mp4")
        try:
            subprocess.run(
                ["maestro", "record", str(flow_path), str(recording_path)],
                capture_output=True,
                text=True,
                timeout=300,
            )
            if recording_path.exists():
                allure.attach.file(
                    str(recording_path),
                    name=f"maestro-recording-{flow_name}",
                    attachment_type=allure.attachment_type.MP4,
                )
        except Exception:
            # Recording is best-effort supplementary evidence — never let a recording
            # failure mask the actual flow result captured above.
            pass

    return result


@pytest.mark.tier1
def test_tc_mob_001_login_valid(mobile_credentials_env):
    result = _run_flow("tc_mob_001_login_valid.yaml", mobile_credentials_env)
    assert result.returncode == 0, "TC-MOB-001 flow failed — see attached Maestro output"


@pytest.mark.negative
def test_tc_mob_002_login_invalid_company_id(mobile_credentials_env):
    result = _run_flow("tc_mob_002_login_invalid_company_id.yaml", mobile_credentials_env)
    assert result.returncode == 0, "TC-MOB-002 flow failed — see attached Maestro output"


@pytest.mark.negative
def test_tc_mob_003_login_incorrect_username(mobile_credentials_env):
    result = _run_flow("tc_mob_003_login_incorrect_username.yaml", mobile_credentials_env)
    assert result.returncode == 0, "TC-MOB-003 flow failed — see attached Maestro output"


@pytest.mark.negative
def test_tc_mob_004_login_incorrect_password(mobile_credentials_env):
    result = _run_flow("tc_mob_004_login_incorrect_password.yaml", mobile_credentials_env)
    assert result.returncode == 0, "TC-MOB-004 flow failed — see attached Maestro output"


@pytest.mark.tier2
def test_tc_mob_005_create_customer(mobile_credentials_env):
    """
    Test data (Phase 3A): `ai.data_generator.generate_customer_data()` - see its docstring
    and web/tests/test_register_company.py's COMPANY dict for the same AI/Faker pattern.
    """
    run_suffix = str(int(time.time()))[-6:]
    generated, data_source = generate_customer_data()
    customer_env = {
        **mobile_credentials_env,
        **generated,
        "OUTLET_NAME": f"{generated['OUTLET_NAME']} {run_suffix}",
    }
    allure.attach(
        f"source: {data_source}\n\n{customer_env}",
        name="customer-test-data-used",
        attachment_type=allure.attachment_type.TEXT,
    )
    result = _run_flow("tc_mob_005_create_customer.yaml", customer_env)
    assert result.returncode == 0, "TC-MOB-005 flow failed — see attached Maestro output"
