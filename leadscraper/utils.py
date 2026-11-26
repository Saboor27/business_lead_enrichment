"""Shared helpers: cell cleaning, URL / email / follower parsing and Excel I/O."""

import re
from pathlib import Path

import pandas as pd

NA = "N/A"
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
FOLLOWERS_RE = re.compile(r"(\d[\d.,]*\s*[KkMm]?)\s+followers")
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")


def clean_value(value):
    """Return NA for empty cells, otherwise the (stripped) value."""
    if value is None or pd.isna(value):
        return NA
    if isinstance(value, str):
        value = value.strip()
        return value or NA
    return value


def normalize_url(site):
    site = str(site).strip()
    if not site.startswith(("http://", "https://")):
        site = "https://" + site
    return site.rstrip("/")


def parse_follower_count(text):
    """Convert '1,234', '12.5K' or '1.2M' to an integer."""
    match = re.match(r"\s*([\d.,]+)\s*([KkMm]?)", text)
    if not match:
        return 0
    try:
        number = float(match.group(1).replace(",", ""))
    except ValueError:
        return 0
    multiplier = {"k": 1_000, "m": 1_000_000}.get(match.group(2).lower(), 1)
    return int(number * multiplier)


def extract_emails(text):
    """Find email addresses in text, ignoring image file names like logo@2x.png."""
    emails = {e.lower().rstrip(".") for e in EMAIL_RE.findall(text)}
    return {e for e in emails if not e.endswith(IMAGE_SUFFIXES)}


def keep_wanted_emails(emails, excluded_patterns):
    return {e for e in emails if not any(p in e.lower() for p in excluded_patterns)}


def find_social_links(hrefs, facebook=NA, instagram=NA):
    """Fill in missing Facebook / Instagram links from a list of hrefs."""
    for href in hrefs:
        lowered = href.lower()
        if "sharer" in lowered or "share.php" in lowered:
            continue
        if facebook == NA and "facebook.com" in lowered:
            facebook = href
        elif instagram == NA and "instagram.com" in lowered:
            instagram = href
    return facebook, instagram


def short_error(exc):
    """First line of an exception message (Selenium errors include long stack traces)."""
    lines = str(exc).strip().splitlines()
    return lines[0] if lines else exc.__class__.__name__


def read_sheet(path, sheet_name, columns):
    """Read a sheet, or return an empty frame if the file or sheet does not exist yet."""
    try:
        return pd.read_excel(path, sheet_name=sheet_name)
    except (FileNotFoundError, ValueError):
        return pd.DataFrame(columns=columns)


def write_sheet(df, path, sheet_name):
    """Write df to one sheet, replacing it and keeping any other sheets in the file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet_name = sheet_name[:31]  # Excel limit
    if path.exists():
        with pd.ExcelWriter(path, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
            df.to_excel(writer, sheet_name=sheet_name, index=False)
    else:
        df.to_excel(path, sheet_name=sheet_name, index=False)
