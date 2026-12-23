"""Shared narrative, completion, and response-package reconciliation."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from src.models.analysis import (
    AnalysisContext,
    AnalysisVerification,
    ResponseType,
)
from src.models.artifacts import (
    AnalysisPlan,
    EvidenceEvaluation,
    QueryArtifact,
    ResponsePackage,
)

from .completion import evaluate_completion
from .narrative import validate_and_reconcile_narrative


@dataclass(frozen=True, slots=True)
class VerificationFinalization:
    package: ResponsePackage
    verification: AnalysisVerification
    completion_status: str
    response_type: ResponseType


def reconcile_response_package(
    *,
    package: ResponsePackage,
    verification: AnalysisVerification,
    analysis_context: AnalysisContext | dict[str, Any] | None,
    requirements: Sequence[Any] | None,
    plan: AnalysisPlan | None,
    artifacts: Sequence[QueryArtifact],
    evaluation: EvidenceEvaluation | None,
    selected_fact_refs: Sequence[str] | None,
    llm_next_checks: Sequence[str] | None,
    terminal_error_status: str | None,
    budget_stopped_reason: str | None,
    finalize_next_checks: bool,
    validate_narrative: bool,
) -> VerificationFinalization:
    if validate_narrative:
        package, verification = validate_and_reconcile_narrative(
            package,
            verification,
            analysis_context,
            selected_fact_refs=selected_fact_refs,
            llm_next_checks=llm_next_checks,
            artifacts=artifacts,
        )
    completion_status, response_type, verification = evaluate_completion(
        analysis_context=analysis_context,
        requirements=requirements,
        verification=verification,
        plan=plan,
        artifacts=artifacts,
        evaluation=evaluation,
        terminal_error_status=terminal_error_status,
        budget_stopped_reason=budget_stopped_reason,
        finalize_next_checks=finalize_next_checks,
    )
    return VerificationFinalization(
        package=package,
        verification=verification,
        completion_status=completion_status,
        response_type=response_type,
    )
