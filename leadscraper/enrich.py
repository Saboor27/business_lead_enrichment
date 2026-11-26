"""Stage 2: enrich collected companies with contact emails and social profile data."""

import logging
import random
import time

import pandas as pd
import requests
from bs4 import BeautifulSoup
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .browser import build_driver, ensure_logged_in
from .utils import (
    EMAIL_RE,
    FOLLOWERS_RE,
    NA,
    USER_AGENT,
    clean_value,
    extract_emails,
    find_social_links,
    keep_wanted_emails,
    normalize_url,
    parse_follower_count,
    short_error,
    write_sheet,
)

log = logging.getLogger(__name__)

COLUMNS = [
    "Location",
    "Company Name",
    "Profile Link",
    "Website Link",
    "Contact Emails",
    "Facebook Link",
    "Instagram Link",
    "Facebook Followers",
    "Instagram Followers",
    "Facebook Missing Link",
    "Instagram Missing Link",
]


# --------------------------------------------------------------------------
# Browsers
# --------------------------------------------------------------------------
def create_drivers(cfg):
    social = cfg["enrich"]["social"]
    drivers = {"website": build_driver(cfg["browser"], "chrome"), "facebook": None, "instagram": None}
    for name in ("facebook", "instagram"):
        if social[name]["enabled"]:
            drivers[name] = build_driver(cfg["browser"], "chrome")
            ensure_logged_in(drivers[name], name, social[name])
    return drivers


def close_drivers(drivers):
    for driver in drivers.values():
        if driver is not None:
            try:
                driver.quit()
            except WebDriverException:
                pass


# --------------------------------------------------------------------------
# Scraping
# --------------------------------------------------------------------------
def emails_from_soup(soup):
    emails = extract_emails(soup.get_text(" "))
    for tag in soup.select("a[href^='mailto:']"):
        address = tag["href"].split(":", 1)[1].split("?")[0]
        emails |= extract_emails(address)
    return emails


def hrefs_from_soup(soup):
    return [tag["href"] for tag in soup.find_all("a", href=True)]


def scrape_static_page(url, timeout):
    try:
        response = requests.get(
            url, timeout=timeout, allow_redirects=True, headers={"User-Agent": USER_AGENT}
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        log.warning("Could not fetch %s: %s", url, short_error(exc))
        return None
    return BeautifulSoup(response.text, "html.parser")


def scroll_page(driver, web):
    height = driver.execute_script("return document.body.scrollHeight")
    for y in range(0, height, web["scroll_step_px"]):
        driver.execute_script("window.scrollTo(0, arguments[0]);", y)
        time.sleep(web["scroll_pause_seconds"])


def collect_page_data(driver):
    """Collect emails and hrefs from the loaded page, its visible text and its iframes."""
    soup = BeautifulSoup(driver.page_source, "html.parser")
    emails = emails_from_soup(soup)
    hrefs = hrefs_from_soup(soup)
    emails |= extract_emails(driver.execute_script("return document.body.innerText;") or "")

    for frame in driver.find_elements(By.TAG_NAME, "iframe"):
        try:
            driver.switch_to.frame(frame)
            frame_soup = BeautifulSoup(driver.page_source, "html.parser")
            emails |= emails_from_soup(frame_soup)
            hrefs += hrefs_from_soup(frame_soup)
        except WebDriverException:
            pass
        finally:
            driver.switch_to.default_content()
    return emails, hrefs


def scrape_contact_pages(driver, base_url, web, facebook, instagram):
    """Visit the configured contact paths until some wanted emails are found."""
    found = set()
    for path in web["contact_paths"]:
        url = base_url + path
        try:
            driver.get(url)
            WebDriverWait(driver, web["page_load_wait_seconds"]).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            scroll_page(driver, web)
            time.sleep(random.uniform(*web["random_delay_seconds"]))
            page_emails, hrefs = collect_page_data(driver)
        except WebDriverException as exc:
            log.warning("Error checking %s: %s", url, short_error(exc))
            continue

        found |= keep_wanted_emails(page_emails, web["excluded_email_patterns"])
        facebook, instagram = find_social_links(hrefs, facebook, instagram)
        if found:
            break
    return found, facebook, instagram


def read_social_profile(driver, url, settings):
    """Open a profile and return (follower_count_or_NA, public_email_or_None)."""
    driver.get(url)
    WebDriverWait(driver, settings["wait_seconds"]).until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, settings["wait_selector"]))
    )
    soup = BeautifulSoup(driver.page_source, "html.parser")

    email = None
    if settings.get("email_selector"):
        for span in soup.select(settings["email_selector"]):
            match = EMAIL_RE.search(span.get_text())
            if match:
                email = match.group(0).lower()
                break

    match = FOLLOWERS_RE.search(soup.get_text(" "))
    followers = parse_follower_count(match.group(1)) if match else NA
    return followers, email


