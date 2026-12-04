
from business_lead_enrichment.deduplication import (
    deduplicate_records,
    is_duplicate,
)
from business_lead_enrichment.models import BusinessRecord, FieldValue


def make_record(name, website=None, location=None, profile_url=None):
    fields = {}

    if website is not None:
        fields["website"] = FieldValue(value=website)

    if location is not None:
        fields["location"] = FieldValue(value=location)

    if profile_url is not None:
        fields["profile_url"] = FieldValue(value=profile_url)

    return BusinessRecord(company_name=name, fields=fields)


def test_same_website_is_duplicate():
    first = make_record("Alpha Agency", "https://www.alpha.com/")
    second = make_record("Different Name", "http://alpha.com")

    assert is_duplicate(first, second)


def test_same_profile_url_is_duplicate():
    first = make_record(
        "Alpha Agency",
        profile_url="https://directory.com/company/alpha/",
    )
    second = make_record(
        "Another Name",
        profile_url="http://www.directory.com/company/alpha",
    )

    assert is_duplicate(first, second)


def test_same_name_and_location_are_duplicate():
    first = make_record("Alpha Agency", location="New York, USA")
    second = make_record("  ALPHA AGENCY ", location="new york, usa")

    assert is_duplicate(first, second)


def test_same_name_different_location_are_not_duplicate():
    first = make_record("Alpha Agency", location="New York")
    second = make_record("Alpha Agency", location="London")

    assert not is_duplicate(first, second)


def test_same_name_without_location_are_not_duplicate():
    first = make_record("Alpha Agency")
    second = make_record("Alpha Agency")

    assert not is_duplicate(first, second)


def test_similar_names_are_not_duplicate():
    first = make_record("Alpha Digital", location="New York")
    second = make_record("Alpha Digital Marketing", location="New York")

    assert not is_duplicate(first, second)


def test_deduplicate_records_keeps_first_matching_record():
    first = make_record("Alpha Agency", "https://alpha.com")
    duplicate = make_record("Different Name", "https://www.alpha.com/")
    another = make_record("Beta Agency", "https://beta.com")

    result = deduplicate_records([first, duplicate, another])

    assert result == [first, another]


def test_empty_input_returns_empty_list():
    assert deduplicate_records([]) == []
