"""Serialize workflow results into the public output schema."""

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from .models import BusinessRecord, WorkflowResult


FIELD_NAME_MAPPING = {
    "email": "public_email_addresses",
    "employee_count": "company_size_employees",
    "facebook": "facebook_url",
    "instagram": "instagram_url",
}


def _get_value(record: BusinessRecord, field_name: str) -> Any:
    """Return a successfully obtained field value, otherwise None."""

    field = record.fields.get(field_name)

    if field is None or field.status is not None:
        return None

    return field.value


def _get_string(record: BusinessRecord, field_name: str) -> str | None:
    """Return a nullable string field."""

    value = _get_value(record, field_name)

    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError(
            f"{record.company_name}: {field_name} must be a string."
        )

    return value or None


def _get_integer(record: BusinessRecord, field_name: str) -> int | None:
    """Return a nullable non-negative integer field."""

    value = _get_value(record, field_name)

    if value is None:
        return None

    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(
            f"{record.company_name}: {field_name} must be a "
            "non-negative integer."
        )

    return value


def _get_email_addresses(record: BusinessRecord) -> list[str]:
    """Normalize a single email or a collection of email addresses."""

    value = _get_value(record, "email")

    if value is None:
        return []

    if isinstance(value, str):
        addresses = [value]
    elif isinstance(value, (list, tuple)):
        addresses = list(value)
    else:
        raise ValueError(
            f"{record.company_name}: email must be a string or list."
        )

    if any(not isinstance(address, str) for address in addresses):
        raise ValueError(
            f"{record.company_name}: every email address must be a string."
        )

    unique_addresses = []
    seen = set()

    for address in addresses:
        address = address.strip()

        if address and address.casefold() not in seen:
            unique_addresses.append(address)
            seen.add(address.casefold())

    return unique_addresses


def _serialize_qualification_reasons(
    record: BusinessRecord,
) -> list[dict[str, str]]:
    """Convert qualification explanations into output dictionaries."""

    return [
        {
            "criterion": reason.criterion,
            "status": reason.status,
            "explanation": reason.explanation,
        }
        for reason in record.qualification_reasons
    ]


def _serialize_missing_fields(
    record: BusinessRecord,
) -> list[dict[str, str]]:
    """Include fields with an explicit missing or evidence status."""

    missing_fields = []

    for field_name, field_value in record.fields.items():
        if field_value.status is None:
            continue

        item = {
            "field": FIELD_NAME_MAPPING.get(field_name, field_name),
            "status": field_value.status,
        }

        missing_fields.append(item)

    return missing_fields


def _serialize_provenance(
    record: BusinessRecord,
) -> list[dict[str, str]]:
    """Convert provenance records and omit optional empty values."""

    provenance = []

    for source in record.provenance:
        item = {
            "id": source.id,
            "provider": source.provider,
        }

        if source.source_url is not None:
            item["source_url"] = source.source_url

        if source.observed_at is not None:
            item["observed_at"] = source.observed_at

        if source.note is not None:
            item["note"] = source.note

        provenance.append(item)

    return provenance


def _serialize_field_sources(
    record: BusinessRecord,
) -> list[dict[str, Any]]:
    """Combine field-source references and verify their provenance."""

    source_mapping = {}

    for field_name, source_ids in record.field_sources.items():
        output_name = FIELD_NAME_MAPPING.get(field_name, field_name)
        source_mapping.setdefault(output_name, [])

        for source_id in source_ids:
            if source_id not in source_mapping[output_name]:
                source_mapping[output_name].append(source_id)

    for field_name, field_value in record.fields.items():
        output_name = FIELD_NAME_MAPPING.get(field_name, field_name)
        source_mapping.setdefault(output_name, [])

        for source_id in field_value.source_ids:
            if source_id not in source_mapping[output_name]:
                source_mapping[output_name].append(source_id)

    known_source_ids = {
        source.id for source in record.provenance
    }

    result = []

    for field_name, source_ids in source_mapping.items():
        if not source_ids:
            continue

        unknown_ids = set(source_ids) - known_source_ids

        if unknown_ids:
            raise ValueError(
                f"{record.company_name}: field {field_name!r} "
                f"references missing provenance IDs: "
                f"{sorted(unknown_ids)}"
            )

        result.append({
            "field": field_name,
            "source_ids": source_ids,
        })

    return result


