# AI-Powered Ontology & Knowledge Graph Builder

A hybrid ontology learning and knowledge graph construction pipeline for heterogeneous industrial data.

The project combines deterministic schema discovery with local LLM-based semantic interpretation to generate OWL ontologies and RDF knowledge graphs from CSV and JSON sources.

## Motivation

Industrial data is often distributed across heterogeneous systems with inconsistent schemas, identifiers and naming conventions.

This project explores how statistical schema discovery and large language models can support semantic data integration without requiring a predefined domain ontology.

## Architecture

```mermaid
flowchart TD
    A[CSV and JSON Sources] --> B[Data Loader]
    B --> C[Data Profiling]
    B --> D[Schema Discovery]
    C --> E[Context Builder]
    D --> E
    E --> F[LLM: Ontology Learning]
    F --> G[Validation and OWL Export]
    G --> H[LLM: Semantic Mapping]
    E --> H
    H --> I[Deterministic Graph Builder]
    B --> I
    G --> I
    I --> J[RDF Knowledge Graph]
    J --> K[SPARQL Queries]
```

## Key Features

- Multi-format data ingestion, including nested JSON
- Automated data profiling and datatype inference
- Unique Column Combination discovery (UCC)
- Inclusion Dependency discovery (IND)
- Functional Dependency discovery (FD)
- Statistical relationship evidence scoring
- Context engineering and evidence selection
- Local LLM inference with structured JSON outputs
- Evidence-backed ontology proposals
- Deterministic validation and OWL export
- LLM-assisted source-to-target mapping
- RDF knowledge graph instantiation
- SPARQL-based graph retrieval

## Technology Stack

| Component | Technology |
|---|---|
| Programming | Python |
| Data Processing | Pandas |
| Local Inference | Ollama |
| Language Model | Qwen3 8B |
| Structured Outputs | Pydantic |
| Semantic Modeling | RDF, RDFS, OWL |
| Graph Processing | RDFLib |
| Graph Queries | SPARQL |
| Testing | Pytest |

## Datasets

The pipeline is evaluated on two synthetic industrial datasets representing manufacturing operations, robotic assets, process measurements, maintenance activities and quality defects.

| Dataset | Sources | Records |
|---|---:|---:|
| Homogeneous | 6 | 81 |
| Heterogeneous | 7 | 61 |

The heterogeneous dataset includes inconsistent identifiers, different naming conventions, nested JSON, duplicate records, missing values and unresolved references.

All data is synthetic. No proprietary or confidential industrial data is used.

## Example Results

The following results were obtained using a local Qwen3 8B model.

| Metric | Homogeneous | Heterogeneous |
|---|---:|---:|
| Proposed classes | 8 | 8 |
| Proposed object properties | 11 | 8 |
| Proposed datatype properties | 12 | 10 |
| Proposed subclass relations | 5 | 2 |
| Exported ontology triples | 109 | 93 |
| Ontology validation warnings | 4 | 3 |
| Knowledge graph triples | 536 | 293 |
| Added instance-level triples | 427 | 200 |
| Mapping validation warnings | 12 | 7 |

Generated ontologies, mapping proposals, knowledge graphs and validation reports are available in the `examples/` directory.

These results demonstrate pipeline functionality rather than a formal measurement of ontology accuracy.

## Repository Structure

```text
automated-knowledge-graph-builder/
├── data/
├── examples/
│   ├── homogeneous/
│   └── heterogeneous/
├── src/
│   ├── data_loader.py
│   ├── profiling.py
│   ├── discovery.py
│   ├── context_builder.py
│   ├── llm_client.py
│   ├── ontology_schema.py
│   ├── ontology_learning.py
│   ├── ontology_builder.py
│   └── graph_builder.py
├── tests/
├── requirements.txt
└── README.md
```

## Installation

Create a virtual environment and install the dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Install Ollama, start its local service and download the model.

```powershell
ollama pull qwen3:8b
```

## Usage

### 1. Build the ontology context

```powershell
python -m src.context_builder --data-dir data/raw --output outputs/homogeneous/ontology_context.json
```

### 2. Generate an ontology proposal

```powershell
python -m src.ontology_learning --context outputs/homogeneous/ontology_context.json --output outputs/homogeneous/ontology_proposal.json
```

### 3. Validate and export the ontology

```powershell
python -m src.ontology_builder --context outputs/homogeneous/ontology_context.json --proposal outputs/homogeneous/ontology_proposal.json --output outputs/homogeneous/ontology.ttl
```

### 4. Generate the knowledge graph

```powershell
python -m src.graph_builder --data-dir data/raw --context outputs/homogeneous/ontology_context.json --ontology outputs/homogeneous/ontology.ttl --output outputs/homogeneous/knowledge_graph.ttl
```

### 5. Query instance-level relationships

```sparql
PREFIX owl: <http://www.w3.org/2002/07/owl#>

SELECT ?subject ?property ?object
WHERE {
    ?property a owl:ObjectProperty .
    ?subject ?property ?object .
}
LIMIT 10
```

## Testing

```powershell
python -m pytest -v
```

The test suite covers data profiling, schema discovery, heterogeneous data ingestion, structured LLM responses, context construction and graph instantiation.

## Design Principles

The LLM is responsible for semantic interpretation and mapping proposals. Deterministic Python components are responsible for structural validation and graph construction.

Actual instance identifiers and attribute values are retrieved from the source data rather than generated by the language model.

Invalid references, duplicate identifiers and unsupported mappings are rejected or reported through validation warnings.

## Limitations

This project is an experimental MVP rather than a production-ready ontology learning system.

- Statistical dependencies do not establish semantic correctness.
- LLM proposals may contain incomplete or incorrect concepts.
- Source evidence validation checks references, not the truth of every semantic claim.
- Graph construction supports direct mappings and single-column identity keys.
- Complex entity resolution and unit normalization are outside the current scope.
- Generated ontologies and mappings require domain expert review.
- Results may vary between models and inference runs.

## Related Work

This project complements an earlier industrial knowledge graph project focused on manually defined ontologies, Neo4j, semantic retrieval and MCP-based agent integration.