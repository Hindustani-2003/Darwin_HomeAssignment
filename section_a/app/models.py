from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

DOC_TYPES = ("id_card", "address_proof", "salary_slip", "other")

@dataclass
class CaseContext:
    case_id: str
    request_text: str
    as_of: str
    notes: dict[str, Any] = field(default_factory=dict)
    citations: list[str] = field(default_factory=list)

    def message(self, from_: str, to: str, goal: str, inputs: dict[str, Any]) -> dict[str, Any]:
        """Required inter-agent JSON envelope, also retained as shared notes."""
        msg = {"from": from_, "to": to, "goal": goal, "inputs": inputs}
        self.notes.setdefault("messages", []).append(msg)
        return msg
