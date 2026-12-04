from unittest.mock import patch

from business_lead_enrichment.enrichment.fetch import FetchResult
from business_lead_enrichment.enrichment.website_pipeline import process_website


def test_successful_website_processing():
    fetch_result = FetchResult(
        success=True,
        url="https://www.example.com/",
        status_code=200,
        html="<html><title>Example Agency</title></html>",
    )

    with patch(
        "business_lead_enrichment.enrichment.website_pipeline.fetch_website",
        return_value=fetch_result,
    ):
        result = process_website("http://example.com")

    assert result.success is True
    assert result.requested_url == "http://example.com"
    assert result.url == "https://www.example.com/"
    assert result.status_code == 200
    assert result.data["title"] == "Example Agency"
    assert result.error is None


def test_failed_fetch_does_not_attempt_extraction():
    fetch_result = FetchResult(
        success=False,
        url="https://example.com",
        status_code=403,
        error="HTTP status 403",
    )

    with (
        patch(
            "business_lead_enrichment.enrichment.website_pipeline.fetch_website",
            return_value=fetch_result,
        ),
        patch(
            "business_lead_enrichment.enrichment.website_pipeline.extract_website_info"
        ) as extraction_mock,
    ):
        result = process_website("https://example.com")

    assert result.success is False
    assert result.status_code == 403
    assert result.error == "HTTP status 403"
    assert result.data is None
    extraction_mock.assert_not_called()


def test_successful_fetch_with_empty_html():
    fetch_result = FetchResult(
        success=True,
        url="https://example.com",
        status_code=200,
        html="",
    )

    with patch(
        "business_lead_enrichment.enrichment.website_pipeline.fetch_website",
        return_value=fetch_result,
    ):
        result = process_website("https://example.com")

    assert result.success is True
    assert result.data["title"] is None
    assert result.data["emails"] == []
    assert result.data["phones"] == []
    assert result.data["social_links"] == {}
