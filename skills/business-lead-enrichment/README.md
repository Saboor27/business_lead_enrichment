# Business Lead Enrichment skill

This directory defines a portable Agent Skill contract for agency prospect discovery, public-information enrichment, qualification, deduplication, and structured results. It is intentionally documentation and schema only; it does not contain scraping code, provider integrations, or runtime setup.

## Contents

- `SKILL.md` — agent workflow and safety/availability guidance.
- `references/input_schema.json` — customer request contract.
- `references/output_schema.json` — normalized prospect records and run metadata.
- `references/architecture.md` — boundaries between workflow stages.
- `references/assumptions.md` — verified format facts, project decisions, and platform questions.

## Request and result semantics

A normalized request must identify at least one agency type or industry and at least one target country or location. Other request fields are optional. If both minimum and maximum company-size criteria are supplied, the minimum must not exceed the maximum; application-level validation is responsible for that cross-field rule. The contract does not impose an Agensi/platform maximum on requested prospects.

A prospect is `qualified` when all explicit criteria are met, `not_qualified` when any criterion is not met, `partial` when at least one criterion is met and another remains unknown or unchecked with none not met, and `unknown` when no criteria were supplied or none could be evaluated. Run `processing_status` is separately `completed`, `partial`, or `failed`, describing execution rather than prospect fit. Result counts count unique records actually returned by qualification status; they do not promise that the requested number was found.

The agent should use only sources and tools actually available and permitted in its environment. Clutch is a possible discovery source, not a required integration. Social profile links and follower counts are included only if publicly available through a permitted source; missing, inaccessible, or unchecked information is not fabricated. The contract does not establish that an agent can execute scripts, install dependencies, access marketplace tools, or deliver generated files. No credentials, cookies, personal sessions, or customer data are included.

## Validation

The reference files declare JSON Schema Draft 2020-12. Use a genuine Draft 2020-12-compatible validator to validate schemas and instances. Parsing JSON alone does not validate JSON Schema conformance. YAML frontmatter should be parsed separately by a YAML parser; no YAML runtime dependency is prescribed here.
