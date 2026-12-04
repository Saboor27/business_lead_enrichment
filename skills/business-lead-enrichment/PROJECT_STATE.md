# Project State — Business Lead Enrichment Agent Skill

_Last updated: 2026-12-04_

## 1. Project objective

Build a portable Agent Skill for business prospect discovery, enrichment, qualification, deduplication and structured output.

The intended workflow is:

1. Interpret a customer's prospect-research request.
2. Discover businesses through a permitted provider.
3. Enrich discovered records using publicly accessible business information.
4. Evaluate explicit qualification criteria using evidence.
5. Deduplicate records while preserving useful information and provenance.
6. Return schema-validated JSON and accurately report processing status.

This is intended to become a usable Agent Skill, not merely a Python library. Actual Agensi.io runtime capabilities and integrations remain unverified.

## 2. Repository and skill location

GitHub repository:

https://github.com/Saboor27/business_lead_enrichment

The skill bundle is located at:

`skills/business-lead-enrichment/`

Its `SKILL.md` is correctly located at the root of that skill bundle. Do not move it to the repository root without a concrete packaging/platform requirement.

Important: the legacy root-level `leadscraper/` project is separate. Do not overwrite, merge, or casually modify it while working on the new skill.

## 3. User working preferences

- Environment: Kali Linux.
- Editing: Mousepad and terminal; do not assume VS Code.
- Give exact commands and precise file-editing instructions.
- Work incrementally, one manageable task at a time.
- Explain important Python code clearly; the user understands overall logic but benefits from line-by-line explanations.
- Do not assume syntax/library details are memorized.
- Avoid repeatedly requesting files or context already supplied.
- Request only the minimum code or output needed for the current task.
- Do not overwrite existing work or make unrelated changes.
- Run tests before commits; inspect `git diff` and `git status`.
- Clearly distinguish verified results, assumptions and unresolved questions.
- Be honest about AI-assisted coding and the user's role in defining requirements, testing, debugging and validating.

## 4. Architecture and product decisions

### Product boundary

- Portable skill with provider adapters.
- Clutch may be one discovery provider, but must not be hard-coded as the only provider.
- No Agensi APIs, tools, permissions or runtime behavior may be invented.
- Verify platform capabilities using official documentation or an actual supported environment before claiming execution support.

### Data collection and privacy

- Use publicly accessible and permitted business information.
- Do not require Facebook/Instagram authentication.
- Never request or store passwords, authentication cookies, personal browser profiles or personal browser sessions.
- Do not bypass access controls.
- Do not fabricate company details, employee counts, social links or follower counts.
- Public social data may be unavailable; report that accurately.

### Enrichment scope

- Current implementation focuses on website homepage fetching and extraction.
- Homepage-only conservative fetching is the initial scope.
- At most three relevant subpages may be considered later, after the basic workflow is reliable.
- Follower counts and broad social scraping are deferred.

### Qualification semantics

- `qualified`: every explicit criterion is met.
- `not_qualified`: at least one explicit criterion is not met.
- `partial`: at least one criterion is met and at least one is unknown or not checked, with none not met.
- `unknown`: no explicit criteria were supplied or none could be evaluated.
- Unsupported free-text criteria must not be guessed; mark them `not_checked`.
- Missing evidence is not a pass and not a failure.

### Missing-field statuses

- `not_found`: an attempted search did not find the field.
- `unavailable`: the field/source could not be accessed.
- `not_checked`: the field was not attempted.
- `unknown`: available evidence is insufficient to determine the value.

### Processing status

Processing status is independent of qualification:

- `completed`: requested stages completed without material gaps.
- `partial`: one or more requested stages or records could not be completed.
- `failed`: a fatal failure prevented a usable result set.

### Output

- JSON is the canonical implemented output.
- CSV is not implemented. Do not claim CSV support even though the input schema currently accepts an output-format field.
- Counts must describe unique records actually returned, not imply that the requested number was found.
- Provenance should be preserved for material facts.

### Deduplication

