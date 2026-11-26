# Business Lead Enrichment

A two-stage Python pipeline for finding agencies, collecting their contact details and checking the state of their social media presence. I built it to build a prospect list for pitching social media management services.

1. **Collect** lists company names, locations and websites from [Clutch.co](https://clutch.co) directory pages and saves them to Excel.
2. **Enrich** visits each company website to find public contact emails and Facebook / Instagram links, then opens those profiles to read follower counts and any public contact email.

The result is one spreadsheet showing, for each company, how to reach it, whether it has social profiles, and how large they are. Gaps (no Facebook, no Instagram, small following) point to businesses that may need help.

```
 Clutch.co listing pages                company websites                 social profiles
          │                                    │                                 │
          ▼                                    ▼                                 ▼
 ┌─────────────────┐   companies.xlsx   ┌─────────────────┐  enriched.xlsx  (follower counts,
 │ 1. collect      │ ─────────────────► │ 2. enrich       │ ──────────────►  emails, links,
 │ names, location,│                    │ emails, FB/IG   │                  missing-link flags)
 │ website host    │                    │ links, followers│
 └─────────────────┘                    └─────────────────┘
```

## Features

- **Fast pass first.** A plain HTTP request checks each website before a browser is started. Selenium only runs on `/contact/` pages when the fast pass finds no emails or no social links.
- **Handles dynamic pages.** Scrolls pages, reads iframes and JavaScript-rendered text, and picks up `mailto:` links.
- **Resilient redirects.** Resolves Clutch's tracking links to the company's real domain, and recovers the host from the error message when a site is down.
- **Clean data.** Emails are lower-cased and de-duplicated, generic addresses (`info@`, `sales@`) are filtered out, and image names such as `logo@2x.png` are ignored.
- **Resumable.** Progress is saved after every page (stage 1) and every N companies (stage 2). Re-running never creates duplicate rows.
- **No hard-coded settings.** Paths, selectors, filters and limits are all in `config.json`.
- **No stored passwords.** For Facebook / Instagram you log in by hand once and the session cookies are reused.

## Project structure

```
leadscraper/
├── collect.py     stage 1: Clutch listing pages -> companies.xlsx
├── enrich.py      stage 2: websites + social profiles -> companies_enriched.xlsx
├── browser.py     Chrome/Firefox setup, saved logins
├── utils.py       parsing helpers and Excel I/O
├── config.py      JSON config loader
└── cli.py         command-line interface
tests/             unit tests (pytest)
config.json        all settings
```

## Setup

Requires Python 3.9+ and Google Chrome. Firefox is only needed if you keep `"profile_browser": "firefox"`. Selenium 4.6+ downloads the matching browser drivers automatically.

```bash
git clone https://github.com/Saboor27/business_lead_enrichment.git
cd business_lead_enrichment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

```bash
# Stage 1: collect companies (pages 1-5 by default, see config.json)
python -m leadscraper collect
python -m leadscraper collect --start-page 20 --pages 10

# Stage 2: enrich them with emails and social data
python -m leadscraper enrich

# Both, in order
python -m leadscraper all
```

Use `--config path/to/other.json` with any command to switch configs.

**First enrich run with social profiles enabled:** a browser window opens on the Facebook (and Instagram) login page. Log in yourself, including any 2-factor prompt, then press **Enter** in the terminal. Sessions are saved in `.cookies/` and reused afterwards. To skip a platform, set its `"enabled"` to `false`.

## Output

`data/companies.xlsx` (stage 1):

| Page | Location | Company Name | Profile Link | Website Link |
|---|---|---|---|---|
| 1 | Austin, TX | Example Studio | https://clutch.co/profile/example-studio | examplestudio.com |

`data/companies_enriched.xlsx` (stage 2) keeps those columns and adds:

| Contact Emails | Facebook Link | Instagram Link | Facebook Followers | Instagram Followers | Facebook Missing Link | Instagram Missing Link |
|---|---|---|---|---|---|---|
| jane@examplestudio.com | facebook.com/examplestudio | N/A | 1200 | N/A | 0 | 1 |

Unknown values are written as `N/A`. The `Missing Link` columns are `1` when no profile was found, which makes it easy to filter for companies without a social presence.

## Configuration

JSON has no comments, so the keys are described here.

| Key | Description |
|---|---|
| `skip_companies` | Company names to ignore in both stages |
| `browser.chrome` / `browser.firefox` | `binary_path` and `driver_path` (`null` = auto-detect), `headless`, Chrome `arguments`, Firefox `preferences` |
| `browser.page_load_timeout_seconds` | Give up on a page after this long |
| **`collect`** | |
| `base_url` | Clutch category URL; `?page=N` is appended |
| `start_page`, `num_pages` | Which listing pages to visit (CLI flags override these) |
| `output_file`, `sheet_name` | Where companies are saved. Existing rows are merged, not duplicated |
| `profile_browser` | Browser used to open company profile pages (`firefox` or `chrome`) |
| `listing_wait_seconds`, `profile_wait_seconds`, `redirect_timeout_seconds` | Timeouts |
| `page_delay_seconds` | `[min, max]` random pause per listing page |
| `selectors` | CSS selectors for Clutch's cards, names, locations and links |
| **`enrich`** | |
| `input_file`, `sheet_name` | Companies to enrich (the output of stage 1) |
| `output_file`, `output_sheet_name` | Where enriched rows are written |
| `start_row`, `end_row` | Row range (0-based, `end_row` exclusive, `null` = all) |
| `save_every` | Save progress after this many companies |
| `website.contact_paths` | Paths tried in the browser pass |
| `website.excluded_email_patterns` | Emails containing these strings are dropped |
| `website.*` (timeouts, scroll, delay) | Pacing and timeouts for website visits |
| `social.facebook` / `social.instagram` | `enabled`, login/home URLs, `cookies_file`, `wait_selector`, `email_selector` |

> Clutch, Facebook and Instagram change their markup regularly. If a stage returns nothing, inspect the page and update the matching CSS selector in `config.json`. No code changes are needed.

## Tests

```bash
pip install pytest
python -m pytest
```

The tests cover the parsing helpers, listing-page parsing, redirect resolution and the merge/de-duplication logic.

## Limitations

- Selectors depend on the current site markup and will need occasional updates.
- Anti-bot protection (for example Cloudflare challenges) is not bypassed. If a listing page times out, the run stops and keeps what it already saved.
- Follower counts are read from page text and are only as accurate as what the platform displays.

## Responsible use

This project is a portfolio and learning example.

- Check the terms of service and `robots.txt` of every site before scraping it, and keep request rates modest.
- Automated access to Facebook and Instagram may breach their terms and can lead to account restrictions. Use at your own risk, or disable them in the config.
- Collect only publicly available **business** contact information. If you contact people from the list, follow the rules that apply (for example GDPR/PECR in the UK and EU, CAN-SPAM in the US) and honor opt-outs.
- Never commit cookies or scraped data. The included `.gitignore` excludes `.cookies/`, `data/` and `*.xlsx`.
