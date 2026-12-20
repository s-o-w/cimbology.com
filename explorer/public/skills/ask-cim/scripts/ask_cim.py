#!/usr/bin/env python3
"""ask-cim — Fast, zero-dependency IEC CIM100 (IEC 61970/61968) lookup, search, and pathfinding CLI.

Powered by dotTC57's cim-model.json (https://cimbology.com/ontology/cim-model.json).
Works offline once cached locally, or point --schema at any cim-model.json file.
MIT License — Copyright (c) Shawn Weekly (https://cimbology.com).
"""
from __future__ import annotations

import fnmatch
import heapq
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

CIM_NAMESPACE = "http://iec.ch/TC57/CIM100#"
EXPLORER_BASE = "https://cimbology.com/cim"
DEFAULT_REMOTE_URL = "https://cimbology.com/ontology/cim-model.json"
INF_CAVEAT = (
    "[Inf-package] Informative, not Normative -- approved/ratified CIM, optional for "
    "compliant implementations, expect more version/vendor drift than the normative core."
)

WRITTEN_END_TABLE: dict[str, tuple[str, str, str]] = {
    "cim:EquipmentContainer.Equipments": ("cim:Equipment.EquipmentContainer", "Equipment", "EquipmentContainer"),
    "cim:Substation.VoltageLevels": ("cim:VoltageLevel.Substation", "VoltageLevel", "Substation"),
    "cim:VoltageLevel.Bays": ("cim:Bay.VoltageLevel", "Bay", "VoltageLevel"),
    "cim:Substation.Bays": ("cim:Bay.Substation", "Bay", "Substation"),
    "cim:GeographicalRegion.Regions": ("cim:SubGeographicalRegion.Region", "SubGeographicalRegion", "GeographicalRegion"),
    "cim:SubGeographicalRegion.Substations": ("cim:Substation.Region", "Substation", "SubGeographicalRegion"),
    "cim:SubGeographicalRegion.Lines": ("cim:Line.Region", "Line", "SubGeographicalRegion"),
    "cim:BaseVoltage.ConductingEquipment": ("cim:ConductingEquipment.BaseVoltage", "ConductingEquipment", "BaseVoltage"),
    "cim:PowerTransformer.PowerTransformerEnd": ("cim:PowerTransformerEnd.PowerTransformer", "PowerTransformerEnd", "PowerTransformer"),
    "cim:AssetInfo.PowerSystemResources": ("cim:PowerSystemResource.AssetDatasheet", "PowerSystemResource", "AssetInfo"),
    "cim:DiagramObject.DiagramObjectPoints": ("cim:DiagramObjectPoint.DiagramObject", "DiagramObjectPoint", "DiagramObject"),
    "cim:IdentifiedObject.DiagramObjects": ("cim:DiagramObject.IdentifiedObject", "DiagramObject", "IdentifiedObject"),
    "cim:Location.PositionPoints": ("cim:PositionPoint.Location", "PositionPoint", "Location"),
    "cim:Location.PowerSystemResources": ("cim:PowerSystemResource.Location", "PowerSystemResource", "Location"),
    "cim:TransformerTankInfo.TransformerEndInfos": ("cim:TransformerEndInfo.TransformerTankInfo", "TransformerEndInfo", "TransformerTankInfo"),
}

EXCLUDED_HUBS = {
    "IdentifiedObject", "InstanceSet", "DataSet", "Document", "ConfigurationEvent",
    "DiagramObject", "Diagram", "PSRType", "EquipmentContainer", "ConnectivityNodeContainer",
    "Location", "Measurement", "Control", "WeatherStation", "LimitDependencyModel",
    "PowerSystemResource", "Equipment",
}

DOMAIN_SYNONYMS: list[tuple[str, list[str]]] = [
    ("ct", ["CurrentTransformer"]),
    ("current transformer", ["CurrentTransformer"]),
    ("pt", ["PotentialTransformer"]),
    ("vt", ["PotentialTransformer"]),
    ("cvt", ["PotentialTransformer"]),
    ("ccvt", ["PotentialTransformer"]),
    ("potential transformer", ["PotentialTransformer"]),
    ("voltage transformer", ["PotentialTransformer"]),
    ("cb", ["Breaker"]),
    ("ocb", ["Breaker"]),
    ("gcb", ["Breaker"]),
    ("circuit breaker", ["Breaker"]),
    ("dcb", ["DisconnectingCircuitBreaker"]),
    ("oltc", ["RatioTapChanger", "TapChanger"]),
    ("ltc", ["RatioTapChanger", "TapChanger"]),
    ("tap changer", ["RatioTapChanger", "PhaseTapChanger", "TapChanger"]),
    ("tapchanger", ["RatioTapChanger", "PhaseTapChanger", "TapChanger"]),
    ("arc quenching", ["InterruptingMediumKind", "Breaker"]),
    ("interrupting medium", ["InterruptingMediumKind"]),
    ("sf6", ["InterruptingMediumKind", "Breaker"]),
    ("der", ["PowerElectronicsConnection", "BatteryUnit", "PhotoVoltaicUnit"]),
    ("inverter", ["PowerElectronicsConnection"]),
    ("bess", ["BatteryUnit", "PowerElectronicsConnection"]),
    ("battery", ["BatteryUnit"]),
    ("solar", ["PhotoVoltaicUnit", "PowerElectronicsConnection"]),
    ("pv", ["PhotoVoltaicUnit", "PowerElectronicsConnection"]),
    ("wind", ["WindGeneratingUnit", "PowerElectronicsWindUnit"]),
    ("busbar", ["BusbarSection"]),
    ("bus", ["BusbarSection", "TopologicalNode", "ConnectivityNode"]),
    ("arrester", ["SurgeArrester"]),
    ("surge arrester", ["SurgeArrester"]),
    ("lightning arrester", ["SurgeArrester"]),
    ("disconnect", ["Disconnector", "LoadBreakSwitch"]),
    ("isolator", ["Disconnector"]),
    ("abs", ["Disconnector", "LoadBreakSwitch"]),
    ("recloser", ["Recloser"]),
    ("sectionalizer", ["Sectionaliser"]),
    ("fuse", ["Fuse"]),
    ("ground switch", ["GroundDisconnector"]),
    ("earthing switch", ["GroundDisconnector"]),
    ("relay", ["ProtectionEquipment", "CurrentRelay", "SynchrocheckRelay"]),
    ("protection", ["ProtectionEquipment", "CurrentRelay", "SynchrocheckRelay"]),
    ("xfmr", ["PowerTransformer", "PowerTransformerEnd"]),
    ("tx", ["PowerTransformer", "PowerTransformerEnd"]),
    ("transformer", ["PowerTransformer", "PowerTransformerEnd", "TransformerTank"]),
    ("cap bank", ["LinearShuntCompensator", "ShuntCompensator"]),
    ("capacitor", ["LinearShuntCompensator", "ShuntCompensator"]),
    ("reactor", ["SeriesCompensator", "LinearShuntCompensator"]),
    ("svc", ["StaticVarCompensator"]),
    ("scada", ["RemoteUnit", "Analog", "Discrete", "Measurement"]),
    ("rtu", ["RemoteUnit"]),
    ("telemetry", ["Measurement", "Analog", "Discrete"]),
    ("meter", ["Meter", "EndDevice", "UsagePoint"]),
    ("ami", ["Meter", "EndDevice", "UsagePoint"]),
    ("feeder", ["Feeder", "ACLineSegment", "Line"]),
    ("overhead line", ["ACLineSegment", "OverheadWireInfo"]),
    ("cable", ["CableInfo", "ConcentricNeutralCableInfo", "TapeShieldCableInfo", "ACLineSegment"]),
    ("conductor", ["Conductor", "ACLineSegment", "WireInfo"]),
    ("substation", ["Substation", "VoltageLevel", "Bay"]),
    ("yard", ["Substation", "VoltageLevel", "Bay"]),
    ("bushing", ["Bushing", "BushingInfo"]),
    ("hvdc", ["DCLineSegment", "CsConverter", "VsConverter", "DCSubstation"]),
    ("bil", ["SurgeArrester", "BaseVoltage", "BushingInfo"]),
    ("cooling", ["CoolingKind", "TransformerTankInfo", "PowerTransformerInfo"]),
    ("winding", ["PowerTransformerEnd", "TransformerEndInfo", "WindingConnection"]),
    ("vector group", ["PowerTransformer", "WindingConnection"]),
    ("phase", ["PhaseCode", "SinglePhaseKind"]),
    ("clearance", ["WireSpacingInfo", "PositionPoint", "Location"]),
]


