
"""Evidence-based qualification of business prospects."""

from typing import Any

from .models import BusinessRecord, FieldValue


def _get_field(record: BusinessRecord, name: str) -> FieldValue:
    """Return a field, marking absent evidence as not checked."""

    return record.fields.get(
        name,
        FieldValue(status="not_checked"),
    )


def _evaluate_presence(
    record: BusinessRecord,
    field_name: str,
) -> str:
    """Evaluate whether a required field is present."""

    field = _get_field(record, field_name)

    if field.status == "unavailable":
        return "unknown"

    if field.status == "not_found":
        return "not_met"

    if field.status == "not_checked":
        return "not_checked"

    if field.status == "unknown":
        return "unknown"

    # A None status means the value was successfully obtained.
    if field.value is None or field.value == "":
        return "not_checked"

    return "met"


def _evaluate_employee_range(
    record: BusinessRecord,
    qualification: dict[str, Any],
) -> str:
    """Evaluate employee count against requested bounds."""

    minimum = qualification.get("minimum_company_size_employees")
    maximum = qualification.get("maximum_company_size_employees")

    if minimum is None and maximum is None:
        return "no_criteria"

    field = _get_field(record, "employee_count")

    if field.status == "unavailable":
        return "unknown"

    if field.status == "not_found":
        return "not_checked"

    if field.status == "not_checked":
        return "not_checked"

    if field.status == "unknown":
        return "unknown"

    count = field.value

    if isinstance(count, bool) or not isinstance(count, int):
        return "not_checked"

    if minimum is not None and count < minimum:
        return "not_met"

    if maximum is not None and count > maximum:
        return "not_met"

    return "met"


def evaluate_qualification(
    record: BusinessRecord,
    qualification: dict[str, Any] | None,
) -> str:
    """Evaluate all explicit qualification criteria."""

    if not qualification:
        record.qualification_status = "unknown"
        return "unknown"

    results: list[str] = []

    employee_result = _evaluate_employee_range(
        record,
        qualification,
    )

    if employee_result != "no_criteria":
        results.append(employee_result)

    contact_mapping = {
        "public_email": "email",
        "website": "website",
        "phone": "phone",
    }

    for requested_field in qualification.get(
        "required_contact_fields", []
    ):
        results.append(
            _evaluate_presence(
                record,
                contact_mapping[requested_field],
            )
        )

    for requested_field in qualification.get(
        "required_social_presence", []
    ):
        results.append(
            _evaluate_presence(record, requested_field)
        )

    other_criteria = qualification.get("other_criteria", [])
    results.extend(["not_checked"] * len(other_criteria))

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
