
"""Core data models for Business Lead Enrichment."""

from dataclasses import dataclass, field
from typing import Any, Literal


QualificationStatus = Literal[
    "qualified",
    "not_qualified",
    "partial",
    "unknown",
]

ProcessingStatus = Literal[
    "completed",
    "partial",
    "failed",
]

FieldStatus = Literal[
    "not_found",
    "unavailable",
    "not_checked",
    "unknown",
]


@dataclass
class ValidationIssue:
    """A single input validation problem."""

    path: str
    message: str
    code: str


@dataclass
class ValidationResult:
    """Result of validating a prospect research request."""

    valid: bool
    issues: list[ValidationIssue] = field(default_factory=list)


@dataclass
class Provenance:
    """Records where a piece of business information came from."""

    id: str
    provider: str
    source_url: str | None = None
    observed_at: str | None = None
    note: str | None = None


@dataclass
class FieldValue:
    """A business field and its evidence status.

    A None status means a value was successfully obtained.
    Availability statuses describe fields without usable values.
    """

    value: Any = None
    status: FieldStatus | None = None
    source_ids: list[str] = field(default_factory=list)
    
QualificationReasonStatus = Literal[
    "met",
    "not_met",
    "unknown",
    "not_checked",
]

@dataclass
class QualificationReason:
    """Explanation of the result of one qualification criterion."""

    criterion: str
    status: QualificationReasonStatus
    explanation: str


@dataclass
class BusinessRecord:
    """A normalized business prospect record."""

    company_name: str
    qualification_status: QualificationStatus = "unknown"
    processing_status: ProcessingStatus = "completed"
    fields: dict[str, FieldValue] = field(default_factory=dict)
    provenance: list[Provenance] = field(default_factory=list)
    field_sources: dict[str, list[str]] = field(default_factory=dict)
    qualification_reasons: list[QualificationReason] = field(
        default_factory=list
    )


@dataclass
class ProcessingCounts:
    """Summary counts for processed business records."""

    returned: int = 0
    qualified: int = 0
    not_qualified: int = 0
    partial: int = 0
    unknown: int = 0


@dataclass
class WorkflowResult:
    """Complete result of a prospect research workflow."""

    processing_status: ProcessingStatus
    counts: ProcessingCounts
    records: list[BusinessRecord] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


@dataclass
class DiscoveryResult:
    """Result returned by a business discovery provider."""

    records: list[BusinessRecord] = field(default_factory=list)
    processing_status: ProcessingStatus = "completed"
    errors: list[str] = field(default_factory=list)
