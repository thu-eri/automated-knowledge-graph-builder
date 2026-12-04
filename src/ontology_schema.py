from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


Identifier = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_]*$")]
NonEmptyText = Annotated[str, Field(min_length=1)]

Datatype = Literal[
    "xsd:string",
    "xsd:integer",
    "xsd:decimal",
    "xsd:double",
    "xsd:boolean",
    "xsd:date",
    "xsd:dateTime",
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class SourceEvidence(StrictModel):
    table: NonEmptyText
    columns: list[NonEmptyText]
    observation: NonEmptyText


class EvidenceBacked(StrictModel):
    rationale: NonEmptyText
    evidence: list[SourceEvidence] = Field(min_length=1)


class OntologyClass(EvidenceBacked):
    name: Identifier
    description: NonEmptyText


class ObjectProperty(EvidenceBacked):
    name: Identifier
    domain: Identifier
    range: Identifier


class DatatypeProperty(EvidenceBacked):
    name: Identifier
    domain: Identifier
    datatype: Datatype


class SubclassRelation(EvidenceBacked):
    child: Identifier
    parent: Identifier


class OntologyProposal(StrictModel):
    classes: list[OntologyClass]
    object_properties: list[ObjectProperty]
    datatype_properties: list[DatatypeProperty]
    subclass_relations: list[SubclassRelation]
    unresolved: list[NonEmptyText]