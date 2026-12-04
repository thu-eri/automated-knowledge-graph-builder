import argparse
import json
from pathlib import Path

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import OWL, RDF, RDFS, XSD

from src.ontology_schema import ObjectProperty, OntologyProposal


BASE = Namespace("https://example.org/ontology/")


def class_uri(name: str):
    return BASE[f"class/{name}"]


def build_ontology(
    proposal: OntologyProposal,
    context: dict,
) -> tuple[Graph, list[str]]:
    graph = Graph()
    graph.bind("onto", BASE)
    graph.bind("owl", OWL)
    graph.bind("rdfs", RDFS)
    graph.bind("xsd", XSD)

    graph.add((BASE["model"], RDF.type, OWL.Ontology))

    warnings = []
    classes = set()

    sources = {
        table["name"]: {
            column["name"] for column in table["columns"]
        }
        for table in context["tables"]
    }

    def valid_evidence(item) -> bool:
        return all(
            evidence.table in sources
            and set(evidence.columns).issubset(
                sources[evidence.table]
            )
            for evidence in item.evidence
        )

    for item in proposal.classes:
        if item.name in classes:
            warnings.append(f"Duplicate class: {item.name}")
            continue

        if not valid_evidence(item):
            warnings.append(f"Invalid class evidence: {item.name}")
            continue

        classes.add(item.name)
        uri = class_uri(item.name)

        graph.add((uri, RDF.type, OWL.Class))
        graph.add((uri, RDFS.label, Literal(item.name)))
        graph.add((uri, RDFS.comment, Literal(item.description)))

    properties = {}

    for item in (
        proposal.object_properties
        + proposal.datatype_properties
    ):
        if item.domain not in classes:
            warnings.append(f"Unknown domain: {item.domain}")
            continue

        if not valid_evidence(item):
            warnings.append(f"Invalid property evidence: {item.name}")
            continue

        if isinstance(item, ObjectProperty):
            if item.range not in classes:
                warnings.append(
                    f"Unknown range: {item.name} -> {item.range}"
                )
                continue

            signature = ("object", item.range)
        else:
            signature = ("datatype", item.datatype)

        key = (item.domain, item.name)
        properties.setdefault(key, []).append(signature)

    for (domain, name), signatures in properties.items():
        if len(set(signatures)) > 1:
            warnings.append(
                f"Conflicting property definitions: {domain}.{name}"
            )
            continue

        if len(signatures) > 1:
            warnings.append(f"Duplicate property: {domain}.{name}")

        kind, target = signatures[0]
        uri = BASE[f"property/{domain}/{name}"]

        graph.add((uri, RDFS.label, Literal(name)))
        graph.add((uri, RDFS.domain, class_uri(domain)))

        if kind == "object":
            graph.add((uri, RDF.type, OWL.ObjectProperty))
            graph.add((uri, RDFS.range, class_uri(target)))
        else:
            datatype = XSD[target.split(":", 1)[1]]
            graph.add((uri, RDF.type, OWL.DatatypeProperty))
            graph.add((uri, RDFS.range, datatype))

    for item in proposal.subclass_relations:
        child, parent = item.child, item.parent

        if child not in classes or parent not in classes:
            warnings.append(f"Unknown subclass reference: {child} -> {parent}")
            continue

        if not valid_evidence(item):
            warnings.append(f"Invalid subclass evidence: {child} -> {parent}")
            continue

        child_uri = class_uri(child)
        parent_uri = class_uri(parent)

        if child_uri in graph.transitive_objects(
            parent_uri, RDFS.subClassOf
        ):
            warnings.append(f"Cyclic subclass relation: {child} -> {parent}")
            continue

        graph.add((child_uri, RDFS.subClassOf, parent_uri))

    return graph, warnings


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate and export an OWL ontology."
    )

    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--proposal", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)

    args = parser.parse_args()

    context = json.loads(
        args.context.read_text(encoding="utf-8")
    )

    proposal = OntologyProposal.model_validate_json(
        args.proposal.read_text(encoding="utf-8")
    )

    graph, warnings = build_ontology(proposal, context)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    graph.serialize(destination=str(args.output), format="turtle")

    report = {
        "triple_count": len(graph),
        "warnings": warnings,
        "unresolved": proposal.unresolved,
    }

    report_path = args.output.with_suffix(".validation.json")
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(f"RDF triples: {len(graph)}")
    print(f"Validation warnings: {len(warnings)}")

    for warning in warnings:
        print(f"  - {warning}")

    print(f"Ontology saved to: {args.output}")
    print(f"Validation report: {report_path}")


if __name__ == "__main__":
    main()