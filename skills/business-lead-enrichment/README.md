# Business Lead Enrichment skill

This directory defines a portable Agent Skill contract for agency prospect discovery, public-information enrichment, qualification, deduplication, and structured results. It is intentionally documentation and schema only; it does not contain scraping code, provider integrations, or runtime setup.

## Contents

- `SKILL.md` — agent workflow and safety/availability guidance.
- `references/input_schema.json` — optional customer request fields and validation.
- `references/output_schema.json` — normalized prospect records and run metadata.
- `references/architecture.md` — boundaries between workflow stages.
- `references/assumptions.md` — verified format requirements, design choices, and platform questions.

## Use and limitations

The agent should translate a customer's natural-language requirements into the input contract, clarify ambiguous constraints, and use only sources and tools actually available and permitted in its environment. Clutch is a possible discovery source, not a required integration. Social profile links and follower counts are included only if publicly available through a permitted source; missing or inaccessible information must not be fabricated.

The contract does not establish that an agent can execute scripts, install dependencies, access marketplace tools, or deliver generated files. Confirm those capabilities in the platform's official documentation before adding runtime implementation. No credentials, cookies, personal sessions, or customer data are included.

## Validation

The reference files are JSON Schema documents using JSON Schema Draft 2020-12. Validate them with a Draft 2020-12 validator when one is available. The YAML frontmatter at the beginning of `SKILL.md` must be parsed separately by a YAML parser; no YAML parser/runtime dependency is prescribed here.
