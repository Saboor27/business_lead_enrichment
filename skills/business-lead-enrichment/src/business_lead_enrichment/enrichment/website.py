
"""Extract public business information from supplied website HTML."""

import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

EMAIL_PATTERN = re.compile(
    r"[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?"
    r"(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?)+"
)

SOCIAL_DOMAINS = {
    "facebook.com": "facebook",
    "instagram.com": "instagram",
    "linkedin.com": "linkedin",
    "x.com": "x",
    "twitter.com": "x",
    "youtube.com": "youtube",
}


def extract_emails(text: str) -> list[str]:
    """Extract unique email addresses from text."""
    found = EMAIL_PATTERN.findall(text or "")

    return sorted({
        email.strip(".,;:!?()[]{}<>").casefold()
        for email in found
        if email.strip(".,;:!?()[]{}<>")
    })


def _social_platform(url: str) -> str | None:
    """Identify a supported social platform from its hostname."""
    try:
        hostname = (urlsplit(url).hostname or "").casefold()
    except ValueError:
        return None

    if hostname.startswith("www."):
        hostname = hostname[4:]

    for domain, platform in SOCIAL_DOMAINS.items():
        if hostname == domain or hostname.endswith("." + domain):
            return platform

    return None


def extract_website_info(html: str, page_url: str) -> dict:
    """Extract basic public business information from HTML."""

    soup = BeautifulSoup(html or "", "html.parser")

    title = soup.title.get_text(" ", strip=True) if soup.title else None

    description_tag = soup.find(
        "meta",
        attrs={"name": re.compile("^description$", re.I)},
    )
    description = (
        description_tag.get("content", "").strip() or None
        if description_tag
        else None
    )

    text = soup.get_text(" ", strip=True)
    emails = extract_emails(text)

    # Include mailto links even when the address is not visible in page text.
    for link in soup.find_all("a", href=True):
        href = link["href"].strip()
        if href.casefold().startswith("mailto:"):
            address = href[7:].split("?", 1)[0].strip()
            emails.extend(extract_emails(address))

    emails = sorted(set(emails))

    social_links = {}
    for link in soup.find_all("a", href=True):
        absolute_url = urljoin(page_url, link["href"].strip())
        platform = _social_platform(absolute_url)

        if platform and platform not in social_links:
            social_links[platform] = absolute_url

    # Extract phone-like values from visible text and tel: links.
    phones = set()
    phone_pattern = re.compile(r"\+?[\d][\d\s().-]{6,}\d")

    for match in phone_pattern.findall(text):
        normalized = " ".join(match.split())
        if sum(character.isdigit() for character in normalized) >= 7:
            phones.add(normalized)

    for link in soup.find_all("a", href=True):
        href = link["href"].strip()
        if href.casefold().startswith("tel:"):
            phone = href[4:].split("?", 1)[0].strip()
            if phone:
                phones.add(phone)

    return {
        "title": title,
        "description": description,
        "emails": emails,
        "phones": sorted(phones),
        "social_links": social_links,
    }
