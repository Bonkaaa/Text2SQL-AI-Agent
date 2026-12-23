"""Compatibility facade for deterministic analytics verification."""

from src.agents.analytics.verification_core.common import PreExecutionVerificationResult
from src.agents.analytics.verification_core.completion import evaluate_completion
from src.agents.analytics.verification_core.narrative import (
    validate_and_reconcile_narrative,
)
from src.agents.analytics.verification_core.post_execution import (
    select_verified_fact,
    verify_post_execution,
    verify_post_execution_sync,
)
from src.agents.analytics.verification_core.pre_execution import (
    verify_sql_pre_execution,
)

__all__ = [
    "PreExecutionVerificationResult",
    "evaluate_completion",
    "select_verified_fact",
    "validate_and_reconcile_narrative",
    "verify_post_execution",
    "verify_post_execution_sync",
    "verify_sql_pre_execution",
]
