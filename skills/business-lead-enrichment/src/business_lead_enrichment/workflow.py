"""Main workflow entry point for business lead enrichment."""

from typing import Any

from business_lead_enrichment.deduplication import (
    deduplicate_records,
)
from business_lead_enrichment.enrichment.record_enrichment import (
    enrich_record_from_website,
)
from business_lead_enrichment.enrichment.website_pipeline import (
    process_website,
    WebsitePipelineResult,
)
from business_lead_enrichment.models import (
    BusinessRecord,
    FieldValue,
    ProcessingCounts,
    WorkflowResult,
    ValidationResult,
)
from business_lead_enrichment.qualification import (
    evaluate_qualification,
)
from business_lead_enrichment.validation import validate_request

from business_lead_enrichment.serialization import (
    serialize_workflow_result,
    validate_output,
)

def validate_workflow_request(
    request: Any,
) -> ValidationResult:
    """Validate a prospect research request before processing."""

    return validate_request(request)


def qualify_records(
    records: list[BusinessRecord],
    request: dict[str, Any],
) -> list[BusinessRecord]:
    """Evaluate qualification criteria for business records."""

    qualification = request.get("qualification")

    for record in records:
        evaluate_qualification(record, qualification)

    return records


def deduplicate_workflow_records(
    records: list[BusinessRecord],
) -> list[BusinessRecord]:
    """Remove duplicate prospects while preserving the first record."""

    return deduplicate_records(records)


def calculate_processing_counts(
    records: list[BusinessRecord],
) -> ProcessingCounts:
    """Calculate qualification counts for returned records."""

    counts = ProcessingCounts(returned=len(records))

    for record in records:
        if record.qualification_status == "qualified":
            counts.qualified += 1
        elif record.qualification_status == "not_qualified":
            counts.not_qualified += 1
        elif record.qualification_status == "partial":
            counts.partial += 1
        else:
            counts.unknown += 1

    return counts


def determine_processing_status(
    records: list[BusinessRecord],
    errors: list[str] | None = None,
) -> str:
    """Determine overall processing status independently of qualification."""

    errors = errors or []

    if records and all(
        record.processing_status == "failed"
        for record in records
    ):
        return "failed"

    if not records and errors:
        return "failed"

    if errors or any(
        record.processing_status in ("partial", "failed")
        for record in records
    ):
        return "partial"

    return "completed"


def build_workflow_result(
    records: list[BusinessRecord],
    errors: list[str] | None = None,
) -> WorkflowResult:
    """Build the final workflow result and its processing summary."""

    errors = errors or []

    return WorkflowResult(
        processing_status=determine_processing_status(
            records,
            errors,
        ),
        counts=calculate_processing_counts(records),
        records=records,
        errors=errors,
    )


def _mark_website_fields_not_checked(
    record: BusinessRecord,
) -> None:
    """Mark website fields that could not be checked because no URL exists."""

    website_fields = (
        "website",
        "email",
        "phone",
        "facebook",
        "instagram",
    )

    for field_name in website_fields:
        existing = record.fields.get(field_name)

        if existing is None or (
            field_name == "website"
            and existing.status is None
            and not existing.value
        ):
            record.fields[field_name] = FieldValue(
                status="not_checked",
            )


def run_workflow(
    request: Any,
    records: list[BusinessRecord],
) -> WorkflowResult:
    """Run website enrichment, qualification, and deduplication."""

    validation = validate_workflow_request(request)

    if not validation.valid:
        errors = [
            f"{issue.path}: {issue.message}"
            for issue in validation.issues
        ]

        return WorkflowResult(
            processing_status="failed",
            counts=ProcessingCounts(),
            records=[],
            errors=errors,
        )

    errors = []

    for record in records:
        website_field = record.fields.get("website")

        website_url = None

        if (
            website_field is not None
            and website_field.status is None
            and isinstance(website_field.value, str)
        ):
            website_url = website_field.value.strip()

        if not website_url:
            _mark_website_fields_not_checked(record)
            record.processing_status = "partial"
            continue

        try:
            website_result = process_website(website_url)

        except Exception as exc:
            website_result = WebsitePipelineResult(
                success=False,
                requested_url=website_url,
                url=website_url,
                error=f"Unexpected website processing error: {exc}",
            )

            errors.append(
                f"{record.company_name}: {website_result.error}"
            )

        enrich_record_from_website(
            record,
            website_result,
        )

    qualify_records(records, request)

    unique_records = deduplicate_workflow_records(records)

    return build_workflow_result(
        unique_records,
        errors,
    )


def run_workflow_output(
    request: Any,
    records: list[BusinessRecord],
) -> dict[str, Any]:
    """Run the workflow and return schema-validated JSON output."""

    workflow_result = run_workflow(request, records)

    output = serialize_workflow_result(
        request=request if isinstance(request, dict) else {},
        result=workflow_result,
    )

    validate_output(output)

    return output
