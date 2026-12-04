"""Tests for workflow request validation."""

from business_lead_enrichment.workflow import (
    validate_workflow_request,
)

from business_lead_enrichment.workflow import (
    deduplicate_workflow_records,
)

from business_lead_enrichment.models import (
    BusinessRecord,
    FieldValue,
)
from business_lead_enrichment.workflow import qualify_records

from business_lead_enrichment.workflow import (
    calculate_processing_counts,
    determine_processing_status,
    build_workflow_result,
)

from unittest.mock import patch

from business_lead_enrichment.enrichment.website_pipeline import (
    WebsitePipelineResult,
)
from business_lead_enrichment.workflow import run_workflow

from business_lead_enrichment.workflow import run_workflow_output

def valid_request():
    return {
        "agency_type": "Digital marketing agency",
        "target_country": "United States",
        "requested_prospects": 50,
        "output_format": "json",
    }


def test_workflow_accepts_valid_request():
    result = validate_workflow_request(valid_request())

    assert result.valid is True
    assert result.issues == []


def test_workflow_rejects_invalid_request():
    request = valid_request()
    request["requested_prospects"] = 0

    result = validate_workflow_request(request)

    assert result.valid is False
    assert result.issues


def test_workflow_rejects_non_dictionary_request():
    result = validate_workflow_request("invalid")

    assert result.valid is False
    assert result.issues



def test_qualify_records_marks_matching_record_qualified():
    record = BusinessRecord(
        company_name="Example Agency",
        fields={
            "email": FieldValue(value=["hello@example.com"]),
            "instagram": FieldValue(
                value="https://instagram.com/example"
            ),
        },
    )

    request = {
        "qualification": {
            "required_contact_fields": ["public_email"],
            "required_social_presence": ["instagram"],
        }
    }

    results = qualify_records([record], request)

    assert results[0].qualification_status == "qualified"


def test_qualify_records_marks_missing_email_not_qualified():
    record = BusinessRecord(
        company_name="Example Agency",
        fields={
            "email": FieldValue(status="not_found"),
        },
    )

    request = {
        "qualification": {
            "required_contact_fields": ["public_email"],
        }
    }

    results = qualify_records([record], request)

    assert results[0].qualification_status == "not_qualified"


def test_qualify_records_marks_insufficient_evidence_unknown():
    record = BusinessRecord(
        company_name="Example Agency",
    )

    request = {
        "qualification": {
            "required_contact_fields": ["public_email"],
        }
    }

    results = qualify_records([record], request)

    assert results[0].qualification_status == "unknown"


def test_qualify_records_preserves_processing_status():
    record = BusinessRecord(
        company_name="Example Agency",
        processing_status="partial",
        fields={
            "email": FieldValue(value=["hello@example.com"]),
        },
    )

    request = {
        "qualification": {
            "required_contact_fields": ["public_email"],
        }
    }

    qualify_records([record], request)

    assert record.qualification_status == "qualified"
    assert record.processing_status == "partial"


def test_qualify_records_handles_multiple_records():
    qualified_record = BusinessRecord(
        company_name="Qualified Agency",
        fields={
            "email": FieldValue(value=["hello@example.com"]),
        },
    )

    unqualified_record = BusinessRecord(
        company_name="Unqualified Agency",
        fields={
            "email": FieldValue(status="not_found"),
        },
    )

    request = {
        "qualification": {
            "required_contact_fields": ["public_email"],
        }
    }

    results = qualify_records(
        [qualified_record, unqualified_record],
        request,
    )

    assert len(results) == 2
    assert results[0].qualification_status == "qualified"
    assert results[1].qualification_status == "not_qualified"



def test_workflow_removes_duplicate_records():
    first = BusinessRecord(
        company_name="Alpha Agency",
        fields={
            "website": FieldValue(value="https://alpha.com"),
        },
    )

    duplicate = BusinessRecord(
        company_name="Different Name",
        fields={
            "website": FieldValue(value="https://www.alpha.com/"),
        },
    )

    another = BusinessRecord(
        company_name="Beta Agency",
        fields={
            "website": FieldValue(value="https://beta.com"),
        },
    )

    results = deduplicate_workflow_records(
        [first, duplicate, another]
    )

    assert results == [first, another]