def serialize_record(record: BusinessRecord) -> dict[str, Any]:
    """Convert one BusinessRecord into the public prospect structure."""

    return {
        "company_name": record.company_name,
        "location": _get_string(record, "location"),
        "website": _get_string(record, "website"),
        "public_email_addresses": _get_email_addresses(record),
        "facebook_url": _get_string(record, "facebook"),
        "instagram_url": _get_string(record, "instagram"),
        "facebook_followers": _get_integer(
            record,
            "facebook_followers",
        ),
        "instagram_followers": _get_integer(
            record,
            "instagram_followers",
        ),
        "company_size_employees": _get_integer(
            record,
            "employee_count",
        ),
        "qualification_status": record.qualification_status,
        "qualification_reasons": _serialize_qualification_reasons(
            record,
        ),
        "missing_or_unavailable_fields": _serialize_missing_fields(
            record,
        ),
        "provenance": _serialize_provenance(record),
        "field_sources": _serialize_field_sources(record),
    }


def _build_request_summary(request: dict[str, Any]) -> str:
    """Build a concise summary using only supplied request information."""

    summary_fields = (
        ("Agency type", "agency_type"),
        ("Industry", "industry"),
        ("Country", "target_country"),
        ("Target location", "target_location"),
        ("Requested prospects", "requested_prospects"),
    )

    parts = []

    for label, field_name in summary_fields:
        value = request.get(field_name)

        if value is not None:
            parts.append(f"{label}: {value}")

    return "; ".join(parts)


def serialize_workflow_result(
    request: dict[str, Any],
    result: WorkflowResult,
    started_at: str | None = None,
    completed_at: str | None = None,
) -> dict[str, Any]:
    """Convert a WorkflowResult into the public JSON structure."""

    metadata = {
        "request_summary": _build_request_summary(request),
        "processing_status": result.processing_status,
        "result_counts": {
            "returned": result.counts.returned,
            "qualified": result.counts.qualified,
            "not_qualified": result.counts.not_qualified,
            "partial": result.counts.partial,
            "unknown": result.counts.unknown,
        },
    }

    if started_at is not None:
        metadata["started_at"] = started_at

    if completed_at is not None:
        metadata["completed_at"] = completed_at

    if result.errors:
        metadata["notes"] = result.errors.copy()

    return {
        "metadata": metadata,
        "prospects": [
            serialize_record(record)
            for record in result.records
        ],
    }


def validate_output(
    data: dict[str, Any],
    schema_path: str | Path | None = None,
) -> None:
    """Validate serialized output against the JSON output schema.

    Raises ValueError with useful validation details if invalid.
    """

    if schema_path is None:
        schema_path = (
            Path(__file__).resolve().parents[2]
            / "references"
            / "output_schema.json"
        )

    schema_path = Path(schema_path)

    with schema_path.open("r", encoding="utf-8") as schema_file:
        schema = json.load(schema_file)

    Draft202012Validator.check_schema(schema)

    validator = Draft202012Validator(
        schema,
        format_checker=FormatChecker(),
    )

    errors = sorted(
        validator.iter_errors(data),
        key=lambda error: list(error.absolute_path),
    )

    if errors:
        messages = []

        for error in errors:
            location = ".".join(
                str(part) for part in error.absolute_path
            ) or "<root>"

            messages.append(f"{location}: {error.message}")

        raise ValueError(
            "Output schema validation failed:\n"
            + "\n".join(messages)
        )
    counts = data["metadata"]["result_counts"]

    qualification_total = (
        counts["qualified"]
        + counts["not_qualified"]
        + counts["partial"]
        + counts["unknown"]
    )

    if counts["returned"] != qualification_total:
        raise ValueError(
            "Output count inconsistency: returned count "
            f"is {counts['returned']}, but qualification counts "
            f"sum to {qualification_total}."
        )
    
    actual_prospects = len(data["prospects"])

    if counts["returned"] != actual_prospects:
        raise ValueError(
            "Output count inconsistency: returned count "
            f"is {counts['returned']}, but the output contains "
            f"{actual_prospects} prospects."
        )
