---
title: IEC CIM100 Modeling Patterns and Gotchas
description: Practical pure-CIM modeling rules for written-end normalization, instrument transformers, Normative vs Informative packages, SHACL validation, and CEII named graphs.
---

Most bugs in IEC CIM integrations and AI-generated CIM files come from the same six modeling mistakes. Every pattern below is verified directly against the hosted [`cim-model.json`](/ontology/cim-model.json) (`IEC61970CIM17v40` and `IEC61968CIM13v13b`).

## 1. Use Canonical Written-End Predicates

In the IEC TC57 UML model, many parent-child associations are bidirectional (for example `EquipmentContainer.Equipments` and `Equipment.EquipmentContainer`). Serializing both directions in the same RDF or JSON-LD graph creates redundant triples that drift out of sync as soon as an equipment node moves.

Write the **child-to-parent (many-to-one) written-end predicate** consistently, and resolve inverse queries via SPARQL `^` path traversal:

| Avoid serializing (container end) | Serialize instead (canonical written end) |
|---|---|
| `cim:EquipmentContainer.Equipments` | `cim:Equipment.EquipmentContainer` |
| `cim:Substation.VoltageLevels` | `cim:VoltageLevel.Substation` |
| `cim:VoltageLevel.Bays` | `cim:Bay.VoltageLevel` |
| `cim:BaseVoltage.ConductingEquipment` | `cim:ConductingEquipment.BaseVoltage` |
| `cim:PowerTransformer.PowerTransformerEnd` | `cim:PowerTransformerEnd.PowerTransformer` |
| `cim:AssetInfo.PowerSystemResources` | `cim:PowerSystemResource.AssetDatasheet` |
| `cim:Location.PositionPoints` | `cim:PositionPoint.Location` |
| `cim:Location.PowerSystemResources` | `cim:PowerSystemResource.Location` |
| `cim:DiagramObject.DiagramObjectPoints` | `cim:DiagramObjectPoint.DiagramObject` |

## 2. Instrument Transformers Never Own a `Terminal`

A classic modeling mistake (and one LLMs make constantly) is wiring a [`CurrentTransformer`](/cim/iec61970/base/auxiliaryequipment/currenttransformer/) or [`PotentialTransformer`](/cim/iec61970/base/auxiliaryequipment/potentialtransformer/) in series with two terminals as if it were `ConductingEquipment`.

In IEC CIM100, both inherit from [`AuxiliaryEquipment`](/cim/iec61970/base/auxiliaryequipment/auxiliaryequipment/), not `ConductingEquipment`. They attach to an existing [`Terminal`](/cim/iec61970/base/core/terminal/) via `cim:AuxiliaryEquipment.Terminal`:

```json
{
  "@context": {
    "cim": "http://iec.ch/TC57/CIM100#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "cim:Equipment.EquipmentContainer": { "@type": "@id" },
    "cim:Terminal.ConductingEquipment": { "@type": "@id" },
    "cim:Terminal.ConnectivityNode": { "@type": "@id" },
    "cim:AuxiliaryEquipment.Terminal": { "@type": "@id" }
  },
  "@graph": [
    {
      "@id": "urn:uuid:0f4e9b20-1a2b-4c3d-8e4f-5a6b7c8d9e01",
      "@type": "cim:VoltageLevel",
      "cim:IdentifiedObject.mRID": "0f4e9b20-1a2b-4c3d-8e4f-5a6b7c8d9e01",
      "cim:IdentifiedObject.name": "161 kV Bus"
    },
    {
      "@id": "urn:uuid:6f9619ff-8b86-d011-b42d-00cf4fc964ff",
      "@type": "cim:Breaker",
      "cim:IdentifiedObject.mRID": "6f9619ff-8b86-d011-b42d-00cf4fc964ff",
      "cim:IdentifiedObject.name": "CB-101",
      "cim:Equipment.EquipmentContainer": "urn:uuid:0f4e9b20-1a2b-4c3d-8e4f-5a6b7c8d9e01"
    },
    {
      "@id": "urn:uuid:3b241101-e2bb-4255-8caf-4136c566a962",
      "@type": "cim:Terminal",
      "cim:IdentifiedObject.mRID": "3b241101-e2bb-4255-8caf-4136c566a962",
      "cim:IdentifiedObject.name": "CB-101-T1",
      "cim:Terminal.ConductingEquipment": "urn:uuid:6f9619ff-8b86-d011-b42d-00cf4fc964ff",
      "cim:Terminal.ConnectivityNode": "urn:uuid:9a7b3301-1c4f-4e82-9b11-0f12e4a7c801"
    },
    {
      "@id": "urn:uuid:c9a4e210-4f78-4b92-a3e1-7c8d9e0f1234",
      "@type": "cim:CurrentTransformer",
      "cim:IdentifiedObject.mRID": "c9a4e210-4f78-4b92-a3e1-7c8d9e0f1234",
      "cim:IdentifiedObject.name": "CT-101-A",
      "cim:CurrentTransformer.accuracyClass": "C800",
      "cim:Equipment.EquipmentContainer": "urn:uuid:0f4e9b20-1a2b-4c3d-8e4f-5a6b7c8d9e01",
      "cim:AuxiliaryEquipment.Terminal": "urn:uuid:3b241101-e2bb-4255-8caf-4136c566a962"
    }
  ]
}
```

