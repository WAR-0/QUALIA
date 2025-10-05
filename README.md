# QUALIA
## QUAntitative Literature Intelligence Archive

> *The definitive RAG system for consciousness research, IIT, emergent behavior, neural networks, and AI systems architecture.*

---

## Vision

QUALIA is designed to provide **peer-review-level analysis** of research papers in consciousness studies and adjacent fields. It enables AI agents to:

- Find supporting and conflicting evidence from 2,000+ papers
- Generate accurate academic citations
- Verify claims against established literature
- Identify research gaps and methodological issues
- Compare competing theories (IIT vs GWT vs HOT)

## Current Status

**Stage:** Foundation & Data Cataloging
**Papers Cataloged:** 2,011
**PDFs Downloaded:** 123
**HTML Sources:** 1,160
**Coverage:** Consciousness, IIT, neural correlates, emergent phenomena

---

## Architecture

### Data Pipeline

```
1. Acquisition    → Download & catalog papers (DOI, PDF, HTML)
2. Validation     → Quality checks, deduplication, OCR verification
3. Extraction     → Parse into structured sections (abstract, methods, results)
4. Chunking       → Create semantic chunks with rich metadata
5. Embedding      → Generate vector representations
6. Indexing       → Upload to vector database
7. QA             → Benchmark retrieval quality
```

### Technology Stack

- **Bibliography DB:** PostgreSQL (structured metadata)
- **Knowledge Graph:** Neo4j (concepts, citations, relationships)
- **Vector Store:** Pinecone (semantic search)
- **Embeddings:** allenai/specter2 (scientific papers)
- **Agents:** LangChain/LlamaIndex (peer review, evidence gathering)

---

## Repository Structure

```
QUALIA/
├── data/
│   ├── raw/                   # Original downloads (gitignored)
│   ├── processed/             # Validated, structured papers
│   ├── chunks/                # Ready for embedding
│   └── embeddings/            # Vector representations
│
├── knowledge_graph/           # Citation network, concept relationships
├── scripts/                   # 7-stage processing pipeline
├── agents/                    # Peer review, evidence gathering
├── tests/                     # Quality benchmarks
├── docs/                      # Schemas, metrics, API docs
└── notebooks/                 # Exploration, analysis
```

---

## Quick Start

### Prerequisites

```bash
# Python 3.11+
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Setup PostgreSQL
createdb qualia_bibliography

# Initialize database
python scripts/01_acquisition/init_database.py
```

### Stage 1: Catalog Existing Data

```bash
# Import existing bibliography
python scripts/01_acquisition/import_existing_bibliography.py

# Scan for new papers
python scripts/01_acquisition/scan_directories.py

# Enrich metadata
python scripts/01_acquisition/enrich_metadata.py
```

### Stage 2: Validate Quality

```bash
# Run quality checks
python scripts/02_validation/check_quality.py

# Detect duplicates
python scripts/02_validation/deduplicate.py

# Generate quality report
python scripts/02_validation/generate_report.py
```

---

## Research Domains

### Core Topics

- **Hard Problem of Consciousness** - Explanatory gap, qualia, phenomenal experience
- **Integrated Information Theory (IIT)** - Φ, axioms, neural correlates
- **Global Workspace Theory (GWT)** - Broadcasting, access consciousness
- **Higher-Order Theories (HOT)** - Meta-representation
- **Neural Correlates of Consciousness (NCC)** - Empirical markers
- **Emergent Phenomena** - Complexity, self-organization, criticality
- **AI & Consciousness** - Machine consciousness, substrate independence

### Adjacent Fields

- Neural networks & deep learning
- Systems architecture & information theory
- Quantum theories of consciousness
- Time perception & temporal binding
- Predictive processing & free energy

---

## Data Schema

### Bibliography Entry

```sql
papers (
  id                SERIAL PRIMARY KEY,
  doi               VARCHAR(255) UNIQUE,
  title             TEXT NOT NULL,
  authors           JSONB,
  year              INTEGER,
  journal           VARCHAR(255),
  citations         INTEGER,
  impact_factor     FLOAT,
  open_access       BOOLEAN,
  retracted         BOOLEAN,
  quality_score     FLOAT,
  created_at        TIMESTAMP,
  updated_at        TIMESTAMP
)
```

### Chunk Schema

```json
{
  "chunk_id": "uuid",
  "paper_id": "doi:10.1038/...",
  "section": "results",
  "text": "Integrated information (Φ) was measured...",
  "metadata": {
    "paper_title": "...",
    "authors": [...],
    "year": 2023,
    "section_hierarchy": ["Results", "IIT 4.0 Validation"],
    "key_claims": ["Φ correlates with consciousness levels"],
    "citations": ["Tononi2016", "Koch2019"],
    "entities": ["IIT", "Φ", "NCC"],
    "confidence_score": 0.95
  }
}
```

---

## Quality Metrics

- **Coverage:** Papers per topic, citation diversity
- **Accuracy:** OCR quality, metadata completeness
- **Retrieval:** Precision@5, recall@10, MRR
- **Consistency:** Citation accuracy, claim verification
- **Freshness:** Days since latest paper added

---

## Contributing

QUALIA aims to be the **source of truth** for consciousness research. Contributions welcome:

1. **Papers:** Submit high-quality sources via issues
2. **Validation:** Review extraction accuracy
3. **Queries:** Add benchmark questions to tests
4. **Agents:** Develop specialized analysis agents

---

## License

MIT - See LICENSE file

---

## Citation

If you use QUALIA in your research:

```bibtex
@software{qualia2025,
  title = {QUALIA: Quantitative Literature Intelligence Archive},
  author = {WAR-0},
  year = {2025},
  url = {https://github.com/WAR-0/QUALIA}
}
```

---

## Roadmap

- [x] Repository setup
- [x] Data structure design
- [ ] PostgreSQL schema implementation
- [ ] Stage 1: Acquisition & cataloging
- [ ] Stage 2: Quality validation
- [ ] Stage 3: Content extraction
- [ ] Stage 4: Intelligent chunking
- [ ] Stage 5: Multi-modal embedding
- [ ] Stage 6: Knowledge graph
- [ ] Stage 7: QA benchmarking
- [ ] Stage 8: Peer review agent

---

**Status:** Active Development
**Contact:** GitHub Issues

*"Making the invisible visible through structured intelligence."*
