import pytest
from pydantic import ValidationError

from src.ontology_schema import OntologyProposal


@pytest.fixture
def proposal():
    evidence = [{
        "table": "books",
        "columns": ["book_id", "title"],
        "observation": "Each book has a title.",
    }]

    return {
        "classes": [{
            "name": "Book",
            "description": "A written publication.",
            "rationale": "The source describes books.",
            "evidence": evidence,
        }],
        "object_properties": [],
        "datatype_properties": [{
            "name": "title",
            "domain": "Book",
            "datatype": "xsd:string",
            "rationale": "Titles are textual values.",
            "evidence": evidence,
        }],
        "subclass_relations": [],
        "unresolved": [],
    }


def test_valid_proposal(proposal):
    result = OntologyProposal.model_validate(proposal)

    assert result.classes[0].name == "Book"
    assert result.datatype_properties[0].datatype == "xsd:string"
    assert OntologyProposal.model_validate_json(
        result.model_dump_json()
    ) == result


def test_invalid_datatype_rejected(proposal):
    proposal["datatype_properties"][0]["datatype"] = "unknown"

    with pytest.raises(ValidationError):
        OntologyProposal.model_validate(proposal)


def test_missing_evidence_rejected(proposal):
    proposal["classes"][0]["evidence"] = []

    with pytest.raises(ValidationError):
        OntologyProposal.model_validate(proposal)


def test_unexpected_field_rejected(proposal):
    proposal["classes"][0]["extra_field"] = "unexpected"

    with pytest.raises(ValidationError):
        OntologyProposal.model_validate(proposal)


def test_invalid_identifier_rejected(proposal):
    proposal["classes"][0]["name"] = "Invalid Name"

    with pytest.raises(ValidationError):
        OntologyProposal.model_validate(proposal)


def test_abstention_allowed():
    result = OntologyProposal.model_validate({
        "classes": [],
        "object_properties": [],
        "datatype_properties": [],
        "subclass_relations": [],
        "unresolved": ["Insufficient evidence for class discovery."],
    })

    assert result.classes == []
    assert len(result.unresolved) == 1