def strip_prefix(s: str) -> str:
    s = s.strip()
    if s.startswith(CIM_NAMESPACE):
        return s[len(CIM_NAMESPACE):]
    if s.startswith("cim:"):
        return s[4:]
    return s


def explorer_url_type(t: dict[str, Any]) -> str:
    pkg = t["package"].lower().replace(".", "/")
    return f"{EXPLORER_BASE}/{pkg}/{t['name'].lower()}/"


def explorer_url_pkg(pkg_id: str) -> str:
    return f"{EXPLORER_BASE}/{pkg_id.lower().replace('.', '/')}/"


def tier_rank(tier: str) -> int:
    return 0 if tier == "Normative" else 1


def split_camel(ident: str) -> list[str]:
    parts = re.findall(r"[A-Z]+(?=[A-Z][a-z]|\d|\b)|[A-Z]?[a-z]+|\d+", ident)
    return [p.lower() for p in parts]


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = curr
    return prev[-1]


def truncate(text: str, limit: int = 200) -> str:
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def resolve_schema_path(explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit).expanduser()
        if not p.is_file():
            raise SystemExit(f"ERROR: schema file not found: {p}")
        return p

    env_path = os.environ.get("ASK_CIM_SCHEMA")
    if env_path:
        p = Path(env_path).expanduser()
        if p.is_file():
            return p

    script_dir = Path(__file__).resolve().parent
    candidates = [
        script_dir.parent / "reference" / "cim-model.json",
        script_dir / "cim-model.json",
    ]
    for c in candidates:
        if c.is_file():
            return c

    cache_dir = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "ask-cim"
    cached = cache_dir / "cim-model.json"
    if cached.is_file():
        return cached

    cache_dir.mkdir(parents=True, exist_ok=True)
    print(f"Downloading cim-model.json from {DEFAULT_REMOTE_URL} -> {cached} ...", file=sys.stderr)
    try:
        urllib.request.urlretrieve(DEFAULT_REMOTE_URL, cached)
    except Exception as exc:
        raise SystemExit(
            f"ERROR: could not download {DEFAULT_REMOTE_URL}: {exc}\n"
            "Download cim-model.json manually and pass --schema <path>."
        ) from exc
    return cached