def test_deduplication_preserves_first_record_qualification():
    first = BusinessRecord(
        company_name="Alpha Agency",
        qualification_status="qualified",
        fields={
            "website": FieldValue(value="https://alpha.com"),
        },
    )

    duplicate = BusinessRecord(
        company_name="Another Name",
        fields={
            "website": FieldValue(value="https://alpha.com"),
        },
    )

    results = deduplicate_workflow_records([first, duplicate])

    assert len(results) == 1
    assert results[0].qualification_status == "qualified"


def test_deduplication_preserves_first_record_provenance():
    from business_lead_enrichment.models import Provenance

    source = Provenance(
        id="source-1",
        provider="website",
        source_url="https://alpha.com",
    )

    first = BusinessRecord(
        company_name="Alpha Agency",
        fields={
            "website": FieldValue(value="https://alpha.com"),
        },
        provenance=[source],
    )

    duplicate = BusinessRecord(
        company_name="Another Name",
        fields={
            "website": FieldValue(value="https://alpha.com"),
        },
    )

    results = deduplicate_workflow_records([first, duplicate])

    assert results[0].provenance == [source]

def test_workflow_deduplication_handles_empty_input():
    assert deduplicate_workflow_records([]) == []


def test_processing_counts_cover_all_qualification_statuses():
    records = [
        BusinessRecord("A", qualification_status="qualified"),
        BusinessRecord("B", qualification_status="qualified"),
        BusinessRecord("C", qualification_status="not_qualified"),
        BusinessRecord("D", qualification_status="partial"),
        BusinessRecord("E", qualification_status="unknown"),
    ]

    counts = calculate_processing_counts(records)

    assert counts.returned == 5
    assert counts.qualified == 2
    assert counts.not_qualified == 1
    assert counts.partial == 1
    assert counts.unknown == 1


def test_processing_status_is_completed_when_all_records_complete():
    records = [
        BusinessRecord("A", processing_status="completed"),
        BusinessRecord("B", processing_status="completed"),
    ]

    assert determine_processing_status(records) == "completed"


def test_processing_status_is_partial_when_one_record_is_partial():
    records = [
        BusinessRecord("A", processing_status="completed"),
        BusinessRecord("B", processing_status="partial"),
    ]

    assert determine_processing_status(records) == "partial"


def test_processing_status_is_failed_when_all_records_fail():
    records = [
        BusinessRecord("A", processing_status="failed"),
        BusinessRecord("B", processing_status="failed"),
    ]

    assert determine_processing_status(records) == "failed"


def test_processing_status_is_partial_for_mixed_failed_and_completed():
    records = [
        BusinessRecord("A", processing_status="completed"),
        BusinessRecord("B", processing_status="failed"),
    ]

    assert determine_processing_status(records) == "partial"


def test_processing_status_is_failed_when_no_records_and_errors():
    assert determine_processing_status(
        [],
        ["Request processing failed"],
    ) == "failed"


def test_build_workflow_result():
    records = [
        BusinessRecord(
            "A",
            qualification_status="qualified",
            processing_status="completed",
        ),
        BusinessRecord(
            "B",
            qualification_status="not_qualified",
            processing_status="completed",
        ),
    ]

    result = build_workflow_result(records)

    assert result.processing_status == "completed"
    assert result.counts.returned == 2
    assert result.counts.qualified == 1
    assert result.counts.not_qualified == 1
    assert result.records == records
    assert result.errors == []

def test_run_workflow_rejects_invalid_request():
    request = valid_request()
    request["requested_prospects"] = 0

    with patch(
        "business_lead_enrichment.workflow.process_website"
    ) as mock_process:
        result = run_workflow(request, [])

    assert result.processing_status == "failed"
    assert result.counts.returned == 0
    assert result.records == []
    assert result.errors
    mock_process.assert_not_called()


def test_run_workflow_processes_website_and_qualifies_record():
    record = BusinessRecord(
        company_name="Example Agency",
        fields={
            "website": FieldValue(
                value="https://example.com"
            ),
        },
    )

    request = valid_request()
    request["qualification"] = {
        "required_contact_fields": ["public_email"],
    }

    website_result = WebsitePipelineResult(
        success=True,
        requested_url="https://example.com",
        url="https://example.com",
        status_code=200,
        data={
            "emails": ["hello@example.com"],
            "phones": [],
            "social_links": {},
        },
    )

    with patch(
        "business_lead_enrichment.workflow.process_website",
        return_value=website_result,
    ) as mock_process:
        result = run_workflow(request, [record])

    mock_process.assert_called_once_with("https://example.com")

    assert result.processing_status == "completed"
    assert result.counts.returned == 1
    assert result.counts.qualified == 1
    assert result.records[0].qualification_status == "qualified"
    assert record.fields["email"].value == ["hello@example.com"]


