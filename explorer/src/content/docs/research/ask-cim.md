---
title: ask-cim Open-Source Agent Skill
description: Give your AI coding agent grounded, verifiable IEC CIM100 (IEC 61970 and IEC 61968) knowledge from dotTC57 instead of letting it guess.
---

Most general-purpose LLMs guess when asked about the IEC Common Information Model. They invent plausible-sounding `cim:` class names, confuse Normative and Informative packages, miss inherited properties five levels up the hierarchy, or forget how equipment connects through `cim:Terminal` and `cim:ConnectivityNode`.

**`ask-cim`** is a free, open-source agent skill that fixes that. Once you drop it into your AI coding agent (Claude Code, Codex, Cursor, Gemini CLI, or Antigravity), **you just ask CIM questions in plain English.** You never have to type Python commands or search XML files yourself: your agent reads the skill instructions and runs the bundled lookup script behind the scenes against `dotTC57`'s [`cim-model.json`](/ontology/cim-model.json) (`1,414` IEC 61970 and IEC 61968 types across `77` packages) before answering.

- **Skill Instructions:** [`/skills/ask-cim/SKILL.md`](/skills/ask-cim/SKILL.md)
- **Background Lookup Script:** [`/skills/ask-cim/scripts/ask_cim.py`](/skills/ask-cim/scripts/ask_cim.py)
- **Backing Schema:** [`/ontology/cim-model.json`](/ontology/cim-model.json) (`dotTC57` v1.1.0: `IEC61970CIM17v40` and `IEC61968CIM13v13b`)
- **License:** MIT (`dotTC57`) + Apache 2.0 (IEC TC57 UML model)

## How It Works

1. **Install the skill once** (two terminal lines below, zero `pip install`).
2. **Ask your agent normal questions** about IEC CIM classes, equipment attributes, enumerations, or topology.
3. **Your agent verifies before answering.** Behind the scenes, it runs `ask_cim.py` against the real `dotTC57` schema, checks inheritance and Normative vs. Informative (`Inf`) package status, and cites exact `cim:` IRIs with links into the [CIM100 Explorer](/cim/).

On the very first lookup, the script automatically downloads and caches [`cim-model.json`](/ontology/cim-model.json) locally (`~/.cache/ask-cim/cim-model.json`). Every lookup after that runs completely offline in milliseconds.

## What You Can Ask Your Agent

Once installed, talk to your agent naturally (or prefix with `/ask-cim` in tools that support slash triggers):

| What you ask your agent in plain English | What the agent verifies behind the scenes |
|---|---|
| *"Does CIM have an enum for breaker arc quenching material?"* | Maps *"arc quenching"* to `cim:InterruptingMediumKind` (`IEC61968.AssetInfo`, Normative) and lists every valid literal (`airBlast`, `bulkOil`, `gasSinglePressure`, `vacuum`, etc.). |
| *"How do `Breaker` and `CurrentTransformer` connect in IEC CIM?"* | Traces canonical written-end paths: `Breaker <-[cim:Terminal.ConductingEquipment]- Terminal <-[cim:AuxiliaryEquipment.Terminal]- CurrentTransformer`, plus the `AssetDatasheet` path. |
| *"What fields does `Breaker` inherit, and what are their units?"* | Walks the full 6-level inheritance chain (`ProtectedSwitch` up to `IdentifiedObject`), lists own and inherited fields with XSD types and `UnitSymbol` units, and flags container-end fields that have a preferred written-end alternative. |
| *"Which CIM classes actually reference `InterruptingMediumKind`?"* | Runs a reverse-reference check and finds `InterrupterUnitInfo.interruptingMedium` without guessing. |
| *"Is `CompatibleUnit` Normative or Informative CIM?"* | Flags `[Inf-package]` (`IEC61968.InfIEC61968.InfWork`) and explains that it is approved, ratified CIM, optional for compliant implementations, and subject to more vendor drift than the Normative core. |
| *"What is the difference between `Breaker` and `Disconnector`?"* | Finds their lowest common ancestor (`cim:Switch`) and diffs every property unique to each class. |
| *"How does CIM represent currency vs. physical units?"* | Checks `QuantityDatatype` unit domains (`cim:Currency` on `Money` and `CostPerEnergyUnit` vs. `cim:UnitSymbol` on `Voltage`, `CurrentFlow`, and `Seconds`). |

## Quick Install (Zero Dependencies)

Only Python 3 (standard library) is required on your machine so your agent can run the background script. No packages to install and no API keys required.

### Claude Code

```bash
mkdir -p ~/.claude/skills/ask-cim/scripts
curl -fsSL https://cimbology.com/skills/ask-cim/SKILL.md -o ~/.claude/skills/ask-cim/SKILL.md
curl -fsSL https://cimbology.com/skills/ask-cim/scripts/ask_cim.py -o ~/.claude/skills/ask-cim/scripts/ask_cim.py
```

### Codex, Antigravity, Cursor, and Project-Local Skills

Use the same two `curl` lines targeting `.agents/skills/ask-cim/` (or your project's skills folder):

```bash
mkdir -p .agents/skills/ask-cim/scripts
curl -fsSL https://cimbology.com/skills/ask-cim/SKILL.md -o .agents/skills/ask-cim/SKILL.md
curl -fsSL https://cimbology.com/skills/ask-cim/scripts/ask_cim.py -o .agents/skills/ask-cim/scripts/ask_cim.py
```

### Air-Gapped / Offline Use

Download [`cim-model.json`](/ontology/cim-model.json) once and place it at `<skill-dir>/reference/cim-model.json` (or set the `ASK_CIM_SCHEMA` environment variable). The script will never touch the network.

## Grounding Rules Built Into the Skill

- **Verify before citing:** Agents query `cim-model.json` before asserting any `cim:` IRI, field name, enum literal, or association path.
- **Explicit Normative vs. Informative (`Inf`) tagging:** Informative CIM packages (`InfWork`, `InfAssetInfo`, `InfOperations`, and siblings) are approved, ratified IEC CIM, but optional for compliant implementations and subject to more vendor drift than the Normative core. `ask-cim` flags them inline on every hit.
- **Canonical written-end guidance:** Flags inverted container-end predicates (such as `cim:EquipmentContainer.Equipments`) and points to the preferred child-to-parent written-end predicate (`cim:Equipment.EquipmentContainer`).
- **Open-world CIM semantics:** CIM defines shared electrical semantics and inheritance. Application-specific cardinality and completeness rules belong in W3C SHACL profiles rather than forked CIM classes.

## Under the Hood: CLI Reference (Optional)

You do not need to run these commands manually: your agent picks the right command automatically from `SKILL.md`. They are also available if you ever want to call the script directly in a terminal, test harness, or CI check (add `--json` to any command for machine-readable output):

```bash
# Schema version and corpus counts
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py info

# Inspect a class, enum, or datatype (supports * wildcards and --direct-only)
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py class Breaker
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py class "*InterruptingMedium*"

# Ranked search across types, fields, and enum literals (with utility jargon synonyms)
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py search "arc quenching"
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py search "CT" --limit 5

# Canonical association paths, reverse references, subclass trees, fields, enums, units, and diffs
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py path Breaker CurrentTransformer --top 2
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py refs InterruptingMediumKind
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py tree ProtectedSwitch
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py field ratedCurrent
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py enum ABCN
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py units Currency
python3 ~/.claude/skills/ask-cim/scripts/ask_cim.py diff Breaker Disconnector
```
