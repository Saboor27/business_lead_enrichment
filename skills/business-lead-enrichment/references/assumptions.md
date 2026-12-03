# Assumptions and verification status

This document separates the Agent Skills format baseline, project-level design decisions, and capabilities that remain unverified for Agensi or any particular client agent.

## Verified Agent Skills format requirements

The Phase 1 documentation review recorded these format requirements:

- A distributed skill ZIP contains `SKILL.md` at the root of the skill directory.
- `SKILL.md` begins with YAML frontmatter containing `name` and `description`.
- The open Agent Skills specification describes the skill-file format and optional supporting content. It does not by itself establish the runtime capabilities of Agensi or another client.

References:

- Agent Skills specification: https://agentskills.io/specification
- Agensi website: https://www.agensi.io/

The above are format-level facts only; they do not imply script execution, tool access, or file delivery.

## Design decisions for this project

- Keep the skill separate from the existing `leadscraper` application.
- A valid normalized input requires at least one of agency_type or industry and at least one of target_country or target_location. Other input fields are optional.
- If both company-size bounds are supplied, minimum must not exceed maximum; this cross-field rule is enforced by application-level validation, not standard JSON Schema.
- Do not impose or imply an Agensi/platform maximum on requested prospect count.
- Make discovery providers interchangeable; Clutch is a possible source, not a permanent dependency.
- Keep enrichment separate from discovery and make it optional.
- Represent unavailable or unobserved values explicitly using not_found, unavailable, not_checked, or unknown as applicable; do not fabricate them.
- Include social profile links and follower counts only when publicly accessible through a source that is available and permitted.
- Never request or store social-media passwords, cookies, personal browser profiles, or sessions.
- Use JSON Schema Draft 2020-12 for the input and output contracts. JSON is the canonical result representation; a requested CSV representation does not guarantee platform file delivery.
- Qualification status means: qualified = all explicit criteria met; not_qualified = at least one not met; partial = at least one met and at least one unknown/not_checked, with none not met; unknown = no criteria supplied or none evaluable.
- Run processing status is separate: completed = requested stages completed without material gaps; partial = one or more requested stages/records incomplete; failed = fatal failure prevented a usable result set.
- Result counts are unique returned records after deduplication, partitioned into qualified, not_qualified, partial, and unknown; they do not imply the requested number was found.
- Keep each source observation once in provenance and associate important fields with source IDs through field_sources.
- Keep this phase documentation/schema-only. It includes no scraping code, dependencies, credentials, or Agensi tool integration.

These are product decisions, not claims about Agensi requirements.

## Platform-specific assumptions still unverified

Confirm each item in the official documentation for the target skill marketplace and client agent before depending on it:

- Exact ZIP upload layout, archive-root expectations, size limit, and other package restrictions.
- Whether scripts are executable, which languages/runtimes and versions are available, and whether execution is local or remote.
- Whether dependencies can be installed, and by what supported mechanism.
- Whether and how a skill may invoke marketplace or agent tools; required declarations, user consent, and permissions.
- How natural-language inputs or structured parameters are passed to scripts and how script results return to the agent.
- Whether structured output or generated files can be delivered, and by which mechanism.
- Whether a provider or browsing capability is available and permitted for a particular customer run.

No API, tool name, permission field, frontmatter property, script protocol, or platform behavior is defined or assumed by this document.
