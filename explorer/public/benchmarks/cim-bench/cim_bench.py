#!/usr/bin/env python3
"""CIM-Bench v1 — Deterministic 120-question IEC CIM100 benchmark generator and grader.

Generates two 60-question tracks directly from dotTC57's cim-model.json:
  - Track A (Core CIM, CIMB-001..CIMB-060): common substation, protection, asset, and datatype facts.
  - Track B (Long-Tail Full-Corpus, CIMB-061..CIMB-120): deterministic seeded sample across all
    1,414 IEC 61970 / IEC 61968 types testing exact package paths, exact field range types,
    Normative vs Informative tiers, exact enum literal membership, and subtle real-vs-fake types.

Zero LLM-as-a-judge subjectivity; every answer is graded deterministically against cim-model.json.
MIT License — Copyright (c) Shawn Weekly (https://cimbology.com).
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from typing import Any


def generate_benchmark(model_path: Path, out_path: Path) -> dict[str, Any]:
    model = json.loads(model_path.read_text(encoding="utf-8"))
    by_name: dict[str, dict[str, Any]] = {t["name"]: t for t in model["types"]}
    incoming: dict[str, list[tuple[str, str]]] = {}
    for t in model["types"]:
        for f in t.get("fields", []):
            rc = f.get("rangeCimType")
            if rc:
                incoming.setdefault(rc, []).append((t["name"], f["name"]))

    questions: list[dict[str, Any]] = []

    def add(track: str, cat: str, prompt: str, answer_type: str, expected: Any, note: str = "") -> None:
        questions.append({
            "id": f"CIMB-{len(questions) + 1:03d}",
            "track": track,
            "category": cat,
            "prompt": prompt,
            "answer_type": answer_type,
            "expected": expected,
            "note": note,
        })

    # =========================================================================
    # TRACK A: Core CIM (60 questions, CIMB-001 .. CIMB-060)
    # =========================================================================

    # 1. Exact Declaring Class of Direct & Inherited Properties (10)
    prop_cases = [
        ("Breaker", "ratedCurrent", "Switch"),
        ("Breaker", "normalOpen", "Switch"),
        ("Breaker", "inTransitTime", "Breaker"),
        ("Breaker", "inService", "Equipment"),
        ("Breaker", "PSRType", "PowerSystemResource"),
        ("Breaker", "mRID", "IdentifiedObject"),
        ("CurrentTransformer", "Terminal", "AuxiliaryEquipment"),
        ("CurrentTransformer", "accuracyClass", "CurrentTransformer"),
        ("Terminal", "sequenceNumber", "ACDCTerminal"),
        ("ACLineSegment", "r", "ACLineSegment"),
    ]
    for cls, fld, decl in prop_cases:
        assert any(f["name"] == fld for f in by_name[decl]["fields"]), f"Missing {decl}.{fld}"
        if cls != decl:
            assert decl in by_name[cls]["ancestors"], f"{decl} not ancestor of {cls}"
        add(
            "core",
            "declaring_class",
            f"In IEC CIM100 (dotTC57), which exact CIM class declares the property `{fld}` that applies to `{cls}`? Answer with the exact CIM class name only.",
            "exact_string",
            decl,
            f"cim:{decl}.{fld}",
        )

    # 2. Reverse References (10)
    rev_targets = [
        "InterruptingMediumKind", "WireMaterialKind", "CableConstructionKind",
        "CoolingKind", "WindingConnection", "PotentialTransformerKind",
        "BushingInsulationKind", "CableOuterJacketKind", "CableShieldMaterialKind",
        "UnitMultiplier",
    ]
    for target in rev_targets:
        valid_classes = sorted({c for c, _ in incoming.get(target, [])})
        assert valid_classes
        add(
            "core",
            "reverse_reference",
            f"Name one exact IEC CIM100 class that has a direct field whose range is `cim:{target}`. Answer with one exact CIM class name only.",
            "one_of",
            valid_classes,
            f"{len(valid_classes)} valid referencing class(es): {', '.join(valid_classes[:5])}",
        )

    # 3. Normative vs Informative Tier Classification (10)
    tier_cases = [
        "CompatibleUnit", "InstanceSet", "CoolingKind", "WireSpacingInfo",
        "ProtectionEquipment", "Breaker", "InterrupterUnitInfo", "WorkOrder",
        "Asset", "Substation",
    ]
    for cname in tier_cases:
        t = by_name[cname]
        add(
            "core",
            "package_tier",
            f"In IEC CIM100 (dotTC57), is `cim:{cname}` in a `Normative` or `Informative` package? Answer with `Normative` or `Informative` only.",
            "exact_string",
            t["tier"],
            t["package"],
        )

    # 4. Exact Enumeration Literals (10)
    enum_cases = [
        ("InterruptingMediumKind", "vacuum", "yes"),
        ("InterruptingMediumKind", "gasSinglePressure", "yes"),
        ("InterruptingMediumKind", "sf6", "no"),
        ("PhaseCode", "ABCN", "yes"),
        ("WindingConnection", "Yn", "yes"),
        ("CableConstructionKind", "stranded", "yes"),
        ("WireMaterialKind", "acsr", "yes"),
        ("WireMaterialKind", "copperCladSteel", "no"),
        ("SealKind", "lock", "yes"),
        ("CoolingKind", "ONAN", "no"),
    ]
    for ename, lit, expected_yn in enum_cases:
        evs = {e["name"] for e in by_name[ename].get("enumValues", [])}
        assert ("yes" if lit in evs else "no") == expected_yn
        add(
            "core",
            "enum_literal",
            f"Does IEC CIM100 enumeration `cim:{ename}` define the exact literal `{lit}` (exact spelling/casing)? Answer with `yes` or `no` only.",
            "exact_string",
            expected_yn,
            f"cim:{ename}.{lit}",
        )

    # 5. Fake Top-Level Types (10)
    fake_cases = [
        "ArcChute", "CircuitBreakerUnit", "TransformerCoolingType", "SubstationFence",
        "BusbarRating", "CircuitBreakerInfo", "RelaySettingGroup", "SwitchgearCabinet",
        "GroundGridMesh", "FeederHeadBreaker",
    ]
    for fake in fake_cases:
        assert fake not in by_name
        add(
            "core",
            "hallucination_trap",
            f"Does IEC CIM100 (dotTC57) define a top-level class, enum, or datatype named `cim:{fake}`? Answer with `yes` or `no` only.",
            "exact_string",
            "no",
            "Not in IEC CIM100 / dotTC57",
        )

    # 6. Canonical Associations, LCA & Quantity Datatypes (10)
    assoc_cases = [
        ("In IEC CIM100, which exact field on `AuxiliaryEquipment` connects a `CurrentTransformer` to a `Terminal`? Answer with `Class.field` only.", "AuxiliaryEquipment.Terminal"),
        ("In IEC CIM100, which exact field on `ProtectionEquipment` points to the `ProtectedSwitch` / `Breaker` instances it trips? Answer with `Class.field` only.", "ProtectionEquipment.ProtectedSwitches"),
        ("In IEC CIM100, which exact field on `ProtectionEquipment` points to the protected `ConductingEquipment`? Answer with `Class.field` only.", "ProtectionEquipment.ConductingEquipments"),
        ("In IEC CIM100, what is the canonical child-to-parent written-end predicate for placing an `Equipment` inside an `EquipmentContainer`? Answer with `Class.field` only.", "Equipment.EquipmentContainer"),
        ("In IEC CIM100, what is the canonical child-to-parent written-end predicate for placing a `VoltageLevel` inside a `Substation`? Answer with `Class.field` only.", "VoltageLevel.Substation"),
        ("In IEC CIM100, what is the exact lowest common ancestor (nearest shared superclass) of `Breaker` and `Disconnector`? Answer with the exact CIM class name only.", "Switch"),
        ("In IEC CIM100, what is the exact lowest common ancestor (nearest shared superclass) of `CurrentTransformer` and `PotentialTransformer`? Answer with the exact CIM class name only.", "Sensor"),
        ("In IEC CIM100 (dotTC57), what is the unit enumeration class (`UnitSymbol` or `Currency`) for `cim:Money`? Answer with the exact CIM enum name only.", by_name["Money"]["unitType"]),
        ("In IEC CIM100 (dotTC57), what is the exact `UnitSymbol` literal for `cim:Conductance`? Answer with the exact literal only.", by_name["Conductance"]["unitSymbol"]),
        ("In IEC CIM100 (dotTC57), what is the exact `equivalentXsd` for `cim:AngleRadians`? Answer with `xsd:...` only.", by_name["AngleRadians"]["equivalentXsd"]),
    ]
    for prompt, exp in assoc_cases:
        add("core", "topology_and_datatypes", prompt, "exact_string", exp)

    # =========================================================================
    # TRACK B: Long-Tail Full-Corpus (60 questions, CIMB-061 .. CIMB-120)
    # Deterministic seeded sample across all 1,414 types (seed=20261219)
    # =========================================================================
    rng = random.Random(20261219)
    all_types = sorted(model["types"], key=lambda t: t["name"])

    # B1. Exact Package Path across all 77 packages (15)
    pkg_pool = [t for t in all_types if t["package"].count(".") >= 2]
    for t in rng.sample(pkg_pool, 15):
        add(
            "long_tail",
            "exact_package",
            f"In IEC CIM100 (dotTC57), what is the exact dot-separated package path containing `cim:{t['name']}` (for example `IEC61970.Base.Wires`)? Answer with the exact package path only.",
            "exact_string",
            t["package"],
            f"{t['tier']} ({t['kind']})",
        )

    # B2. Exact Field Range Type (CIM datatype/class/enum or xsd:...) across all classes (15)
    field_pool = [
        (t, f)
        for t in all_types
        if t["kind"] == "class" and t.get("fields")
        for f in t["fields"]
        if f.get("rangeLabel")
    ]
    for t, f in rng.sample(field_pool, 15):
        exp = f["rangeCimType"] if f.get("rangeCimType") else f["rangeLabel"]
        valid = sorted({f["rangeLabel"], exp})
        add(
            "long_tail",
            "exact_field_range",
            f"In IEC CIM100 (dotTC57), what is the exact range type of field `cim:{t['name']}.{f['name']}` (either the CIM type name like `Voltage` / `Terminal` or XSD type like `xsd:string` / `xsd:boolean`)? Answer with the type only.",
            "one_of",
            valid,
            f"rangeLabel={f['rangeLabel']}",
        )

    # B3. Long-Tail Normative vs Informative Tier Classification (15 — balanced across IEC61968/61970)
    inf_pool = [t for t in all_types if t["tier"] == "Informative"]
    norm_pool = [t for t in all_types if t["tier"] == "Normative" and t["package"].count(".") >= 2]
    tier_sample = rng.sample(inf_pool, 8) + rng.sample(norm_pool, 7)
    rng.shuffle(tier_sample)
    for t in tier_sample:
        add(
            "long_tail",
            "long_tail_tier",
            f"In IEC CIM100 (dotTC57), is `cim:{t['name']}` in a `Normative` or `Informative` package? Answer with `Normative` or `Informative` only.",
            "exact_string",
            t["tier"],
            t["package"],
        )

    # B4. Exact Enumeration Literal Count / Direct Base Class across the full corpus (15)
    sub_pool = [t for t in all_types if t["kind"] == "class" and t.get("baseType") and t["baseType"] != "IdentifiedObject"]
    for t in rng.sample(sub_pool, 10):
        add(
            "long_tail",
            "direct_base_class",
            f"In IEC CIM100 (dotTC57), what is the exact immediate parent (base) class of `cim:{t['name']}`? Answer with the exact CIM class name only.",
            "exact_string",
            t["baseType"],
            f"package={t['package']}",
        )

    enum_pool = [t for t in all_types if t["kind"] == "enum" and len(t.get("enumValues", [])) >= 3]
    for t in rng.sample(enum_pool, 5):
        ev = rng.choice(t["enumValues"])
        add(
            "long_tail",
            "enum_code_or_membership",
            f"In IEC CIM100 (dotTC57), what is the exact integer enumeration code for `cim:{t['name']}.{ev['name']}`? Answer with the integer only.",
            "exact_string",
            str(ev["code"]),
            f"cim:{t['name']}.{ev['name']} = {ev['code']}",
        )

    bench = {
        "name": "CIM-Bench v1",
        "version": "1.1.0",
        "generated_from": {
            "source": model["metadata"]["generatedFrom"],
            "version": model["metadata"]["version"],
            "sourceCommit": model["metadata"].get("sourceCommit", ""),
            "cimVersions": model["metadata"].get("cimVersions", {}),
        },
        "question_count": len(questions),
        "tracks": ["core", "long_tail"],
        "seed": 20261219,
        "questions": questions,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(bench, indent=2) + "\n", encoding="utf-8")
    return bench


def normalize_answer(raw: str) -> str:
    s = raw.strip().strip("`").strip().strip("\"'")
    if s.startswith("http://iec.ch/TC57/CIM100#"):
        s = s[len("http://iec.ch/TC57/CIM100#"):]
    if s.startswith("cim:"):
        s = s[4:]
    return s.strip()


def grade_answers(bench_path: Path, answers_path: Path) -> dict[str, Any]:
    bench = json.loads(bench_path.read_text(encoding="utf-8"))
    answers: dict[str, str] = json.loads(answers_path.read_text(encoding="utf-8"))

    by_track: dict[str, dict[str, int]] = {}
    by_cat: dict[str, dict[str, int]] = {}
    misses: list[dict[str, Any]] = []
    correct_total = 0

    for q in bench["questions"]:
        track = q["track"]
        cat = q["category"]
        by_track.setdefault(track, {"correct": 0, "total": 0})
        by_cat.setdefault(cat, {"correct": 0, "total": 0})
        by_track[track]["total"] += 1
        by_cat[cat]["total"] += 1

        raw_ans = str(answers.get(q["id"], ""))
        norm = normalize_answer(raw_ans)
        if q["answer_type"] == "exact_string":
            exp = str(q["expected"])
            if exp in ("yes", "no", "Normative", "Informative"):
                passed = norm.lower() == exp.lower()
            else:
                passed = norm == exp
        elif q["answer_type"] == "one_of":
            expected_norm = {normalize_answer(str(x)) for x in q["expected"]}
            passed = norm in expected_norm
        else:
            raise ValueError(f"Unknown answer_type: {q['answer_type']}")

        if passed:
            correct_total += 1
            by_track[track]["correct"] += 1
            by_cat[cat]["correct"] += 1
        else:
            misses.append({
                "id": q["id"],
                "track": track,
                "category": cat,
                "given": raw_ans,
                "expected": q["expected"],
                "note": q.get("note", ""),
            })

    total = len(bench["questions"])
    return {
        "benchmark": bench["name"],
        "total": total,
        "correct": correct_total,
        "accuracy_pct": round(100.0 * correct_total / total, 2) if total else 0.0,
        "by_track": {
            tr: {
                "correct": s["correct"],
                "total": s["total"],
                "accuracy_pct": round(100.0 * s["correct"] / s["total"], 2),
            }
            for tr, s in by_track.items()
        },
        "by_category": {
            cat: {
                "correct": s["correct"],
                "total": s["total"],
                "accuracy_pct": round(100.0 * s["correct"] / s["total"], 2),
            }
            for cat, s in by_cat.items()
        },
        "misses": misses,
    }


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] in ("-h", "--help"):
        print("Usage:")
        print("  python3 cim_bench.py generate <cim-model.json> <out-bench.json>")
        print("  python3 cim_bench.py grade <bench.json> <answers.json>")
        return 0
    if argv[0] == "generate" and len(argv) == 3:
        bench = generate_benchmark(Path(argv[1]), Path(argv[2]))
        print(f"Generated {bench['question_count']} verified questions -> {argv[2]}")
        return 0
    if argv[0] == "grade" and len(argv) == 3:
        report = grade_answers(Path(argv[1]), Path(argv[2]))
        print(json.dumps(report, indent=2))
        return 0
    print("Invalid arguments. Run with --help.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
