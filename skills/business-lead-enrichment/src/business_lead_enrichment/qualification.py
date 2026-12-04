"""Evidence-based qualification of business prospects."""

from typing import Any

from .models import (
    BusinessRecord,
    FieldValue,
    QualificationReason,
)


def _get_field(record: BusinessRecord, name: str) -> FieldValue:
    """Return a field, marking absent evidence as not checked."""

    return record.fields.get(
        name,
        FieldValue(status="not_checked"),
    )


def _evaluate_presence(
    record: BusinessRecord,
    field_name: str,
) -> tuple[str, str]:
    """Evaluate whether a required field is present."""

    field = _get_field(record, field_name)

    if field.status == "unavailable":
        return "unknown", "The field could not be retrieved."

    if field.status == "not_found":
        return "not_met", "The field was checked but not found."

    if field.status == "not_checked":
        return "not_checked", "The field has not been checked."

    if field.status == "unknown":
        return "unknown", "Available evidence is insufficient."

    value = field.value

    has_usable_value = (
        isinstance(value, str) and bool(value.strip())
    ) or (
        isinstance(value, list)
        and any(
            isinstance(item, str) and item.strip()
            for item in value
        )
    )

    if not has_usable_value:
        return "not_checked", "No usable field value is available."

    return "met", "The required field was found."


def _evaluate_employee_range(
    record: BusinessRecord,
    qualification: dict[str, Any],
) -> tuple[str, str]:
    """Evaluate employee count against requested bounds."""

    minimum = qualification.get("minimum_company_size_employees")
    maximum = qualification.get("maximum_company_size_employees")

    if minimum is None and maximum is None:
        return "no_criteria", "No employee-count requirement was specified."

    field = _get_field(record, "employee_count")

    if field.status == "unavailable":
        return "unknown", "Employee count could not be retrieved."

    if field.status == "not_found":
        return "not_checked", "Employee count was not found."

    if field.status == "not_checked":
        return "not_checked", "Employee count has not been checked."

    if field.status == "unknown":
        return "unknown", "Available evidence is insufficient."

    count = field.value

    if isinstance(count, bool) or not isinstance(count, int):
        return "not_checked", "No valid integer employee count is available."

    if minimum is not None and count < minimum:
        return (
            "not_met",
            f"Employee count {count} is below the minimum of {minimum}.",
        )

    if maximum is not None and count > maximum:
        return (
            "not_met",
            f"Employee count {count} exceeds the maximum of {maximum}.",
        )

    return "met", f"Employee count {count} is within the requested range."


def evaluate_qualification(
    record: BusinessRecord,
    qualification: dict[str, Any] | None,
) -> str:
    """Evaluate criteria and store individual explanations."""

    record.qualification_reasons = []

    if not qualification:
        record.qualification_status = "unknown"
        return "unknown"

    results = []

    employee_result, employee_explanation = _evaluate_employee_range(
        record,
        qualification,
    )

    if employee_result != "no_criteria":
        results.append(employee_result)
        record.qualification_reasons.append(
            QualificationReason(
                criterion="company_size_employees",
                status=employee_result,
                explanation=employee_explanation,
            )
        )

    contact_mapping = {
        "public_email": "email",
        "website": "website",
        "phone": "phone",
    }

    for requested_field in qualification.get(
        "required_contact_fields", []
    ):
        result, explanation = _evaluate_presence(
            record,
            contact_mapping[requested_field],
        )

        results.append(result)

        record.qualification_reasons.append(
            QualificationReason(
                criterion=requested_field,
                status=result,
                explanation=explanation,
            )
        )

    for requested_field in qualification.get(
        "required_social_presence", []
    ):
        result, explanation = _evaluate_presence(
            record,
            requested_field,
        )

        results.append(result)

        record.qualification_reasons.append(
            QualificationReason(
                criterion=requested_field,
                status=result,
                explanation=explanation,
            )
        )

    for criterion in qualification.get("other_criteria", []):
        results.append("not_checked")

        record.qualification_reasons.append(
            QualificationReason(
                criterion=criterion,
                status="not_checked",
                explanation=(
                    "This free-text criterion is not currently "
                    "supported by automated evaluation."
                ),
            )
        )

    if not results:
        status = "unknown"
    elif "not_met" in results:
        status = "not_qualified"
    elif "met" in results and (
        "unknown" in results or "not_checked" in results
    ):
        status = "partial"
    elif all(result == "met" for result in results):
        status = "qualified"
    else:
        status = "unknown"

    record.qualification_status = status
    return status
