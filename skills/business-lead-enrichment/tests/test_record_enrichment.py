"""Tests for converting website results into business records."""

from business_lead_enrichment.enrichment.record_enrichment import (
    enrich_record_from_website,
)
from business_lead_enrichment.enrichment.website_pipeline import (
    WebsitePipelineResult,
)
from business_lead_enrichment.models import (
    BusinessRecord,
    FieldValue,
)


def make_record(fields=None):
    return BusinessRecord(
        company_name="Example Agency",
        fields=fields or {},
    )


def successful_result(data=None):
    return WebsitePipelineResult(
        success=True,
        requested_url="https://example.com",
        url="https://www.example.com/",
        status_code=200,
        data=data or {},
    )


def failed_result():
    return WebsitePipelineResult(
        success=False,
        requested_url="https://example.com",
        url="https://example.com",
        status_code=None,
        error="Connection timed out",
    )


def test_successful_enrichment_maps_extracted_fields():
    record = make_record()

    result = successful_result({
        "title": "Example Agency",
        "description": "Digital marketing services",
        "emails": ["hello@example.com", "sales@example.com"],
        "phones": ["+1 555 123 4567"],
        "social_links": {
            "facebook": "https://facebook.com/example",
            "instagram": "https://instagram.com/example",
        },
    })

    enriched = enrich_record_from_website(record, result)

    assert enriched.fields["website"].value == "https://www.example.com/"
    assert enriched.fields["email"].value == [
        "hello@example.com",
        "sales@example.com",
    ]
    assert enriched.fields["phone"].value == ["+1 555 123 4567"]
    assert enriched.fields["facebook"].value == (
        "https://facebook.com/example"
    )
    assert enriched.fields["instagram"].value == (
        "https://instagram.com/example"
    )


def test_successful_enrichment_marks_missing_fields():
    record = make_record()

    enriched = enrich_record_from_website(
        record,
        successful_result(),
    )

    for field_name in (
        "email",
        "phone",
        "facebook",
        "instagram",
    ):
        assert enriched.fields[field_name].status == "not_found"

    assert enriched.fields["website"].value == "https://www.example.com/"


def test_failed_fetch_marks_fields_unavailable():
    record = make_record()

    enriched = enrich_record_from_website(
        record,
        failed_result(),
    )

    for field_name in (
        "website",
        "email",
        "phone",
        "facebook",
        "instagram",
    ):
        assert enriched.fields[field_name].status == "unavailable"


def test_failed_fetch_sets_partial_processing_status():
    record = make_record()

    enriched = enrich_record_from_website(
        record,
        failed_result(),
    )

    assert enriched.processing_status == "partial"


def test_provenance_is_recorded():
    record = make_record()

    enriched = enrich_record_from_website(
        record,
        successful_result({
            "emails": ["hello@example.com"],
        }),
    )

    assert len(enriched.provenance) == 1

    source = enriched.provenance[0]

    assert source.provider == "website"
    assert source.source_url == "https://www.example.com/"
    assert source.observed_at is not None

    assert enriched.fields["email"].source_ids == [source.id]
    assert enriched.field_sources["email"] == [source.id]


def test_failed_fetch_records_error_in_provenance():
    record = make_record()

    enriched = enrich_record_from_website(
        record,
        failed_result(),
    )

    assert len(enriched.provenance) == 1
    assert enriched.provenance[0].note == "Connection timed out"


def test_existing_successful_field_is_preserved():
    existing_email = FieldValue(
        value=["existing@example.com"],
        source_ids=["previous-source"],
    )

    record = make_record({
        "email": existing_email,
    })

    result = successful_result({
        "emails": ["new@example.com"],
    })

    enriched = enrich_record_from_website(record, result)

    assert enriched.fields["email"] is existing_email
    assert enriched.fields["email"].value == ["existing@example.com"]


def test_existing_missing_field_can_be_updated():
    record = make_record({
        "email": FieldValue(status="not_checked"),
    })

    result = successful_result({
        "emails": ["hello@example.com"],
    })

    enriched = enrich_record_from_website(record, result)

    assert enriched.fields["email"].value == ["hello@example.com"]
    assert enriched.fields["email"].status is None


def test_field_sources_do_not_duplicate_ids():
    record = make_record({
        "email": FieldValue(
            status="not_checked",
            source_ids=["previous-source"],
        ),
    })

    record.field_sources["email"] = ["previous-source"]

    result = successful_result({
        "emails": ["hello@example.com"],
    })

    enriched = enrich_record_from_website(record, result)

    assert len(enriched.field_sources["email"]) == 2
    assert enriched.field_sources["email"][0] == "previous-source"
