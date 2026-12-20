---
title: IEC CIM SPARQL 1.1 and JSON-LD Cookbook
description: Verified, copy-pasteable SPARQL 1.1 queries for IEC CIM100 electrical connectivity, protection zones, asset ratings, and auditing the hosted OWL ontologies.
---

Every query below uses standard W3C SPARQL 1.1 and canonical `http://iec.ch/TC57/CIM100#` IRIs verified against [`cim-model.json`](/ontology/cim-model.json). Queries 1 through 4 run against any Pure-CIM100 instance graph; Queries 5 and 6 run directly against the hosted [`iec61970.ttl`](/ontology/iec61970.ttl) and [`iec61968.ttl`](/ontology/iec61968.ttl) ontology files on this site.

## Common Prefixes

```sparql
PREFIX rdf:    <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs:   <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:    <http://www.w3.org/2002/07/owl#>
PREFIX cim:    <http://iec.ch/TC57/CIM100#>
PREFIX cimdoc: <https://cimbology.com/ontology/cimdoc#>
```

## 1. List All Breakers With Substation, Voltage Level, and Base Voltage

Uses canonical child-to-parent written-end predicates (`Equipment.EquipmentContainer`, `Bay.VoltageLevel`, `VoltageLevel.Substation`, `ConductingEquipment.BaseVoltage`) and works whether a breaker sits directly under a `VoltageLevel` or inside a `Bay`.

```sparql
PREFIX cim: <http://iec.ch/TC57/CIM100#>

SELECT ?substationName ?vlName ?breakerName ?nominalVoltageV ?ratedCurrent ?normalOpen
WHERE {
  ?breaker a cim:Breaker ;
           cim:IdentifiedObject.name ?breakerName .
  OPTIONAL { ?breaker cim:Switch.ratedCurrent ?ratedCurrent . }
  OPTIONAL { ?breaker cim:Switch.normalOpen ?normalOpen . }
  OPTIONAL { ?breaker cim:ConductingEquipment.BaseVoltage ?bvEquip . }
  OPTIONAL {
    ?breaker cim:Equipment.EquipmentContainer ?container .
    OPTIONAL {
      ?container a cim:Bay ;
                 cim:Bay.VoltageLevel ?vlFromBay .
    }
    BIND(COALESCE(?vlFromBay, ?container) AS ?vl)
    ?vl a cim:VoltageLevel ;
        cim:IdentifiedObject.name ?vlName ;
        cim:VoltageLevel.Substation ?sub .
    OPTIONAL { ?vl cim:VoltageLevel.BaseVoltage ?bvVl . }
    ?sub cim:IdentifiedObject.name ?substationName .
  }
  OPTIONAL {
    BIND(COALESCE(?bvEquip, ?bvVl) AS ?bv)
    ?bv cim:BaseVoltage.nominalVoltage ?nominalVoltageV .
  }
}
ORDER BY ?substationName ?vlName ?breakerName
```

## 2. Trace Adjacent Conducting Equipment Through `Terminal` and `ConnectivityNode`

Finds every pair of electrically adjacent equipment nodes sharing a `cim:ConnectivityNode`.

```sparql
PREFIX cim: <http://iec.ch/TC57/CIM100#>

SELECT DISTINCT ?equipAName ?equipAType ?nodeName ?equipBName ?equipBType
WHERE {
  ?tA a cim:Terminal ;
      cim:Terminal.ConductingEquipment ?equipA ;
      cim:Terminal.ConnectivityNode ?cn .
  ?tB a cim:Terminal ;
      cim:Terminal.ConductingEquipment ?equipB ;
      cim:Terminal.ConnectivityNode ?cn .
  FILTER(?equipA != ?equipB)

  ?equipA a ?equipAType ; cim:IdentifiedObject.name ?equipAName .
  ?equipB a ?equipBType ; cim:IdentifiedObject.name ?equipBName .
  OPTIONAL { ?cn cim:IdentifiedObject.name ?nodeName . }
}
ORDER BY ?nodeName ?equipAName ?equipBName
```

## 3. Trace a Protection Zone (Relays, Protected Equipment, Tripped Breakers, and Sensing CTs)