Current deduplication is conservative:
- normalized website/domain/path comparison;
- normalized profile URL comparison;
- exact normalized company name plus normalized location fallback;
- similar names alone are not merged.

Current limitation: the first matching record is retained and later duplicate records are discarded. Complementary fields/provenance are not yet merged. Improve this carefully in a later stage with tests.

### SSRF and network safety

Website fetching includes URL checks, blocks local/private destinations, validates redirect destinations, uses manual redirects, timeouts and response-size limits.

This is defense-in-depth, not complete SSRF protection. DNS rebinding/TOCTOU remains possible. Production deployment should use outbound network controls or a proxy. Add overall request/time budgets and rate limiting in a later hardening stage.

## 5. Current implementation

Skill package structure:

```text
skills/business-lead-enrichment/
  SKILL.md
  README.md
  pyproject.toml
  references/
    input_schema.json
    output_schema.json
    architecture.md
    assumptions.md
  src/business_lead_enrichment/
    __init__.py
    models.py
    validation.py
    qualification.py
    deduplication.py
    workflow.py
    serialization.py
    enrichment/
      fetch.py
      website.py
      website_pipeline.py
      record_enrichment.py
  tests/
    test_validation.py
    test_qualification.py
    test_deduplication.py
    test_fetch.py
    test_website.py
    test_website_pipeline.py
    test_workflow.py
    test_record_enrichment.py
    test_serialization.py
```

The discovery/provider adapter is not implemented yet.

### Implemented behavior

- Dataclass models for records, fields, provenance, validation, counts and workflow results.
- Input JSON Schema validation and employee min/max cross-field validation.
- Evidence-based qualification with criterion-level reasons.
- Conservative deduplication.
- Website HTML extraction for title, description, emails, phones and social links.
- Website fetching with defensive URL/redirect/size/timeout checks.
- Website enrichment with provenance and missing-field states.
- Workflow for records supplied to it.
- JSON serialization and output-schema validation.
- Count consistency checks.

Important: `run_workflow(request, records)` and `run_workflow_output(request, records)` require records to be supplied already. They do not discover prospects.

## 6. Git state and completed stages

Last known Git state (2026-12-04):

```text
8d584e8 (HEAD -> main, origin/main, origin/HEAD) Add qualification explanations and JSON serialization
f297f8b Integrate end-to-end lead enrichment workflow
f381605 Implement website fetching and enrichment
274e2c6 Implement prospect qualification and deduplication
d698d38 Implement skill foundation and request validation
```

Last reported local working tree was clean. Always verify current state before making changes.

### Completed stages

1. **Foundation and request validation** — commit `d698d38`.
2. **Qualification and deduplication** — commit `274e2c6`.
3. **Website fetching and enrichment** — commit `f381605`.
4. **End-to-end workflow for supplied records** — commit `f297f8b`.
5. **Qualification explanations and JSON serialization** — commit `8d584e8`.

Last reported full test suite: **98 tests passed**. Also reported clean `compileall` and `git diff --check` at Stage 5. These are historical results; rerun tests when needed and do not assume they still pass after changes.

## 7. Independent audit findings

A GitHub Copilot audit of commit `8d584e8a450ea062877f0350092b6946dff2866c` found significant product and architecture gaps. Copilot did not modify files and could not independently run the tests or inspect the local working tree.

Findings to verify and address:

1. **No discovery implementation:** workflow requires pre-existing `BusinessRecord` objects. No provider interface or discovery adapter exists.
2. **No demonstrated skill execution path:** `SKILL.md` describes a workflow but there is no CLI or verified Agensi execution adapter.
3. **Dependency packaging risk:** `requests` is an optional `fetch` extra, but the main workflow imports the fetch/enrichment chain unconditionally. A clean core installation may fail to import the workflow.
4. **Schema packaging risk:** JSON schemas are in `references/` outside the Python package. Current setuptools configuration does not explicitly include them in a wheel.
5. **Deduplication loses complementary evidence:** first matching record is retained; later records are dropped rather than merged.
6. **Qualification false positives:** `_evaluate_presence()` may treat any non-empty value as present. Empty lists and malformed email/URL values may be incorrectly accepted.
7. **Network hardening gaps:** DNS rebinding/TOCTOU, no overall wall-clock/request budget and no rate limiting.
8. **Provenance is not mandatory for every material fact.**
9. **CSV is accepted but ignored.**
10. **Legacy documentation drift:** root README/requirements may describe legacy Clutch and authenticated social-login behavior that conflicts with the new skill's product boundary.
11. **Marketplace readiness is unverified:** no real Agensi runtime execution has been demonstrated.

