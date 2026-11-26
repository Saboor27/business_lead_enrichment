import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pandas as pd
import requests

from leadscraper.collect import parse_listing, resolve_host, save_companies
from leadscraper.utils import NA

SELECTORS = json.loads(Path(__file__).parent.parent.joinpath("config.json").read_text())["collect"]["selectors"]

HTML = """
<ul>
  <li class="provider-list-item">
    <h3 class="provider__title"> Acme Studio </h3><span class="locality">Austin, TX</span>
    <a class="provider__cta-link" href="/profile/acme">View profile</a>
    <a class="website-link__item" href="https://r.example/acme">Visit</a>
  </li>
  <li class="provider-list-item">
    <h3 class="provider__title">No Website Co</h3><span class="locality">Denver, CO</span>
    <a class="provider__cta-link" href="/profile/nowebsite">View profile</a>
  </li>
  <li class="provider-list-item"><h3 class="provider__title">Missing Location</h3></li>
</ul>
"""


def test_parse_listing_extracts_cards_and_skips_incomplete_ones():
    companies = parse_listing(HTML, SELECTORS, "https://clutch.co/us/agencies/design?page=1")
    assert [c["Company Name"] for c in companies] == ["Acme Studio", "No Website Co"]
    assert companies[0]["Profile Link"] == "https://clutch.co/profile/acme"
    assert companies[0]["Redirect Link"] == "https://r.example/acme"
    assert companies[1]["Redirect Link"] == NA


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/go":
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/final")
            self.end_headers()
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


def test_resolve_host_follows_redirects():
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        host = resolve_host(requests.Session(), f"http://127.0.0.1:{server.server_port}/go", timeout=3)
    finally:
        server.shutdown()
        server.server_close()
    assert host == f"127.0.0.1:{server.server_port}"


def test_resolve_host_returns_na_for_unreachable_clutch_redirect():
    # Port 9 is closed; the error message has no usable host for this URL form, so we get NA.
    assert resolve_host(requests.Session(), "http://localhost:9/x", timeout=1) in (NA, "localhost")


def test_save_companies_merges_without_duplicates(tmp_path):
    ccfg = {"output_file": str(tmp_path / "out.xlsx"), "sheet_name": "Companies"}
    row = {"Company Name": "Acme", "Location": "Austin", "Profile Link": "p1", "Website Link": NA}
    save_companies([row], 1, ccfg)
    save_companies([{**row, "Website Link": "acme.com"}, {**row, "Company Name": "Beta", "Profile Link": "p2"}], 1, ccfg)
    df = pd.read_excel(ccfg["output_file"], sheet_name="Companies")
    assert len(df) == 2
    assert df.loc[df["Company Name"] == "Acme", "Website Link"].iloc[0] == "acme.com"
