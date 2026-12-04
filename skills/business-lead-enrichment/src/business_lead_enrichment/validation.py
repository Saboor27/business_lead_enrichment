
"""Input validation for Business Lead Enrichment requests."""

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from .models import ValidationIssue, ValidationResult


DEFAULT_SCHEMA_PATH = (
    Path(__file__).resolve().parents[2]
    / "references"
    / "input_schema.json"
)


def load_input_schema(
    schema_path: str | Path | None = None,
) -> dict[str, Any]:
    """Load and validate the input JSON Schema."""

    path = Path(schema_path) if schema_path else DEFAULT_SCHEMA_PATH

    try:
        with path.open("r", encoding="utf-8") as file:
            schema = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(
            f"Could not load input schema from {path}: {exc}"
        ) from exc

    Draft202012Validator.check_schema(schema)
    return schema


def _format_error_path(error: Any) -> str:
    """Convert a JSON Schema error path into a readable path."""

    path = "$"

    for part in error.absolute_path:
        if isinstance(part, int):
            path += f"[{part}]"
        else:
            path += f".{part}"

    return path


def validate_request(
    request: Any,
    schema_path: str | Path | None = None,
) -> ValidationResult:
    """Validate a request against the input schema and business rules."""

    schema = load_input_schema(schema_path)
    validator = Draft202012Validator(schema)

    issues: list[ValidationIssue] = []

    for error in validator.iter_errors(request):
        issues.append(
            ValidationIssue(
                path=_format_error_path(error),
                message=error.message,
                code=str(error.validator or "schema_validation"),
            )
        )

    # Application-level cross-field validation.
    if isinstance(request, dict):
        qualification = request.get("qualification")

        if isinstance(qualification, dict):
            minimum = qualification.get(
                "minimum_company_size_employees"
            )
            maximum = qualification.get(
                "maximum_company_size_employees"
            )

            valid_minimum = (
                isinstance(minimum, int)
                and not isinstance(minimum, bool)
            )
            valid_maximum = (
                isinstance(maximum, int)
                and not isinstance(maximum, bool)
            )

            if (
                valid_minimum
                and valid_maximum
                and minimum > maximum
            ):
                issues.append(
                    ValidationIssue(
                        path="$.qualification.minimum_company_size_employees",
                        message=(
                            "Minimum company size cannot exceed "
                            "maximum company size."
                        ),
                        code="employee_range",
                    )
                )

    issues.sort(key=lambda issue: (issue.path, issue.code))

    return ValidationResult(
        valid=len(issues) == 0,
        issues=issues,
    )
