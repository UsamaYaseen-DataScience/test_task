from __future__ import annotations

from collections import defaultdict
from typing import Any, DefaultDict, Dict, List

from .base import Tool


_GOVERNANCE_STORE: DefaultDict[str, List[str]] = defaultdict(list)


class GovernanceNoteTool(Tool):
    """
    Append governance notes to an in-memory store keyed by proposal_id.
    """

    name = "governance_note"
    description = "Append a short governance note to a proposal."
    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "proposal_id": {
                "type": "string",
                "description": "Identifier of the governance proposal.",
            },
            "note": {
                "type": "string",
                "description": "Governance note to append.",
            },
        },
        "required": ["proposal_id", "note"],
    }

    async def run(self, **kwargs: Any) -> Dict[str, Any]:
        proposal_id = kwargs.get("proposal_id")
        note = kwargs.get("note")

        if not isinstance(proposal_id, str) or not proposal_id.strip():
            raise ValueError("`proposal_id` must be a non-empty string.")
        if not isinstance(note, str) or not note.strip():
            raise ValueError("`note` must be a non-empty string.")

        _GOVERNANCE_STORE[proposal_id].append(note)
        return {"proposal_id": proposal_id, "note": note, "count": len(_GOVERNANCE_STORE[proposal_id])}


def list_governance_notes(proposal_id: str) -> List[str]:
    """
    Helper for the API layer to fetch notes for a proposal.
    """
    return list(_GOVERNANCE_STORE.get(proposal_id, []))


