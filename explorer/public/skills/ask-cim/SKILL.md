---
name: ask-cim
description: >-
  Ground AI answers about IEC CIM (IEC 61970 / IEC 61968 CIM100) classes, properties,
  enumerations, units, inheritance hierarchies, and canonical association paths directly
  against dotTC57's cim-model.json instead of guessing from LLM weights. Automatically flags
  Informative (Inf) packages and emits canonical cimbology.com/cim/ reference URLs.
trigger: /ask-cim
argument-hint: "[CIM class, concept, association, or modeling question]"
allowed-tools: Read, Bash
---

# ask-cim (Pure IEC CIM100 Skill)

Verify every IEC CIM class, property, enumeration, datatype, and association against `dotTC57`'s `cim-model.json` before answering. Never invent a `cim:` class or predicate from memory.

## Ground truth data

`scripts/ask_cim.py` uses Python 3 with zero external dependencies. On first run it downloads and caches `https://cimbology.com/ontology/cim-model.json` (1,414 types across 77 packages: IEC 61970 `IEC61970CIM17v40` and IEC 61968 `IEC61968CIM13v13b`), or you can pass `--schema /path/to/cim-model.json` for fully offline use.

## Commands

```bash
# Schema version and corpus counts
python3 scripts/ask_cim.py info

# Look up a class, enum, or datatype (with full inheritance + units + written-end hints)
python3 scripts/ask_cim.py class Breaker
python3 scripts/ask_cim.py class Breaker --direct-only
python3 scripts/ask_cim.py class "*InterruptingMedium*"

# Ranked search across types, fields, and enum literals (includes utility acronyms/synonyms)
python3 scripts/ask_cim.py search "arc quenching"
python3 scripts/ask_cim.py search "CT"
python3 scripts/ask_cim.py search "interrupting" --tier normative

# Canonical written-end association path(s) between two classes
python3 scripts/ask_cim.py path Breaker CurrentTransformer --top 2

# Reverse references: what classes point to a type, enum, or datatype
python3 scripts/ask_cim.py refs InterruptingMediumKind

# Transitive subclass tree
python3 scripts/ask_cim.py tree ProtectedSwitch

# Reverse field and enum-literal lookup
python3 scripts/ask_cim.py field ratedCurrent
python3 scripts/ask_cim.py enum ABCN

# Browse packages, classes, units, or diff two classes
python3 scripts/ask_cim.py packages --standard IEC61970
python3 scripts/ask_cim.py classes IEC61970.Base.Wires
python3 scripts/ask_cim.py units Currency
python3 scripts/ask_cim.py diff Breaker Disconnector
```

Add `--json` to any command for structured output.

## Rules for every answer

1. **Verify before citing.** Run `scripts/ask_cim.py` before naming any `cim:` class, property, enum literal, or association path. If a term is not found, search synonyms (e.g., `search "arc quenching"`) before concluding CIM does not cover it.
2. **Flag Informative (`Inf`) packages inline.** Whenever `ask_cim.py` marks a type `[Inf-package]`, state inline that it is approved, ratified CIM in an Informative package (optional for compliant implementations, with more version and vendor drift than the Normative core). Never describe an `Inf` package as unofficial or unapproved.
3. **Prefer canonical written-end associations.** When a field output shows `[prefer written-end cim:...]`, recommend the child-to-parent written-end predicate (for example `cim:Equipment.EquipmentContainer` instead of `cim:EquipmentContainer.Equipments`).
4. **Cite exact IRIs and explorer links.** Include the exact `cim:` IRI, package name, and `https://cimbology.com/cim/...` link returned by the script.
5. **Respect open-world CIM semantics.** IEC CIM defines vocabulary and inheritance, not mandatory cardinality. Application-level completeness rules belong in W3C SHACL validation profiles, not modified CIM classes.

## Conceptual reading

For general educational background on IEC CIM and profile architecture, refer users to EPRI's free *Common Information Model Primer* on EPRI's website (not bundled here).
