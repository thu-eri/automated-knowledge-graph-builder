from pyshacl import validate
from rdflib import Graph


ONTOLOGY = """
@prefix ex: <https://example.org/library/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

ex:Publication a owl:Class .

ex:Book a owl:Class ;
    rdfs:subClassOf ex:Publication .

ex:title a owl:DatatypeProperty .
"""

DATA = """
@prefix ex: <https://example.org/library/> .

ex:book001 a ex:Book ;
    ex:title "Knowledge Graph Engineering" .
"""

SHAPES = """
@prefix ex: <https://example.org/library/> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

ex:BookShape a sh:NodeShape ;
    sh:targetClass ex:Book ;
    sh:property [
        sh:path ex:title ;
        sh:minCount 1 ;
        sh:datatype xsd:string
    ] .
"""


def test_sparql_query():
    graph = Graph()
    graph.parse(data=ONTOLOGY, format="turtle")
    graph.parse(data=DATA, format="turtle")

    query = """
    PREFIX ex: <https://example.org/library/>
    PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

    SELECT ?title WHERE {
        ?item rdf:type/rdfs:subClassOf* ex:Publication ;
              ex:title ?title .
    }
    """

    results = list(graph.query(query))

    assert len(results) == 1
    assert str(results[0][0]) == "Knowledge Graph Engineering"


def test_valid_graph():
    graph = Graph().parse(data=DATA, format="turtle")
    shapes = Graph().parse(data=SHAPES, format="turtle")

    conforms, _, _ = validate(
        graph,
        shacl_graph=shapes,
    )

    assert conforms


def test_invalid_graph():
    graph = Graph().parse(
        data="""
        @prefix ex: <https://example.org/library/> .
        ex:book002 a ex:Book .
        """,
        format="turtle",
    )

    shapes = Graph().parse(data=SHAPES, format="turtle")

    conforms, _, _ = validate(
        graph,
        shacl_graph=shapes,
    )

    assert not conforms