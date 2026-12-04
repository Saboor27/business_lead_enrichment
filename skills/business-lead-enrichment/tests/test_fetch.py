import requests
import socket
from unittest.mock import Mock, patch


from business_lead_enrichment.enrichment.fetch import (
    FetchResult,
    fetch_website,
    is_public_website_url,
    validate_website_url,
)

def make_response(
    status_code=200,
    url="https://example.com",
    content_type="text/html; charset=utf-8",
    content=b"<html><title>Example</title></html>",
    headers=None,
):
    response = Mock()
    response.status_code = status_code
    response.url = url
    response.headers = headers or {"Content-Type": content_type}
    response.encoding = "utf-8"
    response.iter_content.return_value = [content]
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)
    return response

def mock_public_dns():
    return [
        (
            socket.AF_INET,
            socket.SOCK_STREAM,
            6,
            "",
            ("93.184.216.34", 0),
        )
    ]

def test_valid_http_and_https_urls():
    assert validate_website_url("https://example.com")
    assert validate_website_url("http://example.com")


def test_invalid_urls_are_rejected():
    assert not validate_website_url("")
    assert not validate_website_url("example.com")
    assert not validate_website_url("ftp://example.com")
    assert not validate_website_url("https://")
    assert not validate_website_url("https://user:pass@example.com")


def test_successful_html_fetch():
    response = make_response()

    with (
        patch(
            "business_lead_enrichment.enrichment.fetch.requests.get",
            return_value=response,
        ),
        patch(
            "business_lead_enrichment.enrichment.fetch.socket.getaddrinfo",
            return_value=mock_public_dns(),
        ),
    ):
        result = fetch_website("https://example.com")

    assert result.success
    assert result.status_code == 200
    assert "<title>Example</title>" in result.html


def test_http_error_is_reported():
    response = make_response(status_code=404)

    with (
        patch(
            "business_lead_enrichment.enrichment.fetch.requests.get",
            return_value=response,
        ),
        patch(
            "business_lead_enrichment.enrichment.fetch.socket.getaddrinfo",
            return_value=mock_public_dns(),
        ),
    ):
        result = fetch_website("https://example.com")

    assert not result.success
    assert result.status_code == 404


def test_non_html_response_is_rejected():
    response = make_response(content_type="application/pdf")

    with (
        patch(
            "business_lead_enrichment.enrichment.fetch.requests.get",
            return_value=response,
        ),
        patch(
            "business_lead_enrichment.enrichment.fetch.socket.getaddrinfo",
            return_value=mock_public_dns(),
        ),
    ):
        result = fetch_website("https://example.com")

    assert not result.success
    assert result.error == "Response is not HTML"


def test_oversized_response_is_rejected():
    response = make_response(
        content=b"x" * 100,
        headers={"Content-Type": "text/html"},
    )

    with (
        patch(
            "business_lead_enrichment.enrichment.fetch.requests.get",
            return_value=response,
        ),
        patch(
            "business_lead_enrichment.enrichment.fetch.socket.getaddrinfo",
            return_value=mock_public_dns(),
        ),
    ):
        result = fetch_website("https://example.com", max_bytes=50)

    assert not result.success
    assert result.error == "Response exceeds size limit"


def test_request_failure_is_handled():
    with (
        patch(
            "business_lead_enrichment.enrichment.fetch.requests.get",
            side_effect=requests.ConnectionError("Network unavailable"),
        ),
        patch(
            "business_lead_enrichment.enrichment.fetch.socket.getaddrinfo",
            return_value=mock_public_dns(),
        ),
    ):
    
    
        result = fetch_website("https://example.com")

    assert not result.success
    assert result.error == "Request failed: ConnectionError"

def test_invalid_url_does_not_make_request():
    with patch(
        "business_lead_enrichment.enrichment.fetch.requests.get"
    ) as mock_get:
        result = fetch_website("not-a-url")

    assert not result.success
    mock_get.assert_not_called()


def test_invalid_limits_are_rejected():
    assert not fetch_website(
        "https://example.com",
        timeout=0,
    ).success

    assert not fetch_website(
        "https://example.com",
        max_bytes=0,
    ).success
    
def test_localhost_is_rejected():
    assert not is_public_website_url("http://localhost")
    assert not is_public_website_url("http://printer.local")


def test_private_ip_is_rejected():
    assert not is_public_website_url("http://127.0.0.1")
    assert not is_public_website_url("http://192.168.1.10")
    assert not is_public_website_url("http://10.0.0.1")


def test_public_ip_is_accepted():
    assert is_public_website_url("https://93.184.216.34")


def test_dns_resolving_to_private_ip_is_rejected():
    private_dns = [
        (
            socket.AF_INET,
            socket.SOCK_STREAM,
            6,
            "",
            ("10.0.0.5", 0),
        )
    ]

    with patch(
        "business_lead_enrichment.enrichment.fetch.socket.getaddrinfo",
        return_value=private_dns,
    ):
        assert not is_public_website_url("https://example.com")


def test_redirect_to_localhost_is_blocked():
    response = make_response(status_code=302)
    response.headers = {
        "Location": "http://127.0.0.1/admin",
    }

    with (
        patch(
            "business_lead_enrichment.enrichment.fetch.requests.get",
            return_value=response,
        ),
        patch(
            "business_lead_enrichment.enrichment.fetch.socket.getaddrinfo",
            return_value=mock_public_dns(),
        ),
    ):
        result = fetch_website("https://example.com")

    assert not result.success
    assert result.error == "URL is not an allowed public destination"
