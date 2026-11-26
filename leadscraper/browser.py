"""Browser creation, saved login sessions (cookies) and lazy driver handling."""

import json
import logging
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService

log = logging.getLogger(__name__)


def build_chrome(settings):
    options = ChromeOptions()
    if settings.get("binary_path"):
        options.binary_location = settings["binary_path"]
    if settings.get("headless"):
        options.add_argument("--headless=new")
    for argument in settings.get("arguments", []):
        options.add_argument(argument)
    service = ChromeService(settings["driver_path"]) if settings.get("driver_path") else ChromeService()
    return webdriver.Chrome(service=service, options=options)


def build_firefox(settings):
    options = FirefoxOptions()
    if settings.get("binary_path"):
        options.binary_location = settings["binary_path"]
    if settings.get("headless"):
        options.add_argument("-headless")
    for name, value in settings.get("preferences", {}).items():
        options.set_preference(name, value)
    service = FirefoxService(settings["driver_path"]) if settings.get("driver_path") else FirefoxService()
    return webdriver.Firefox(service=service, options=options)


def build_driver(browser_cfg, kind):
    """Create a 'chrome' or 'firefox' driver from the browser section of the config."""
    builders = {"chrome": build_chrome, "firefox": build_firefox}
    if kind not in builders:
        raise ValueError(f"Unknown browser '{kind}' (use 'chrome' or 'firefox')")
    driver = builders[kind](browser_cfg[kind])
    driver.set_page_load_timeout(browser_cfg["page_load_timeout_seconds"])
    return driver


class LazyDriver:
    """Starts a browser on first use, so runs that never need it never open it."""

    def __init__(self, factory):
        self._factory = factory
        self._driver = None

    def get(self):
        if self._driver is None:
            self._driver = self._factory()
        return self._driver

    def reset(self):
        """Close the browser; the next get() starts a fresh one (e.g. after a crash)."""
        self.close()

    def close(self):
        if self._driver is not None:
            try:
                self._driver.quit()
            except WebDriverException:
                pass
            self._driver = None


# --- Saved logins -----------------------------------------------------------
def save_cookies(driver, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(driver.get_cookies()), encoding="utf-8")
    log.info("Cookies saved to %s", path)


def load_cookies(driver, path, home_url):
    cookie_file = Path(path)
    if not cookie_file.exists():
        return False
    driver.get(home_url)
    for cookie in json.loads(cookie_file.read_text(encoding="utf-8")):
        cookie.pop("domain", None)  # avoid domain mismatches
        try:
            driver.add_cookie(cookie)
        except WebDriverException as exc:
            log.debug("Skipped cookie %s: %s", cookie.get("name"), exc)
    driver.refresh()
    return True


def ensure_logged_in(driver, name, settings):
    """Reuse saved cookies, or let the user log in by hand once and save the session."""
    if load_cookies(driver, settings["cookies_file"], settings["home_url"]):
        log.info("Loaded saved %s session.", name)
        return
    driver.get(settings["login_url"])
    input(f"Log in to {name} in the browser window, then press Enter here... ")
    save_cookies(driver, settings["cookies_file"])
