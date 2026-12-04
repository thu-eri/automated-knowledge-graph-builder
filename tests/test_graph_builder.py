import pandas as pd
from rdflib import Graph
from rdflib.namespace import OWL, RDF, RDFS

from src.graph_builder import MappingProposal, build_graph, instance_uri
from src.ontology_builder import BASE, class_uri


def test_graph_instantiation():
    ontology = Graph()

    ontology.add((class_uri("Book"), RDF.type, OWL.Class))
    ontology.add((class_uri("Author"), RDF.type, OWL.Class))

    prop = BASE["property/Book/writtenBy"]

    ontology.add((prop, RDF.type, OWL.ObjectProperty))
    ontology.add((prop, RDFS.domain, class_uri("Book")))
    ontology.add((prop, RDFS.range, class_uri("Author")))

    tables = {
        "books": pd.DataFrame({
            "book_id": ["B1", "B2"],
            "author_id": ["A1", "A2"],
        }),
        "authors": pd.DataFrame({
            "author_id": ["A1"],
        }),
    }

    proposal = MappingProposal.model_validate({
        "mappings": [
            {
                "class_name": "Book",
                "table": "books",
                "key": "book_id",
                "attributes": [],
                "relationships": [
                    {
                        "property_name": "writtenBy",
                        "column": "author_id",
                    }
                ],
            },
            {
                "class_name": "Author",
                "table": "authors",
                "key": "author_id",
                "attributes": [],
                "relationships": [],
            },
        ],
        "unresolved": [],
    })

    graph, warnings = build_graph(ontology, tables, proposal)

    assert (
        instance_uri("Book", "B1"),
        prop,
        instance_uri("Author", "A1"),
    ) in graph

    assert (
        instance_uri("Book", "B2"),
        prop,
        instance_uri("Author", "A2"),
    ) not in graph

    assert any("1 values could not be mapped" in w for w in warnings)


def test_duplicate_identity_rejected():
    ontology = Graph()
    ontology.add((class_uri("Book"), RDF.type, OWL.Class))

    tables = {
        "books": pd.DataFrame({
            "book_id": ["B1", "B1"],
        }),
    }

    proposal = MappingProposal.model_validate({
        "mappings": [{
            "class_name": "Book",
            "table": "books",
            "key": "book_id",
            "attributes": [],
            "relationships": [],
        }],
        "unresolved": [],
    })

    graph, warnings = build_graph(ontology, tables, proposal)

    assert len(graph) == len(ontology)
    assert any("Invalid identity key" in w for w in warnings)