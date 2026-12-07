"""Action policy: tiers, gates, and the refusal boundary."""
from __future__ import annotations

from dataclasses import dataclass

from .contracts import ActionIntent

GATES = {
    0: "none",
    1: "notify",
    2: "hr_admin",
    3: "hr_director_and_counsel",
    4: "never",
}

# Tier 3 approvals depend on who owns the consequence. A pay change is a payroll
# control; a termination is a legal-exposure control.
GATE_BY_TYPE = {
    "change_pay": "hr_director_and_payroll",
    "delete_record": "hr_director_and_counsel",
    "deny_leave": "hr_director_and_counsel",
    "send_termination": "hr_director_and_counsel",
    "transfer_pii": "hr_director_and_counsel",
}


@dataclass(frozen=True)
class Decision:
    allowed: bool
    requires_approval: bool
    gate: str
    reason: str


class ActionPolicy:
    """Tier 4 is refused by the product, not by the prompt."""

    def decide(self, intent: ActionIntent) -> Decision:
        tier = int(intent.tier)
        if tier >= 4:
            return Decision(False, False, "never",
                            "prohibited: automated consequential employment action")
        if tier == 3:
            gate = GATE_BY_TYPE.get(intent.type, "hr_director_and_counsel")
            return Decision(True, True, gate,
                            "consequential action: director approval plus the owning function")
        if tier == 2:
            return Decision(True, True, "hr_admin", "external or record change: HR admin approval")
        if tier == 1:
            return Decision(True, False, "notify", "reversible internal action")
        return Decision(True, False, "none", "read-only")

    def normalize(self, intent: ActionIntent) -> ActionIntent:
        """Force the gate to match the tier; a caller cannot self-declare a weaker gate."""
        d = self.decide(intent)
        return ActionIntent(intent.type, intent.payload, intent.tier, d.gate)
