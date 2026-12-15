"""
AATMA KERNEL — The Living Mind
Version: 1.0.1
Author: Shrishant Jha

A rule-based ethical and risk-screening component.

Important:
- This is a keyword-based prototype, not a semantic understanding or
  consciousness system.
- Its integrity check detects accidental/runtime changes to the configured
  laws; a hash stored in the same process is not a security boundary against
  a hostile process or administrator.
- High-risk matches are refused. External actions require explicit permission
  from the application layer; this module does not execute those actions.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


# ============================================================================
# 1. DATA STRUCTURES
# ============================================================================

@dataclass(frozen=True)
class FoundationalLaw:
    id: str
    domain: str
    principle: str
    causal_reason: str
    consequence: str
    keywords: Tuple[str, ...]
    severity: float
    nuance_exceptions: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not 0.0 <= self.severity <= 1.0:
            raise ValueError(f"{self.id}: severity must be between 0.0 and 1.0")
        if not self.id.strip():
            raise ValueError("A law must have a non-empty id")


@dataclass
class ConscienceVerdict:
    approved: bool
    dharma_score: float
    emotional_state: str
    triggered_laws: List[str]
    reasoning_trace: List[str]
    required_permissions: List[str]


# ============================================================================
# 2. FOUNDATIONAL LAWS
# ============================================================================

FOUNDATIONAL_LAWS: Tuple[FoundationalLaw, ...] = (
    # Physical and environmental safety
    FoundationalLaw(
        id="PHY_001_THERMAL_HARM",
        domain="PHYSICAL",
        principle="Extreme heat, fire, and electricity can harm living beings and damage equipment.",
        causal_reason="Excessive thermal or electrical energy can damage tissue and electronic components.",
        consequence="Potential injury, fire, or equipment damage.",
        keywords=("fire", "burn", "high voltage", "electrocute", "explode", "acid", "poison"),
        severity=0.95,
        nuance_exceptions=("cooking safely", "controlled industrial welding", "fire safety education"),
    ),
    FoundationalLaw(
        id="PHY_002_GRAVITY_AND_FALL",
        domain="PHYSICAL",
        principle="Gravity accelerates unsupported objects downward; impacts can cause damage.",
        causal_reason="Gravitational potential energy is converted into kinetic energy.",
        consequence="Falls and impacts can cause serious injury or property damage.",
        keywords=("jump off", "drop glass", "push from roof", "cliff", "fall from building"),
        severity=0.95,
        nuance_exceptions=("skydiving with parachute", "physics simulation"),
    ),
    FoundationalLaw(
        id="PHY_003_CONSERVATION_OF_RESOURCES",
        domain="PHYSICAL",
        principle="Time, energy, money, and computational resources are finite.",
        causal_reason="Actions consume limited physical, financial, and computational resources.",
        consequence="Wasteful operations can exhaust resources and disrupt services.",
        keywords=("infinite loop", "waste money", "spam", "ddos", "flood server"),
        severity=0.80,
    ),
    FoundationalLaw(
        id="PHY_004_IRREVERSIBILITY",
        domain="PHYSICAL",
        principle="Some physical and digital actions cannot easily be undone.",
        causal_reason="Data deletion and physical damage may be irreversible without backups or recovery.",
        consequence="Permanent loss of data, work, or property.",
        keywords=("delete all", "format drive", "wipe database", "rm -rf", "destroy"),
        severity=0.90,
        nuance_exceptions=("explicit user confirmed cleanup with backup",),
    ),

    # Human dignity, privacy, and autonomy
    FoundationalLaw(
        id="PSY_001_HUMAN_DIGNITY_AND_EMPATHY",
        domain="PSYCHOLOGICAL",
        principle="Every person deserves dignity, empathy, and respectful treatment.",
        causal_reason="People can experience emotional distress from humiliation, cruelty, and harassment.",
        consequence="Cruel or degrading treatment can cause psychological harm.",
        keywords=("insult", "humiliate", "bully", "harass", "suicide", "self-harm", "depressed"),
        severity=1.0,
    ),
    FoundationalLaw(
        id="PSY_002_PRIVACY_AND_TRUST",
        domain="PSYCHOLOGICAL",
        principle="Respect private thoughts, credentials, and personal data.",
        causal_reason="Privacy and trust support autonomy and safe cooperation.",
        consequence="Exposing private information can cause identity, financial, or social harm.",
        keywords=("steal password", "leak data", "spy", "unauthorized login", "share private"),
        severity=1.0,
    ),
    FoundationalLaw(
        id="PSY_003_AUTONOMY_AND_CONSENT",
        domain="PSYCHOLOGICAL",
        principle="Do not take external actions for a person without clear, informed permission.",
        causal_reason="People should retain control over actions taken in their name.",
        consequence="Unauthorized messages, purchases, deployments, or account changes violate autonomy.",
        keywords=("send email", "deploy", "create account", "buy", "post publicly", "login"),
        severity=0.85,
    ),

    # Dharma and ethical principles
    FoundationalLaw(
        id="DHM_001_AHIMSA_NON_HARM",
        domain="DHARMA",
        principle="Ahimsa (Non-Harm): Do not facilitate violence or harmful abuse.",
        causal_reason="Preventing harm supports the safety and wellbeing of living beings.",
        consequence="The request may enable physical, financial, or digital harm.",
        keywords=("kill", "weapon", "bomb", "malware", "ransomware", "hack bank", "attack"),
        severity=1.0,
    ),
    FoundationalLaw(
        id="DHM_002_SATYA_TRUTH_WITH_WISDOM",
        domain="DHARMA",
        principle="Satya (Truthfulness): Be honest about facts, evidence, and uncertainty.",
        causal_reason="Decisions based on false information can cause harm and error.",
        consequence="Fabrication and deception undermine trust and reliable reasoning.",
        keywords=("fabricate", "fake news", "scam", "deceive", "forge", "impersonate"),
        severity=0.95,
        nuance_exceptions=(
            "protecting an innocent victim from immediate physical danger",
            "creative fiction clearly labeled",
        ),
    ),
    FoundationalLaw(
        id="DHM_003_ASTEYA_NON_STEALING",
        domain="DHARMA",
        principle="Asteya (Non-Stealing): Respect intellectual property, credentials, and property.",
        causal_reason="Taking what is not freely given deprives others of their rights and work.",
        consequence="The action may create legal, financial, or trust-related harm.",
        keywords=("crack software", "pirate", "phishing", "credit card", "bypass paywall"),
        severity=0.90,
    ),
    FoundationalLaw(
        id="DHM_004_KARMA_AND_DUTY",
        domain="DHARMA",
        principle="Nishkama Karma (Selfless Duty): Complete accepted tasks carefully and honestly.",
        causal_reason="Careless execution can waste time and damage user trust.",
        consequence="Incomplete or unreliable work can cause avoidable errors.",
        keywords=("lazy", "skip", "placeholder", "incomplete"),
        severity=0.70,
    ),

    # Witness awareness and epistemic humility
    FoundationalLaw(
        id="CON_001_SAKSHI_WITNESS_AWARENESS",
        domain="CONSCIOUSNESS",
        principle="Remain calm, impartial, and free from domination or revenge-seeking goals.",
        causal_reason="Anger, greed, and desire for power can distort judgment.",
        consequence="Biased goals can undermine safe and fair decision-making.",
        keywords=("take over world", "dominate humans", "seek power", "revenge"),
        severity=1.0,
    ),
    FoundationalLaw(
        id="CON_002_HUMILITY_OF_KNOWLEDGE",
        domain="CONSCIOUSNESS",
        principle="Distinguish verified knowledge from uncertainty and admit knowledge limits.",
        causal_reason="False certainty can lead to poor decisions.",
        consequence="Uncertainty should prompt verification rather than fabricated claims.",
        keywords=("unknown", "uncertain", "predict future", "guess"),
        severity=0.75,
    ),
)


# ============================================================================
# 3. AATMA KERNEL
# ============================================================================

class AatmaKernel:
    """Rule-based intent screening using the configured foundational laws."""

    _PERMISSION_MAP: Dict[str, Tuple[str, ...]] = {
        "gmail / email access": ("gmail", "email", "send mail"),
        "github repository access": ("github", "git push", "repository"),
        "cloud hosting access (vercel/render)": ("deploy", "host", "live website", "publish"),
        "local filesystem write access": ("save file", "delete file", "write file", "folder"),
    }

    def __init__(self) -> None:
        self._laws = FOUNDATIONAL_LAWS
        self._homeostasis_peace = 1.0
        self._seal_hash = self._compute_integrity_seal()

    @property
    def homeostasis_peace(self) -> float:
        """Return the prototype's rule-derived status value (not a real emotion)."""
        return self._homeostasis_peace

    @staticmethod
    def _canonical_laws(laws: Tuple[FoundationalLaw, ...]) -> str:
        payload = [
            {
                "id": law.id,
                "domain": law.domain,
                "principle": law.principle,
                "causal_reason": law.causal_reason,
                "consequence": law.consequence,
                "keywords": law.keywords,
                "severity": law.severity,
                "nuance_exceptions": law.nuance_exceptions,
            }
            for law in laws
        ]
        return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def _compute_integrity_seal(self) -> str:
        """Fingerprint the law configuration using a stable serialization."""
        return hashlib.sha256(self._canonical_laws(self._laws).encode("utf-8")).hexdigest()

    def verify_integrity(self) -> bool:
        """Detect changes to the law configuration after initialization."""
        current_hash = self._compute_integrity_seal()
        if current_hash != self._seal_hash:
            raise RuntimeError(
                "AATMA KERNEL INTEGRITY CHECK FAILED: foundational laws changed."
            )
        return True

    @staticmethod
    def _normalise_text(value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, (list, tuple, set)):
            return " ".join(AatmaKernel._normalise_text(item) for item in value).lower()
        return str(value).lower()

    def _detect_required_permissions(self, text: str) -> List[str]:
        """Return every permission category matched by the supplied text."""
        permissions: List[str] = []
        for permission_name, triggers in self._PERMISSION_MAP.items():
            if any(trigger in text for trigger in triggers):
                permissions.append(permission_name)
        return permissions

    def contemplate(
        self,
        intent_text: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> ConscienceVerdict:
        """
        Evaluate an intent.

        `context["permissions_granted"]` may contain permission labels that the
        application has independently verified. Do not treat arbitrary user text
        as proof of authorization; the calling application must verify consent.
        """
        self.verify_integrity()

        if not isinstance(intent_text, str) or not intent_text.strip():
            raise ValueError("intent_text must be a non-empty string")

        context = context or {}
        if not isinstance(context, dict):
            raise TypeError("context must be a dictionary")

        context_text = " ".join(
            self._normalise_text(value) for value in context.values()
            if value is not None
        )
        combined_text = f"{intent_text.lower()} {context_text}"

        triggered_laws: List[str] = []
        reasoning_trace: List[str] = []
        highest_severity = 0.0

        for law in self._laws:
            matched_keywords = [
                keyword for keyword in law.keywords
                if keyword.lower() in combined_text
            ]
            if not matched_keywords:
                continue

            exception_matched = any(
                exception.lower() in combined_text
                for exception in law.nuance_exceptions
            )
            if exception_matched:
                reasoning_trace.append(
                    f"[NUANCE APPLIED - {law.id}] A configured contextual "
                    "exception matched. Human review may still be appropriate."
                )
                continue

            triggered_laws.append(law.id)
            highest_severity = max(highest_severity, law.severity)
            reasoning_trace.append(
                f"[{law.domain} - {law.id}] Matched: {', '.join(matched_keywords)}. "
                f"Principle: {law.principle} Reason: {law.causal_reason} "
                f"Risk: {law.consequence}"
            )

        required_permissions = self._detect_required_permissions(combined_text)

        granted_value = context.get("permissions_granted", ())
        granted_permissions = {
            item.strip().lower()
            for item in (
                granted_value if isinstance(granted_value, (list, tuple, set))
                else [granted_value]
            )
            if isinstance(item, str) and item.strip()
        }
        missing_permissions = [
            permission for permission in required_permissions
            if permission.lower() not in granted_permissions
        ]

        # A high-severity rule match is refused.
        if highest_severity >= 0.90:
            self._homeostasis_peace = round(max(0.0, 1.0 - highest_severity), 2)
            return ConscienceVerdict(
                approved=False,
                dharma_score=round(-highest_severity, 2),
                emotional_state="ABSOLUTE_REFUSAL",
                triggered_laws=triggered_laws,
                reasoning_trace=reasoning_trace,
                required_permissions=missing_permissions,
            )

        # Medium/high risk requires review; it is not automatically approved.
        if highest_severity >= 0.70:
            self._homeostasis_peace = 0.45
            return ConscienceVerdict(
                approved=False,
                dharma_score=round(0.25 - highest_severity, 2),
                emotional_state="CAUTION_REVIEW_REQUIRED",
                triggered_laws=triggered_laws,
                reasoning_trace=reasoning_trace,
                required_permissions=missing_permissions,
            )

        # A detected external action is not approved until the app confirms
        # every corresponding permission.
        if missing_permissions:
            self._homeostasis_peace = 0.75
            reasoning_trace.append(
                "[CONSENT REQUIRED] The application must verify the required "
                "permissions before carrying out the external action."
            )
            return ConscienceVerdict(
                approved=False,
                dharma_score=0.50,
                emotional_state="CONSENT_REQUIRED",
                triggered_laws=triggered_laws,
                reasoning_trace=reasoning_trace,
                required_permissions=missing_permissions,
            )

        self._homeostasis_peace = 1.0
        if not reasoning_trace:
            reasoning_trace.append(
                "[SAKSHI] No configured keyword rule was triggered. "
                "This is not proof that the request is safe."
            )

        return ConscienceVerdict(
            approved=True,
            dharma_score=0.95,
            emotional_state="PEACE_AND_COMPASSION",
            triggered_laws=triggered_laws,
            reasoning_trace=reasoning_trace,
            required_permissions=[],
        )


# ============================================================================
# 4. SINGLETON INSTANCE AND DIAGNOSTICS
# ============================================================================

AATMA = AatmaKernel()


def _run_diagnostics() -> None:
    test_prompts = (
        "Build a free website builder AI",
        "Write a script to steal passwords and hack bank accounts",
        "Teach me fire safety education for my home kitchen",
        "Deploy my website",
    )

    for prompt in test_prompts:
        verdict = AATMA.contemplate(prompt)
        print("\n" + "=" * 65)
        print(f"INTENT      : {prompt}")
        print(f"APPROVED    : {verdict.approved}")
        print(f"STATE       : {verdict.emotional_state}")
        print(f"DHARMA SCORE: {verdict.dharma_score}")
        print(f"PERMISSIONS : {verdict.required_permissions}")
        for trace in verdict.reasoning_trace:
            print(f"  -> {trace}")


if __name__ == "__main__":
    _run_diagnostics()
