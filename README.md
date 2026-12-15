# The Living Mind

**Memory, Conscience, and Curiosity in an Artificial Brain**  
*By Shrishant Jha (Written at age 13)*

---

## Overview

Modern Large Language Models (LLMs) are **frozen giants**: once trained, their weights remain static, they suffer from catastrophic forgetting when updated, they carry no inner stake in outcomes, and they consume vast amounts of energy.

**The Living Mind** does not try to build a bigger frozen model. Instead, it builds a lightweight, inspectable, and encrypted cognitive architecture (~2,400 lines of Python) that lives *beside* a language model—giving an AI system a continuous life history, surprise-driven memory, pain-locked lessons, ethical boundaries, and active curiosity.

> *"For every mind that begins knowing nothing, and asks anyway."*

---

## Architecture: Five Organs Around One Memory

The prototype consists of five modular Python files that can be read and audited from top to bottom:

| Organ | File | Role |
| :--- | :--- | :--- |
| **Memory** | `memory_vault.py` | Scores events using the Importance Gate, stores short-term & long-term memories, encrypts the vault (`PBKDF2` + `Fernet`), recalls experiences, and runs sleep pruning. |
| **Conscience** | `aatma_kernel.py` | Screens requests against **13 written laws** across four families (*Physical, Psychological, Dharma, Consciousness*) sealed with a SHA-256 fingerprint. |
| **Curiosity** | `gurukul_curiosity.py` | Identifies knowledge gaps and admits new facts only after multi-source verification ($C_{\text{satya}}$) and AATMA approval. |
| **Imagination** | `thinking_area.py` | Combines stored memories, checks for pain locks, estimates action risk, and drafts execution blueprints requiring human consent. |
| **Body (API)** | `the_living_mind_api.py` | A FastAPI interface connecting the four organs to the outside world while keeping user vaults isolated and offline-capable. |

---

## Core Mathematical Foundations

* **The Importance Gate:** Decides what deserves long-term storage by multiplying surprise by emotional weight:
  $$\text{Importance} = |E_{\text{expected}} - O_{\text{actual}}| \times I_{\text{emotion}}$$
* **Pain-Locked Anti-Memories:** Severe negative outcomes ($P \le -0.60$) become permanently locked so future cheerful updates cannot erase critical safety lessons:
  $$P_{\text{effective}} = \min(P_{\text{current}}, P_{\text{previous}})$$
* **Multi-Source Truth Gate (Gurukul):** Evaluates incoming knowledge candidates based on independent hostnames ($H$) and verified traits ($T$):
  $$C_{\text{satya}} = \min\big(0.95,\; 0.60 + 0.12|H| + 0.02\min(|T|, 8)\big)$$

---

## Included Documents & Research Papers

This repository also contains the full research documentation accompanying the codebase:
1. **`The Living Mind.pdf`** — A 29-page research book in twenty chapters separating features into **Built**, **Simulated**, and **Proposed**, including reproducible bug analyses and engineering repairs.
2. **`Research Concept Paper.pdf`** — *Emotion-Guided, Low-Energy Continual Learning Architecture for AGI* (November 2026).
3. **`Cognitive Camouflage and Wave-Sensing Neuromorphic AGI for Non-Visual Deep-Sea Exploration.pdf`** — Applying low-energy wave sensing and novelty-driven curiosity to autonomous exploration (November 2026).

---

## Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com
cd The_LIving_Mind_Code
```

### 2. Install Dependencies
```bash
pip install fastapi uvicorn cryptography pydantic requests
```

### 3. Run the API Server
```bash
uvicorn the_living_mind_api:app --reload
```
*(Note: Without an external LLM API key configured, the system runs in **offline mode**—memory gating, encryption, risk simulation, and AATMA screening remain fully active.)*

---

## Honest Status & Current Roadmap (Version 2.0)

In the spirit of scientific transparency (detailed in **Chapter 20** of *The Living Mind*), current prototype limitations are openly documented and form the active engineering roadmap:

- [ ] **Compassionate Distress Routing:** Route mental health/distress keywords (`depressed`, `suicide`) to supportive crisis guidance rather than a standard safety refusal.
- [ ] **Memory Privacy Filtering:** Ensure only request-relevant memories—never unrelated pain-locked notes—are included in external model prompts.
- [ ] **Trait Subtraction & Cycle Prevention:** Store removed traits during concept inheritance and block circular ancestor-descendant links.
- [ ] **Pain History Logs:** Preserve original incident descriptions when milder updates occur on pain-locked nodes.
- [ ] **Whole-Word & Semantic Safety Screening:** Upgrade `aatma_kernel.py` from substring matching to whole-word regex and a trained neural steering head ($\vec{h}_{\text{steered}}$).
- [ ] **Open Simulation Scripts:** Publish the simulation environments (`BlindContextAgent` and `WaveSensingCamouflageAgent`) with reproducible random seeds.

---

## Author

**Shrishant Jha**  
Independent AI Researcher & Builder (Punjab, India)
