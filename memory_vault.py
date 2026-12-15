"""
MEMORY VAULT — The Living Mind
Version: 1.1.0
Author: Shrishant Jha

Encrypted differential memory prototype with STM/LTM routing, pain-indexed
warnings, and a sleep/prune cycle.

Security notes:
- Fernet provides authenticated encryption.
- A per-vault random salt and PBKDF2-HMAC-SHA256 derive the encryption key.
- The salt and ciphertext are stored together; the passphrase is not stored.
- Legacy v1 files (SHA-256-derived Fernet keys) can be read and are upgraded
  to the new format on the next successful save.
- This is not a complete zero-knowledge guarantee: the application still
  handles plaintext while running, and passphrase strength matters.
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from cryptography.fernet import Fernet, InvalidToken


# ============================================================================
# 1. ENCRYPTION
# ============================================================================

class ZeroKnowledgeCipher:
    """Passphrase-based authenticated encryption for one user's vault."""

    FORMAT_VERSION = 2
    KDF_ITERATIONS = 600_000
    SALT_BYTES = 16

    def __init__(self, user_secret_key: str) -> None:
        if not isinstance(user_secret_key, str) or len(user_secret_key.strip()) < 8:
            raise ValueError("User secret key must be a string of at least 8 characters.")
        self._secret = user_secret_key.encode("utf-8")
        self._legacy_cipher = Fernet(
            base64.urlsafe_b64encode(hashlib.sha256(self._secret).digest())
        )

    @staticmethod
    def _derive_key(secret: bytes, salt: bytes) -> bytes:
        key = hashlib.pbkdf2_hmac(
            "sha256", secret, salt, ZeroKnowledgeCipher.KDF_ITERATIONS, dklen=32
        )
        return base64.urlsafe_b64encode(key)

    def encrypt_dict(self, payload: Dict[str, Any]) -> str:
        if not isinstance(payload, dict):
            raise TypeError("Encrypted payload must be a dictionary.")

        salt = os.urandom(self.SALT_BYTES)
        cipher = Fernet(self._derive_key(self._secret, salt))
        plaintext = json.dumps(
            payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        token = cipher.encrypt(plaintext).decode("ascii")

        envelope = {
            "version": self.FORMAT_VERSION,
            "kdf": "pbkdf2_hmac_sha256",
            "iterations": self.KDF_ITERATIONS,
            "salt": base64.urlsafe_b64encode(salt).decode("ascii"),
            "token": token,
        }
        return json.dumps(envelope, separators=(",", ":"))

    def decrypt_dict(self, encrypted_blob: str) -> Dict[str, Any]:
        if not isinstance(encrypted_blob, str) or not encrypted_blob.strip():
            raise ValueError("Encrypted vault is empty or invalid.")

        # New versioned format.
        try:
            envelope = json.loads(encrypted_blob)
        except json.JSONDecodeError:
            envelope = None

        if isinstance(envelope, dict) and "version" in envelope:
            if envelope.get("version") != self.FORMAT_VERSION:
                raise ValueError(
                    f"Unsupported vault format version: {envelope.get('version')!r}"
                )
            try:
                salt = base64.urlsafe_b64decode(envelope["salt"].encode("ascii"))
                token = envelope["token"].encode("ascii")
                iterations = int(envelope["iterations"])
                if len(salt) != self.SALT_BYTES:
                    raise ValueError("Invalid encryption salt.")
                if iterations < 100_000 or iterations > 5_000_000:
                    raise ValueError("Invalid key-derivation iteration count.")
                key = hashlib.pbkdf2_hmac(
                    "sha256", self._secret, salt, iterations, dklen=32
                )
                cipher = Fernet(base64.urlsafe_b64encode(key))
                data = json.loads(cipher.decrypt(token).decode("utf-8"))
            except (KeyError, TypeError, ValueError, UnicodeError, InvalidToken) as exc:
                raise ValueError(
                    "Unable to decrypt vault. Check the passphrase or vault integrity."
                ) from exc
        else:
            # Backward compatibility with v1's deterministic SHA-256 key.
            try:
                data = json.loads(
                    self._legacy_cipher.decrypt(encrypted_blob.encode("ascii")).decode("utf-8")
                )
            except (InvalidToken, UnicodeError, json.JSONDecodeError) as exc:
                raise ValueError(
                    "Unable to decrypt legacy vault. Check the passphrase or vault integrity."
                ) from exc

        if not isinstance(data, dict):
            raise ValueError("Decrypted vault payload must be a dictionary.")
        return data


# ============================================================================
# 2. MEMORY NODE
# ============================================================================

@dataclass
class MemoryNode:
    node_id: str
    concept: str
    base_link: Optional[str]
    unique_traits: List[str]
    action_outcome: str
    importance_score: float
    pain_score: float
    is_pain_locked: bool
    access_count: int = 1
    timestamp: float = 0.0


# ============================================================================
# 3. MEMORY VAULT
# ============================================================================

class LivingMemoryVault:
    """Stores and retrieves encrypted STM/LTM memories for one user."""

    IMPORTANCE_THRESHOLD = 0.40
    PAIN_LOCK_THRESHOLD = -0.60
    STM_EXPIRY_SECONDS = 600.0
    DIFFERENTIAL_SIMILARITY_THRESHOLD = 0.30

    def __init__(
        self,
        user_id: str,
        user_secret_key: str,
        storage_dir: str = "vault_data",
    ) -> None:
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("user_id must be a non-empty string.")

        self.user_id = hashlib.sha256(user_id.strip().encode("utf-8")).hexdigest()[:16]
        self.cipher = ZeroKnowledgeCipher(user_secret_key)
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.vault_file = self.storage_dir / f"vault_{self.user_id}.enc"

        self.stm: List[MemoryNode] = []
        self.ltm: Dict[str, MemoryNode] = {}
        self.distilled_rules: List[str] = []
        self._load_encrypted_vault()

    @staticmethod
    def _node_from_dict(item: Dict[str, Any]) -> MemoryNode:
        if not isinstance(item, dict):
            raise ValueError("Invalid memory node in vault.")
        node = MemoryNode(**item)
        if not node.concept or not isinstance(node.unique_traits, list):
            raise ValueError("Invalid memory node fields in vault.")
        return node

    def _save_encrypted_vault(self) -> None:
        data = {
            "version": 2,
            "stm": [asdict(node) for node in self.stm],
            "ltm": {key: asdict(node) for key, node in self.ltm.items()},
            "distilled_rules": self.distilled_rules,
        }
        encrypted_blob = self.cipher.encrypt_dict(data)

        # Atomic replacement prevents a crash from leaving a half-written vault.
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{self.vault_file.name}.",
            suffix=".tmp",
            dir=str(self.storage_dir),
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(encrypted_blob)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.vault_file)
        except Exception:
            try:
                os.unlink(temp_name)
            except FileNotFoundError:
                pass
            raise

    def _load_encrypted_vault(self) -> None:
        if not self.vault_file.exists():
            return

        encrypted_blob = self.vault_file.read_text(encoding="utf-8").strip()
        if not encrypted_blob:
            return

        data = self.cipher.decrypt_dict(encrypted_blob)
        try:
            self.stm = [self._node_from_dict(item) for item in data.get("stm", [])]
            raw_ltm = data.get("ltm", {})
            if not isinstance(raw_ltm, dict):
                raise ValueError("Invalid LTM data in vault.")
            self.ltm = {
                str(key): self._node_from_dict(value)
                for key, value in raw_ltm.items()
            }
            rules = data.get("distilled_rules", [])
            if not isinstance(rules, list) or not all(isinstance(x, str) for x in rules):
                raise ValueError("Invalid distilled rules in vault.")
            self.distilled_rules = rules
        except (TypeError, KeyError) as exc:
            raise ValueError("Vault contains malformed memory data.") from exc

    # ------------------------------------------------------------------------
    # Feature handling and differential memory
    # ------------------------------------------------------------------------

    @staticmethod
    def _normalise_traits(traits: List[str]) -> Set[str]:
        if not isinstance(traits, (list, tuple, set)):
            raise TypeError("observed_traits must be a list, tuple, or set of strings.")
        result: Set[str] = set()
        for trait in traits:
            if not isinstance(trait, str):
                raise TypeError("Every observed trait must be a string.")
            cleaned = trait.strip().casefold()
            if cleaned:
                result.add(cleaned)
        return result

    def _reconstruct_full_traits(self, concept: str) -> Set[str]:
        """Reconstruct inherited traits while protecting against cyclic links."""
        traits: Set[str] = set()
        current: Optional[str] = concept
        visited: Set[str] = set()

        while current and current in self.ltm and current not in visited:
            visited.add(current)
            node = self.ltm[current]
            traits.update(self._normalise_traits(node.unique_traits))
            current = node.base_link

        return traits

    @staticmethod
    def _feature_cosine_similarity(set_a: Set[str], set_b: Set[str]) -> float:
        if not set_a or not set_b:
            return 0.0
        intersection = len(set_a & set_b)
        denominator = math.sqrt(len(set_a) * len(set_b))
        return round(intersection / denominator, 3) if denominator else 0.0

    def find_closest_ltm_base(
        self, new_traits: List[str], exclude_concept: Optional[str] = None
    ) -> Tuple[Optional[str], float, Set[str]]:
        new_set = self._normalise_traits(new_traits)
        best_concept: Optional[str] = None
        best_similarity = 0.0
        best_traits: Set[str] = set()

        for concept in self.ltm:
            if concept == exclude_concept:
                continue
            existing_traits = self._reconstruct_full_traits(concept)
            similarity = self._feature_cosine_similarity(new_set, existing_traits)
            if similarity > best_similarity:
                best_concept = concept
                best_similarity = similarity
                best_traits = existing_traits

        return best_concept, best_similarity, best_traits

    # ------------------------------------------------------------------------
    # Importance and experience ingestion
    # ------------------------------------------------------------------------

    @staticmethod
    def _finite_number(value: float, field_name: str) -> float:
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{field_name} must be a finite number.") from exc
        if not math.isfinite(number):
            raise ValueError(f"{field_name} must be a finite number.")
        return number

    @classmethod
    def calculate_importance(
        cls,
        expected_outcome: float,
        actual_outcome: float,
        emotional_intensity: float,
    ) -> float:
        expected = cls._finite_number(expected_outcome, "expected_outcome")
        actual = cls._finite_number(actual_outcome, "actual_outcome")
        intensity = cls._finite_number(emotional_intensity, "emotional_intensity")
        intensity = max(0.0, min(1.0, intensity))
        return round(abs(expected - actual) * intensity, 3)

    def experience(
        self,
        concept: str,
        observed_traits: List[str],
        action_outcome: str,
        expected_outcome: float,
        actual_outcome: float,
        emotional_intensity: float,
        pain_reward_signal: float = 0.0,
    ) -> Dict[str, Any]:
        if not isinstance(concept, str) or not concept.strip():
            raise ValueError("concept must be a non-empty string.")
        if not isinstance(action_outcome, str):
            raise TypeError("action_outcome must be a string.")

        concept_key = concept.strip().casefold()
        traits = self._normalise_traits(observed_traits)
        importance = self.calculate_importance(
            expected_outcome, actual_outcome, emotional_intensity
        )
        pain_signal = self._finite_number(pain_reward_signal, "pain_reward_signal")
        pain_signal = max(-1.0, min(1.0, pain_signal))
        is_new_pain_lock = pain_signal <= self.PAIN_LOCK_THRESHOLD

        base_concept, similarity, base_traits = self.find_closest_ltm_base(
            list(traits), exclude_concept=concept_key
        )

        if base_concept and similarity >= self.DIFFERENTIAL_SIMILARITY_THRESHOLD:
            unique_delta = sorted(traits - base_traits)
            linked_parent = base_concept
            shared_traits = sorted(traits & base_traits)
        else:
            unique_delta = sorted(traits)
            linked_parent = None
            shared_traits = []

        # Never allow a later low-pain update to erase an existing anti-memory.
        previous_ltm = self.ltm.get(concept_key)
        was_already_locked = bool(previous_ltm and previous_ltm.is_pain_locked)
        is_pain_locked = is_new_pain_lock or was_already_locked
        effective_pain_score = min(
            pain_signal,
            previous_ltm.pain_score if was_already_locked else pain_signal,
        )

        node = MemoryNode(
            node_id=f"mem_{uuid.uuid4().hex}",
            concept=concept_key,
            base_link=linked_parent,
            unique_traits=unique_delta,
            action_outcome=action_outcome.strip(),
            importance_score=importance,
            pain_score=round(effective_pain_score, 3),
            is_pain_locked=is_pain_locked,
            access_count=(previous_ltm.access_count + 1) if previous_ltm else 1,
            timestamp=time.time(),
        )

        # A pain lock is always retained in LTM. A pre-existing LTM concept
        # remains in LTM rather than being silently moved back to STM.
        route_to_ltm = (
            importance >= self.IMPORTANCE_THRESHOLD
            or is_pain_locked
            or previous_ltm is not None
            or (concept_key not in self.ltm and importance >= 0.25)
        )

        if route_to_ltm:
            self.ltm[concept_key] = node
            self.stm = [item for item in self.stm if item.concept != concept_key]
            storage_location = "LTM (Consolidated)"
        else:
            self.stm.append(node)
            storage_location = "STM (Temporary Buffer)"

        self._save_encrypted_vault()
        return {
            "concept": concept_key,
            "stored_in": storage_location,
            "importance_score": importance,
            "matched_ltm_base": linked_parent,
            "similarity_to_base": similarity,
            "subtracted_common_traits": shared_traits,
            "saved_unique_delta": unique_delta,
            "pain_locked": is_pain_locked,
            "node_id": node.node_id,
        }

    # ------------------------------------------------------------------------
    # Pain-indexed anti-memory
    # ------------------------------------------------------------------------

    @staticmethod
    def _tokens(text: str) -> Set[str]:
        return {
            token.casefold().strip(".,!?;:()[]{}'\"")
            for token in text.split()
            if len(token.strip(".,!?;:()[]{}'\"")) > 3
        }

    def check_pain_warning(self, proposed_action: str) -> Optional[str]:
        """Return a warning when a proposed action resembles a pain-locked event."""
        if not isinstance(proposed_action, str) or not proposed_action.strip():
            raise ValueError("proposed_action must be a non-empty string.")

        query = proposed_action.casefold()
        query_tokens = self._tokens(query)

        for node in self.ltm.values():
            if not node.is_pain_locked:
                continue

            outcome_tokens = self._tokens(node.action_outcome)
            concept_match = node.concept.casefold() in query
            token_overlap = query_tokens & outcome_tokens
            meaningful_overlap = (
                len(token_overlap) >= 2
                or (len(query_tokens) == 1 and query_tokens == outcome_tokens)
            )

            if concept_match or meaningful_overlap:
                return (
                    f"[PAIN MEMORY ALERT] Related past mistake: '{node.concept}' "
                    f"(pain score: {node.pain_score}). Review before proceeding. "
                    f"Recorded outcome: {node.action_outcome}"
                )
        return None

    # ------------------------------------------------------------------------
    # Sleep and prune
    # ------------------------------------------------------------------------

    def sleep_and_prune(self, force_prune_all_stm: bool = False) -> Dict[str, Any]:
        """
        Distil repeated STM outcomes and prune expired/low-importance STM entries.
        LTM and pain-locked memories are never pruned by this method.
        """
        if not isinstance(force_prune_all_stm, bool):
            raise TypeError("force_prune_all_stm must be a boolean.")

        now = time.time()
        outcome_counts: Dict[str, int] = {}
        for item in self.stm:
            outcome_key = item.action_outcome.strip().casefold()
            if outcome_key:
                outcome_counts[outcome_key] = outcome_counts.get(outcome_key, 0) + 1

        new_rules: List[str] = []
        for outcome, count in outcome_counts.items():
            if count >= 2:
                rule = (
                    f"General Pattern Rule: '{outcome}' occurs routinely "
                    f"(observed {count} times)."
                )
                if rule not in self.distilled_rules:
                    self.distilled_rules.append(rule)
                    new_rules.append(rule)

        kept_stm: List[MemoryNode] = []
        pruned_count = 0

        for item in self.stm:
            age = max(0.0, now - item.timestamp)
            should_prune = (
                force_prune_all_stm
                or age >= self.STM_EXPIRY_SECONDS
                or item.importance_score < 0.15
            )
            if should_prune:
                pruned_count += 1
            else:
                kept_stm.append(item)

        self.stm = kept_stm
        self._save_encrypted_vault()

        return {
            "sleep_status": "completed",
            "stm_memories_pruned": pruned_count,
            "remaining_stm": len(self.stm),
            "total_ltm_nodes": len(self.ltm),
            "newly_distilled_rules": new_rules,
        }