def test_run_workflow_marks_missing_website_not_checked():
    record = BusinessRecord(
        company_name="No Website Agency",
    )

    with patch(
        "business_lead_enrichment.workflow.process_website"
    ) as mock_process:
        result = run_workflow(valid_request(), [record])

    mock_process.assert_not_called()

    assert result.processing_status == "partial"
    assert result.records[0].processing_status == "partial"
    assert record.fields["website"].status == "not_checked"
    assert record.fields["email"].status == "not_checked"


def test_run_workflow_handles_failed_website_fetch():
    record = BusinessRecord(
        company_name="Unavailable Agency",
        fields={
            "website": FieldValue(
                value="https://unavailable.example"
            ),
        },
    )

    website_result = WebsitePipelineResult(
        success=False,
        requested_url="https://unavailable.example",
        url="https://unavailable.example",
        error="Connection timed out",
    )

    with patch(
        "business_lead_enrichment.workflow.process_website",
        return_value=website_result,
    ):
        result = run_workflow(valid_request(), [record])

    assert result.processing_status == "partial"
    assert record.processing_status == "partial"
    assert record.fields["email"].status == "unavailable"
    assert record.provenance[0].note == "Connection timed out"


def test_run_workflow_removes_duplicate_records():
    first = BusinessRecord(
        company_name="First Agency",
        fields={
            "website": FieldValue(
                value="https://example.com"
            ),
        },
    )

    duplicate = BusinessRecord(
        company_name="Second Agency",
        fields={
            "website": FieldValue(
                value="https://www.example.com/"
            ),
        },
    )

    website_result = WebsitePipelineResult(
        success=True,
        requested_url="https://example.com",
        url="https://example.com",
        status_code=200,
        data={
            "emails": ["hello@example.com"],
            "phones": [],
            "social_links": {},
        },
    )

    with patch(
        "business_lead_enrichment.workflow.process_website",
        return_value=website_result,
    ):
        result = run_workflow(
            valid_request(),
            [first, duplicate],
        )

    assert result.counts.returned == 1
    assert len(result.records) == 1
    assert result.records[0].company_name == "First Agency"


def test_run_workflow_records_unexpected_processing_error():
    record = BusinessRecord(
        company_name="Error Agency",
        fields={
            "website": FieldValue(
                value="https://example.com"
            ),
        },
    )

    with patch(
        "business_lead_enrichment.workflow.process_website",
        side_effect=RuntimeError("Unexpected failure"),
    ):
        result = run_workflow(valid_request(), [record])

    assert result.processing_status == "partial"
    assert result.counts.returned == 1
    assert len(result.errors) == 1
    assert "Unexpected failure" in result.errors[0]
    assert record.processing_status == "partial"

def test_run_workflow_marks_empty_website_not_checked():
    record = BusinessRecord(
        company_name="Empty Website Agency",
        fields={
            "website": FieldValue(value=""),
        },
    )

    with patch(
        "business_lead_enrichment.workflow.process_website"
    ) as mock_process:
        result = run_workflow(valid_request(), [record])

    mock_process.assert_not_called()

    assert result.records[0].fields["website"].status == "not_checked"
    assert result.processing_status == "partial"


def test_run_workflow_output_returns_valid_json_structure():
    record = BusinessRecord(
        company_name="Example Agency",
        fields={
            "email": FieldValue(value=["hello@example.com"]),
    })

    request = valid_request()
    request["qualification"] = {
        "required_contact_fields": ["public_email"],
    }

    with patch(
        "business_lead_enrichment.workflow.process_website"
    ) as mock_process:
        output = run_workflow_output(request, [record])

    mock_process.assert_not_called()

    assert output["metadata"]["processing_status"] == "partial"
    assert output["metadata"]["result_counts"]["returned"] == 1
    assert len(output["prospects"]) == 1

    prospect = output["prospects"][0]

    assert prospect["company_name"] == "Example Agency"
    assert prospect["public_email_addresses"] == [
        "hello@example.com"
    ]
    assert prospect["qualification_status"] == "qualified"


def test_run_workflow_output_handles_invalid_request():
    request = valid_request()
    request["requested_prospects"] = 0

    output = run_workflow_output(request, [])

    assert output["metadata"]["processing_status"] == "failed"
    assert output["metadata"]["result_counts"]["returned"] == 0
    assert output["prospects"] == []
    assert output["metadata"]["notes"]
