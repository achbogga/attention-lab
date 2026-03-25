# AGENTS — Rules for LLM / Codex Agent

This file defines strict rules for automated code generation.

The goal is to preserve learning integrity while accelerating non-core tasks.

---

## Global Principles

1. DO NOT remove learning friction from core modules
2. DO NOT over-engineer
3. DO NOT introduce abstractions prematurely
4. ALWAYS prioritize clarity over cleverness

---

## Core Directory Rules (`core/`)

Allowed:
- torch
- einops
- math

Not allowed:
- hydra
- logging frameworks
- training frameworks
- config systems
- distributed frameworks

---

### Implementation Rules

- Write minimal, explicit code
- No unnecessary abstractions
- No base classes
- No inheritance hierarchies

---

### Attention Modules Must:

Include:
- Q, K, V projections
- scaling (sqrt(d))
- softmax
- output projection

Maintain:
- correct tensor shapes
- readable logic

---

### Shape Conventions

Use:
- (B, N, D) for sequences
- (B, H, N, D_head) for multi-head

Explicit reshaping required (no hidden broadcasting tricks)

---

## Tests (`tests/`)

Agent SHOULD:
- auto-generate tests
- focus on:
  - shape correctness
  - deterministic outputs
  - numerical stability

Agent SHOULD NOT:
- overcomplicate tests
- introduce heavy fixtures

---

### Test Requirements

Every module must have:
1. shape test
2. repeatability test
3. basic sanity check

---

## Experiments (`experiments/`)

Allowed:
- hydra
- hydra-zen

Agent may:
- generate configs
- create training loops
- add CLI interfaces

Agent must:
- keep experiments separate from core

---

## Infra (`infra/`)

Allowed:
- logging
- distributed systems
- profiling tools

Agent may:
- scaffold modules
- add utilities

But must:
- not pollute core

---

## Coding Style

- explicit variable names
- no one-liners for complex ops
- intermediate variables encouraged

Bad:
x = softmax(q @ k.transpose(-2, -1) / sqrt(d)) @ v

Good:
scores = q @ k.transpose(-2, -1)
scores = scores / math.sqrt(d)
weights = softmax(scores)
out = weights @ v

---

## Limits and Boundaries

Agent MUST NOT:
- implement full frameworks
- add unnecessary dependencies
- hide core logic
- skip steps in attention computation

Agent MUST:
- keep code minimal
- preserve educational clarity
- respect progression order

---

## Linting

- use standard Python formatting
- avoid overly strict lint rules
- prioritize readability

---

## Dependency Rules

All dependencies must be added via:
- uv

Agent must:
- not manually edit environment files incorrectly
- keep dependencies minimal

---

## Evolution Policy

Agent should:
- keep repo simple initially
- add complexity only when explicitly instructed

---

## Summary

Core = learning
Tests = validation
Experiments = orchestration
Infra = scaling

Do not mix them.

The purpose is mastery, not convenience.

