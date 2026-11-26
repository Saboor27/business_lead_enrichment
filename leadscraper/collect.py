"""Stage 1: collect companies (name, location, website) from Clutch.co listing pages."""

import logging
import random
import re
import time
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .browser import LazyDriver, build_driver
from .utils import NA, USER_AGENT, read_sheet, short_error, write_sheet

log = logging.getLogger(__name__)

COLUMNS = ["Page", "Location", "Company Name", "Profile Link", "Website Link"]
KEY_COLUMNS = ["Company Name", "Location", "Profile Link"]


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------
def _text(element):
    return element.get_text(" ", strip=True) if element else ""


def _href(element, base_url):
    if element is not None and element.get("href"):
        return urljoin(base_url, element["href"])
    return NA


def parse_listing(html, selectors, page_url):
    """Extract company cards from a listing page's HTML."""
    soup = BeautifulSoup(html, "html.parser")
    companies = []
    for card in soup.select(selectors["card"]):
        name = _text(card.select_one(selectors["name"]))
        location = _text(card.select_one(selectors["location"]))
        if not name or not location:
            continue
        companies.append(
            {
                "Company Name": name,
                "Location": location,
                "Profile Link": _href(card.select_one(selectors["profile_link"]), page_url),
                "Redirect Link": _href(card.select_one(selectors["website_link"]), page_url),
            }
        )
    return companies


# --------------------------------------------------------------------------
# Website resolution
# --------------------------------------------------------------------------
def resolve_host(session, redirect_link, timeout):
    """Follow a tracking/redirect link and return the company's real host name."""
    try:
        host = urlparse(session.get(redirect_link, allow_redirects=True, timeout=timeout).url).netloc
    except requests.exceptions.RequestException as exc:
        # A dead site still tells us its host inside the error message.
        match = re.search(r"host='([^']+)'", str(exc))
        host = match.group(1) if match else ""
    if not host or host.endswith("clutch.co"):  # never got past Clutch's own redirect
        return NA
    return host


def fetch_redirect_from_profile(driver, profile_url, ccfg):
    """Open a Clutch profile page and read its 'Visit website' link."""
    selectors = ccfg["selectors"]
    driver.get(profile_url)
    WebDriverWait(driver, ccfg["profile_wait_seconds"]).until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, selectors["profile_visit_website"]))
    )
    link = driver.find_element(By.CSS_SELECTOR, selectors["website_link"])
    return link.get_attribute("href") or NA


def resolve_website(company, session, ccfg, profile_driver):
    redirect = company["Redirect Link"]
    if redirect == NA and company["Profile Link"] != NA:
        try:
            redirect = fetch_redirect_from_profile(profile_driver.get(), company["Profile Link"], ccfg)
        except WebDriverException as exc:
            log.warning("Profile page failed for %s: %s", company["Company Name"], short_error(exc))
            profile_driver.reset()
            return NA
    if redirect == NA:
        return NA
    return resolve_host(session, redirect, ccfg["redirect_timeout_seconds"])


# --------------------------------------------------------------------------
# Pages and output
# --------------------------------------------------------------------------
def collect_page(driver, url, ccfg):
    driver.get(url)
    WebDriverWait(driver, ccfg["listing_wait_seconds"]).until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, ccfg["selectors"]["card"]))
    )
    time.sleep(random.uniform(*ccfg["page_delay_seconds"]))
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(1)  # let lazy-loaded cards appear
    return parse_listing(driver.page_source, ccfg["selectors"], url)


def save_companies(rows, page, ccfg):
    """Merge this page's rows into the output sheet (re-runs never create duplicates)."""
    new = pd.DataFrame(rows, columns=COLUMNS[1:]).assign(Page=page)[COLUMNS]
    existing = read_sheet(ccfg["output_file"], ccfg["sheet_name"], COLUMNS)
    merged = pd.concat([existing, new], ignore_index=True)
    merged = merged.drop_duplicates(subset=KEY_COLUMNS, keep="last")
    write_sheet(merged, ccfg["output_file"], ccfg["sheet_name"])
    log.info("Saved page %s: %d new rows, %d total", page, len(new), len(merged))


def run_collect(cfg, start_page=None, pages=None):
    ccfg = cfg["collect"]
    start = ccfg["start_page"] if start_page is None else start_page
    count = ccfg["num_pages"] if pages is None else pages
    skip = set(cfg["skip_companies"])

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    listing_driver = build_driver(cfg["browser"], "chrome")
    profile_driver = LazyDriver(lambda: build_driver(cfg["browser"], ccfg["profile_browser"]))
    total = 0
    started = time.time()

    try:
        for page in range(start, start + count):
            log.info("Scraping page %d ...", page)
            try:
                companies = collect_page(listing_driver, f"{ccfg['base_url']}?page={page}", ccfg)
            except TimeoutException:
                log.warning("No company cards on page %d (end of results, or the site blocked us). Stopping.", page)
                break

            companies = [c for c in companies if c["Company Name"] not in skip]
            log.info("Found %d companies on page %d", len(companies), page)

            rows = []
            for company in companies:
                company["Website Link"] = resolve_website(company, session, ccfg, profile_driver)
                log.info("  %s | %s | %s", company["Location"], company["Company Name"], company["Website Link"])
                rows.append(company)
            if rows:
                save_companies(rows, page, ccfg)
                total += len(rows)
    finally:
        listing_driver.quit()
        profile_driver.close()

    minutes, seconds = divmod(time.time() - started, 60)
    log.info("Collected %d companies in %d min %.0f s.", total, minutes, seconds)