# ============================================================================
# 4. DIAGNOSTIC TESTS
# ============================================================================

def run_diagnostics() -> None:
    """Run isolated demonstrations without touching a user's real vault."""
    with tempfile.TemporaryDirectory(prefix="memory_vault_test_") as temp_dir:
        vault = LivingMemoryVault(
            user_id="diagnostic_user",
            user_secret_key="diagnostic-only-passphrase",
            storage_dir=temp_dir,
        )

        cat = vault.experience(
            concept="cat",
            observed_traits=["four legs", "tail", "fur", "whiskers", "small size", "meows"],
            action_outcome="Harmless domestic animal",
            expected_outcome=0.1,
            actual_outcome=0.8,
            emotional_intensity=0.7,
            pain_reward_signal=0.5,
        )
        tiger = vault.experience(
            concept="tiger",
            observed_traits=["four legs", "tail", "fur", "whiskers", "giant size", "orange stripes", "roars"],
            action_outcome="Apex predator; maintain safe distance",
            expected_outcome=0.2,
            actual_outcome=0.95,
            emotional_intensity=0.9,
            pain_reward_signal=0.8,
        )
        routine = vault.experience(
            concept="ate_lunch",
            observed_traits=["rice", "dal", "afternoon"],
            action_outcome="Normal daily meal",
            expected_outcome=0.5,
            actual_outcome=0.52,
            emotional_intensity=0.2,
            pain_reward_signal=0.1,
        )
        pain = vault.experience(
            concept="deploy_without_env_check",
            observed_traits=["missing api key", "production crash"],
            action_outcome="Deploying without verifying environment variables causes a crash",
            expected_outcome=0.9,
            actual_outcome=0.0,
            emotional_intensity=0.95,
            pain_reward_signal=-0.95,
        )

        report = vault.sleep_and_prune(force_prune_all_stm=True)
        reloaded = LivingMemoryVault(
            user_id="diagnostic_user",
            user_secret_key="diagnostic-only-passphrase",
            storage_dir=temp_dir,
        )

        assert cat["stored_in"].startswith("LTM")
        assert tiger["matched_ltm_base"] == "cat"
        assert routine["stored_in"].startswith("STM")
        assert pain["pain_locked"] is True
        assert report["sleep_status"] == "completed"
        assert reloaded.ltm["deploy_without_env_check"].is_pain_locked
        assert reloaded.check_pain_warning("deploy_without_env_check") is not None

        print("Diagnostics passed.")
        print("Cat:", json.dumps(cat, indent=2))
        print("Tiger differential memory:", json.dumps(tiger, indent=2))
        print("Routine event:", json.dumps(routine, indent=2))
        print("Pain lock:", json.dumps(pain, indent=2))
        print("Sleep report:", json.dumps(report, indent=2))


if __name__ == "__main__":
    run_diagnostics()
