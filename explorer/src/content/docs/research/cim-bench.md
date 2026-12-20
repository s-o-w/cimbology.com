---
title: "CIM-Bench v1: Measuring LLM Guessing on IEC CIM100"
description: Deterministic 120-question IEC CIM100 benchmark comparing ungrounded LLMs against ask-cim grounded lookups across Core CIM and Long-Tail full-corpus queries.
---

Modern frontier LLMs no longer fail on textbook `cim:Breaker` or `cim:Substation` trivia. That fluency is exactly what makes ungrounded CIM generation risky in real engineering pipelines: a model looks authoritative enough to trust, then silently misclassifies Normative vs. Informative packages, collapses intermediate inheritance layers, picks the wrong unit datatype (`PU` vs. `PerCent`), or invents enumeration values once you leave the top 30 classes.

**CIM-Bench v1** is an open, deterministic 120-question benchmark generated directly from [`dotTC57`'s `cim-model.json`](/ontology/cim-model.json) (`IEC61970CIM17v40` and `IEC61968CIM13v13b`) with a zero-subjectivity automated grader (no LLM-as-a-judge).

- **Benchmark Dataset (120 questions):** [`/benchmarks/cim-bench/cim-bench-v1.json`](/benchmarks/cim-bench/cim-bench-v1.json)
- **Generator & Grader Script (Python 3 stdlib):** [`/benchmarks/cim-bench/cim_bench.py`](/benchmarks/cim-bench/cim_bench.py)
- **Raw Graded Results JSON:** [`/benchmarks/cim-bench/results-v1.json`](/benchmarks/cim-bench/results-v1.json)

## Headline Results (120 Questions)

All three runs were evaluated against the exact same 120-question set (`seed=20261219`):

| Condition | Track A: Core CIM (60) | Track B: Long-Tail Full-Corpus (60) | Overall (120) | Total Misses |
|---|---:|---:|---:|---:|
| **Ungrounded Fast LLM** (parametric memory only) | 58 / 60 (**96.67%**) | 47 / 60 (**78.33%**) | 105 / 120 (**87.50%**) | 15 |
| **Ungrounded Frontier LLM** (parametric memory only) | 58 / 60 (**96.67%**) | 52 / 60 (**86.67%**) | 110 / 120 (**91.67%**) | 10 |
| **Fast LLM + [`ask-cim`](/research/ask-cim/)** (grounded on `cim-model.json`) | **60 / 60 (100.0%)** | **60 / 60 (100.0%)** | **120 / 120 (100.0%)** | **0** |

The key takeaway is simple: **grounding a smaller, faster model against a 3 MB deterministic schema index beats a larger ungrounded frontier model by +8.33 percentage points overall and +13.33 percentage points on the long tail.**

## Breakdown by Category

| Track | Category | Questions | Ungrounded Fast | Ungrounded Frontier | Fast + `ask-cim` |
|---|---|---:|---:|---:|---:|
| Core | Declaring Class of Direct/Inherited Fields | 10 | 100.0% | 100.0% | **100.0%** |
| Core | Reverse References (Class Referencing Enum/Type) | 10 | 100.0% | 100.0% | **100.0%** |
| Core | Normative vs. Informative (`Inf`) Package Tier | 10 | 90.0% | 80.0% | **100.0%** |
| Core | Exact Enumeration Literal Membership | 10 | 90.0% | 100.0% | **100.0%** |
| Core | Fake Top-Level Type Hallucination Traps | 10 | 100.0% | 100.0% | **100.0%** |
| Core | Canonical Associations, LCA & Quantity Datatypes | 10 | 100.0% | 100.0% | **100.0%** |
| Long-Tail | Exact Dot-Separated Package Path (77 packages) | 15 | 80.0% | 86.67% | **100.0%** |
| Long-Tail | Exact Field Range Type (across 8,022 fields) | 15 | 93.33% | 100.0% | **100.0%** |
| Long-Tail | Long-Tail Normative vs. Informative Tier | 15 | 86.67% | 86.67% | **100.0%** |
| Long-Tail | Immediate Base Class (Inheritance) | 10 | 60.0% | 80.0% | **100.0%** |
| Long-Tail | Exact Enumeration Integer Codes | 5 | 40.0% | 60.0% | **100.0%** |

## Real Failure Modes Caught in Ungrounded Runs

Even on a relatively compact 120-question suite, ungrounded models produced concrete errors that break real parsers, SHACL shapes, and utility exchange contracts:

1. **Silent Normative vs. Informative (`[Inf-package]`) flips:** Both ungrounded models misclassified Normative `cim:WorkOrder` (`IEC61968.Work`) as Informative and misclassified Informative HVDC dynamics classes `cim:VDCOL` and `cim:Qmode` (`InfHVDCDynamics`) as Normative. The ungrounded frontier model also misclassified Normative `cim:InterrupterUnitInfo` (`IEC61968.AssetInfo`) as Informative.
2. **Collapsed intermediate base classes:** Both ungrounded models skipped intermediate ancestors and guessed `IdentifiedObject` for `cim:ErpJournalEntry` (actual base class: `ErpIdentifiedObject`) and missed `cim:BusinessCase` (actual base class: `WorkDocument`). The fast model also missed `TemperaturePolynomialLimit` (`EnvironmentalDependentLimit`) and `CUContractorItem` (`WorkIdentifiedObject`).
3. **Wrong datatype and enum membership:** The ungrounded fast model guessed `PU` instead of `PerCent` for `ShortCircuitTest.voltage`, placed Informative `cim:Ratio` (`IEC61968.InfIEC61968.InfCommon`) into Normative `IEC61970.Base.Domain`, and answered `no` on `WireMaterialKind.acsr` (which is a real CIM literal).
4. **Package path drift and guessed enum codes:** Both ungrounded models misplaced `OilTemperatureSource` and `TAPPIStandard` (guessing `IEC61968.Assets` or `IEC61968.AssetMeas` instead of `IEC61968.AssetInfo.Assets`) and missed exact integer enum codes (`OilAnalysisMetalsAnalogKind.titanium = 23`, `MeasuringPeriodKind.rollingBlock15MinIntvl3MinSubIntvl = 72`).

## Run CIM-Bench Yourself

Every question and expected answer is generated programmatically from `cim-model.json` so anyone can audit the suite or grade other cloud and local models:

```bash
# Regenerate the 120-question benchmark from cim-model.json (deterministic seed 20261219)
python3 cim_bench.py generate cim-model.json cim-bench-v1.json

# Grade any JSON map of {"CIMB-001": "...", ..., "CIMB-120": "..."}
python3 cim_bench.py grade cim-bench-v1.json my-model-answers.json
```

Want your own coding agent to stop guessing on IEC CIM? Install the free zero-dependency [`ask-cim` skill](/research/ask-cim/).
