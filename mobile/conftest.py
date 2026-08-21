"""
Shared fixtures for the Maestro-driven mobile suite.

Design: the Maestro YAML flows in `mobile/flows/` are the source of truth for UI interaction
(per the brief's "Flows are YAML" requirement). Pytest's job here is orchestration only:
confirm the environment is actually usable (Maestro CLI + a connected device), invoke each
flow as a subprocess, and feed the result (pass/fail + full CLI output, and optionally a
screen recording) into the SAME Allure run the web suite writes to — pytest.ini's
`--alluredir=allure-results` and `testpaths = web/tests mobile/tests` already point both
suites at one results directory, per "a Pytest wrapper invokes them so web and mobile report
into the same Allure run."

This cloud sandbox has neither the Maestro CLI nor an Android emulator/adb device, so the
whole suite is designed to SKIP CLEANLY here — mirroring web/conftest.py's
`authenticated_storage_state` skip-if-no-creds pattern — rather than fail with a confusing
subprocess error. It is meant to be run for real on the user's own machine/CI, where both
are available (see README.md "Setup").
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
from dotenv import load_dotenv

load_dotenv()

FLOWS_DIR = Path(__file__).parent / "flows"


def _maestro_available() -> bool:
    return shutil.which("maestro") is not None


def _device_available() -> bool:
    """True if `adb devices` lists at least one attached device/emulator."""
    if shutil.which("adb") is None:
        return False
    try:
        result = subprocess.run(
            ["adb", "devices"], capture_output=True, text=True, timeout=10
        )
    except Exception:
        return False
    lines = [
        line for line in result.stdout.splitlines()[1:] if line.strip().endswith("device")
    ]
    return len(lines) > 0


@pytest.fixture(scope="session")
def maestro_env_ready():
    """
    Skips the whole mobile session cleanly when the Maestro CLI or a device isn't
    available, instead of every test failing on a confusing subprocess/FileNotFoundError.
    """
    if not _maestro_available():
        pytest.skip(
            "Maestro CLI not found on PATH — install it and verify with "
            "`maestro --version` before running the mobile suite. See README.md 'Setup'."
        )
    if not _device_available():
        pytest.skip(
            "No device/emulator visible to `adb devices` — connect a real Android device "
            "or start an emulator with eWork SFA installed before running the mobile "
            "suite. See README.md 'Setup'."
        )
    return True


@pytest.fixture(scope="session")
def mobile_credentials_env():
    """
    Login credentials as env vars for Maestro's `-e KEY=VALUE`, sourced from .env — never
    hardcoded in a YAML flow (per the brief's engineering requirement). Falls back to the
    brief's own documented fallback credentials if .env doesn't set them; see README.md
    "Known issues" for why the fallback is this suite's default path (Company User creation
    for a newly-created company currently fails with a confirmed HTTP 500).
    """
    return {
        "MOBILE_COMPANY_ID": os.environ.get("MOBILE_COMPANY_ID", "5049209"),
        "MOBILE_USERNAME": os.environ.get("MOBILE_USERNAME", "salesmanqaauto"),
        "MOBILE_PASSWORD": os.environ.get("MOBILE_PASSWORD", "it.QA2025"),
    }
