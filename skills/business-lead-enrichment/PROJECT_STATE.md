# Project State — Business Lead Enrichment Agent Skill

_Last updated: 2026-12-05_

## 1. Project objective

Build a portable Agent Skill for business prospect discovery, enrichment, qualification, deduplication and structured output.

The intended workflow is:

1. Interpret a customer's prospect-research request.
2. Discover businesses through a permitted provider.
3. Enrich discovered records using publicly accessible business information.
4. Evaluate explicit qualification criteria using evidence.
5. Deduplicate records while preserving useful information and provenance.
6. Return schema-validated JSON and accurately report processing status.

The intended product is a usable Agent Skill, not merely a Python library.

The current marketplace direction is to design primarily for Agensi users while keeping the Python core provider-independent.

Actual end-to-end execution in the Agensi marketplace remains unverified.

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
- Agensi is the primary marketplace route, not a hard dependency of the Python core.
- The Python package must remain independent of Agensi and support other providers or manually supplied records.
- Clutch may be considered as a provider only if its use is permitted. Do not resume automated Clutch collection without written authorization.
- No Agensi APIs, tools, permissions or runtime behavior may be invented.
- Verify platform capabilities using official documentation or an actual supported environment before claiming execution support.

### Intended Agensi integration boundary

The current proposed architecture is:

1. The Agensi agent interprets the customer's request.
2. The agent uses available and permitted Agensi discovery tools.
3. The agent normalizes discovered business data into the project's canonical JSON data contract.
4. The data is passed to the provider-independent Python core through a supported execution and data-transfer mechanism.
5. The Python core performs enrichment, qualification, deduplication and output validation.
6. The agent presents the results to the customer.

This is a proposed integration design, not a demonstrated working execution path.

Important Agensi findings:

- Agensi exposes marketplace tools through its agent/MCP control plane.
- The agent can discover, quote and run available tools.
- Data tools may use provider accounts and charge the user's Agensi balance.
- Skill instructions can declare marketplace tools.
- Bundled scripts cannot directly invoke Agensi tools themselves.
- Script execution and file/data transfer have platform-specific constraints.
- Agensi tool availability, prices and underlying provider terms may vary.

The agent-to-Python handoff must be verified before implementation is treated as complete.

Do not assume that a Python package can run as a conventional multi-module application inside the Agensi marketplace environment.

### Data collection and privacy

- Use publicly accessible and permitted business information.
- Do not require Facebook/Instagram authentication.
- Never request or store passwords, authentication cookies, personal browser profiles or personal browser sessions.
- Do not bypass access controls.
- Do not fabricate company details, employee counts, social links or follower counts.
- Public social data may be unavailable; report that accurately.
- Agensi access to a provider does not automatically establish unrestricted rights to store, redistribute or resell that provider's data.
- Check relevant underlying provider terms before commercial reuse or redistribution.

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
  PROJECT_STATE.md
  references/
    input_schema.json
    output_schema.json
    architecture.md
    assumptions.md
  src/
    business_lead_enrichment/
      __init__.py
      models.py
      validation.py
      qualification.py
      deduplication.py
      workflow.py
      serialization.py
      discovery/
        __init__.py
        provider.py
      enrichment/
        fetch.py
        website.py
        website_pipeline.py
        record_enrichment.py
      references/
        input_schema.json
        output_schema.json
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
    test_discovery_provider.py
