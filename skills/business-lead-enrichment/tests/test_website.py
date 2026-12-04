
from pathlib import Path

from business_lead_enrichment.enrichment.website import (
    extract_emails,
    extract_website_info,
)


FIXTURE = (
    Path(__file__).parent
    / "fixtures"
    / "websites"
    / "sample_agency.html"
)


def test_extract_website_information():
    html = FIXTURE.read_text(encoding="utf-8")

    result = extract_website_info(
        html,
        "https://example-agency.com",
    )

    assert result["title"] == "Example Digital Agency"
    assert result["description"] == (
        "A digital marketing and web development agency."
    )

    assert "hello@example-agency.com" in result["emails"]
    assert "sales@example-agency.com" in result["emails"]

    assert any("212" in phone for phone in result["phones"])

    assert result["social_links"]["facebook"].startswith(
        "https://www.facebook.com/"
    )
    assert result["social_links"]["instagram"].startswith(
        "https://www.instagram.com/"
    )
    assert result["social_links"]["linkedin"].startswith(
        "https://www.linkedin.com/"
    )

    assert "youtube" not in result["social_links"]


def test_extract_emails_removes_duplicates():
    text = (
        "Contact TEST@example.com and "
        "test@example.com again."
    )

    assert extract_emails(text) == ["test@example.com"]


def test_empty_html_returns_empty_information():
    result = extract_website_info("", "https://example.com")

    assert result["title"] is None
    assert result["description"] is None
    assert result["emails"] == []
    assert result["phones"] == []
    assert result["social_links"] == {}


def test_relative_social_url_is_resolved():
    html = """
    <html>
      <body>
        <a href="https://www.instagram.com/exampleagency">
          Instagram
        </a>
      </body>
    </html>
    """

    result = extract_website_info(html, "https://example.com")

    assert result["social_links"]["instagram"] == (
        "https://www.instagram.com/exampleagency"
    )
