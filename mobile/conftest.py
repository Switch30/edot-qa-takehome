"""
Shared fixtures for the Maestro-driven mobile suite.

The Maestro YAML flows in `mobile/flows/` are the source of truth for UI interaction;
pytest's job here is orchestration only - confirm the environment is usable, invoke each
flow as a subprocess, and feed the result into the same Allure run the web suite writes to.

Skips cleanly (not a confusing subprocess error) when Maestro CLI or a device isn't
available - see README.md "Setup" to run this for real.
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
    """Login credentials for Maestro's `-e KEY=VALUE`, sourced from .env - falls back to
    the brief's documented fallback credentials (see README.md "Known issues")."""
    return {
        "MOBILE_COMPANY_ID": os.environ.get("MOBILE_COMPANY_ID", "5049209"),
        "MOBILE_USERNAME": os.environ.get("MOBILE_USERNAME", "salesmanqaauto"),
        "MOBILE_PASSWORD": os.environ.get("MOBILE_PASSWORD", "it.QA2025"),
    }
