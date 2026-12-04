"""Coordinate website fetching and information extraction."""

from dataclasses import dataclass

from business_lead_enrichment.enrichment.fetch import fetch_website
from business_lead_enrichment.enrichment.website import extract_website_info


@dataclass
class WebsitePipelineResult:
    """Result of fetching and extracting one business website."""

    success: bool
    requested_url: str
    url: str
    status_code: int | None = None
    data: dict | None = None
    error: str | None = None


def process_website(url: str) -> WebsitePipelineResult:
    """Fetch a public website and extract its available business information."""

    fetch_result = fetch_website(url)

    if not fetch_result.success:
        return WebsitePipelineResult(
            success=False,
            requested_url=url,
            url=fetch_result.url,
            status_code=fetch_result.status_code,
            error=fetch_result.error,
        )

    extracted_data = extract_website_info(
        fetch_result.html or "",
        fetch_result.url,
    )

    return WebsitePipelineResult(
        success=True,
        requested_url=url,
        url=fetch_result.url,
        status_code=fetch_result.status_code,
        data=extracted_data,
    )
