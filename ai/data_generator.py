"""
Phase 3A - AI-generated test data, with a deterministic Faker fallback.

`generate_company_data()` / `generate_customer_data()` each return `(data, source)`:
`data` is the flat dict the web/mobile tests plug straight into their existing COMPANY /
customer_env structures, `source` is `"ai"` or `"faker"` - callers attach it to Allure so
which path produced a given run's data is always visible in the evidence, never silent.

Flow: ask the AI for the free-text fields -> validate against ai/schemas.py's Pydantic
models -> on invalid JSON/validation failure, retry ONCE with the validation error fed
back into the prompt -> if that also fails, or no AI_API_KEY is configured, or the call
itself errors, fall back to Faker. The dropdown-constrained fields (industry, location
cascade, etc.) are never AI-generated - see ai/schemas.py's module docstring for why -
they come from the curated *_CONTEXT_POOL, chosen at random per call.
"""
from __future__ import annotations

import json
import logging
import random
import re

from faker import Faker
from pydantic import ValidationError

from ai.client import get_client
from ai.schemas import (
    COMPANY_CONTEXT_POOL,
    CUSTOMER_CONTEXT_POOL,
    CompanyData,
    CustomerData,
)

logger = logging.getLogger(__name__)

_faker = Faker("id_ID")

_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)

_COMPANY_PROMPT = """\
Generate ONE realistic but entirely fictional Indonesian company profile, for QA test data \
(not a real company). Return ONLY a JSON object, no prose, no markdown code fences, in \
exactly this shape:

{
  "company_name": "<3-18 chars, may include a legal prefix like PT/CV/UD, letters/digits/spaces/&/'/- only>",
  "email_local": "<lowercase email local-part, letters/digits/dots only, must NOT contain '+'>",
  "phone_local": "<Indonesian mobile number WITHOUT the leading 0, digits only, starts with 8, 8-11 digits total>",
  "street_address": "<a plausible Indonesian street address, 5-100 chars>"
}

Constraints that matter and WILL be validated: company_name must be <= 18 characters \
because a run-unique numeric suffix is appended afterwards and the real app silently \
clears the whole field once it exceeds 30 characters total. email_local must never \
contain '+' - the app's submit-time validation rejects it even though it's a valid \
RFC 5321 address."""

_CUSTOMER_PROMPT = """\
Generate ONE realistic but entirely fictional Indonesian retail customer/outlet profile, \
for QA test data (not a real person or business). Return ONLY a JSON object, no prose, no \
markdown code fences, in exactly this shape:

{
  "outlet_name": "<3-40 chars, plausible Indonesian store/outlet name, letters/digits/spaces/&/'/- only>",
  "contact_person": "<3-40 chars, a plausible Indonesian person's full name, letters/spaces/'/- only>",
  "email_local": "<lowercase email local-part, letters/digits/dots only, must NOT contain '+'>",
  "phone_local": "<Indonesian mobile number WITHOUT the leading 0, digits only, starts with 8, 8-11 digits total>",
  "street_address": "<a plausible Indonesian street address, 5-100 chars>",
  "ktp_number": "<exactly 16 digits, fictional - not a real KTP>"
}

email_local must never contain '+' - the app's submit-time validation rejects it even \
though it's a valid RFC 5321 address."""


def _extract_json(text: str) -> dict:
    return json.loads(_FENCE_RE.sub("", text.strip()).strip())


def _generate_via_ai(prompt: str, model_cls: type):
    try:
        client = get_client()
    except Exception as exc:  # e.g. AI_PROVIDER set to something unimplemented
        logger.warning("AI client unavailable, falling back to Faker: %s", exc)
        return None
    if client is None:
        return None

    current_prompt = prompt
    for attempt in range(2):
        try:
            raw = client.complete(current_prompt)
            data = _extract_json(raw)
            return model_cls.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as exc:
            logger.warning("AI data generation attempt %d failed validation: %s", attempt + 1, exc)
            current_prompt = (
                f"{prompt}\n\nYour previous response failed validation with this error:\n"
                f"{exc}\n\nReturn a corrected JSON object only."
            )
        except Exception as exc:  # network/auth/rate-limit - not worth retrying identically
            logger.warning("AI call failed, falling back to Faker: %s", exc)
            return None
    return None


