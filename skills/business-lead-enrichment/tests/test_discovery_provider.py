"""Tests for the business discovery provider contract."""

from business_lead_enrichment.discovery.provider import (
    DiscoveryProvider,
)
from business_lead_enrichment.models import (
    BusinessRecord,
    DiscoveryResult,
    Provenance,
)


class FakeDiscoveryProvider:
    """Minimal provider used to verify the discovery contract."""

    def discover(self, request):
        return DiscoveryResult(
            records=[
                BusinessRecord(
                    company_name="Example Agency",
                    provenance=[
                        Provenance(
                            id="source-1",
                            provider="fake",
                            source_url="https://example.com",
                        )
                    ],
                )
            ]
        )


def test_provider_implements_discovery_interface():
    provider = FakeDiscoveryProvider()

    assert isinstance(provider, DiscoveryProvider)


def test_provider_receives_research_request():
    provider = FakeDiscoveryProvider()

    request = {
        "agency_type": "Digital marketing agency",
        "target_country": "United States",
        "requested_prospects": 50,
    }

    result = provider.discover(request)

    assert isinstance(result, DiscoveryResult)
    assert len(result.records) == 1
    assert result.records[0].company_name == "Example Agency"


def test_discovery_result_has_correct_defaults():
    result = DiscoveryResult()

    assert result.records == []
    assert result.processing_status == "completed"
    assert result.errors == []


def test_object_without_discover_method_is_not_a_provider():
    class InvalidProvider:
        pass

    assert not isinstance(InvalidProvider(), DiscoveryProvider)
