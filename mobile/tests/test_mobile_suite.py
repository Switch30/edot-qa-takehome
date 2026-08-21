"""
Pytest wrapper for the Maestro YAML flows (Phase 2B) — see mobile/conftest.py's module
docstring for the overall design. One test function per TC-MOB case; each just invokes its
flow file via `maestro test` and feeds the result into Allure. All tests skip cleanly (via
the `maestro_env_ready` fixture) when the Maestro CLI or a device isn't available, which is
always true in this cloud sandbox — see README.md for how to run this for real.
"""
from __future__ import annotations

import os
import subprocess

import allure
import pytest

from mobile.conftest import FLOWS_DIR

pytestmark = pytest.mark.usefixtures("maestro_env_ready")


def _run_flow(flow_name: str, env: dict) -> subprocess.CompletedProcess:
    flow_path = FLOWS_DIR / flow_name
    cmd = ["maestro", "test", str(flow_path)]
    for key, value in env.items():
        cmd += ["-e", f"{key}={value}"]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    allure.attach(
        f"$ {' '.join(cmd)}\n\n--- stdout ---\n{result.stdout}\n\n--- stderr ---\n"
        f"{result.stderr}",
        name=f"maestro-output-{flow_name}",
        attachment_type=allure.attachment_type.TEXT,
    )

    # Optional screen recording — "attach ... a screen recording where possible" per the
    # brief. Opt-in via MAESTRO_RECORD=1 rather than always-on: re-running every flow a
    # second time under `maestro record` roughly doubles suite time and adds a second
    # source of flakiness, which isn't worth paying on every local run.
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
def test_tc_mob_002_login_wrong_password(mobile_credentials_env):
    result = _run_flow("tc_mob_002_login_wrong_password.yaml", mobile_credentials_env)
    assert result.returncode == 0, "TC-MOB-002 flow failed — see attached Maestro output"


@pytest.mark.negative
def test_tc_mob_003_login_invalid_company_id(mobile_credentials_env):
    result = _run_flow("tc_mob_003_login_invalid_company_id.yaml", mobile_credentials_env)
    assert result.returncode == 0, "TC-MOB-003 flow failed — see attached Maestro output"


@pytest.mark.tier2
def test_tc_mob_004_create_customer(mobile_credentials_env):
    """
    TODO Phase 3A: replace this hardcoded CUSTOMER dict with ai/data_generator.py output,
    the same pattern used in web/tests/test_register_company.py's COMPANY dict.
    """
    customer_env = {
        **mobile_credentials_env,
        "OUTLET_NAME": "Gotham QA Store",
        "OUTLET_PHONE": "+6282123456789",
        "CONTACT_PERSON": "Batman QA",
        "CHANNEL_TYPE": "Modern Trade (MT)",
        "CUSTOMER_TYPE": "Semi Grosir",
        "ADDRESS_TYPE": "Outlet",
        "ADDRESS": "Jl. Banjar Sari",
        "PROVINCE": "DKI Jakarta",
        "CITY": "Jakarta Selatan",
        "DISTRICT": "Kebayoran Baru",
        "SUB_DISTRICT": "Senayan",
        "KTP_NUMBER": "3273010101990001",
    }
    allure.attach(
        str(customer_env),
        name="customer-test-data-used",
        attachment_type=allure.attachment_type.TEXT,
    )
    result = _run_flow("tc_mob_004_create_customer.yaml", customer_env)
    assert result.returncode == 0, "TC-MOB-004 flow failed — see attached Maestro output"


@pytest.mark.negative
def test_tc_mob_005_outlet_name_required(mobile_credentials_env):
    customer_env = {
        **mobile_credentials_env,
        "OUTLET_PHONE": "+6282123456789",
        "CONTACT_PERSON": "Batman QA",
        "CHANNEL_TYPE": "Modern Trade (MT)",
        "CUSTOMER_TYPE": "Semi Grosir",
    }
    result = _run_flow("tc_mob_005_required_field_validation.yaml", customer_env)
    assert result.returncode == 0, "TC-MOB-005 flow failed — see attached Maestro output"


@pytest.mark.negative
def test_tc_mob_006_login_unregistered_username(mobile_credentials_env):
    result = _run_flow(
        "tc_mob_006_login_unregistered_username.yaml", mobile_credentials_env
    )
    assert result.returncode == 0, "TC-MOB-006 flow failed — see attached Maestro output"
