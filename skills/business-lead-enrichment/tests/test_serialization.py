"""Tests for workflow result serialization."""

import pytest

from business_lead_enrichment.models import (
    BusinessRecord,
    FieldValue,
    ProcessingCounts,
    Provenance,
    QualificationReason,
    WorkflowResult,
)
from business_lead_enrichment.serialization import (
    serialize_record,
    serialize_workflow_result,
    validate_output,
)


def make_record():
    source = Provenance(
        id="source-1",
        provider="website",
        source_url="https://example.com",
        observed_at="2026-12-04T12:00:00Z",
        note="Public company website",
    )

    return BusinessRecord(
        company_name="Example Agency",
        qualification_status="qualified",
        fields={
            "location": FieldValue(value="London, UK"),
            "website": FieldValue(
                value="https://example.com",
                source_ids=["source-1"],
            ),
            "email": FieldValue(
                value=["hello@example.com"],
                source_ids=["source-1"],
            ),
            "facebook": FieldValue(
                value="https://facebook.com/example",
            ),
            "instagram": FieldValue(
                value="https://instagram.com/example",
            ),
            "employee_count": FieldValue(value=25),
            "facebook_followers": FieldValue(value=1200),
            "instagram_followers": FieldValue(value=2500),
            "phone": FieldValue(status="not_found"),
        },
        provenance=[source],
        field_sources={
            "website": ["source-1"],
            "email": ["source-1"],
        },
        qualification_reasons=[
            QualificationReason(
                criterion="company_size_employees",
                status="met",
                explanation="Employee count 25 is within the requested range.",
            ),
            QualificationReason(
                criterion="public_email",
                status="met",
                explanation="The required field was found.",
            ),
        ],
    )


def test_serialize_record_maps_fields():
    result = serialize_record(make_record())

    assert result["company_name"] == "Example Agency"
    assert result["location"] == "London, UK"
    assert result["website"] == "https://example.com"
    assert result["public_email_addresses"] == [
        "hello@example.com"
    ]
    assert result["facebook_url"] == (
        "https://facebook.com/example"
    )
    assert result["instagram_url"] == (
        "https://instagram.com/example"
    )
    assert result["company_size_employees"] == 25
    assert result["facebook_followers"] == 1200
    assert result["instagram_followers"] == 2500


def test_serialize_record_preserves_qualification_reasons():
    result = serialize_record(make_record())

    assert result["qualification_reasons"] == [
        {
            "criterion": "company_size_employees",
            "status": "met",
            "explanation": (
                "Employee count 25 is within the requested range."
            ),
        },
        {
            "criterion": "public_email",
            "status": "met",
            "explanation": "The required field was found.",
        },
    ]


def test_serialize_record_includes_missing_fields():
    result = serialize_record(make_record())

    assert {
        "field": "phone",
        "status": "not_found",
    } in result["missing_or_unavailable_fields"]


def test_serialize_record_includes_provenance():
    result = serialize_record(make_record())

    assert result["provenance"] == [
        {
            "id": "source-1",
            "provider": "website",
            "source_url": "https://example.com",
            "observed_at": "2026-12-04T12:00:00Z",
            "note": "Public company website",
        }
    ]


def test_serialize_record_deduplicates_field_source_ids():
    result = serialize_record(make_record())

    website_sources = next(
        item
        for item in result["field_sources"]
        if item["field"] == "website"
    )

    assert website_sources["source_ids"] == ["source-1"]


def test_serialize_record_rejects_unknown_provenance_reference():
    record = make_record()
    record.fields["website"].source_ids = ["missing-source"]

    with pytest.raises(ValueError, match="missing provenance IDs"):
        serialize_record(record)


def test_serialize_record_uses_null_for_missing_values():
    record = BusinessRecord(
        company_name="Unknown Agency",
        fields={
            "website": FieldValue(status="not_found"),
            "email": FieldValue(status="not_checked"),
        },
    )

    result = serialize_record(record)

    assert result["website"] is None
    assert result["public_email_addresses"] == []
    assert result["facebook_url"] is None
    assert result["instagram_url"] is None
    assert result["company_size_employees"] is None


def test_serialize_workflow_result_builds_metadata():
    record = make_record()

    workflow_result = WorkflowResult(
        processing_status="completed",
        counts=ProcessingCounts(
            returned=1,
            qualified=1,
        ),
        records=[record],
    )

    result = serialize_workflow_result(
        request={
            "agency_type": "Digital marketing agency",
            "target_country": "United Kingdom",
            "requested_prospects": 10,
        },
        result=workflow_result,
        started_at="2026-12-04T11:00:00Z",
        completed_at="2026-12-04T12:00:00Z",
    )

    assert result["metadata"]["request_summary"] == (
        "Agency type: Digital marketing agency; "
        "Country: United Kingdom; "
        "Requested prospects: 10"
    )

    assert result["metadata"]["processing_status"] == "completed"

    assert result["metadata"]["result_counts"] == {
        "returned": 1,
        "qualified": 1,
        "not_qualified": 0,
        "partial": 0,
        "unknown": 0,
    }

    assert result["metadata"]["started_at"] == (
        "2026-12-04T11:00:00Z"
    )

    assert len(result["prospects"]) == 1


def test_serialized_result_passes_output_schema():
    record = make_record()

    workflow_result = WorkflowResult(
        processing_status="completed",
        counts=ProcessingCounts(
            returned=1,
            qualified=1,
        ),
        records=[record],
    )

    output = serialize_workflow_result(
        request={
            "agency_type": "Digital marketing agency",
            "target_country": "United Kingdom",
        },
        result=workflow_result,
    )

    validate_output(output)


def test_output_schema_rejects_invalid_website_url():
    record = make_record()
    record.fields["website"] = FieldValue(
        value="not-a-valid-url",
    )

    workflow_result = WorkflowResult(
        processing_status="completed",
        counts=ProcessingCounts(
            returned=1,
            qualified=1,
        ),
        records=[record],
    )

    output = serialize_workflow_result(
        request={
            "agency_type": "Digital marketing agency",
            "target_country": "United Kingdom",
        },
        result=workflow_result,
    )

    with pytest.raises(ValueError, match="Output schema validation failed"):
        validate_output(output)
        
def test_output_schema_rejects_inconsistent_result_counts():
    record = make_record()

    workflow_result = WorkflowResult(
        processing_status="completed",
        counts=ProcessingCounts(
            returned=2,
            qualified=1,
        ),
        records=[record],
    )

    output = serialize_workflow_result(
        request={
            "agency_type": "Digital marketing agency",
            "target_country": "United Kingdom",
        },
        result=workflow_result,
    )

    with pytest.raises(
        ValueError,
        match="Output count inconsistency",
    ):
        validate_output(output)

def test_output_schema_rejects_returned_count_mismatch():
    record = make_record()

    workflow_result = WorkflowResult(
        processing_status="completed",
        counts=ProcessingCounts(
            returned=2,
            qualified=1,
            unknown=1,
        ),
        records=[record],
    )

    output = serialize_workflow_result(
        request={
            "agency_type": "Digital marketing agency",
            "target_country": "United Kingdom",
        },
        result=workflow_result,
    )

    with pytest.raises(
        ValueError,
        match="output contains 1 prospects",
    ):
        validate_output(output)
