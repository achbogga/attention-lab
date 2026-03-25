# Attention Lab — Program Spec

## Mission

Build deep, reflexive mastery of attention mechanisms and their application in autonomous driving systems.

The goal is not familiarity.
The goal is:
- implement from memory
- reason about variants
- map to real systems (BEV, multimodal, temporal)
- teach it clearly

This repo will evolve into:
1. a learning system
2. a production-grade sandbox
3. a public teaching artifact (YouTube course)

---

## Core Philosophy

Learn by building.
Repeat until it becomes instinct.
Separate learning from infrastructure.

---

## Modes

### Mode A — Learning Core (default)
- minimal PyTorch
- no abstractions
- no config systems
- no hidden logic

### Mode B — Pro Mode (later)
- Hydra + Hydra-Zen
- scalable experiments
- distributed training (optional)
- benchmarking + profiling

Strict rule:
Core code must remain clean and dependency-light.

---

## Repository Structure

attention-lab/
│
├── core/                  # pure learning zone
│   └── attention/
│       ├── vanilla.py
│       ├── multi_head.py
│       ├── cross_attention.py
│       ├── deformable.py        # later
│       └── graph_attention.py   # later
│
├── tests/                 # automated correctness
│
├── experiments/           # hydra configs + training
│
├── infra/                 # scaling layer (later)
│
├── notebooks/             # visualization + teaching
│
└── benchmarks/            # perf analysis (later)

---

## Learning Progression

### Level 0 — Mechanical Foundations
Implement from scratch:
- vanilla attention
- multi-head attention
- cross attention

Goal:
Write each in < 15 minutes from memory.

---

### Level 1 — Spatial Attention
- attention over images (H × W)
- flatten vs structured reasoning

---

### Level 2 — Sparse Attention
- deformable attention (minimal)
- sampling-based attention

Key idea:
Attention is sampling, not full comparison.

---

### Level 3 — AV Mapping (critical)
Map attention to:
- BEV queries
- camera projection
- multi-view fusion

---

### Level 4 — Temporal Attention
- BEV(t) ↔ BEV(t-1)
- ego-motion compensation

---

### Level 5 — Graph Attention
- agents + lanes
- structured interactions

---

### Level 6 — Integration
Build:
Mini BEVFormer-lite system:
- multi-camera
- temporal fusion
- sparse attention

---

## Core Attention Template

All attention mechanisms reduce to:

1. Project Q, K, V
2. Compute similarity
3. Normalize (softmax)
4. Weighted aggregation

Variations:
- multi-head → partitioning
- deformable → sparse sampling
- graph → structured neighbors
- BEV → projection-based queries

---

## Daily Training Loop

1. Implement module (no reference)
2. Run tests
3. Delete file
4. Re-implement from memory
5. Explain each line
6. Map to AV system

---

## Weekly Pressure Test

From blank file:
- vanilla attention
- multi-head attention
- deformable attention

No reference allowed.

---

## Constraints

- No passive reading
- No copy-paste
- Time-box implementations
- Always understand tensor shapes

---

## AV Mapping (Mental Model)

| Concept | AV Equivalent |
|--------|--------------|
| Query | BEV grid cell |
| Key | image feature |
| Value | image feature |
| Attention | projection + sampling |

---

## Long-Term Goals

- build strong intuition for attention as a design pattern
- create reusable AV attention modules
- publish high-quality educational content
- reach Staff-level system design depth

---

## Success Criteria

You can:
- implement attention from memory
- explain every line of code
- derive variants logically
- map attention to AV pipelines without hesitation

