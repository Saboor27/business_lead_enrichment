
"""Conservative HTTP fetching with SSRF-oriented address checks."""

from dataclasses import dataclass
import ipaddress
import socket
from urllib.parse import urljoin, urlsplit

import requests


@dataclass
class FetchResult:
    success: bool
    url: str
    status_code: int | None = None
    html: str | None = None
    error: str | None = None


DEFAULT_TIMEOUT = 15
MAX_RESPONSE_BYTES = 2_000_000
MAX_REDIRECTS = 5

USER_AGENT = "BusinessLeadEnrichment/0.1 (+public business research)"

REDIRECT_CODES = {301, 302, 303, 307, 308}


def validate_website_url(url: str) -> bool:
    """Validate basic absolute HTTP(S) URL syntax."""
    if not isinstance(url, str) or not url.strip():
        return False

    try:
        parsed = urlsplit(url.strip())

        return (
            parsed.scheme.lower() in {"http", "https"}
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and parsed.port != 0
        )
    except ValueError:
        return False


def _hostname_is_allowed(hostname: str) -> bool:
    """Reject local/internal hostnames and non-public IP addresses."""
    hostname = hostname.rstrip(".").casefold()

    if not hostname:
        return False

    if hostname == "localhost" or hostname.endswith(".localhost"):
        return False

    blocked_suffixes = (
        ".local",
        ".internal",
        ".lan",
        ".home",
        ".test",
    )

    if hostname.endswith(blocked_suffixes):
        return False

    # Reject single-label names such as "printer" or "intranet".
    if "." not in hostname and not hostname.startswith("["):
        return False

    try:
        address = ipaddress.ip_address(hostname.strip("[]"))
        return address.is_global
    except ValueError:
        pass

    return True


def _resolve_public_addresses(hostname: str) -> bool:
    """Require DNS to resolve exclusively to globally routable IPs."""
    try:
        results = socket.getaddrinfo(
            hostname,
            None,
            type=socket.SOCK_STREAM,
        )
    except (socket.gaierror, OSError):
        return False

    if not results:
        return False

    for result in results:
        address_text = result[4][0]

        try:
            address = ipaddress.ip_address(address_text)
        except ValueError:
            return False

        if not address.is_global:
            return False

    return True


def is_public_website_url(url: str) -> bool:
    """Check URL syntax, hostname, and resolved addresses."""
    if not validate_website_url(url):
        return False

    parsed = urlsplit(url)

    if not _hostname_is_allowed(parsed.hostname or ""):
        return False

    try:
        # Literal IP addresses do not require DNS resolution.
        ipaddress.ip_address(parsed.hostname.strip("[]"))
        return True
    except ValueError:
        pass

    return _resolve_public_addresses(parsed.hostname)


def fetch_website(
    url: str,
    timeout: int = DEFAULT_TIMEOUT,
    max_bytes: int = MAX_RESPONSE_BYTES,
) -> FetchResult:
    """Fetch public HTML while validating each redirect destination."""

    if timeout <= 0 or max_bytes <= 0:
        return FetchResult(
            success=False,
            url=url,
            error="Timeout and response size must be positive",
        )

    current_url = url

    for redirect_number in range(MAX_REDIRECTS + 1):
        if not is_public_website_url(current_url):
            return FetchResult(
                success=False,
                url=current_url,
                error="URL is not an allowed public destination",
            )

        try:
            with requests.get(
                current_url,
                headers={"User-Agent": USER_AGENT},
                timeout=timeout,
                stream=True,
                allow_redirects=False,
            ) as response:

                if response.status_code in REDIRECT_CODES:
                    location = response.headers.get("Location")

                    if not location:
                        return FetchResult(
                            success=False,
                            url=current_url,
                            status_code=response.status_code,
                            error="Redirect response has no Location",
                        )

                    if redirect_number >= MAX_REDIRECTS:
                        return FetchResult(
                            success=False,
                            url=current_url,
                            status_code=response.status_code,
                            error="Too many redirects",
                        )

                    current_url = urljoin(current_url, location)
                    continue

                if response.status_code != 200:
                    return FetchResult(
                        success=False,
                        url=current_url,
                        status_code=response.status_code,
                        error=f"HTTP status {response.status_code}",
                    )

                content_type = response.headers.get(
                    "Content-Type", ""
                ).lower()

                if "text/html" not in content_type:
                    return FetchResult(
                        success=False,
                        url=current_url,
                        status_code=response.status_code,
                        error="Response is not HTML",
                    )

                content_length = response.headers.get("Content-Length")

                if content_length:
                    try:
                        if int(content_length) > max_bytes:
                            return FetchResult(
                                success=False,
                                url=current_url,
                                status_code=response.status_code,
                                error="Response exceeds size limit",
                            )
                    except ValueError:
                        pass

                chunks = []
                total_bytes = 0

                for chunk in response.iter_content(chunk_size=8192):
                    if not chunk:
                        continue

                    total_bytes += len(chunk)

                    if total_bytes > max_bytes:
                        return FetchResult(
                            success=False,
                            url=current_url,
                            status_code=response.status_code,
                            error="Response exceeds size limit",
                        )

                    chunks.append(chunk)

                encoding = response.encoding or "utf-8"
                html = b"".join(chunks).decode(
                    encoding,
                    errors="replace",
                )

                return FetchResult(
                    success=True,
                    url=current_url,
                    status_code=response.status_code,
                    html=html,
                )

        except requests.RequestException as exc:
            return FetchResult(
                success=False,
                url=current_url,
                error=f"Request failed: {exc.__class__.__name__}",
            )

    return FetchResult(
        success=False,
        url=current_url,
        error="Too many redirects",
    )
