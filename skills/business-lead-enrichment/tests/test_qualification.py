
"""Tests for evidence-based business qualification."""

from business_lead_enrichment.models import BusinessRecord, FieldValue
from business_lead_enrichment.qualification import evaluate_qualification


def make_record(fields):
    return BusinessRecord(
        company_name="Example Agency",
        fields=fields,
    )


def test_all_criteria_met():
    record = make_record({
        "employee_count": FieldValue(value=25),
        "email": FieldValue(value="hello@example.com"),
        "instagram": FieldValue(value="https://instagram.com/example"),
    })

    qualification = {
        "minimum_company_size_employees": 10,
        "maximum_company_size_employees": 50,
        "required_contact_fields": ["public_email"],
        "required_social_presence": ["instagram"],
    }

    assert evaluate_qualification(record, qualification) == "qualified"


def test_employee_count_outside_range():
    record = make_record({
        "employee_count": FieldValue(value=80),
    })

    qualification = {
        "minimum_company_size_employees": 10,
        "maximum_company_size_employees": 50,
    }

    assert evaluate_qualification(record, qualification) == "not_qualified"


def test_unavailable_social_presence_produces_partial():
    record = make_record({
        "employee_count": FieldValue(value=25),
        "email": FieldValue(value="hello@example.com"),
        "instagram": FieldValue(status="unavailable"),
    })

    qualification = {
        "minimum_company_size_employees": 10,
        "maximum_company_size_employees": 50,
        "required_contact_fields": ["public_email"],
        "required_social_presence": ["instagram"],
    }

    assert evaluate_qualification(record, qualification) == "partial"


def test_missing_email_disqualifies():
    record = make_record({
        "email": FieldValue(status="not_found"),
    })

    qualification = {
        "required_contact_fields": ["public_email"],
    }

    assert evaluate_qualification(record, qualification) == "not_qualified"


def test_unchecked_criteria_produce_unknown():
    record = make_record({})

    qualification = {
        "required_contact_fields": ["public_email"],
    }

    assert evaluate_qualification(record, qualification) == "unknown"


def test_unsupported_free_text_criteria():
    record = make_record({
        "email": FieldValue(value="hello@example.com"),
    })

    qualification = {
        "required_contact_fields": ["public_email"],
        "other_criteria": ["Must have international clients"],
    }

    assert evaluate_qualification(record, qualification) == "partial"


def test_no_criteria():
    record = make_record({})

    assert evaluate_qualification(record, {}) == "unknown"


def test_boolean_is_not_employee_count():
    record = make_record({
        "employee_count": FieldValue(value=True, status="unknown"),
    })

    qualification = {
        "minimum_company_size_employees": 10,
    }

    assert evaluate_qualification(record, qualification) == "unknown"

def test_qualification_reasons_are_recorded():
    record = make_record({
        "employee_count": FieldValue(value=25),
        "email": FieldValue(value="hello@example.com"),
        "instagram": FieldValue(
            value="https://instagram.com/example"
        ),
    })

    qualification = {
        "minimum_company_size_employees": 10,
        "maximum_company_size_employees": 50,
        "required_contact_fields": ["public_email"],
        "required_social_presence": ["instagram"],
    }

    evaluate_qualification(record, qualification)

    assert len(record.qualification_reasons) == 3

    assert [
        reason.criterion for reason in record.qualification_reasons
    ] == [
        "company_size_employees",
        "public_email",
        "instagram",
    ]

    assert all(
        reason.status == "met"
        for reason in record.qualification_reasons
    )


def test_missing_required_email_has_explanation():
    record = make_record({
        "email": FieldValue(status="not_found"),
    })

    evaluate_qualification(
        record,
        {"required_contact_fields": ["public_email"]},
    )

    reason = record.qualification_reasons[0]

    assert reason.criterion == "public_email"
    assert reason.status == "not_met"
    assert "not found" in reason.explanation.lower()


def test_unsupported_criterion_is_not_checked():
    record = make_record({
        "email": FieldValue(value="hello@example.com"),
    })

    evaluate_qualification(
        record,
        {
            "required_contact_fields": ["public_email"],
            "other_criteria": ["Must have international clients"],
        },
    )

    reason = record.qualification_reasons[1]

    assert reason.criterion == "Must have international clients"
    assert reason.status == "not_checked"
    assert "not currently supported" in reason.explanation


def test_no_criteria_produces_no_reasons():
    record = make_record({})

    evaluate_qualification(record, {})

    assert record.qualification_status == "unknown"
    assert record.qualification_reasons == []


def test_empty_or_invalid_presence_values_are_not_met():
    invalid_values = [
        None,
        "",
        "   ",
        [],
        ["", "   "],
        [None],
        [123],
        {},
        123,
    ]

    for value in invalid_values:
        record = make_record({
            "email": FieldValue(value=value),
        })

        result = evaluate_qualification(
            record,
            {"required_contact_fields": ["public_email"]},
        )

        assert result == "unknown"
        assert record.qualification_reasons[0].status == "not_checked"


def test_non_empty_email_list_counts_as_present():
    record = make_record({
        "email": FieldValue(value=["hello@example.com"]),
    })

    result = evaluate_qualification(
        record,
        {"required_contact_fields": ["public_email"]},
    )

    assert result == "qualified"
    assert record.qualification_reasons[0].status == "met"
