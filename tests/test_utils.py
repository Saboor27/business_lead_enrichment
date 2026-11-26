from leadscraper.utils import (
    NA,
    clean_value,
    extract_emails,
    find_social_links,
    keep_wanted_emails,
    normalize_url,
    parse_follower_count,
)


def test_parse_follower_count():
    assert parse_follower_count("1,234") == 1234
    assert parse_follower_count("12.5K") == 12500
    assert parse_follower_count("1.2M") == 1_200_000
    assert parse_follower_count("no number") == 0


def test_extract_emails_ignores_image_names_and_normalizes_case():
    text = "Write to Jane@Example.com. Logo: logo@2x.png"
    assert extract_emails(text) == {"jane@example.com"}


def test_keep_wanted_emails_drops_generic_addresses():
    emails = {"info@acme.com", "jane@acme.com", "sales@acme.com"}
    assert keep_wanted_emails(emails, ["info@", "sales@"]) == {"jane@acme.com"}


def test_find_social_links_skips_share_buttons_and_keeps_existing():
    hrefs = [
        "https://www.facebook.com/sharer/sharer.php?u=x",
        "https://www.facebook.com/acme",
        "https://instagram.com/acme",
        "https://instagram.com/other",
    ]
    assert find_social_links(hrefs) == ("https://www.facebook.com/acme", "https://instagram.com/acme")
    assert find_social_links(hrefs, facebook="https://fb.com/mine")[0] == "https://fb.com/mine"


def test_clean_value_and_normalize_url():
    assert clean_value(float("nan")) == NA
    assert clean_value("  ") == NA
    assert clean_value(" x ") == "x"
    assert normalize_url("acme.com/") == "https://acme.com"
    assert normalize_url("http://acme.com") == "http://acme.com"
