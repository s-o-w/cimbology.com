---
title: IEC CIM Across the Utility Lifecycle
description: How the same canonical IEC 61970 and IEC 61968 CIM classes connect Substation Design, GIS, EMS/ADMS, DERMS, and EAM/O&M without vendor lock-in.
---

Utilities do not lack data. They lack a shared semantic identity across the systems that touch the exact same physical equipment. A breaker starts life as a CAD block in substation design, gets redrawn into GIS, gets re-entered into EMS/ADMS for switching and protection, gets linked into DERMS for feeder hosting capacity, and gets tracked as a serialized asset in EAM/O&M.

IEC CIM (IEC 61970 and IEC 61968) solves that handoff because it is an ontology of the **electrical system itself**, not a file format for any single department. Every downstream system reads and enriches the same canonical `cim:` graph rather than translating point-to-point between proprietary schemas.

## One Canonical Graph, Five Utility Views

<pre class="mermaid">
flowchart LR
  CORE["Canonical CIM100 Core<br/>Substation, Bay, Breaker,<br/>PowerTransformer, Terminal,<br/>ConnectivityNode"]
  DES["Substation &amp; Line Design<br/>AssetInfo datasheets,<br/>WireSpacingInfo, Diagram"]
  GIS["GIS &amp; Spatial<br/>Location, PositionPoint,<br/>CoordinateSystem, Feeder"]
  ADMS["EMS &amp; ADMS Operations<br/>Switch state, Measurement,<br/>ProtectionEquipment, RemoteUnit"]
  DERMS["DERMS &amp; Metering<br/>PowerElectronicsConnection,<br/>BatteryUnit, PhotoVoltaicUnit,<br/>Meter, UsagePoint"]
  EAM["EAM &amp; O&amp;M Lifecycle<br/>Asset, ProductAssetModel,<br/>CatalogAssetType, swaps"]

  CORE --> DES
  CORE --> GIS
  CORE --> ADMS
  CORE --> DERMS
  CORE --> EAM
</pre>

## 1. Substation and Line Design

During engineering design, you are defining **functional electrical roles** and **specification requirements** before any physical serial number exists on site.

- **Containment hierarchy:** [`Substation`](/cim/iec61970/base/core/substation/) -> [`VoltageLevel`](/cim/iec61970/base/core/voltagelevel/) -> [`Bay`](/cim/iec61970/base/core/bay/), anchored to [`BaseVoltage`](/cim/iec61970/base/core/basevoltage/).
- **Primary equipment:** [`Breaker`](/cim/iec61970/base/wires/breaker/), [`Disconnector`](/cim/iec61970/base/wires/disconnector/), [`PowerTransformer`](/cim/iec61970/base/wires/powertransformer/), [`PowerTransformerEnd`](/cim/iec61970/base/wires/powertransformerend/), [`RatioTapChanger`](/cim/iec61970/base/wires/ratiotapchanger/), and [`ACLineSegment`](/cim/iec61970/base/wires/aclinesegment/).
- **Design datasheets and geometry:** [`AssetInfo`](/cim/iec61968/assetinfo/assets/assetinfo/), [`InterrupterUnitInfo`](/cim/iec61968/assetinfo/interrupterunitinfo/), [`WireSpacingInfo`](/cim/iec61968/assetinfo/wirespacinginfo/), and single-line layout via [`Diagram`](/cim/iec61970/base/diagramlayout/diagram/), [`DiagramObject`](/cim/iec61970/base/diagramlayout/diagramobject/), and [`DiagramObjectPoint`](/cim/iec61970/base/diagramlayout/diagramobjectpoint/).
- **Work units (Informative):** [`CompatibleUnit`](/cim/iec61968/infiec61968/infwork/compatibleunit/) (`[Inf-package]`, approved, ratified CIM in `IEC61968.InfIEC61968.InfWork`, optional for compliant implementations and subject to greater vendor drift than the Normative core).

## 2. GIS and Spatial Connectivity

GIS adds geospatial placement and feeder-level containment without altering the electrical model.

