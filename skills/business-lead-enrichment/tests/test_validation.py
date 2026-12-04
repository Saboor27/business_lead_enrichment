
"""Tests for request validation."""

from business_lead_enrichment.validation import validate_request


def valid_request():
    return {
        "agency_type": "Digital marketing agency",
        "target_country": "United States",
        "requested_prospects": 50,
        "output_format": "json",
    }


def test_valid_request():
    result = validate_request(valid_request())

    assert result.valid is True
    assert result.issues == []


def test_missing_agency_type_and_industry():
    request = valid_request()
    del request["agency_type"]

    result = validate_request(request)

    assert result.valid is False


def test_missing_geography():
    request = valid_request()
    del request["target_country"]

    result = validate_request(request)

    assert result.valid is False


def test_unknown_property_is_rejected():
    request = valid_request()
    request["unknown_field"] = "unexpected"

    result = validate_request(request)

    assert result.valid is False
    assert any(
        issue.code == "additionalProperties"
        for issue in result.issues
    )


def test_inverted_employee_range():
    request = valid_request()
    request["qualification"] = {
        "minimum_company_size_employees": 50,
        "maximum_company_size_employees": 10,
    }

    result = validate_request(request)

    assert result.valid is False
    assert any(
        issue.code == "employee_range"
        for issue in result.issues
    )


def test_invalid_requested_prospects():
    request = valid_request()
    request["requested_prospects"] = 0

    result = validate_request(request)

    assert result.valid is False


def test_invalid_output_format():
    request = valid_request()
    request["output_format"] = "excel"

    result = validate_request(request)

    assert result.valid is False


def test_invalid_request_type():
    result = validate_request("not a dictionary")

    assert result.valid is False
