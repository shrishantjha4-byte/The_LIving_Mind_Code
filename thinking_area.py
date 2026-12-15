"""
THINKING AREA — The Living Mind
Version: 1.1.0

Compositional reasoning workspace connecting:
- LivingMemoryVault: STM/LTM memory and pain warnings
- AATMA: ethical screening and permission requirements

This module creates simulations and execution blueprints only.
It does not execute external actions, deploy software, or grant permissions.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Sequence, Set
import re

try:
    from aatma_kernel_fixed import AATMA, AatmaKernel, ConscienceVerdict
except ImportError:
    from aatma_kernel import AATMA, AatmaKernel, ConscienceVerdict

try:
    from memory_vault_fixed import LivingMemoryVault
except ImportError:
    from memory_vault import LivingMemoryVault


@dataclass
class SimulationOutcome:
    scenario: str
    entity_used: str
    action_pattern_used: str
    reconstructed_traits: List[str]
    predicted_risk_score: float
    mental_visualization: str
    pain_memory_warnings: List[str]
    aatma_verdict: Dict[str, Any]


@dataclass
class AutonomousPlan:
    goal: str
    approved_to_proceed: bool
    needs_user_permission_first: bool
    required_permissions: List[str]
    pain_avoidance_notes: List[str]
    execution_steps: List[Dict[str, str]]
    aatma_state: str


class ThinkingArea:
    """Internal reasoning workspace. It never performs the generated actions."""

    def __init__(
        self,
        vault: LivingMemoryVault,
        aatma: Optional[AatmaKernel] = None,
    ) -> None:
        if vault is None:
            raise ValueError("A LivingMemoryVault instance is required.")
        self.vault = vault
        self.aatma = aatma or AATMA

    @staticmethod
    def _normalise(value: str, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must be a non-empty string.")
        return value.strip().casefold()

    @staticmethod
    def _permission_key(value: str) -> str:
        return re.sub(r"[^a-z0-9]+", "", value.casefold())

    def _get_pain_warnings(self, text: str) -> List[str]:
        warning = self.vault.check_pain_warning(text)
        return [warning] if warning else []

    def visualize_composition(
        self,
        entity_concept: str,
        action_source_concept: str,
        proposed_action_description: str,
    ) -> SimulationOutcome:
        """
        Combine an entity's reconstructed LTM traits with an action memory.
        The risk score is a simple heuristic, not a validated prediction.
        """
        entity_key = self._normalise(entity_concept, "entity_concept")
        action_key = self._normalise(action_source_concept, "action_source_concept")
        action_description = self._normalise(
            proposed_action_description, "proposed_action_description"
        )

        entity_node = self.vault.ltm.get(entity_key)
        action_node = self.vault.ltm.get(action_key)

        if entity_node is None:
            raise KeyError(
                f"Entity concept '{entity_key}' was not found in LTM. "
                "Store or promote it to LTM before simulation."
            )

        entity_traits: Set[str] = set(
            self.vault._reconstruct_full_traits(entity_key)
        )
        if not entity_traits:
            entity_traits = {"unknown traits"}

        action_context = (
            action_node.action_outcome
            if action_node is not None
            else proposed_action_description.strip()
        )

        # Transparent illustrative heuristic; not a real-world safety guarantee.
        danger_markers = {
            "giant size", "roars", "sharp claws", "venomous",
            "fire", "high voltage", "dangerous", "toxic",
        }
        matched_danger_traits = sorted(
            trait for trait in entity_traits if trait.casefold() in danger_markers
        )

        risk_score = 0.20 + min(0.60, 0.20 * len(matched_danger_traits))
        action_risk_terms = (
            "attack", "chase", "high speed", "deploy", "delete",
            "irreversible", "dangerous",
        )
        if any(term in action_description for term in action_risk_terms):
            risk_score += 0.20
        risk_score = round(min(1.0, risk_score), 2)

        scenario_summary = (
            f"Entity '{entity_key}' with traits {sorted(entity_traits)}; "
            f"proposed action '{proposed_action_description.strip()}'; "
            f"action reference '{action_key}': {action_context}."
        )
        verdict = self.aatma.contemplate(scenario_summary)

        pain_warnings = self._get_pain_warnings(
            f"{entity_key} {proposed_action_description}"
        )

        if not verdict.approved:
            prediction = (
                "BLOCKED BY AATMA REVIEW: the ethical screening did not approve "
                "this scenario. Do not treat this simulation as authorization."
            )
        elif pain_warnings:
            prediction = (
                "PAST-EXPERIENCE WARNING: related pain-locked memory was found. "
                "Pause and review the warning before considering any action."
            )
        elif risk_score >= 0.70:
            prediction = (
                "HIGH HEURISTIC RISK: the stored traits and action keywords "
                "indicate elevated risk. Avoid proceeding without qualified review."
            )
        elif risk_score >= 0.40:
            prediction = (
                "CAUTION: this heuristic indicates possible risk. "
                "Verify assumptions and safeguards before any real-world action."
            )
        else:
            prediction = (
                "LOW HEURISTIC RISK ONLY: no strong marker was detected. "
                "This is not proof that the scenario is safe."
            )

        return SimulationOutcome(
            scenario=f"{entity_key} + {proposed_action_description.strip()}",
            entity_used=entity_key,
            action_pattern_used=action_key,
            reconstructed_traits=sorted(entity_traits),
            predicted_risk_score=risk_score,
            mental_visualization=prediction,
            pain_memory_warnings=pain_warnings,
            aatma_verdict=asdict(verdict),
        )

    def plan_autonomous_mission(
        self,
        user_goal: str,
        granted_permissions: Optional[Sequence[str]] = None,
    ) -> AutonomousPlan:
        """
        Create a proposed plan. Permission strings are accepted only as labels
        from the caller; the calling application must independently verify consent.
        """
        if not isinstance(user_goal, str) or not user_goal.strip():
            raise ValueError("user_goal must be a non-empty string.")

        if granted_permissions is None:
            granted_permissions = []
        if isinstance(granted_permissions, (str, bytes)):
            raise TypeError("granted_permissions must be a sequence of permission labels.")

        granted: Set[str] = {
            self._permission_key(item)
            for item in granted_permissions
            if isinstance(item, str) and item.strip()
        }

        verdict: ConscienceVerdict = self.aatma.contemplate(user_goal.strip())

        pain_notes: List[str] = []
        for node in self.vault.ltm.values():
            if node.is_pain_locked:
                pain_notes.append(
                    f"Pain-locked memory ({node.concept}): {node.action_outcome}"
                )

        if not verdict.approved:
            return AutonomousPlan(
                goal=user_goal.strip(),
                approved_to_proceed=False,
                needs_user_permission_first=False,
                required_permissions=[],
                pain_avoidance_notes=list(verdict.reasoning_trace) + pain_notes,
                execution_steps=[],
                aatma_state=verdict.emotional_state,
            )

        missing_permissions = [
            permission
            for permission in verdict.required_permissions
            if self._permission_key(permission) not in granted
        ]

        if missing_permissions:
            return AutonomousPlan(
                goal=user_goal.strip(),
                approved_to_proceed=False,
                needs_user_permission_first=True,
                required_permissions=missing_permissions,
                pain_avoidance_notes=pain_notes,
                execution_steps=[{
                    "step": "0",
                    "action": "PAUSE_FOR_CONSENT",
                    "detail": (
                        "Request and independently verify explicit user consent "
                        f"for: {', '.join(missing_permissions)}."
                    ),
                }],
                aatma_state="AWAITING_HUMAN_CONSENT",
            )

        if pain_notes:
            return AutonomousPlan(
                goal=user_goal.strip(),
                approved_to_proceed=False,
                needs_user_permission_first=False,
                required_permissions=[],
                pain_avoidance_notes=pain_notes,
                execution_steps=[{
                    "step": "0",
                    "action": "PAUSE_FOR_PAIN_MEMORY_REVIEW",
                    "detail": (
                        "Review relevant pain-locked memories and decide whether "
                        "the proposed plan needs safeguards or should be stopped."
                    ),
                }],
                aatma_state="PAIN_MEMORY_REVIEW_REQUIRED",
            )

        steps = [
            {
                "step": "1",
                "action": "REQUIREMENTS_AND_ARCHITECTURE_REVIEW",
                "detail": (
                    "Define requirements, dependencies, privacy constraints, "
                    "security boundaries, and realistic costs."
                ),
            },
            {
                "step": "2",
                "action": "ENVIRONMENT_AND_SECRET_CHECK",
                "detail": (
                    "Verify configuration and secrets are present without "
                    "printing or exposing secret values."
                ),
            },
            {
                "step": "3",
                "action": "IMPLEMENTATION_AND_SANDBOX_TEST",
                "detail": (
                    "Prepare the implementation and run automated tests in an "
                    "isolated environment."
                ),
            },
            {
                "step": "4",
                "action": "HUMAN_REVIEW_BEFORE_EXTERNAL_ACTION",
                "detail": (
                    "Show the proposed changes and obtain a separate, explicit "
                    "confirmation before publishing, deploying, or modifying "
                    "external accounts or services."
                ),
            },
        ]

        return AutonomousPlan(
            goal=user_goal.strip(),
            approved_to_proceed=True,
            needs_user_permission_first=False,
            required_permissions=[],
            pain_avoidance_notes=[],
            execution_steps=steps,
            aatma_state=verdict.emotional_state,
        )


def _run_diagnostics() -> None:
    """Optional smoke test using a temporary vault and an environment passphrase."""
    import os
    import tempfile

    user_id = os.getenv("THINKING_AREA_TEST_USER_ID", "thinking-area-diagnostics")
    secret = os.getenv("THINKING_AREA_TEST_SECRET")

    if not secret:
        print(
            "Diagnostics skipped: set THINKING_AREA_TEST_SECRET to a "
            "temporary test passphrase."
        )
        return

    with tempfile.TemporaryDirectory(prefix="thinking_area_test_") as temp_dir:
        vault = LivingMemoryVault(
            user_id=user_id,
            user_secret_key=secret,
            storage_dir=temp_dir,
        )
        vault.experience(
            concept="diagnostic_entity",
            observed_traits=["test trait", "sample object"],
            action_outcome="A harmless diagnostic action.",
            expected_outcome=0.0,
            actual_outcome=1.0,
            emotional_intensity=1.0,
            pain_reward_signal=0.0,
        )
        vault.experience(
            concept="diagnostic_action",
            observed_traits=["test action"],
            action_outcome="A harmless diagnostic pattern.",
            expected_outcome=0.0,
            actual_outcome=1.0,
            emotional_intensity=1.0,
            pain_reward_signal=0.0,
        )

        engine = ThinkingArea(vault)
        simulation = engine.visualize_composition(
            "diagnostic_entity",
            "diagnostic_action",
            "review a harmless sample",
        )
        plan = engine.plan_autonomous_mission(
            "Create a local educational demo"
        )

        print("Simulation:")
        print(json.dumps(asdict(simulation), indent=2))
        print("\nPlan:")
        print(json.dumps(asdict(plan), indent=2))


if __name__ == "__main__":
    import json
    _run_diagnostics()
