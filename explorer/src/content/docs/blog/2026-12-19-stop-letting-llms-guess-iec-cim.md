---
title: "Stop Letting LLMs Guess on IEC CIM: Introducing ask-cim and CIM-Bench v1"
date: 2026-12-19
authors:
  - shawn
tags:
  - cim
  - ontology
  - ai
  - dottc57
  - knowledge-graphs
excerpt: "Why fluent LLMs still silently miss 13% to 22% of long-tail IEC CIM100 facts, and how a free zero-dependency agent skill backed by dotTC57 brings accuracy to 100%."
---

Ask a modern LLM about `cim:Breaker` or `cim:Substation` and it will usually give a solid answer. That fluency creates a trap. The moment real engineering work moves past the top 30 classes into IEC 61968 asset info, dynamics, Normative vs. Informative (`Inf`) package boundaries, intermediate base classes, or exact enumeration literals, ungrounded models start guessing quietly.

Today I published four new open-source artifacts on **cimbology.com** to fix that gap directly from [`dotTC57`](/research/dottc57/):

## 1. `dotTC57` v1.1.0 Reflection Update & Refreshed Hosted Ontologies

`dotTC57.OwlGenerator` now reflects `public static readonly` version constants directly from the compiled assembly (`IEC61970CIM17v40` / `2020-08-24` and `IEC61968CIM13v13b` / `2022-07-04`) and captures the `Unit Domain` (`cim:Currency` vs. `cim:UnitSymbol`) on all 57 quantity datatypes. Every `.ttl`, `.owl`, `.jsonld`, and [`cim-model.json`](/ontology/cim-model.json) file hosted under `/ontology/` has been regenerated and verified offline.

## 2. `ask-cim`: Free Zero-Dependency Agent Skill

[**`ask-cim`**](/research/ask-cim/) is a standalone agent skill for Claude Code, Codex, Cursor, Gemini CLI, and Antigravity. Install it once (two `curl` commands, Python 3 stdlib only, zero `pip install`), then ask normal IEC CIM questions in plain English. Behind the scenes, your agent verifies every class, inherited field, reverse reference, enum literal, Normative/Informative tier, and canonical written-end association path against `cim-model.json` before answering.

## 3. `CIM-Bench v1`: Deterministic 120-Question Evaluation

To test whether grounding actually matters against modern models, I built [**CIM-Bench v1**](/research/cim-bench/): 60 Core CIM questions plus 60 deterministically sampled Long-Tail Full-Corpus questions across all 1,414 types, graded with zero LLM-as-a-judge subjectivity:

- **Ungrounded Fast LLM:** 96.67% Core, **78.33% Long-Tail**, 87.50% Overall (15 misses)
- **Ungrounded Frontier LLM:** 96.67% Core, **86.67% Long-Tail**, 91.67% Overall (10 misses)
- **Fast LLM + `ask-cim`:** **100.0% Core, 100.0% Long-Tail, 100.0% Overall (0 misses)**

Grounding even a smaller, faster model against a 3 MB deterministic schema index eliminated every silent package-tier flip, collapsed base class, wrong datatype, and guessed enum code.

## 4. New Pure-CIM Reference Guides

Alongside `ask-cim` and `CIM-Bench v1`, three new technical guides are now live under **Research**:

- [IEC CIM Across the Utility Lifecycle](/research/cim-across-the-grid/): how canonical IEC 61970 and IEC 61968 classes connect Design, GIS, EMS/ADMS, DERMS, and EAM/O&M.
- [IEC CIM100 Modeling Patterns and Gotchas](/research/cim-patterns/): written-end normalization, `AuxiliaryEquipment.Terminal`, Normative vs. `[Inf-package]` discipline, SHACL profiles, and CEII named-graph isolation.
- [IEC CIM SPARQL 1.1 and JSON-LD Cookbook](/research/cim-sparql-cookbook/): six verified, copy-pasteable SPARQL 1.1 queries for electrical connectivity, protection zones, asset swaps, and auditing the hosted ontologies.