```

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
- Provider-independent discovery interface using a Python Protocol.
- DiscoveryResult model for provider records, processing status and errors.
- Contract tests for the discovery provider interface.

### Discovery interface

The provider interface is located at:

`src/business_lead_enrichment/discovery/provider.py`

It defines a runtime-checkable `DiscoveryProvider` Protocol with a `discover(request)` method returning `DiscoveryResult`.

The `DiscoveryResult` model contains:

- `records`: discovered BusinessRecord objects.
- `processing_status`: completed, partial or failed.
- `errors`: discovery-related error messages.

This establishes a common contract for future discovery providers.

Important distinction:

The provider interface is implemented, but no concrete discovery provider currently exists.

The interface tests verify the contract. They do not demonstrate actual business discovery.

### Existing workflow limitation

`run_workflow(request, records)` and `run_workflow_output(request, records)` require records to be supplied already.

They do not discover prospects.

There is no demonstrated end-to-end connection between Agensi discovery tools and the Python workflow.

## 6. Git State and Completed Stages

### Current Git State

Last verified repository state on 2026-12-05:

- Branch: `main`
- Latest committed revision: `eb27c75`
- Remote: `origin/main`
- The latest committed revision was synchronized with the remote.
- The working tree currently has two uncommitted modifications: `PROJECT_STATE.md` and `references/architecture.md`.

Last verified committed history:

```text
eb27c75 Update project state after Stage 7
8a8f75b Add provider-independent discovery interface
5f26018 Make business lead enrichment package installable
8a37ec5 Add project state and development handoff
8d584e8 Add qualification explanations and JSON serialization
```

Recheck Git status and history before further changes. This is the last verified state, not a guarantee that the repository has not changed since.

### Completed stages

1. **Foundation and request validation** — commit `d698d38`.
2. **Qualification and deduplication** — commit `274e2c6`.
3. **Website fetching and enrichment** — commit `f381605`.
4. **End-to-end workflow for supplied records** — commit `f297f8b`.
5. **Qualification explanations and JSON serialization** — commit `8d584e8`.
6. **Packaging and execution readiness** — commit `5f26018`.
7. **Provider-independent discovery interface** — commit `8a8f75b`.

### Stage 6 — Packaging and execution readiness

Implemented:

- Added `requests>=2.31,<3` to core dependencies because the workflow imports website-fetching functionality.
- Configured setuptools to include JSON schemas in the installed package.
- Added packaged copies of `input_schema.json` and `output_schema.json`.
- Updated schema loaders to resolve files relative to the installed Python package.
- Built and installed the wheel in a separate virtual environment.
- Verified imports and schema loading outside the source repository.
- Executed the installed workflow successfully using a test record.

Verification:

- 98 tests passed.
- `git diff --check` reported no whitespace errors.
- Wheel installation and package checks succeeded.

The installed workflow test used a record without a website. It correctly returned partial processing status and unknown qualification status.

Limitation: Stage 6 verified packaging and execution of the existing workflow. It did not implement business discovery or Agensi marketplace execution.

### Stage 7 — Provider-independent discovery interface

Implemented:

- Added `DiscoveryResult` to `models.py`.
- Added `discovery/__init__.py`.
- Added `discovery/provider.py` with the `DiscoveryProvider` Protocol.
- Added `tests/test_discovery_provider.py`.
- Added tests for protocol conformance, request handling, default result values and rejection of an invalid provider object.

Verification:

- Full project test suite: 102 tests passed.
- `git diff --check` clean.
- Commit: `8a8f75b Add provider-independent discovery interface`.
- Local and remote branches were synchronized at that commit.

Limitation: Stage 7 implements the provider contract only. It does not implement a real discovery provider or connect discovery to the workflow.

## 7. Independent audit findings

A GitHub Copilot audit of commit `8d584e8a450ea062877f0350092b6946dff2866c` found significant product and architecture gaps.

Copilot did not modify files and could not independently run the tests or inspect the local working tree.

The findings below describe the state at the time of that audit. Subsequent changes have addressed some of them.

### Original findings and current status

1. **No discovery implementation:** workflow requires pre-existing `BusinessRecord` objects.
   - Status: Provider-independent interface has since been implemented.
   - Remaining: No concrete discovery provider exists.

2. **No demonstrated skill execution path:** `SKILL.md` describes a workflow but there is no CLI or verified Agensi execution adapter.
   - Status: Still unresolved. Agensi-to-Python execution and data handoff must be verified.

3. **Dependency packaging risk:** `requests` was an optional fetch extra, but the main workflow imports the fetch/enrichment chain unconditionally.
   - Status: Addressed in Stage 6 by making requests a core dependency.

4. **Schema packaging risk:** JSON schemas were in `references/` outside the Python package.
   - Status: Addressed in Stage 6 by packaging schema copies and updating schema loaders.

5. **Deduplication loses complementary evidence:** first matching record is retained; later records are dropped rather than merged.
   - Status: Still unresolved.

6. **Qualification false positives:** `_evaluate_presence()` may treat any non-empty value as present. Empty lists and malformed email/URL values may be incorrectly accepted.
   - Status: Requires separate verification and testing. Do not assume fixed.

7. **Network hardening gaps:** DNS rebinding/TOCTOU, no overall wall-clock/request budget and no rate limiting.
   - Status: Still unresolved.

8. **Provenance is not mandatory for every material fact.**
   - Status: Requires further review.

9. **CSV is accepted but ignored.**
   - Status: Still unresolved. JSON remains the only implemented canonical output.

10. **Legacy documentation drift:** root README/requirements may describe legacy Clutch and authenticated social-login behavior that conflicts with the new skill's product boundary.
    - Status: Requires separate review. Do not casually modify the legacy project.

11. **Marketplace readiness is unverified:** no real Agensi runtime execution has been demonstrated.
    - Status: Still unresolved.

Treat these as audit findings and risks, not as fixes already made.

## 8. Packaging and Dependencies

The project uses a `src/` package layout.

Core dependencies:

- beautifulsoup4
- jsonschema
- requests

The `test` optional dependency group contains pytest.

The optional `fetch` dependency group still declares requests. This is redundant because requests is now a core dependency, but it does not prevent installation.

Setuptools package data is configured to include:

`business_lead_enrichment/references/*.json`

The packaged schemas are located at:

- `src/business_lead_enrichment/references/input_schema.json`
- `src/business_lead_enrichment/references/output_schema.json`

The original schema files remain in:

`skills/business-lead-enrichment/references/`

The validation and serialization modules resolve schemas relative to their installed package directory.

### Stage 6 verification

- Wheel built successfully.
- Packaged schemas were present in the installed environment.
- Package imports succeeded outside the repository.
- Schema loading and output validation succeeded.
- Installed workflow execution succeeded.

These checks do not demonstrate business discovery or provider integration.

## 9. Current SKILL.md and architecture facts

### SKILL.md

`SKILL.md` currently:

- Defines the purpose of the skill.
- Describes request interpretation and validation requirements.
- Defines the discovery, enrichment, qualification, deduplication and output stages.
- Documents privacy and access restrictions.
- Explains missing data and processing status.
- Avoids claiming unsupported Agensi capabilities.
- States that actual execution depends on the capabilities of the agent environment.

It remains primarily a workflow specification rather than a verified executable invocation guide.

### architecture.md

`references/architecture.md` documents:

- Request interpretation.
- Discovery provider boundaries.
- Website enrichment.
- Qualification.
- Deduplication.
- Output normalization.
- Provider interchange.

The provider-independent interface now exists in Python, but the platform-specific execution and data-transfer mechanism remains unspecified.

### Agensi integration research

Official Agensi documentation was reviewed during the project.

The research supports an agent-mediated approach: marketplace agents invoke Agensi tools and can use tool results in a skill workflow.

However, it does not establish that our specific Python package can be invoked with the necessary inputs and outputs in the actual marketplace runtime.

The next stage must verify this boundary before implementing an adapter or modifying the Python workflow.

## 10. Immediate Next Task

### Stage 8 progress

**Stage 8A — Documentation and integration-boundary design: complete, pending commit.**

- Reviewed official Agensi documentation covering tools, skills, scripts, execution and data transfer.
- Updated `references/architecture.md` to clarify permitted discovery-provider use and the proposed agent-mediated Agensi integration.
- Explicitly documented that Python execution, dependency handling and structured input/output transfer remain unverified.
- No Agensi-specific adapter or marketplace execution code has been implemented.

**Stage 8B — Actual Agensi environment verification: blocked.**

The user does not currently have an Agensi account. Consequently, actual marketplace testing cannot be performed.

Do not implement an Agensi-specific adapter based only on assumptions or documentation. Resume this verification when access to a suitable Agensi account and agent environment becomes available.

Until then, continue only with provider-independent design, documentation and independently testable improvements that do not assume an unverified Agensi execution path.

### Stage 8 — Agensi Integration and Data-Handoff Design

The objective is to determine and demonstrate how the Agensi agent can transfer discovered business records into the existing provider-independent Python core.

Preserve the current architecture:

- Agensi remains the primary marketplace discovery route.
- Agensi-specific logic must not enter the provider-independent core.
- The canonical JSON data contract remains the interchange format.
- The existing workflow must continue to support manually supplied records and future providers.
- Do not assume bundled scripts can directly invoke Agensi tools.

### Planned sequence

1. Inspect the current repository and Git state before making changes.
2. Review the relevant official Agensi documentation for skill scripts, tool execution, script inputs, outputs and file/data transfer.
3. Identify the supported way, if any, for an agent to pass structured discovery results to the Python package.
4. Compare that mechanism against the existing input/output schemas and provider interface.
5. Document the proposed integration boundary in `references/architecture.md`.
6. Update `SKILL.md` only when the supported workflow is sufficiently established.
7. Implement a minimal demonstrable handoff only after the execution mechanism is verified.
8. Test the handoff independently before integrating it with the full workflow.

### Important limitations

- Do not invent Agensi APIs, tool names, runtime behavior or permissions.
- Do not assume Python scripts can invoke marketplace tools directly.
- Do not assume marketplace tool results can be passed to arbitrary local files.
- Do not assume that a skill can install arbitrary dependencies or run a conventional multi-module Python application.
- Do not claim marketplace execution works until tested in the actual target environment.

The immediate goal is to establish a reliable and supported data handoff, not to add more discovery features prematurely.

## 11. How to Resume Work

Start by reading this `PROJECT_STATE.md`.

The next task is Stage 8 — Agensi Integration and Data-Handoff Design.

Before implementation:

1. Inspect `git status -sb`.
2. Inspect `git log -5 --oneline`.
3. Review only the files relevant to the Agensi handoff and existing schemas/provider contract.
4. Verify platform-specific behavior against official documentation or an actual supported environment.
5. Preserve the existing provider-independent architecture.

Relevant existing files include:

- `SKILL.md`
- `references/architecture.md`
- `references/input_schema.json`
- `references/output_schema.json`
- `src/business_lead_enrichment/discovery/provider.py`
- `src/business_lead_enrichment/models.py`
- `src/business_lead_enrichment/workflow.py`

Do not ask for these files again if their current contents are already available in the conversation or project files.

Implement one manageable step at a time. Run relevant tests before proceeding.

## 12. Important integrity rules

- Do not describe the project as marketplace-ready until execution has been demonstrated in the actual target environment.
- Do not describe discovery as implemented until a concrete provider can actually discover records.
- Distinguish a provider interface from a working provider.
- Do not claim CSV output is supported.
- Do not imply the legacy `leadscraper/` package is part of the new skill.
- Do not resume automated Clutch collection without written authorization.
- Do not claim historical test results are current without rerunning tests.
- Do not claim Agensi integration works based solely on documentation.
- Preserve the provider-independent Python core.
- Prefer a small, demonstrable MVP over a large collection of unverified features.
- Inspect `git diff` and `git status` before committing.
- Update this document at the end of each meaningful development stage.