# --------------------------------------------------------------------------
# Row processing
# --------------------------------------------------------------------------
def base_record(row):
    return {column: clean_value(row[column]) for column in COLUMNS}


def finalize(record, emails):
    record["Contact Emails"] = ", ".join(sorted(emails)) or NA
    record["Facebook Missing Link"] = int(record["Facebook Link"] == NA)
    record["Instagram Missing Link"] = int(record["Instagram Link"] == NA)
    return record


def process_row(row, cfg, drivers):
    ecfg = cfg["enrich"]
    web = ecfg["website"]
    record = base_record(row)
    emails = extract_emails(str(record["Contact Emails"]))

    website, company = record["Website Link"], record["Company Name"]
    if website == NA or company in set(cfg["skip_companies"]):
        return finalize(record, emails)

    facebook, instagram = record["Facebook Link"], record["Instagram Link"]
    base_url = normalize_url(website)

    # 1. Plain HTTP request (fast)
    found = set()
    soup = scrape_static_page(base_url, web["request_timeout_seconds"])
    if soup is not None:
        found |= keep_wanted_emails(emails_from_soup(soup), web["excluded_email_patterns"])
        facebook, instagram = find_social_links(hrefs_from_soup(soup), facebook, instagram)

    # 2. Browser on the contact pages (slower, handles JavaScript content)
    if not found or (facebook == NA and instagram == NA):
        page_emails, facebook, instagram = scrape_contact_pages(
            drivers["website"], base_url, web, facebook, instagram
        )
        found |= page_emails

    record["Facebook Link"], record["Instagram Link"] = facebook, instagram

    # 3. Social profiles: follower counts and public Facebook email
    for platform, link in (("facebook", facebook), ("instagram", instagram)):
        driver = drivers[platform]
        if link == NA or driver is None:
            continue
        try:
            followers, page_email = read_social_profile(driver, link, ecfg["social"][platform])
        except WebDriverException as exc:
            log.warning("Could not read %s profile %s: %s", platform, link, short_error(exc))
            continue
        if followers != NA:
            record[f"{platform.title()} Followers"] = followers
        if page_email:
            found.add(page_email)

    return finalize(record, emails | found)


# --------------------------------------------------------------------------
# Input / output
# --------------------------------------------------------------------------
def read_input(ecfg):
    df = pd.read_excel(ecfg["input_file"], sheet_name=ecfg["sheet_name"])
    for column in COLUMNS:
        if column not in df.columns:
            df[column] = pd.NA
    return df.iloc[ecfg["start_row"]: ecfg["end_row"]]


def save_results(results, ecfg):
    df = pd.DataFrame(results, columns=COLUMNS)
    write_sheet(df, ecfg["output_file"], ecfg["output_sheet_name"])
    log.info("Saved %d rows to %s", len(df), ecfg["output_file"])


def run_enrich(cfg):
    ecfg = cfg["enrich"]
    started = time.time()
    rows = read_input(ecfg)
    drivers = create_drivers(cfg)
    save_every = ecfg["save_every"]
    results = []

    try:
        for position, (_, row) in enumerate(rows.iterrows(), start=1):
            if clean_value(row["Company Name"]) == NA and clean_value(row["Location"]) == NA:
                log.info("Reached an empty row, stopping.")
                break
            log.info("[%d/%d] %s", position, len(rows), row["Company Name"])
            try:
                record = process_row(row, cfg, drivers)
            except Exception:  # keep the batch going and keep the original data
                log.exception("Failed on %s", row["Company Name"])
                record = finalize(base_record(row), extract_emails(str(row["Contact Emails"])))
            results.append(record)
            log.info(
                "  emails: %s | FB: %s (%s) | IG: %s (%s)",
                record["Contact Emails"], record["Facebook Link"], record["Facebook Followers"],
                record["Instagram Link"], record["Instagram Followers"],
            )
            if save_every and len(results) % save_every == 0:
                save_results(results, ecfg)
    finally:
        if results:
            save_results(results, ecfg)
        close_drivers(drivers)

    minutes, seconds = divmod(time.time() - started, 60)
    log.info("Enriched %d companies in %d min %.0f s.", len(results), minutes, seconds)