Treat these as audit findings and risks, not as fixes already made.

## 8. Current `pyproject.toml` facts

The skill's current packaging configuration has:
- core dependencies: `beautifulsoup4>=4.12,<5`, `jsonschema>=4.20,<5`;
- optional `test` extra: pytest;
- optional `fetch` extra: requests;
- setuptools package discovery from `src`;
- no explicit package-data configuration for schemas.

The source imports `requests` in `src/business_lead_enrichment/enrichment/fetch.py`. `workflow.py` imports the website pipeline through the enrichment modules at import time.

`validation.py` and `serialization.py` load schemas from the sibling `references/` directory using paths relative to the source package. Wheel contents have not yet been checked.

## 9. Current `SKILL.md` facts

`SKILL.md` is careful not to claim unsupported Agensi capabilities. It documents request interpretation, discovery/enrichment/qualification/dedup/output stages, privacy restrictions, missing data and platform limitations.

However, it is currently more of a workflow specification than an executable invocation guide. An actual execution path must be designed and tested without inventing platform-specific APIs.

## 10. Roadmap — next work

### Immediate next task: Stage 6 — packaging and execution readiness

Do not implement discovery yet. First verify packaging.

The user was asked to run these commands from the repository root:

```bash
cd skills/business-lead-enrichment

python -m pip wheel . --no-deps --wheel-dir /tmp/ble-wheel

unzip -l /tmp/ble-wheel/business_lead_enrichment-0.1.0-py3-none-any.whl
```

The output has not yet been provided.

Inspect the wheel contents to establish whether Python modules and required JSON schemas are included. Then test a clean installation/import and schema loading. Address the dependency and schema packaging issues with the smallest maintainable changes.

Potential direction (decide after verification):
- move `requests` into core dependencies if the main workflow always requires it; or redesign imports if fetching should truly be optional;
- package schemas as package data or deliberately establish a different reliable schema location;
- test installation and workflow import from outside the source checkout, ideally in a clean virtual environment.

After packaging is reliable, proceed in this order:

1. Define a provider interface and contract tests.
2. Implement one permitted discovery provider.
3. Integrate discovery with enrichment, qualification, deduplication and JSON output.
4. Fix qualification validation and merge-aware deduplication.
5. Add network budgets/rate limiting and strengthen provenance.
6. Demonstrate repeatable execution in the actual target environment.
7. Update `SKILL.md` with verified invocation instructions.
8. Defer CSV, multiple providers, broad subpage crawling and follower-count collection until the MVP works.

## 11. How to resume in a new conversation

Start a new conversation inside the ChatGPT Project and say:

> Continue the Business Lead Enrichment Agent Skill project. Read `PROJECT_STATE.md` first and follow the project instructions. We are at Stage 6: packaging and execution readiness. The wheel inspection output is the next missing evidence. Do not ask me to resend files already documented or available in the project.

At the start of a resumed session, if necessary, ask for only:

```bash
git status --short
git log -5 --oneline
```

Then request only the specific file or command output needed for the next decision.

## 12. Important integrity rules

- Do not describe the project as marketplace-ready until execution has been demonstrated in the actual target environment.
- Do not describe discovery as implemented until a provider can actually discover records.
- Do not claim CSV output is supported.
- Do not imply the legacy `leadscraper/` package is part of the new skill.
- Do not claim historical test results are current without rerunning tests.
- Prefer a small, demonstrable MVP over a large collection of unverified features.