class CimSchema:
    def __init__(self, data: dict[str, Any]) -> None:
        self.metadata: dict[str, Any] = data["metadata"]
        self.packages: list[dict[str, Any]] = data["packages"]
        self.types: list[dict[str, Any]] = data["types"]
        self.by_name: dict[str, dict[str, Any]] = {t["name"]: t for t in self.types}
        self.by_lower: dict[str, dict[str, Any]] = {t["name"].lower(): t for t in self.types}
        self.incoming: dict[str, list[dict[str, Any]]] = {}
        for t in self.types:
            url = explorer_url_type(t)
            for f in t.get("fields", []):
                target = f.get("rangeCimType")
                if target:
                    curie = f"cim:{f['declaringClass']}.{f['name']}"
                    we = WRITTEN_END_TABLE.get(curie)
                    self.incoming.setdefault(target, []).append({
                        "from_class": t["name"],
                        "from_package": t["package"],
                        "from_tier": t["tier"],
                        "field_name": f["name"],
                        "field_iri": f["iri"],
                        "is_datatype_property": f["isDatatypeProperty"],
                        "written_end_replacement": we[0] if we else None,
                        "summary": f.get("summary", ""),
                        "explorer_url": url,
                    })
        for lst in self.incoming.values():
            lst.sort(key=lambda r: (tier_rank(r["from_tier"]), r["from_class"], r["field_name"]))

    def get_type(self, name_or_iri: str) -> dict[str, Any] | None:
        short = strip_prefix(name_or_iri)
        return self.by_name.get(short) or self.by_lower.get(short.lower())

    def ancestors(self, name: str) -> list[str]:
        t = self.get_type(name)
        if not t:
            return []
        # cim-model.json stores ancestors root-to-parent; reverse to immediate-parent-to-root
        return list(reversed(t.get("ancestors", [])))

    def all_subclasses(self, name: str) -> list[str]:
        root = self.get_type(name)
        if not root:
            return []
        seen: set[str] = set()
        stack = list(root.get("directSubclasses", []))
        out: list[str] = []
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            t = self.by_name.get(cur)
            if t:
                out.append(t["name"])
                stack.extend(t.get("directSubclasses", []))
        out.sort()
        return out

    def subclass_tree(self, name: str) -> dict[str, Any] | None:
        root = self.get_type(name)
        if not root:
            return None
        visited: set[str] = set()

        def build(t: dict[str, Any]) -> dict[str, Any]:
            visited.add(t["name"])
            children = []
            for sub in sorted(t.get("directSubclasses", [])):
                if sub not in visited and sub in self.by_name:
                    children.append(build(self.by_name[sub]))
            return {
                "name": t["name"],
                "package": t["package"],
                "tier": t["tier"],
                "explorer_url": explorer_url_type(t),
                "children": children,
            }

        return build(root)

    def properties_of(self, name: str, include_inherited: bool = True) -> list[dict[str, Any]]:
        t = self.get_type(name)
        if not t:
            return []
        by_iri: dict[str, dict[str, Any]] = {}

        def add_from(ty: dict[str, Any], inherited_from: str | None) -> None:
            for f in ty.get("fields", []):
                if f["iri"] in by_iri:
                    continue
                rt = self.by_name.get(f.get("rangeCimType") or "")
                is_qty = rt is not None and rt["kind"] == "quantityDatatype"
                curie = f"cim:{f['declaringClass']}.{f['name']}"
                we = WRITTEN_END_TABLE.get(curie)
                by_iri[f["iri"]] = {
                    "field": f,
                    "unit_type": rt.get("unitType") if is_qty else None,
                    "unit_symbol": rt.get("unitSymbol") if is_qty else None,
                    "unit_multiplier": rt.get("unitMultiplier") if is_qty else None,
                    "inherited_from": inherited_from,
                    "written_end_replacement": we[0] if we else None,
                }

        add_from(t, None)
        if include_inherited:
            for anc in self.ancestors(t["name"]):
                anc_t = self.by_name.get(anc)
                if anc_t:
                    add_from(anc_t, anc_t["name"])
        return [by_iri[k] for k in sorted(by_iri)]

    def match_types(self, pattern: str) -> list[dict[str, Any]]:
        pat = strip_prefix(pattern)
        if "*" not in pat and "?" not in pat:
            t = self.get_type(pattern)
            return [t] if t else []
        pat_l = pat.lower()
        hits = [t for t in self.types if fnmatch.fnmatchcase(t["name"].lower(), pat_l)]
        hits.sort(key=lambda t: (tier_rank(t["tier"]), t["name"]))
        return hits

    def suggest_types(self, query: str, limit: int = 6) -> list[str]:
        q = strip_prefix(query).lower()
        if not q:
            return []
        terms = q.split()
        syn = self._synonym_targets(q, terms)
        max_dist = max(2, min(5, len(q) // 2))
        scored: list[tuple[int, int, str]] = []
        seen: set[str] = set()
        for target in syn:
            t = self.by_name.get(target)
            if t and t["name"] not in seen:
                seen.add(t["name"])
                scored.append((0, tier_rank(t["tier"]), t["name"]))
        for t in self.types:
            if t["name"] in seen:
                continue
            nl = t["name"].lower()
            if q in nl or nl in q:
                scored.append((1 + min(4, abs(len(nl) - len(q))), tier_rank(t["tier"]), t["name"]))
            else:
                d = levenshtein(q, nl)
                if d <= max_dist:
                    scored.append((2 + d, tier_rank(t["tier"]), t["name"]))
        scored.sort()
        return [name for _, _, name in scored[:limit]]

    @staticmethod
    def _synonym_targets(q_lower: str, terms: list[str]) -> dict[str, str]:
        out: dict[str, str] = {}
        for alias, targets in DOMAIN_SYNONYMS:
            matched = (
                q_lower == alias
                or (" " in alias and alias in q_lower)
                or (" " not in alias and alias in terms)
            )
            if matched:
                for tgt in targets:
                    out.setdefault(tgt, f"synonym:{alias}")
        return out

    def search_all(
        self,
        query: str,
        hit_kind: str | None = None,
        type_kind: str | None = None,
        tier: str | None = None,
        standard: str | None = None,
        package_prefix: str | None = None,
        limit: int = 25,
    ) -> list[dict[str, Any]]:
        q = query.strip().lower()
        terms = q.split()
        if not terms:
            return []
        syn = self._synonym_targets(q, terms)

        def collect(require_all: bool) -> list[dict[str, Any]]:
            hits: list[dict[str, Any]] = []
            pkg_norm = package_prefix.strip().rstrip(".").lower() if package_prefix else None
            for t in self.types:
                if tier and t["tier"].lower() != tier:
                    continue
                if type_kind and t["kind"].lower() != type_kind:
                    continue
                if standard and t["standard"].lower() != standard.lower():
                    continue
                if pkg_norm:
                    tp = t["package"].lower()
                    if tp != pkg_norm and not tp.startswith(pkg_norm + "."):
                        continue
                url = explorer_url_type(t)
                boost = 12 if t["tier"] == "Normative" else 0

                if hit_kind in (None, "type"):
                    nl = t["name"].lower()
                    tokens = split_camel(t["name"])
                    pl = t["package"].lower()
                    sl = t.get("summary", "").lower()
                    score = 0
                    reasons: list[str] = []
                    if t["name"] in syn:
                        score += 95
                        reasons.append(syn[t["name"]])
                    if nl == q:
                        score += 120
                        reasons.append("exact-name")
                    elif q in nl:
                        score += 55
                        reasons.append("name")
                    matched = 0
                    for term in terms:
                        hit = False
                        if term in tokens:
                            score += 32
                            hit = True
                            if "name-token" not in reasons:
                                reasons.append("name-token")
                        elif term in nl:
                            score += 24
                            hit = True
                            if "name" not in reasons:
                                reasons.append("name")
                        if term in pl:
                            score += 10
                            hit = True
                            if "package" not in reasons:
                                reasons.append("package")
                        if term in sl:
                            score += 6
                            hit = True
                            if "summary" not in reasons:
                                reasons.append("summary")
                        if hit:
                            matched += 1
                    ok = (t["name"] in syn or matched == len(terms)) if require_all else (t["name"] in syn or matched > 0)
                    if ok and score > 0:
                        hits.append({
                            "hit_kind": "type",
                            "name": t["name"],
                            "iri": t["iri"],
                            "package": t["package"],
                            "standard": t["standard"],
                            "tier": t["tier"],
                            "type_kind": t["kind"],
                            "summary": t.get("summary", ""),
                            "score": score + boost,
                            "match_reason": "+".join(reasons),
                            "explorer_url": url,
                        })

                if hit_kind in (None, "field"):
                    for f in t.get("fields", []):
                        fnl = f["name"].lower()
                        full_l = f"{t['name'].lower()}.{fnl}"
                        ftoks = split_camel(f["name"])
                        fsl = f.get("summary", "").lower()
                        rl = f.get("rangeLabel", "").lower()
                        score = 0
                        reasons = []
                        if fnl == q or full_l == q:
                            score += 90
                            reasons.append("exact-field")
                        elif q in fnl or q in full_l:
                            score += 45
                            reasons.append("field-name")
                        matched = 0
                        for term in terms:
                            hit = False
                            if term in ftoks:
                                score += 26
                                hit = True
                                if "field-token" not in reasons:
                                    reasons.append("field-token")
                            elif term in fnl:
                                score += 18
                                hit = True
                                if "field-name" not in reasons:
                                    reasons.append("field-name")
                            if term in rl:
                                score += 8
                                hit = True
                            if term in fsl:
                                score += 5
                                hit = True
                                if "field-summary" not in reasons:
                                    reasons.append("field-summary")
                            if hit:
                                matched += 1
                        ok = (matched == len(terms)) if require_all else (matched > 0)
                        if ok and score > 0:
                            hits.append({
                                "hit_kind": "field",
                                "name": f"{t['name']}.{f['name']}",
                                "parent_type": t["name"],
                                "iri": f["iri"],
                                "package": t["package"],
                                "standard": t["standard"],
                                "tier": t["tier"],
                                "summary": f.get("summary", ""),
                                "score": score + boost,
                                "match_reason": "+".join(reasons),
                                "explorer_url": url,
                            })

                if hit_kind in (None, "enum") and t["kind"] == "enum":
                    for ev in t.get("enumValues", []):
                        enl = ev["name"].lower()
                        full_l = f"{t['name'].lower()}.{enl}"
                        etoks = split_camel(ev["name"])
                        esl = ev.get("summary", "").lower()
                        score = 0
                        reasons = []
                        if enl == q or full_l == q:
                            score += 90
                            reasons.append("exact-enum")
                        elif q in enl or q in full_l:
                            score += 45
                            reasons.append("enum-name")
                        matched = 0
                        for term in terms:
                            hit = False
                            if term in etoks:
                                score += 24
                                hit = True
                                if "enum-token" not in reasons:
                                    reasons.append("enum-token")
                            elif term in enl:
                                score += 18
                                hit = True
                                if "enum-name" not in reasons:
                                    reasons.append("enum-name")
                            if term in esl:
                                score += 5
                                hit = True
                                if "enum-summary" not in reasons:
                                    reasons.append("enum-summary")
                            if hit:
                                matched += 1
                        ok = (matched == len(terms)) if require_all else (matched > 0)
                        if ok and score > 0:
                            hits.append({
                                "hit_kind": "enumValue",
                                "name": f"{t['name']}.{ev['name']}",
                                "parent_type": t["name"],
                                "iri": ev["iri"],
                                "package": t["package"],
                                "standard": t["standard"],
                                "tier": t["tier"],
                                "summary": ev.get("summary", ""),
                                "score": score + boost,
                                "match_reason": "+".join(reasons),
                                "explorer_url": url,
                            })
            return hits

        res = collect(True)
        if not res and len(terms) > 1:
            res = collect(False)
        res.sort(key=lambda h: (-h["score"], tier_rank(h["tier"]), h["name"]))
        return res[:limit]

    def explain_paths(
        self, class_a: str, class_b: str, max_paths: int = 3, max_hops: int = 4, include_hubs: bool = False
    ) -> list[dict[str, Any]]:
        ta = self.get_type(class_a)
        tb = self.get_type(class_b)
        if not ta or not tb:
            return []
        start, goal = ta["name"], tb["name"]
        if start == goal:
            return [{"class_a": start, "class_b": goal, "hops": [], "summary": f"{start} is the same CIM class."}]

        def edge_cost(pred: str, tgt: str) -> int:
            if any(k in pred for k in ("Terminal", "ConnectivityNode", "AuxiliaryEquipment", "ProtectionEquipment", "TransformerEnd")) or tgt in ("Terminal", "ConnectivityNode"):
                return 1
            if any(k in pred for k in ("Asset", "Location", "Diagram")):
                return 3
            return 5

        adj: dict[str, list[tuple[int, str, str, str, str]]] = {}
        for ty in self.types:
            if ty["kind"] != "class":
                continue
            for f in ty.get("fields", []):
                if f.get("isDatatypeProperty"):
                    continue
                rname = f.get("rangeCimType")
                rt = self.by_name.get(rname or "")
                if not rt or rt["kind"] != "class":
                    continue
                curie = f"cim:{f['declaringClass']}.{f['name']}"
                if curie in WRITTEN_END_TABLE:
                    pred, subj, obj = WRITTEN_END_TABLE[curie]
                else:
                    subj, obj, pred = ty["name"], rt["name"], curie
                c = edge_cost(pred, obj)
                note = f.get("summary", "")
                adj.setdefault(subj, []).append((c, pred, obj, "forward", note))
                adj.setdefault(obj, []).append((c, pred, subj, "inverse", note))
        for pred, dom, rng in WRITTEN_END_TABLE.values():
            c = edge_cost(pred, rng)
            note = "Canonical written-end association"
            adj.setdefault(dom, []).append((c, pred, rng, "forward", note))
            adj.setdefault(rng, []).append((c, pred, dom, "inverse", note))
        for k in adj:
            seen_e: set[tuple[str, str, str]] = set()
            deduped = []
            for e in sorted(adj[k]):
                key = (e[2], e[1], e[3])
                if key not in seen_e:
                    seen_e.add(key)
                    deduped.append(e)
            adj[k] = deduped

        start_fam = {start, *self.ancestors(start)}
        goal_fam = {goal, *self.ancestors(goal)}

        def is_hub(n: str) -> bool:
            return (not include_hubs) and (n in EXCLUDED_HUBS)

        start_edges = []
        for anc in sorted(start_fam):
            for e in adj.get(anc, []):
                if is_hub(e[2]) and e[2] != goal and e[2] not in goal_fam:
                    continue
                start_edges.append(e)
        start_edges.sort()

        heap: list[tuple[int, int, str, tuple[str, ...], list[tuple[str, str, tuple[int, str, str, str, str]]]]] = [
            (0, 0, start, (start,), [])
        ]
        pops: dict[str, int] = {}
        seen_sigs: set[tuple[tuple[str, str], ...]] = set()
        results: list[dict[str, Any]] = []
        max_pops = max(1, min(24, max_paths * 3))
        expansions = 0

        while heap and expansions < 20000:
            cost, hop_cnt, node, visited, hops = heapq.heappop(heap)
            expansions += 1
            if hop_cnt > 0 and node in goal_fam:
                sig = tuple((e[1], e[3]) for _, _, e in hops)
                if sig not in seen_sigs:
                    seen_sigs.add(sig)
                    total = len(hops)
                    out_hops = []
                    for idx, (fc, tc, e) in enumerate(hops):
                        out_hops.append({
                            "from_class": start if idx == 0 else fc,
                            "to_class": goal if idx + 1 == total else tc,
                            "predicate": e[1],
                            "direction": e[3],
                            "notes": e[4],
                        })
                    summary = " ; ".join(
                        f"{h['from_class']} -[{h['predicate']}]-> {h['to_class']}"
                        if h["direction"] == "forward"
                        else f"{h['from_class']} <-[{h['predicate']}]- {h['to_class']}"
                        for h in out_hops
                    )
                    results.append({"class_a": start, "class_b": goal, "hops": out_hops, "summary": summary})
                    if len(results) >= max_paths:
                        break
                continue
            if pops.get(node, 0) >= max_pops:
                continue
            pops[node] = pops.get(node, 0) + 1
            if hop_cnt >= max_hops:
                continue
            neighbors = start_edges if node == start else [
                e
                for fam in [node, *self.ancestors(node)]
                if not (is_hub(fam) and fam != node)
                for e in adj.get(fam, [])
            ]
            for e in neighbors:
                tgt = e[2]
                is_g = tgt in goal_fam
                if (not is_g and is_hub(tgt)) or (tgt in start_fam and not is_g) or (tgt in visited):
                    continue
                heapq.heappush(heap, (cost + e[0] + 10, hop_cnt + 1, tgt, (*visited, tgt), [*hops, (node, tgt, e)]))
        return results


def print_usage() -> None:
    print(
        """ask-cim — Fast, offline IEC CIM100 (IEC 61970/61968) lookup & graph CLI (powered by dotTC57)

Usage:
  python3 ask_cim.py <command> [args...] [--json] [--schema <cim-model.json>]

Commands:
  info                                   Show CIM versions, counts, and namespaces
  class <name-or-glob> [--direct-only]   Inspect a CIM class, enum, or datatype (supports * wildcards)
  search <query> [filters...]            Ranked search across types, fields, enums + power-systems synonyms
    --kind <type|field|enum> --type-kind <class|enum|quantityDatatype|primitiveDatatype>
    --tier <normative|informative> --standard <IEC61970|IEC61968> --package <prefix> --limit <N>
  path <class_a> <class_b> [opts]        Canonical written-end association path(s)
    --top <K> --max-hops <N> --include-hubs
  refs <type> [--limit <N>]              Reverse references: classes/fields pointing to <type>
  tree <type>                            Full transitive subclass hierarchy rooted at <type>
  field <name-or-glob> [--limit <N>]     Find a CIM field across all classes
  enum <literal-or-glob> [--limit <N>]   Reverse-lookup an enum literal across all 254 enums
  packages [--standard S] [--tier T]     List CIM packages
  classes <package-prefix>               List all CIM types under a package prefix
  units [query]                          List CIM quantity datatypes (filter by symbol, unitType, or name)
  diff <class_a> <class_b>               Compare two classes (LCA, shared ancestors, property diff)"""
    )


def print_tree(node: dict[str, Any], prefix: str, is_last: bool, inf_flag: list[bool]) -> None:
    inf = ""
    if node["tier"] == "Informative":
        inf_flag[0] = True
        inf = " [Inf-package]"
    branch = "" if not prefix else ("└── " if is_last else "├── ")
    print(f"{prefix}{branch}{node['name']}{inf} ({node['package']})")
    next_prefix = "  " if not prefix else (prefix + ("    " if is_last else "│   "))
    kids = node["children"]
    for idx, ch in enumerate(kids):
        print_tree(ch, next_prefix, idx + 1 == len(kids), inf_flag)


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help", "help"):
        print_usage()
        return 0

    as_json = False
    schema_arg: str | None = None
    filtered: list[str] = []
    i = 0
    while i < len(argv):
        if argv[i] == "--json":
            as_json = True
            i += 1
        elif argv[i] == "--schema":
            if i + 1 >= len(argv):
                print("ERROR: --schema requires a path", file=sys.stderr)
                return 1
            schema_arg = argv[i + 1]
            i += 2
        else:
            filtered.append(argv[i])
            i += 1

    if not filtered or filtered[0] in ("-h", "--help"):
        print_usage()
        return 0

    cmd, rest = filtered[0], filtered[1:]
    if any(a in ("-h", "--help") for a in rest):
        print_usage()
        return 0

    schema_path = resolve_schema_path(schema_arg)
    schema = CimSchema(json.loads(schema_path.read_text(encoding="utf-8")))

    def out_json(obj: Any) -> int:
        print(json.dumps(obj, indent=2))
        return 0

    if cmd == "info":
        m = schema.metadata
        if as_json:
            return out_json(m)
        print(f"=== IEC CIM100 Schema ({m['generatedFrom']} v{m['version']}) ===")
        if m.get("sourceCommit"):
            print(f"Source commit: {m['sourceCommit']}")
        for sk, sv in sorted((m.get("cimVersions") or {}).items()):
            print(f"  {sk.upper()}: {sv.get('version', 'unknown')} ({sv.get('date', 'unknown')})")
        print(f"CIM namespace: {m['cimNamespace']}")
        c = m["counts"]
        print(
            f"Counts: {c['totalTypes']} types across {c['totalPackages']} packages "
            f"(IEC61970: {c['iec61970Total']}, IEC61968: {c['iec61968Total']}; "
            f"Normative: {c['normativeTypes']}, Informative: {c['informativeTypes']})"
        )
        print(f"Explorer: {EXPLORER_BASE}/")
        return 0

    if cmd in ("class", "type"):
        direct_only = "--direct-only" in rest
        pos = [a for a in rest if a != "--direct-only"]
        if len(pos) != 1:
            print("Usage: ask_cim.py class <name-or-glob> [--direct-only]", file=sys.stderr)
            return 1
        matches = schema.match_types(pos[0])
        if not matches:
            sugg = schema.suggest_types(pos[0], 6)
            if as_json:
                out_json({"found": False, "query": pos[0], "suggestions": sugg})
                return 1
            print(f"No CIM type matches '{pos[0]}'.", file=sys.stderr)
            if sugg:
                print("Did you mean: " + ", ".join(sugg), file=sys.stderr)
            print(f'Try free-text search: python3 ask_cim.py search "{pos[0]}"', file=sys.stderr)
            return 1
        if as_json:
            return out_json([
                {
                    "type": t,
                    "is_informative": t["tier"] == "Informative",
                    "explorer_url": explorer_url_type(t),
                    "ancestors": schema.ancestors(t["name"]),
                    "all_subclass_count": len(schema.all_subclasses(t["name"])),
                    "incoming_ref_count": len(schema.incoming.get(t["name"], [])),
                    "properties": schema.properties_of(t["name"], not direct_only),
                }
                for t in matches
            ])
        for t in matches:
            print(f"\n=== {t['name']} ({t['kind']}) ===")
            print(f"IRI:      {t['iri']}")
            print(f"Package:  {t['package']} ({t['tier']})")
            print(f"Explorer: {explorer_url_type(t)}")
            if t["tier"] == "Informative":
                print(INF_CAVEAT)
            if t.get("summary"):
                print(f"\n{t['summary']}")
            if t["kind"] == "enum":
                evs = t.get("enumValues", [])
                print(f"\nEnumeration values ({len(evs)}):")
                for ev in evs:
                    cs = f" [code={ev['code']}]" if ev.get("code") is not None else ""
                    s = f": {ev['summary']}" if ev.get("summary") else ""
                    print(f"  - {ev['name']}{cs}{s}")
            elif t["kind"] in ("quantityDatatype", "primitiveDatatype"):
                print(f"\nEquivalent XSD: {t.get('equivalentXsd') or 'none'}")
                if t.get("unitType"):
                    print(f"Unit type:      cim:{t['unitType']}")
                if t.get("unitSymbol"):
                    print(f"Unit symbol:    cim:UnitSymbol.{t['unitSymbol']}")
                if t.get("unitMultiplier"):
                    print(f"Unit mult:      cim:UnitMultiplier.{t['unitMultiplier']}")
            else:
                ancs = schema.ancestors(t["name"])
                if ancs:
                    print(f"\nInheritance: {t['name']} -> " + " -> ".join(ancs))
                dsubs = t.get("directSubclasses", [])
                if dsubs:
                    all_subs = schema.all_subclasses(t["name"])
                    print(f"Subclasses:  {len(dsubs)} direct ({len(all_subs)} total): " + ", ".join(dsubs))
                props = schema.properties_of(t["name"], not direct_only)
                own = sum(1 for p in props if p["inherited_from"] is None)
                print(f"\nFields ({own} own, {len(props) - own} inherited):")
                for p in props:
                    f = p["field"]
                    owner = p["inherited_from"] or t["name"]
                    tags = []
                    if p["unit_symbol"]:
                        tags.append(f"unit={p['unit_symbol']}")
                    elif p["unit_type"]:
                        tags.append(f"unitType={p['unit_type']}")
                    if f.get("constantValue"):
                        tags.append(f"const={f['constantValue']}")
                    if p["written_end_replacement"]:
                        tags.append(f"prefer written-end {p['written_end_replacement']}")
                    tag_s = f" [{'; '.join(tags)}]" if tags else ""
                    summ = f" -- {f['summary']}" if f.get("summary") else ""
                    print(f"  [{owner}] {f['name']}: {f['rangeLabel']}{tag_s}{summ}")
            rc = len(schema.incoming.get(t["name"], []))
            if rc:
                print(f"\nIncoming references: {rc} (run 'ask_cim.py refs {t['name']}' to inspect)")
        return 0

    if cmd == "search":
        hit_kind = type_kind = tier = standard = pkg = None
        limit = 25
        q_parts: list[str] = []
        j = 0
        while j < len(rest):
            if rest[j] == "--kind":
                hit_kind = rest[j + 1].lower(); j += 2
            elif rest[j] == "--type-kind":
                type_kind = rest[j + 1].lower(); j += 2
            elif rest[j] == "--tier":
                tier = rest[j + 1].lower(); j += 2
            elif rest[j] == "--standard":
                standard = rest[j + 1]; j += 2
            elif rest[j] == "--package":
                pkg = rest[j + 1]; j += 2
            elif rest[j] == "--limit":
                limit = int(rest[j + 1]); j += 2
            else:
                q_parts.append(rest[j]); j += 1
        query = " ".join(q_parts).strip()
        if not query:
            print("Usage: ask_cim.py search <query> [filters...]", file=sys.stderr)
            return 1
        hits = schema.search_all(query, hit_kind, type_kind, tier, standard, pkg, limit)
        if as_json:
            return out_json(hits)
        if not hits:
            print(f"No matches for '{query}'.")
            return 0
        print(f"{len(hits)} match(es) for '{query}':")
        any_inf = False
        for h in hits:
            inf = " [Inf-package]" if h["tier"] == "Informative" else ""
            if inf:
                any_inf = True
            kt = {"type": "TYPE", "field": "FIELD", "enumValue": "ENUM"}[h["hit_kind"]]
            print(f"\n[{kt}]{inf} {h['name']} ({h['package']}, score={h['score']}, via {h['match_reason']})")
            print(f"  {h['explorer_url']}")
            if h["summary"]:
                print(f"  {truncate(h['summary'], 200)}")
        if any_inf:
            print(f"\n{INF_CAVEAT}")
        return 0

    if cmd in ("path", "interact"):
        top, max_hops, include_hubs = 3, 4, False
        pos = []
        j = 0
        while j < len(rest):
            if rest[j] == "--top":
                top = int(rest[j + 1]); j += 2
            elif rest[j] == "--max-hops":
                max_hops = int(rest[j + 1]); j += 2
            elif rest[j] == "--include-hubs":
                include_hubs = True; j += 1
            else:
                pos.append(rest[j]); j += 1
        if len(pos) != 2:
            print("Usage: ask_cim.py path <class_a> <class_b> [--top K] [--max-hops N] [--include-hubs]", file=sys.stderr)
            return 1
        paths = schema.explain_paths(pos[0], pos[1], top, max_hops, include_hubs)
        if as_json:
            return out_json(paths)
        if not paths:
            print(f"No association path found between '{pos[0]}' and '{pos[1]}'.", file=sys.stderr)
            return 1
        print(f"{len(paths)} canonical path(s) between {paths[0]['class_a']} and {paths[0]['class_b']}:")
        for idx, p in enumerate(paths, 1):
            print(f"\nPath {idx} ({len(p['hops'])} hop(s)): {p['summary']}")
            for h in p["hops"]:
                if h["notes"]:
                    print(f"  - {h['predicate']} ({h['direction']}): {truncate(h['notes'], 160)}")
        return 0

    if cmd == "refs":
        limit = 50
        pos = []
        j = 0
        while j < len(rest):
            if rest[j] == "--limit":
                limit = int(rest[j + 1]); j += 2
            else:
                pos.append(rest[j]); j += 1
        if len(pos) != 1:
            print("Usage: ask_cim.py refs <type> [--limit N]", file=sys.stderr)
            return 1
        t = schema.get_type(pos[0])
        if not t:
            print(f"Unknown CIM type '{pos[0]}'.", file=sys.stderr)
            return 1
        refs = schema.incoming.get(t["name"], [])
        if as_json:
            return out_json(refs[:limit])
        print(f"{len(refs)} incoming reference(s) to {t['name']} (showing {min(len(refs), limit)}):")
        any_inf = False
        for r in refs[:limit]:
            inf = " [Inf-package]" if r["from_tier"] == "Informative" else ""
            if inf:
                any_inf = True
            we = f" [prefer written-end {r['written_end_replacement']}]" if r["written_end_replacement"] else ""
            print(f"  - {r['from_class']}.{r['field_name']}{inf} ({r['from_package']}){we}")
        if any_inf:
            print(f"\n{INF_CAVEAT}")
        return 0

    if cmd == "tree":
        if len(rest) != 1:
            print("Usage: ask_cim.py tree <type>", file=sys.stderr)
            return 1
        tree = schema.subclass_tree(rest[0])
        if not tree:
            print(f"Unknown CIM type '{rest[0]}'.", file=sys.stderr)
            return 1
        if as_json:
            return out_json(tree)
        print(f"Subclass tree for {tree['name']} ({len(schema.all_subclasses(tree['name']))} total descendant(s)):")
        inf_flag = [False]
        print_tree(tree, "", True, inf_flag)
        if inf_flag[0]:
            print(f"\n{INF_CAVEAT}")
        return 0

    if cmd == "field":
        limit = 50
        pos = []
        j = 0
        while j < len(rest):
            if rest[j] == "--limit":
                limit = int(rest[j + 1]); j += 2
            else:
                pos.append(rest[j]); j += 1
        if len(pos) != 1:
            print("Usage: ask_cim.py field <name-or-glob> [--limit N]", file=sys.stderr)
            return 1
        pat = strip_prefix(pos[0]).lower()
        is_glob = "*" in pat or "?" in pat
        hits = []
        for t in schema.types:
            for f in t.get("fields", []):
                full = f"{f['declaringClass']}.{f['name']}".lower()
                ok = (fnmatch.fnmatchcase(f["name"].lower(), pat) or fnmatch.fnmatchcase(full, pat)) if is_glob else (f["name"].lower() == pat or full == pat)
                if ok:
                    curie = f"cim:{f['declaringClass']}.{f['name']}"
                    we = WRITTEN_END_TABLE.get(curie)
                    hits.append({
                        "declaring_class": t["name"],
                        "package": t["package"],
                        "tier": t["tier"],
                        "field": f,
                        "written_end_replacement": we[0] if we else None,
                        "explorer_url": explorer_url_type(t),
                    })
        hits.sort(key=lambda h: (tier_rank(h["tier"]), h["declaring_class"], h["field"]["name"]))
        if as_json:
            return out_json(hits[:limit])
        print(f"{len(hits)} field match(es) for '{pos[0]}' (showing {min(len(hits), limit)}):")
        for h in hits[:limit]:
            inf = " [Inf-package]" if h["tier"] == "Informative" else ""
            we = f" [prefer written-end {h['written_end_replacement']}]" if h["written_end_replacement"] else ""
            print(f"  - {h['declaring_class']}.{h['field']['name']}: {h['field']['rangeLabel']}{inf}{we} -- {truncate(h['field'].get('summary', ''), 140)}")
        return 0

    if cmd == "enum":
        limit = 50
        pos = []
        j = 0
        while j < len(rest):
            if rest[j] == "--limit":
                limit = int(rest[j + 1]); j += 2
            else:
                pos.append(rest[j]); j += 1
        if len(pos) != 1:
            print("Usage: ask_cim.py enum <literal-or-glob> [--limit N]", file=sys.stderr)
            return 1
        pat = strip_prefix(pos[0]).lower()
        is_glob = "*" in pat or "?" in pat
        hits = []
        for t in schema.types:
            if t["kind"] != "enum":
                continue
            for ev in t.get("enumValues", []):
                full = f"{t['name']}.{ev['name']}".lower()
                ok = (fnmatch.fnmatchcase(ev["name"].lower(), pat) or fnmatch.fnmatchcase(full, pat)) if is_glob else (ev["name"].lower() == pat or full == pat)
                if ok:
                    hits.append({"enum_name": t["name"], "package": t["package"], "tier": t["tier"], "value": ev, "explorer_url": explorer_url_type(t)})
        hits.sort(key=lambda h: (tier_rank(h["tier"]), h["enum_name"], h["value"]["name"]))
        if as_json:
            return out_json(hits[:limit])
        print(f"{len(hits)} enum literal match(es) for '{pos[0]}' (showing {min(len(hits), limit)}):")
        for h in hits[:limit]:
            inf = " [Inf-package]" if h["tier"] == "Informative" else ""
            code = f" [code={h['value']['code']}]" if h["value"].get("code") is not None else ""
            print(f"  - {h['enum_name']}.{h['value']['name']}{code} ({h['package']}){inf} -- {truncate(h['value'].get('summary', ''), 140)}")
        return 0

    if cmd == "packages":
        standard = tier = None
        j = 0
        while j < len(rest):
            if rest[j] == "--standard":
                standard = rest[j + 1]; j += 2
            elif rest[j] == "--tier":
                tier = rest[j + 1].lower(); j += 2
            else:
                print(f"Unknown arg for packages: {rest[j]}", file=sys.stderr)
                return 1
        pkgs = [
            p for p in schema.packages
            if (not standard or p["standard"].lower() == standard.lower())
            and (not tier or p["tier"].lower() == tier)
        ]
        if as_json:
            return out_json(pkgs)
        print(f"{len(pkgs)} package(s):")
        for p in pkgs:
            inf = " [Inf-package]" if p["tier"] == "Informative" else ""
            print(f"  - {p['id']} ({p['typeCount']} types){inf}  {explorer_url_pkg(p['id'])}")
        return 0

    if cmd == "classes":
        if len(rest) != 1:
            print("Usage: ask_cim.py classes <package-prefix>", file=sys.stderr)
            return 1
        pn = rest[0].strip().rstrip(".").lower()
        types = sorted(
            [t for t in schema.types if t["package"].lower() == pn or t["package"].lower().startswith(pn + ".")],
            key=lambda t: (t["package"], t["name"]),
        )
        if as_json:
            return out_json(types)
        print(f"{len(types)} type(s) under '{rest[0]}':")
        for t in types:
            inf = " [Inf-package]" if t["tier"] == "Informative" else ""
            print(f"  - {t['name']} ({t['kind']}, {t['package']}){inf}")
        return 0

    if cmd == "units":
        q = rest[0].strip().lower() if rest else None
        types = sorted(
            [
                t for t in schema.types
                if t["kind"] == "quantityDatatype"
                and (
                    not q
                    or (t.get("unitSymbol") or "").lower() == q
                    or (t.get("unitType") or "").lower() == q
                    or q in t["name"].lower()
                    or q in t.get("summary", "").lower()
                )
            ],
            key=lambda t: t["name"],
        )
        if as_json:
            return out_json(types)
        print(f"{len(types)} quantity datatype(s):")
        for t in types:
            print(
                f"  - {t['name']} (xsd={t.get('equivalentXsd') or '-'}, "
                f"unitType={t.get('unitType') or '-'}, symbol={t.get('unitSymbol') or '-'}) -- {truncate(t.get('summary', ''), 120)}"
            )
        return 0

    if cmd == "diff":
        if len(rest) != 2:
            print("Usage: ask_cim.py diff <class_a> <class_b>", file=sys.stderr)
            return 1
        ta, tb = schema.get_type(rest[0]), schema.get_type(rest[1])
        if not ta or not tb:
            print(f"Could not resolve one or both CIM types: '{rest[0]}', '{rest[1]}'.", file=sys.stderr)
            return 1
        anc_a = [ta["name"], *schema.ancestors(ta["name"])]
        anc_b = {tb["name"], *schema.ancestors(tb["name"])}
        shared_anc = [a for a in anc_a if a in anc_b]
        pa = schema.properties_of(ta["name"], True)
        pb = schema.properties_of(tb["name"], True)
        ia = {p["field"]["iri"] for p in pa}
        ib = {p["field"]["iri"] for p in pb}
        result = {
            "class_a": ta["name"],
            "class_b": tb["name"],
            "lowest_common_ancestor": shared_anc[0] if shared_anc else None,
            "shared_ancestors": shared_anc,
            "shared_property_count": len(ia & ib),
            "only_in_a": [p for p in pa if p["field"]["iri"] not in ib],
            "only_in_b": [p for p in pb if p["field"]["iri"] not in ia],
        }
        if as_json:
            return out_json(result)
        print(f"=== {ta['name']} vs {tb['name']} ===")
        print(f"Lowest common ancestor: {result['lowest_common_ancestor'] or '(none)'}")
        if shared_anc:
            print("Shared ancestors:       " + " -> ".join(shared_anc))
        print(f"Shared properties:      {result['shared_property_count']}")
        print(f"\nOnly in {ta['name']} ({len(result['only_in_a'])}):")
        for p in result["only_in_a"]:
            print(f"  + {p['field']['name']}: {p['field']['rangeLabel']}")
        print(f"\nOnly in {tb['name']} ({len(result['only_in_b'])}):")
        for p in result["only_in_b"]:
            print(f"  + {p['field']['name']}: {p['field']['rangeLabel']}")
        return 0

    print(f"Unknown command '{cmd}'. Run with --help for usage.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
