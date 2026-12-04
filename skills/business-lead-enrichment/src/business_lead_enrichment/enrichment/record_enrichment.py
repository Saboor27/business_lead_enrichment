"""Convert website pipeline results into structured business records."""

from datetime import datetime, timezone
from uuid import uuid4

from business_lead_enrichment.enrichment.website_pipeline import (
    WebsitePipelineResult,
)
from business_lead_enrichment.models import (
    BusinessRecord,
    FieldValue,
    Provenance,
)


WEBSITE_FIELDS = (
    "website",
    "email",
    "phone",
    "facebook",
    "instagram",
)


def enrich_record_from_website(
    record: BusinessRecord,
    result: WebsitePipelineResult,
) -> BusinessRecord:
    """Apply website extraction results to an existing business record."""

    source_id = str(uuid4())

    source_url = result.url or result.requested_url

    provenance = Provenance(
        id=source_id,
        provider="website",
        source_url=source_url,
        observed_at=datetime.now(timezone.utc).isoformat(),
        note=result.error if not result.success else "Public website extraction",
    )

    record.provenance.append(provenance)

    if not result.success:
        for field_name in WEBSITE_FIELDS:
            _set_field(
                record,
                field_name,
                FieldValue(
                    status="unavailable",
                    source_ids=[source_id],
                ),
            )

        record.processing_status = "partial"
        return record

    data = result.data or {}
    social_links = data.get("social_links") or {}

    extracted_values = {
        "website": result.url,
        "email": data.get("emails") or [],
        "phone": data.get("phones") or [],
        "facebook": social_links.get("facebook"),
        "instagram": social_links.get("instagram"),
    }

    for field_name, value in extracted_values.items():
        if value:
            field_value = FieldValue(
                value=value,
                source_ids=[source_id],
            )
        else:
            field_value = FieldValue(
                status="not_found",
                source_ids=[source_id],
            )

        _set_field(record, field_name, field_value)

    return record


def _set_field(
    record: BusinessRecord,
    field_name: str,
    new_value: FieldValue,
) -> None:
    """Update a field without replacing an existing successful value."""

    existing = record.fields.get(field_name)

    if existing is not None and existing.status is None:
        return

    record.fields[field_name] = new_value

    record.field_sources[field_name] = list(
        dict.fromkeys(
            record.field_sources.get(field_name, [])
            + new_value.source_ids
        )
    )
