# Architecture and stage boundaries

The skill separates request interpretation, discovery, enrichment, qualification, deduplication, and output normalization. These are workflow boundaries and data contracts, not claims about available runtime tools or integrations.

## 1. Request interpretation

Translate the customer's natural-language request into the optional fields in `input_schema.json`. Clarify the intended agency type, industry, geography, record limit, and criteria when ambiguous. Preserve user intent; do not silently invent target values, defaults, data, or source capabilities.

## 2. Discovery providers

A discovery provider produces candidate agency records with source/provenance. Providers should conform to a common conceptual result: company identity, location, website/profile links when known, and provenance. Clutch is one possible provider, not a required or permanent dependency. Other providers may be selected only when actually available and permitted in the execution environment. No Agensi API or tool interface is defined here.

## 3. Website enrichment

An optional stage enriches discovered candidates from publicly accessible business sources. Keep discovery output intact and add observations with provenance. Public emails and social links are not guaranteed. Facebook/Instagram follower counts are included only when available from a public, permitted source. Authentication, cookies, or personal browser sessions are not part of this design.

## 4. Qualification

Evaluate explicit customer criteria against recorded evidence. Company-size criteria are unknown if no suitable size data is supplied. Required contact or social fields can be met only when observed; unavailable evidence remains unknown rather than being silently counted as absent or present. Record a reason for each evaluated criterion.

## 5. Deduplication

Deduplicate records across provider pages or stages using reliable identity evidence, preferably normalized website or source profile URL, with company name/location as supporting attributes. Do not merge ambiguous matches silently. Retain all useful provenance for consolidated records.

## 6. Output normalization

Normalize results to `output_schema.json`, including field availability, qualification reasons, provenance, processing status, and counts. JSON is the canonical contract. CSV is a requested representation option, not a promise that the current platform can create or deliver a file. Output transport and generated-file delivery must be confirmed from platform documentation.

## Provider interchange

Keep provider choice outside qualification rules. Discovery may use an available agent-platform capability or a separately implemented local provider; enrichment may be independently enabled or omitted. The concrete invocation, execution location, and data exchange are platform-specific and intentionally unspecified until verified.
