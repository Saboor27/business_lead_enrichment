# Architecture and stage boundaries

The skill separates request interpretation, discovery, enrichment, qualification, deduplication, and output normalization. These are workflow boundaries and data contracts, not claims about available runtime tools or integrations.

## 1. Request interpretation

Translate the customer's natural-language request into `input_schema.json`. A valid request identifies at least one of agency type or industry and at least one of target country or location. Other fields are optional. If both employee-size bounds are supplied, minimum must not exceed maximum; application-level validation enforces this cross-field rule. No platform-level prospect-count limit is assumed.

## 2. Discovery providers

A discovery provider produces candidate agency records with source/provenance. Providers should conform to a common conceptual result: non-empty company name, location and website/profile links when known, and source provenance. Clutch is one possible provider, not a required or permanent dependency. Other providers may be selected only when actually available and permitted in the execution environment. No Agensi API or tool interface is defined here.

## 3. Website enrichment

An optional stage enriches discovered candidates from publicly accessible business sources. Keep discovery output intact and add observations with provenance. Public emails and social links are not guaranteed. Facebook/Instagram follower counts are included only when available from a public, permitted source. Authentication, cookies, or personal browser sessions are not part of this design. Missing field state is recorded as `not_found`, `unavailable`, `not_checked`, or `unknown`.

## 4. Qualification

Evaluate explicit customer criteria against recorded evidence and provide a reason per criterion. Overall `qualified` means all explicit criteria are met; `not_qualified` means at least one criterion is not met; `partial` means at least one is met and at least one is unknown or not checked, with none not met; `unknown` means no criteria were supplied or none could be evaluated. Missing evidence never counts as a pass or failure.

## 5. Deduplication

Deduplicate records across provider pages or stages using reliable identity evidence, preferably normalized website or source profile URL, with company name/location as supporting attributes. Do not merge ambiguous matches silently. Retain all useful provenance for consolidated records.

## 6. Output normalization

Normalize results to `output_schema.json`. Keep each source observation once in `provenance` and map important fields to source identifiers through `field_sources`. Result counts are unique records actually returned after deduplication, partitioned by qualification status; these counts do not indicate that the requested prospect count was met. Run processing status is independent: `completed` means requested stages completed without material gaps, `partial` means some requested work was unavailable or incomplete, and `failed` means a fatal failure prevented a usable result set. JSON is the canonical contract. CSV is a requested representation option, not a promise that the current platform can create or deliver a file.

## Provider interchange

Keep provider choice outside qualification rules. Discovery may use an available agent-platform capability or a separately implemented local provider; enrichment may be independently enabled or omitted. The concrete invocation, execution location, and data exchange are platform-specific and intentionally unspecified until verified.
