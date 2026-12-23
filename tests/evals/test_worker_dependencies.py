"""Dependency checks for failed and pending evaluation turns."""

from evals.self_service_contracts import EvalCase
from evals.self_service_worker import _failed_dependencies


def test_explicit_reference_and_pending_clarification_dependencies() -> None:
    case = EvalCase(
        id="next",
        question="Continue",
        persona="Analyst",
        chain_id="chain",
        sequence=2,
        depends_on=["prior"],
        reference_turn_case_id="other",
        expected_behavior="Continue",
    )
    assert _failed_dependencies(case, {"prior"}, {"other"}) == ["prior", "other"]
    # A pending clarification can be answered implicitly.
    assert (
        _failed_dependencies(
            case.model_copy(update={"reference_turn_case_id": None}), set(), {"prior"}
        )
        == []
    )
