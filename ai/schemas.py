"""
Data shapes for Phase 3A (AI-generated test data).

Two kinds of field live in the web/mobile forms this suite drives:

1. Free-text fields (company/outlet name, email local-part, phone, street address,
   contact person, KTP number) - safe for an AI/Faker to invent freely, validated here
   against the real constraints this app enforces (see README "Known issues": the
   30-char Company Name limit, the '+'-in-email rejection, etc).
2. Dropdown-constrained fields (Industry Type, Company Type, Language, Country, the
   Province/City/District/Sub District cascade, Channel Type, Customer Type, Address
   Type) - these must match an option that actually exists in the app, which an LLM
   generating from general knowledge cannot guarantee (Indonesia has thousands of
   sub-districts; the app only accepts specific ones). These are never AI-generated -
   they're picked from `*_CONTEXT_POOL` below, a set of combinations confirmed live
   against the real app. Each pool currently holds exactly ONE confirmed-valid entry
   (see README/AI_USAGE.md for why) - the pool shape supports more once additional
   combinations are verified live.
"""
from __future__ import annotations

import re

from pydantic import BaseModel, field_validator

_NAME_CHARS = re.compile(r"^[A-Za-z0-9 .&'-]+$")
_EMAIL_LOCAL = re.compile(r"^[a-z0-9](?:[a-z0-9.]*[a-z0-9])?$")
_ID_MOBILE_LOCAL = re.compile(r"^8[0-9]{7,10}$")  # Indonesian mobile, no leading 0
_KTP = re.compile(r"^[0-9]{16}$")


class LocationContext(BaseModel):
    """One fully cascaded, confirmed-valid Province/City/District/Sub District chain."""

    country: str
    province: str
    city: str
    district: str
    sub_district: str
    postal_code: str


class CompanyContext(LocationContext):
    industry_type: str
    company_type: str
    language: str


class CustomerContext(LocationContext):
    channel_type: str
    customer_type: str
    address_type: str


# Confirmed live 2026-08-22 against the real app (web register-company wizard and the
# mobile New Customer Registration flow both use this same chain) - see README "Mobile
# suite design" and `web/tests/test_register_company.py`'s COMPANY dict.
COMPANY_CONTEXT_POOL: list[CompanyContext] = [
    CompanyContext(
        country="Indonesia",
        province="DKI JAKARTA",
        city="JAKARTA SELATAN",
        district="KEBAYORAN BARU",
        sub_district="SENAYAN",
        postal_code="12190",
        industry_type="Retail",
        company_type="Importer/Exporter",
        language="Indonesia",
    ),
]

CUSTOMER_CONTEXT_POOL: list[CustomerContext] = [
    CustomerContext(
        country="Indonesia",
        province="DKI JAKARTA",
        city="JAKARTA SELATAN",
        district="KEBAYORAN BARU",
        sub_district="SENAYAN",
        postal_code="12190",
        channel_type="Modern Trade (MT)",
        customer_type="Semi Grosir",
        address_type="Others",
    ),
]


class CompanyData(BaseModel):
    """Free-text fields for the Register Company wizard's Step 1."""

    company_name: str
    email_local: str
    phone_local: str
    street_address: str

    @field_validator("company_name")
    @classmethod
    def _company_name(cls, v: str) -> str:
        v = v.strip()
        # <=18 so a " {6-digit run suffix}" still fits under the app's hard 30-char
        # limit, which CLEARS the field (doesn't truncate) once exceeded - see README.
        if not (3 <= len(v) <= 18):
            raise ValueError("company_name must be 3-18 chars")
        if not _NAME_CHARS.match(v):
            raise ValueError("company_name has disallowed characters")
        return v

    @field_validator("email_local")
    @classmethod
    def _email_local(cls, v: str) -> str:
        v = v.strip().lower()
        # The app rejects '+' at submit time even though it's RFC 5321-valid - see README.
        if "+" in v:
            raise ValueError("email_local must not contain '+'")
        if not _EMAIL_LOCAL.match(v):
            raise ValueError("email_local is not a plausible email local-part")
        return v

    @field_validator("phone_local")
    @classmethod
    def _phone_local(cls, v: str) -> str:
        v = v.strip()
        if not _ID_MOBILE_LOCAL.match(v):
            raise ValueError("phone_local must be digits, starting with 8, 8-11 digits total")
        return v

    @field_validator("street_address")
    @classmethod
    def _street_address(cls, v: str) -> str:
        v = v.strip()
        if not (5 <= len(v) <= 100):
            raise ValueError("street_address must be 5-100 chars")
        return v


class CustomerData(BaseModel):
    """Free-text fields for the mobile New Customer Registration wizard."""

    outlet_name: str
    contact_person: str
    email_local: str
    phone_local: str
    street_address: str
    ktp_number: str

    @field_validator("outlet_name", "contact_person")
    @classmethod
    def _plain_name(cls, v: str) -> str:
        v = v.strip()
        if not (3 <= len(v) <= 40):
            raise ValueError("must be 3-40 chars")
        if not _NAME_CHARS.match(v):
            raise ValueError("has disallowed characters")
        return v

    @field_validator("email_local")
    @classmethod
    def _email_local(cls, v: str) -> str:
        v = v.strip().lower()
        if "+" in v:
            raise ValueError("email_local must not contain '+'")
        if not _EMAIL_LOCAL.match(v):
            raise ValueError("email_local is not a plausible email local-part")
        return v

    @field_validator("phone_local")
    @classmethod
    def _phone_local(cls, v: str) -> str:
        v = v.strip()
        if not _ID_MOBILE_LOCAL.match(v):
            raise ValueError("phone_local must be digits, starting with 8, 8-11 digits total")
        return v

    @field_validator("street_address")
    @classmethod
    def _street_address(cls, v: str) -> str:
        v = v.strip()
        if not (5 <= len(v) <= 100):
            raise ValueError("street_address must be 5-100 chars")
        return v

    @field_validator("ktp_number")
    @classmethod
    def _ktp(cls, v: str) -> str:
        v = v.strip()
        if not _KTP.match(v):
            raise ValueError("ktp_number must be exactly 16 digits")
        return v