- **Connectivity backbone:** Every piece of [`ConductingEquipment`](/cim/iec61970/base/core/conductingequipment/) connects through [`Terminal`](/cim/iec61970/base/core/terminal/) nodes to shared [`ConnectivityNode`](/cim/iec61970/base/core/connectivitynode/) instances.
- **Distribution grouping:** [`Feeder`](/cim/iec61970/base/core/feeder/) groups distribution line segments, switches, and transformers from the substation exit downstream.
- **Spatial isolation:** [`Location`](/cim/iec61968/common/location/), [`PositionPoint`](/cim/iec61968/common/positionpoint/), and [`CoordinateSystem`](/cim/iec61968/common/coordinatesystem/) can live in a separate named graph so sensitive geospatial coordinates can be redacted for Critical Energy Infrastructure Information (CEII) sharing while keeping electrical connectivity intact.

## 3. EMS, SCADA, and ADMS Operations

Operations reads the exact same electrical topology and layers real-time telemetry, switching state, and protection schemes on top.

- **Switching and state:** [`Switch`](/cim/iec61970/base/wires/switch/) carries `normalOpen`, `open`, `locked`, `retained`, and `ratedCurrent`.
- **SCADA telemetry:** [`Measurement`](/cim/iec61970/base/meas/measurement/), [`Analog`](/cim/iec61970/base/meas/analog/), [`Discrete`](/cim/iec61970/base/meas/discrete/), and [`RemoteUnit`](/cim/iec61970/base/scada/remoteunit/) bind real-time points to equipment and terminals.
- **Protection and sensing:** [`ProtectionEquipment`](/cim/iec61970/base/protection/protectionequipment/), [`CurrentRelay`](/cim/iec61970/base/protection/currentrelay/), and [`SynchrocheckRelay`](/cim/iec61970/base/protection/synchrocheckrelay/) reference protected equipment and tripped [`ProtectedSwitch`](/cim/iec61970/base/wires/protectedswitch/) devices, while [`CurrentTransformer`](/cim/iec61970/base/auxiliaryequipment/currenttransformer/) and [`PotentialTransformer`](/cim/iec61970/base/auxiliaryequipment/potentialtransformer/) sense directly on a [`Terminal`](/cim/iec61970/base/core/terminal/).

## 4. DERMS and Grid-Edge Metering

Distributed Energy Resources (DER) and Advanced Metering Infrastructure (AMI) plug straight into the same IEC 61970 and IEC 61968 graph rather than requiring a parallel grid model.

- **Inverter-based DER:** [`PowerElectronicsConnection`](/cim/iec61970/base/wires/powerelectronicsconnection/) (inheriting from `ConductingEquipment`) links to [`BatteryUnit`](/cim/iec61970/base/generation/production/batteryunit/) and [`PhotoVoltaicUnit`](/cim/iec61970/base/generation/production/photovoltaicunit/) for storage and solar dispatch.
- **Customer and metering edge:** [`UsagePoint`](/cim/iec61968/metering/usagepoint/), [`Meter`](/cim/iec61968/metering/meter/), and [`EndDevice`](/cim/iec61968/metering/enddevice/) tie service delivery points back to the feeder topology.

## 5. EAM and Operations & Maintenance (O&M)

Physical equipment fails, gets repaired, and gets swapped. Functional grid roles stay permanent. IEC 61968 models this cleanly by separating three concepts:

1. **Functional Role ([`PowerSystemResource`](/cim/iec61970/base/core/powersystemresource/)):** Permanent `urn:uuid:` for the electrical position in the substation or feeder (for example, Bay 1 circuit breaker).
2. **Catalog Specification ([`AssetInfo`](/cim/iec61968/assetinfo/assets/assetinfo/), [`ProductAssetModel`](/cim/iec61968/assetinfo/assets/productassetmodel/), [`CatalogAssetType`](/cim/iec61968/assetinfo/assets/catalogassettype/)):** Shared engineering ratings and manufacturer model specifications.
3. **Physical Serialized Instance ([`Asset`](/cim/iec61968/assetinfo/assets/asset/)):** Serial number, purchase price (`cim:Money`), lifecycle dates, and field condition. When a breaker is replaced in the yard, a new `Asset` links to the existing `Breaker` role without breaking topology, protection, SCADA, or historical records.

## Next Steps

- Review concrete modeling rules in [IEC CIM100 Modeling Patterns and Gotchas](/research/cim-patterns/).
- Run live queries over CIM graphs with the [CIM SPARQL 1.1 and JSON-LD Cookbook](/research/cim-sparql-cookbook/).
- Explore every class above directly in the [CIM100 Explorer](/cim/) or ground your AI agent with [`ask-cim`](/research/ask-cim/).
