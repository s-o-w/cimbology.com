---
title: ask-cim Open-Source Agent Skill
description: Zero-dependency IEC CIM100 lookup, ranked search, reverse reference, and association pathfinding tool for AI coding agents, powered by dotTC57 and cim-model.json.
---

Most general-purpose LLMs guess when asked about the IEC Common Information Model. They invent plausible-sounding `cim:` class names, confuse Normative and Informative packages, miss inherited properties five levels up the hierarchy, or forget how equipment actually connects through `cim:Terminal` and `cim:ConnectivityNode`.

**`ask-cim`** fixes that by grounding any AI coding agent (Claude Code, Codex, Cursor, Gemini CLI, Antigravity) directly against the compiled `dotTC57` schema (`1,414` IEC 61970 and IEC 61968 types across `77` packages) hosted right here at [`/ontology/cim-model.json`](/ontology/cim-model.json).

- **Skill File:** [`/skills/ask-cim/SKILL.md`](/skills/ask-cim/SKILL.md)
- **Zero-Dependency Script:** [`/skills/ask-cim/scripts/ask_cim.py`](/skills/ask-cim/scripts/ask_cim.py)
- **Backing Schema:** [`/ontology/cim-model.json`](/ontology/cim-model.json) (`dotTC57` v1.1.0: `IEC61970CIM17v40` and `IEC61968CIM13v13b`)
- **License:** MIT (`dotTC57`) + Apache 2.0 (IEC TC57 UML model)

## Quick Install (2 Commands, Zero Dependencies)

Install `ask-cim` into your agent's skills directory (replace `.claude/skills` with `.agents/skills` or your tool's skill path). Requires only Python 3 from the standard library.

```bash
mkdir -p ~/.claude/skills/ask-cim/scripts
curl -fsSL https://cimbology.com/skills/ask-cim/SKILL.md -o ~/.claude/skills/ask-cim/SKILL.md
curl -fsSL https://cimbology.com/skills/ask-cim/scripts/ask_cim.py -o ~/.claude/skills/ask-cim/scripts/ask_cim.py
```

On first run, `ask_cim.py` downloads and caches [`cim-model.json`](/ontology/cim-model.json) under `~/.cache/ask-cim/cim-model.json` so every subsequent query runs offline in milliseconds. For air-gapped environments, download `cim-model.json` once and pass `--schema /path/to/cim-model.json` (or set `ASK_CIM_SCHEMA`).

## What `ask-cim` Can Answer

Every command supports `--json` for structured agent consumption, flags Informative (`[Inf-package]`) classes automatically, and outputs direct links into the [CIM100 Explorer](/cim/).

### 1. Class, Enum, and Datatype Inspection

Walks the full inheritance chain (`Breaker -> ProtectedSwitch -> Switch -> ConductingEquipment -> Equipment -> PowerSystemResource -> IdentifiedObject`), shows direct subclasses, lists own and inherited fields with ranges and units, and warns when a container-end field has a preferred canonical written-end predicate.

```bash
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py class Breaker
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py class "*InterruptingMedium*"
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py class CompatibleUnit
```

### 2. Utility-Jargon Search Across Types, Fields, and Enum Literals

Splits CamelCase identifiers, boosts Normative packages over Informative packages, and maps common power-systems shorthand (`CT`, `PT`/`VT`, `OLTC`, `arc quenching`, `DER`, `BESS`, `recloser`, `busbar`, `arrester`) to canonical CIM100 types.

```bash
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py search "arc quenching"
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py search "CT" --limit 5
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py search "cooling" --tier normative
```

### 3. Canonical Association Pathfinding (`path`)

Explains how two CIM classes connect using canonical written-end predicates and inheritance lifting, filtering out non-topological metadata hubs by default (with `--include-hubs` available when needed).

```bash
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py path Breaker CurrentTransformer --top 2
```

Example output:

```text
2 canonical path(s) between Breaker and CurrentTransformer:

Path 1 (2 hop(s)): Breaker <-[cim:Terminal.ConductingEquipment]- Terminal ; Terminal <-[cim:AuxiliaryEquipment.Terminal]- CurrentTransformer
Path 2 (2 hop(s)): Breaker -[cim:PowerSystemResource.AssetDatasheet]-> AssetInfo ; AssetInfo <-[cim:PowerSystemResource.AssetDatasheet]- CurrentTransformer
```

### 4. Reverse References, Subclass Trees, Units, and Class Diffs

```bash
# Which CIM classes reference InterruptingMediumKind?
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py refs InterruptingMediumKind

# Full transitive subclass hierarchy under ProtectedSwitch
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py tree ProtectedSwitch

# Reverse lookup a field name or enumeration literal across all 1,414 types
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py field ratedCurrent
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py enum ABCN

# Filter quantity datatypes by unit symbol or unit domain (UnitSymbol vs Currency)
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py units Currency

# Compare two CIM classes (lowest common ancestor + property diff)
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py diff Breaker Disconnector
```

## Grounding Rules Built Into the Skill

- **Verify before citing:** Agents query `cim-model.json` before asserting any `cim:` IRI, field name, enum literal, or association path.
- **Explicit Normative vs. Informative (`Inf`) tagging:** Informative CIM packages (`InfWork`, `InfAssetInfo`, `InfOperations`, and siblings) are approved, ratified IEC CIM, but optional for compliant implementations and subject to greater vendor drift than the Normative core. `ask-cim` flags them inline on every hit.
- **Open-world CIM semantics:** CIM defines shared electrical semantics and inheritance. Application-specific cardinality and completeness constraints belong in W3C SHACL profiles rather than forked CIM classes.
