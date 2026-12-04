"""Provider-independent business discovery interface."""

from typing import Any, Protocol, runtime_checkable

from business_lead_enrichment.models import DiscoveryResult


@runtime_checkable
class DiscoveryProvider(Protocol):
    """Contract that all business discovery providers must implement."""

    def discover(
        self,
        request: dict[str, Any],
    ) -> DiscoveryResult:
        """Discover businesses matching a validated research request."""
        ...
