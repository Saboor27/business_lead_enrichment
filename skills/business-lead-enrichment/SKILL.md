---
name: business-lead-enrichment
description: Discover agency prospects, enrich publicly available business information, deduplicate results, and assess prospects against explicit customer criteria. Use when a user wants a qualified, structured agency prospect list and is willing to specify a target market or qualification requirements.
---

# Business Lead Enrichment

## Purpose

Help users identify agency prospects, collect available public business information, evaluate prospects against stated criteria, remove duplicate records, and present structured results. Interpret natural-language requirements and clarify material ambiguities before discovery.

This skill defines a workflow and data contract. It does not assert that a particular agent can execute bundled scripts, invoke marketplace tools, install dependencies, or deliver generated files. Use only capabilities actually available and permitted in the current agent environment. Do not invent tool names, APIs, permissions, or integrations.

## Interpret the request

1. Identify the requested agency type or industry and geographic market. A valid normalized request includes at least one of `agency_type` or `industry`, and at least one of `target_country` or `target_location`. Ask for clarification if either target dimension is missing or ambiguous.
2. Capture the desired number of prospects, explicit qualification criteria, required contact fields, required social-profile presence, and preferred output format when provided.
3. Treat company-size criteria as evaluable only when a source supplies relevant company-size evidence. The minimum employee count must not exceed the maximum when both are supplied; enforce this cross-field rule during application-level validation. Do not infer size from appearance, follower counts, or unrelated attributes.
4. Use `references/input_schema.json` for the normalized request. Other fields are optional. `requested_prospects` has no platform-defined maximum in this contract; practical limits depend on available providers and the execution environment and must be disclosed rather than represented as Agensi limits.
5. Clarify criteria that cannot be evaluated as written. Do not broaden the user's target without saying so.

## Workflow

1. **Discovery:** Select an available, permitted discovery provider for the target. A Clutch provider may be used as one option; Clutch is not a permanent or mandatory dependency. Record the provider and source for discovered claims. If no suitable source is available, explain the limitation rather than implying a search occurred.
2. **Enrichment:** Separately inspect available public business sources for requested fields, such as a company website, public business email addresses, and social profile links. Enrichment is optional and should preserve the original discovery data. Never require social account authentication.
3. **Qualification:** Evaluate each explicit criterion and record a reason for each. Overall `qualified` means every explicit criterion was met; `not_qualified` means at least one criterion was not met; `partial` means at least one criterion was met and at least one remains unknown or unchecked, with none not met; `unknown` means no explicit qualification criteria were supplied or none could be evaluated. Missing evidence is unknown, not a pass or failure.
4. **Deduplication:** Consolidate records that refer to the same company using reliable identity evidence, such as a normalized website or source profile URL. Preserve useful source provenance and avoid merging uncertain matches without flagging uncertainty.
5. **Output normalization:** Return records following `references/output_schema.json` where the environment supports structured output. Distinguish `not_found`, `unavailable`, `not_checked`, and `unknown`. Result counts describe unique prospect records actually returned, partitioned by qualification status; they do not mean the requested number was found. Do not claim a file was created or delivered unless the current environment confirms it.

Overall `processing_status` is `completed` when all requested stages finished without material gaps, `partial` when one or more requested stages or records could not be completed, and `failed` when a fatal failure prevented a usable result set. It describes the run, not the qualification of individual prospects.

## Social information and missing data

Include Facebook or Instagram URLs and follower counts only when they are publicly accessible through an available, permitted source. Public availability is not guaranteed. Do not bypass access controls or infer counts from other information. Represent missing, inaccessible, or unchecked values as `null` where appropriate and describe their state in `missing_or_unavailable_fields`. Never fabricate data.

Never request or store social-media passwords, authentication cookies, personal browser profiles, or personal browser sessions. Do not ask customers to provide these materials.

## Current limitations and unverified assumptions

The supported execution location, script invocation, Python runtime, dependency installation, marketplace-tool invocation and permissions, input/output transport, and generated-file delivery depend on the agent platform and are not established by this skill. Verify those capabilities using official platform documentation before relying on them. No Agensi tool integration is included or assumed.

Discovery and enrichment providers may be unavailable, blocked, rate-limited, or structurally changed. Report partial results and explain unavailable fields. This skill does not promise complete market coverage, accurate company-size data, access to social profiles, current follower counts, or fulfilment of the requested prospect count.

## References

- `references/input_schema.json` — normalized request contract.
- `references/output_schema.json` — normalized results and processing metadata.
- `references/architecture.md` — stage boundaries and provider design.
- `references/assumptions.md` — format facts, project decisions, and platform questions.
