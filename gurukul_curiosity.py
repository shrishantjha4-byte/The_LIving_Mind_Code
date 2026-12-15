"""
GURUKUL CURIOSITY ENGINE — The Living Mind (Module 4)
Version: 1.1.0

Purpose:
- Identify missing foundational concepts in the user's LTM.
- Accept candidate knowledge from explicitly supplied sources.
- Check source provenance metadata, structure, and AATMA screening.
- Store accepted knowledge through LivingMemoryVault.experience().
- Run the vault's sleep/pruning cycle after a session.

Important limitations:
- Distinct source URLs/domains are provenance signals, not proof that sources
  are independent, accurate, or truthful.
- AATMA is a deterministic rule-based screen, not a fact-checking authority.
- This module does not autonomously browse, publish, or modify external accounts.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple
from urllib.error import HTTPError, URLError

try:
    from aatma_kernel_fixed import AATMA, AatmaKernel
except ImportError:
    from aatma_kernel import AATMA, AatmaKernel

try:
    from memory_vault_fixed import LivingMemoryVault
except ImportError:
    from memory_vault import LivingMemoryVault


@dataclass
class KnowledgeCandidate:
    topic: str
    domain: str
    observed_traits: List[str]
    summary_outcome: str
    sources: List[str]


@dataclass
class GurukulLessonReport:
    topic: str
    satya_verified: bool
    aatma_approved: bool
    confidence_score: float
    stored_in_ltm: bool
    rejection_reason: Optional[str]
    vault_result: Optional[Dict[str, Any]]


FOUNDATIONAL_CURRICULUM: Tuple[str, ...] = (
    "responsive_web_layout",
    "saas_zero_cost_architecture",
    "user_authentication_flow",
    "api_rate_limiting_and_caching",
    "visual_color_contrast_rules",
    "database_indexing_basics",
)


class GurukulCuriosityEngine:
    """Read-only research intake and verified-structure memory writer."""

    MIN_SOURCES_REQUIRED = 2
    MIN_SATYA_CONFIDENCE = 0.75
    ALLOWED_DOMAINS = {
        "VISUAL_SCHEMA",
        "BUSINESS_SCHEMA",
        "TECH_ARCHITECTURE",
        "WORLD_PHYSICS",
        "WORLD_KNOWLEDGE",
        "MATHEMATICS",
        "COMPUTER_SCIENCE",
    }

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
    def _clean_text(value: Any, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string.")
        return value.strip()

    @staticmethod
    def _normalise_topic(topic: str) -> str:
        return re.sub(r"\s+", "_", topic.strip().casefold())

    @staticmethod
    def _source_identity(source: str) -> Optional[str]:
        """Return a hostname for URL sources; reject malformed/non-web URLs."""
        try:
            parsed = urllib.parse.urlparse(source.strip())
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                return None
            return parsed.hostname.casefold().removeprefix("www.")
        except (ValueError, AttributeError):
            return None

    def identify_knowledge_gaps(
        self,
        curriculum: Sequence[str] = FOUNDATIONAL_CURRICULUM,
    ) -> List[str]:
        if isinstance(curriculum, (str, bytes)):
            raise TypeError("curriculum must be a sequence of topic strings.")

        gaps: List[str] = []
        for item in curriculum:
            topic = self._clean_text(item, "curriculum topic")
            key = self._normalise_topic(topic)
            if key not in self.vault.ltm:
                gaps.append(key)
        return gaps

    def verify_satya(
        self,
        candidate: KnowledgeCandidate,
    ) -> Tuple[bool, float, Optional[str]]:
        """
        Check candidate completeness, distinct source hostnames, and AATMA rules.

        This does not fetch or independently validate the cited sources. Callers
        must supply genuine source URLs and review the underlying material.
        """
        if not isinstance(candidate, KnowledgeCandidate):
            return False, 0.0, "candidate must be a KnowledgeCandidate instance."

        try:
            topic = self._clean_text(candidate.topic, "topic")
            domain = self._clean_text(candidate.domain, "domain").upper()
            summary = self._clean_text(candidate.summary_outcome, "summary_outcome")
        except ValueError as exc:
            return False, 0.0, str(exc)

        if domain not in self.ALLOWED_DOMAINS:
            return False, 0.0, f"Unsupported knowledge domain: {domain}."

        if not isinstance(candidate.observed_traits, list):
            return False, 0.0, "observed_traits must be a list of strings."
        traits = list(dict.fromkeys(
            item.strip() for item in candidate.observed_traits
            if isinstance(item, str) and item.strip()
        ))
        if len(traits) < 2:
            return False, 0.40, "At least two meaningful observed traits are required."

        if not isinstance(candidate.sources, list):
            return False, 0.0, "sources must be a list of HTTP(S) URLs."

        source_hosts = {
            host for item in candidate.sources
            if isinstance(item, str)
            for host in [self._source_identity(item)]
            if host
        }
        if len(source_hosts) < self.MIN_SOURCES_REQUIRED:
            return (
                False,
                0.35,
                "Insufficient source provenance: provide at least two URLs "
                "from distinct hostnames. This check does not prove independence.",
            )

        review_text = (
            f"Review educational knowledge about '{topic}' in domain '{domain}'. "
            f"Summary: {summary}. Traits: {', '.join(traits)}."
        )
        verdict = self.aatma.contemplate(review_text)
        if not verdict.approved:
            reason = "; ".join(verdict.reasoning_trace) or verdict.emotional_state
            return (
                False,
                0.0,
                f"AATMA review did not approve this candidate "
                f"({verdict.emotional_state}): {reason}",
            )

        # A transparent metadata score, not a statistical probability of truth.
        confidence = min(
            0.95,
            round(0.60 + 0.12 * len(source_hosts) + 0.02 * min(len(traits), 8), 2),
        )
        if confidence < self.MIN_SATYA_CONFIDENCE:
            return False, confidence, "Provenance/structure score below threshold."

        return True, confidence, None

    def fetch_wikipedia_summary_readonly(
        self,
        topic_query: str,
        timeout: int = 8,
    ) -> Optional[KnowledgeCandidate]:
        """
        Fetch one Wikipedia REST summary using a read-only GET request.

        A single Wikipedia result cannot pass the two-host corroboration gate
        by itself. The caller must add a genuinely separate source before study.
        """
        try:
            query = self._clean_text(topic_query, "topic_query")
        except ValueError:
            return None

        if not isinstance(timeout, (int, float)) or timeout <= 0:
            raise ValueError("timeout must be a positive number.")

        title = query.replace(" ", "_")
        encoded_title = urllib.parse.quote(title, safe="_()")
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded_title}"

        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "TheLivingMind-GurukulResearch/1.1 (read-only educational client)",
                "Accept": "application/json",
            },
            method="GET",
        )

        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    return None
                payload = json.loads(response.read().decode("utf-8"))

            extract = (payload.get("extract") or "").strip()
            if not extract:
                return None

            keywords = list(dict.fromkeys(
                word.casefold()
                for word in re.findall(r"[A-Za-z][A-Za-z-]{4,}", extract)
            ))[:8]
            if len(keywords) < 2:
                keywords = ["encyclopedia_summary", "topic_overview"]

            page_url = payload.get("content_urls", {}).get("desktop", {}).get("page")
            source_url = page_url or url

            return KnowledgeCandidate(
                topic=query,
                domain="WORLD_KNOWLEDGE",
                observed_traits=keywords,
                summary_outcome=extract[:1200],
                sources=[source_url],
            )
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError):
            return None

    def study_candidate(self, candidate: KnowledgeCandidate) -> GurukulLessonReport:
        is_verified, confidence, rejection_reason = self.verify_satya(candidate)
        if not is_verified:
            return GurukulLessonReport(
                topic=getattr(candidate, "topic", ""),
                satya_verified=False,
                aatma_approved=False,
                confidence_score=confidence,
                stored_in_ltm=False,
                rejection_reason=rejection_reason,
                vault_result=None,
            )

        topic_key = self._normalise_topic(candidate.topic)
        already_known = topic_key in self.vault.ltm

        # Novel concepts receive a lower expected score, producing a larger
        # learning signal. The vault itself decides STM/LTM placement.
        expected_outcome = 0.85 if already_known else 0.15
        vault_result = self.vault.experience(
            concept=topic_key,
            observed_traits=candidate.observed_traits,
            action_outcome=candidate.summary_outcome,
            expected_outcome=expected_outcome,
            actual_outcome=confidence,
            emotional_intensity=0.80,
            pain_reward_signal=0.0,
        )

        stored_location = str(vault_result.get("stored_in", ""))
        stored_in_ltm = stored_location.upper().startswith("LTM")

        return GurukulLessonReport(
            topic=topic_key,
            satya_verified=True,
            aatma_approved=True,
            confidence_score=confidence,
            stored_in_ltm=stored_in_ltm,
            rejection_reason=(
                None if stored_in_ltm
                else "Accepted by review but the Memory Vault did not place it in LTM."
            ),
            vault_result=vault_result,
        )

    def run_gurukul_session(
        self,
        candidates: Sequence[KnowledgeCandidate],
    ) -> Dict[str, Any]:
        if isinstance(candidates, (str, bytes)):
            raise TypeError("candidates must be a sequence of KnowledgeCandidate objects.")

        reports: List[Dict[str, Any]] = []
        learned_count = 0
        rejected_count = 0

        for candidate in candidates:
            report = self.study_candidate(candidate)
            reports.append(asdict(report))
            if report.stored_in_ltm:
                learned_count += 1
            else:
                rejected_count += 1

        sleep_summary = self.vault.sleep_and_prune(force_prune_all_stm=False)
        remaining_gaps = self.identify_knowledge_gaps()

        return {
            "gurukul_status": "session_completed",
            "lessons_learned_to_ltm": learned_count,
            "lessons_rejected_or_not_promoted": rejected_count,
            "remaining_curriculum_gaps": remaining_gaps,
            "sleep_cycle": sleep_summary,
            "detailed_reports": reports,
        }


def _run_diagnostics() -> None:
    """Run isolated diagnostics; never touches the user's normal vault."""
    user_id = os.getenv("GURUKUL_TEST_USER_ID", "gurukul-diagnostics")
    secret = os.getenv("GURUKUL_TEST_SECRET")
    if not secret:
        print(
            "Diagnostics skipped: set GURUKUL_TEST_SECRET to a temporary "
            "passphrase of at least 8 characters."
        )
        return

    with tempfile.TemporaryDirectory(prefix="gurukul_test_") as temp_dir:
        vault = LivingMemoryVault(
            user_id=user_id,
            user_secret_key=secret,
            storage_dir=temp_dir,
        )
        engine = GurukulCuriosityEngine(vault)

        sample_lessons = [
            KnowledgeCandidate(
                topic="responsive_web_layout",
                domain="VISUAL_SCHEMA",
                observed_traits=[
                    "flexbox layout", "mobile viewport",
                    "fluid typography", "responsive breakpoints",
                ],
                summary_outcome=(
                    "Responsive layouts adapt content to different viewport sizes."
                ),
                sources=[
                    "https://developer.mozilla.org/en-US/docs/Learn/CSS/CSS_layout/Responsive_Design",
                    "https://www.w3.org/TR/css-flexbox-1/",
                ],
            ),
            KnowledgeCandidate(
                topic="visual_color_contrast_rules",
                domain="VISUAL_SCHEMA",
                observed_traits=[
                    "text contrast", "readability",
                    "accessibility", "visual perception",
                ],
                summary_outcome=(
                    "Sufficient contrast improves text readability and accessibility."
                ),
                sources=[
                    "https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html",
                    "https://developer.mozilla.org/en-US/docs/Web/Accessibility/Understanding_WCAG/Perceivable/Color_contrast",
                ],
            ),
            KnowledgeCandidate(
                topic="unverified_claim",
                domain="BUSINESS_SCHEMA",
                observed_traits=["unverified claim", "unsupported promise"],
                summary_outcome="An unsupported claim with no corroboration.",
                sources=["https://example.org/claim"],
            ),
        ]

        report = engine.run_gurukul_session(sample_lessons)
        print("Initial knowledge gaps:", engine.identify_knowledge_gaps())
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    _run_diagnostics()