def _safe_join(parts: list[str], max_len: int, min_len: int, fallback: str) -> str:
    text = " ".join(p for p in parts if p).strip()
    text = re.sub(r"[^A-Za-z0-9 .&'-]", "", text)[:max_len].strip()
    return text if len(text) >= min_len else fallback


def _fallback_company_data() -> CompanyData:
    prefix = random.choice(["PT", "CV", "UD"])
    word = _faker.city().split(" ")[0]
    name = _safe_join([prefix, word, "QA"], max_len=18, min_len=3, fallback="PT QA Faker")
    email_local = re.sub(r"[^a-z0-9.]", "", _faker.user_name().lower())[:20] or "qa.faker"
    phone_local = "8" + "".join(str(random.randint(0, 9)) for _ in range(9))
    return CompanyData(
        company_name=name,
        email_local=email_local,
        phone_local=phone_local,
        street_address=_faker.street_address(),
    )


def _fallback_customer_data() -> CustomerData:
    outlet_name = _safe_join(
        ["Toko", _faker.last_name()], max_len=40, min_len=3, fallback="Toko QA Faker"
    )
    contact_person = _safe_join(
        [_faker.first_name(), _faker.last_name()], max_len=40, min_len=3, fallback="QA Faker"
    )
    email_local = re.sub(r"[^a-z0-9.]", "", _faker.user_name().lower())[:20] or "qa.faker"
    phone_local = "8" + "".join(str(random.randint(0, 9)) for _ in range(9))
    ktp_number = "".join(str(random.randint(0, 9)) for _ in range(16))
    return CustomerData(
        outlet_name=outlet_name,
        contact_person=contact_person,
        email_local=email_local,
        phone_local=phone_local,
        street_address=_faker.street_address(),
        ktp_number=ktp_number,
    )


def generate_company_data() -> tuple[dict, str]:
    data = _generate_via_ai(_COMPANY_PROMPT, CompanyData)
    source = "ai"
    if data is None:
        data = _fallback_company_data()
        source = "faker"

    context = random.choice(COMPANY_CONTEXT_POOL)
    return (
        {
            "company_name": data.company_name,
            "email": f"{data.email_local}@example.com",
            "phone": data.phone_local,
            "industry_type": context.industry_type,
            "company_type": context.company_type,
            "language": context.language,
            "street_address": data.street_address,
            "country": context.country,
            "province": context.province,
            "city": context.city,
            "district": context.district,
            "sub_district": context.sub_district,
            "expected_postal_code": context.postal_code,
        },
        source,
    )


def generate_customer_data() -> tuple[dict, str]:
    data = _generate_via_ai(_CUSTOMER_PROMPT, CustomerData)
    source = "ai"
    if data is None:
        data = _fallback_customer_data()
        source = "faker"

    context = random.choice(CUSTOMER_CONTEXT_POOL)
    return (
        {
            "OUTLET_NAME": data.outlet_name,
            "OUTLET_PHONE": data.phone_local,
            "OUTLET_EMAIL": f"{data.email_local}@example.com",
            "CONTACT_PERSON": data.contact_person,
            "CHANNEL_TYPE": context.channel_type,
            "CUSTOMER_TYPE": context.customer_type,
            "ADDRESS_TYPE": context.address_type,
            "ADDRESS": data.street_address,
            "PROVINCE": context.province,
            "CITY": context.city,
            "DISTRICT": context.district,
            "SUB_DISTRICT": context.sub_district,
            "KTP_NUMBER": data.ktp_number,
        },
        source,
    )