Walks [`ProtectionEquipment`](/cim/iec61970/base/protection/protectionequipment/) (`ProtectionEquipment.ConductingEquipments` and `ProtectionEquipment.ProtectedSwitches`) plus any [`CurrentTransformer`](/cim/iec61970/base/auxiliaryequipment/currenttransformer/) sensing on a terminal of the tripped breaker via `AuxiliaryEquipment.Terminal`.

```sparql
PREFIX cim: <http://iec.ch/TC57/CIM100#>

SELECT ?relayName ?ansiCode ?protectedName ?trippedBreakerName ?ctName ?ctAccuracy
WHERE {
  VALUES ?relayType { cim:ProtectionEquipment cim:CurrentRelay cim:SynchrocheckRelay }
  ?relay a ?relayType ;
         cim:IdentifiedObject.name ?relayName .
  OPTIONAL {
    ?relay cim:PowerSystemResource.PSRType ?psrType .
    ?psrType cim:IdentifiedObject.name ?ansiCode .
  }
  OPTIONAL {
    ?relay cim:ProtectionEquipment.ConductingEquipments ?protected .
    ?protected cim:IdentifiedObject.name ?protectedName .
  }
  OPTIONAL {
    ?relay cim:ProtectionEquipment.ProtectedSwitches ?breaker .
    ?breaker cim:IdentifiedObject.name ?trippedBreakerName .
    OPTIONAL {
      ?term cim:Terminal.ConductingEquipment ?breaker .
      ?ct a cim:CurrentTransformer ;
          cim:AuxiliaryEquipment.Terminal ?term ;
          cim:IdentifiedObject.name ?ctName .
      OPTIONAL { ?ct cim:CurrentTransformer.accuracyClass ?ctAccuracy . }
    }
  }
}
ORDER BY ?relayName ?trippedBreakerName ?ctName
```

## 4. Audit Functional Role vs. Physical Asset Swaps (Three-Graph Pattern)

Joins functional equipment roles in a Thing graph against physical serialized [`Asset`](/cim/iec61968/assetinfo/assets/asset/) instances and catalog [`AssetInfo`](/cim/iec61968/assetinfo/assets/assetinfo/) datasheets.

```sparql
PREFIX cim: <http://iec.ch/TC57/CIM100#>

SELECT ?roleName ?serialNumber ?lifecycleState ?datasheetName
WHERE {
  ?asset a cim:Asset ;
         cim:Asset.PowerSystemResources ?role .
  ?role cim:IdentifiedObject.name ?roleName .
  OPTIONAL { ?asset cim:Asset.serialNumber ?serialNumber . }
  OPTIONAL { ?asset cim:Asset.lifecycleState ?lifecycleState . }
  OPTIONAL {
    ?asset cim:Asset.AssetInfo ?info .
    ?info cim:IdentifiedObject.name ?datasheetName .
  }
}
ORDER BY ?roleName ?serialNumber
```

## 5. Query the Hosted Ontologies: Walk Every Inherited Property of `cim:Breaker`

Load [`/ontology/iec61970.ttl`](/ontology/iec61970.ttl) into any SPARQL 1.1 store (Oxigraph, Jena, GraphDB, RDFLib) and walk `rdfs:subClassOf*` directly with zero OWL reasoner required:

```sparql
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX cim:  <http://iec.ch/TC57/CIM100#>

SELECT ?declaringClass ?prop ?range
WHERE {
  cim:Breaker rdfs:subClassOf* ?declaringClass .
  ?prop rdfs:domain ?declaringClass ;
        rdfs:range ?range .
}
ORDER BY ?declaringClass ?prop
```

## 6. Query the Hosted Ontologies: Find All Informative (`[Inf-package]`) Classes

Load [`/ontology/iec61968.ttl`](/ontology/iec61968.ttl) and filter on `cimdoc:packageTier` emitted by `dotTC57.OwlGenerator`:

```sparql
PREFIX owl:    <http://www.w3.org/2002/07/owl#>
PREFIX cimdoc: <https://cimbology.com/ontology/cimdoc#>

SELECT ?class ?package
WHERE {
  ?class a owl:Class ;
         cimdoc:packageTier "Informative" ;
         cimdoc:cimPackage ?package .
}
ORDER BY ?package ?class
```