## 3. Understand Normative vs. Informative (`[Inf-package]`) Packages

IEC CIM splits its 77 packages into two ratified tiers:

- **Normative packages** (`1,116` types, including `IEC61970.Base.*`, `IEC61968.Common`, `IEC61968.AssetInfo`, and `IEC61968.Metering`): the stable core expected across compliant implementations.
- **Informative (`Inf`) packages** (`298` types, such as `InfWork`, `InfAssets`, `InfOperations`, and `InfIEC61970.Part303.GenericDataSet`): **approved, ratified IEC CIM** (not draft or unofficial), but optional for compliant implementations and more prone to version-to-version and vendor-to-vendor drift.

Watch for subtle surprises: [`WireSpacingInfo`](/cim/iec61968/assetinfo/wirespacinginfo/) (`IEC61968.AssetInfo`) and [`InterrupterUnitInfo`](/cim/iec61968/assetinfo/interrupterunitinfo/) (`IEC61968.AssetInfo`) are fully **Normative**, whereas [`CoolingKind`](/cim/iec61968/infiec61968/infassets/coolingkind/) (`IEC61968.InfIEC61968.InfAssets`), [`CompatibleUnit`](/cim/iec61968/infiec61968/infwork/compatibleunit/) (`IEC61968.InfIEC61968.InfWork`), and [`InstanceSet`](/cim/iec61970/infiec61970/part303/genericdataset/instanceset/) (`IEC61970.InfIEC61970.Part303.GenericDataSet`) are **`[Inf-package]`**. Always check package tier before locking a class into an enterprise exchange contract.

## 4. Keep CIM Open-World and Put Rules in SHACL

IEC CIM is an open-world ontology with almost no hard cardinality rules. Do not fork CIM classes or invent custom subclasses just to require `ratedCurrent` on a breaker at 60% design.

Instead, keep the data graph pure `cim:` and enforce milestone rules with **W3C SHACL validation profiles** (concept design vs. 60% review vs. issued-for-construction vs. as-built). That lets the same dataset pass progressively stricter engineering gates without mutating the underlying ontology.

## 5. Separate Functional Roles, Datasheets, and Physical Assets

Never store manufacturer serial numbers directly on a `cim:Breaker` if you want the electrical topology to survive equipment replacement. Use the IEC 61968 three-part pattern:

- [`Breaker`](/cim/iec61970/base/wires/breaker/) (`PowerSystemResource`): permanent functional position (`urn:uuid:` stays fixed across replacements).
- [`InterrupterUnitInfo`](/cim/iec61968/assetinfo/interrupterunitinfo/) / [`AssetInfo`](/cim/iec61968/assetinfo/assets/assetinfo/): reusable catalog engineering ratings (`interruptingMedium` -> [`InterruptingMediumKind`](/cim/iec61968/assetinfo/interruptingmediumkind/)).
- [`Asset`](/cim/iec61968/assetinfo/assets/asset/): physical serialized unit (`serialNumber`, `lifecycleState`, `purchasePrice`), linked to the functional role via `cim:Asset.PowerSystemResources` and to its catalog spec via `cim:Asset.AssetInfo`.

## 6. Isolate Sensitive Coordinates and Serials in Named Graphs (CEII)

Substation electrical connectivity, GPS coordinates (`Location` / `PositionPoint`), and physical asset serial numbers (`Asset`) have very different security profiles. Putting them in separate RDF 1.1 named graphs (Thing graph, Spatial graph, Diagram graph, Asset Register graph) allows you to strip or withhold the Spatial and Asset graphs for CEII compliance while sharing a completely valid, intact Pure-CIM electrical connectivity graph.
