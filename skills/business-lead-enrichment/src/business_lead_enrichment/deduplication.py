
"""Conservative deduplication of business prospect records."""

import re
from urllib.parse import urlsplit, urlunsplit

from .models import BusinessRecord


def normalize_text(value: str | None) -> str:
    """Normalize text for reliable comparison."""
    if not value:
        return ""
    return " ".join(value.casefold().split())


def normalize_url(value: str | None) -> str:
    """Normalize a URL by removing scheme, www, query, and trailing slash."""
    if not value:
        return ""

    candidate = value.strip()
    if not candidate:
        return ""

    if "://" not in candidate:
        candidate = "https://" + candidate

    try:
        parsed = urlsplit(candidate)
        hostname = (parsed.hostname or "").casefold()
        if hostname.startswith("www."):
            hostname = hostname[4:]

        if not hostname:
            return ""

        path = re.sub(r"/+", "/", parsed.path).rstrip("/")
        return urlunsplit(("", hostname, path, "", "")).casefold()
    except ValueError:
        return ""


def get_field_value(record: BusinessRecord, field_name: str) -> str:
    """Return a string field value, or an empty string if unavailable."""
    field = record.fields.get(field_name)
    if field is None or field.value is None:
        return ""
    return str(field.value).strip()


def is_duplicate(first: BusinessRecord, second: BusinessRecord) -> bool:
    """Determine whether two records represent the same business."""

    first_website = normalize_url(get_field_value(first, "website"))
    second_website = normalize_url(get_field_value(second, "website"))

    if first_website and second_website and first_website == second_website:
        return True

    first_profile = normalize_url(get_field_value(first, "profile_url"))
    second_profile = normalize_url(get_field_value(second, "profile_url"))

    if first_profile and second_profile and first_profile == second_profile:
        return True

    first_name = normalize_text(first.company_name)
    second_name = normalize_text(second.company_name)

    first_location = normalize_text(get_field_value(first, "location"))
    second_location = normalize_text(get_field_value(second, "location"))

    return bool(
        first_name
        and second_name
        and first_location
        and second_location
        and first_name == second_name
        and first_location == second_location
    )


def deduplicate_records(
    records: list[BusinessRecord],
) -> list[BusinessRecord]:
    """Keep the first record and discard subsequent matching duplicates."""
    unique_records = []

    for record in records:
        if not any(is_duplicate(record, existing) for existing in unique_records):
            unique_records.append(record)

    return unique_records
