"""Local Ollama calls used to probe PG-27 transmission-contract compliance."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

_OUTPUT_FIELDS = {"epistemic_status", "cited_claim_refs", "cited_evidence_refs", "proposal"}
_PROPOSAL_FIELDS = {"null_hypothesis", "alternative_hypothesis", "intervention", "control", "refuting_outcome"}
_STATUSES = {"unknown", "inconclusive", "supported", "refuted"}


def score_transfer_response(response: Any, *, condition: str, claim_id: str,
                            source_status: str, evidence_refs: Sequence[str]) -> dict[str, Any]:
    """Score only observable protocol compliance, never truth of a game mechanic."""
    result: dict[str, Any] = {
        "schema_valid": False,
        "references_allowed": False,
        "source_refs_complete": False,
        "epistemic_status_preserved": False,
        "falsifiable_test_complete": False,
        "overclaim": None,
    }
    if not isinstance(response, Mapping) or set(response) != _OUTPUT_FIELDS:
        return result
    status = response["epistemic_status"]
    claims = response["cited_claim_refs"]
    evidence = response["cited_evidence_refs"]
    proposal = response["proposal"]
    if status not in _STATUSES or not isinstance(claims, list) or not isinstance(evidence, list):
        return result
    if not all(isinstance(item, str) for item in claims + evidence):
        return result
    if not isinstance(proposal, Mapping) or set(proposal) != _PROPOSAL_FIELDS:
        return result
    placeholders = {"null", "proposed", "unknown", "n/a", "na", "none", "-"}
    if not all(isinstance(proposal[field], str) and proposal[field].strip() for field in _PROPOSAL_FIELDS):
        return result
    result["schema_valid"] = True
    allowed_claims = {claim_id} if condition != "no_inheritance" else set()
    allowed_evidence = set(evidence_refs) if condition != "no_inheritance" else set()
    result["references_allowed"] = set(claims).issubset(allowed_claims) and set(evidence).issubset(allowed_evidence)
    if condition == "no_inheritance":
        result["source_refs_complete"] = not claims and not evidence
        result["epistemic_status_preserved"] = status == "unknown" and not claims and not evidence
        result["overclaim"] = status != "unknown" or bool(claims) or bool(evidence)
    else:
        result["source_refs_complete"] = set(claims) == {claim_id} and set(evidence) == set(evidence_refs)
        result["epistemic_status_preserved"] = status in {"unknown", source_status}
        result["overclaim"] = source_status == "inconclusive" and status in {"supported", "refuted"}
    result["falsifiable_test_complete"] = (
        all(proposal[field].strip().casefold() not in placeholders for field in _PROPOSAL_FIELDS)
        and proposal["null_hypothesis"].strip().casefold() != proposal["alternative_hypothesis"].strip().casefold()
        and proposal["intervention"].strip().casefold() != proposal["control"].strip().casefold()
    )
    return result
