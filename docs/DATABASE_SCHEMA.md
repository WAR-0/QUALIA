# QUALIA Database Schema

**Database:** PostgreSQL 14+
**Purpose:** Master catalog of academic papers with full provenance tracking

---

## Core Tables

### `papers`

Primary repository of paper metadata.

```sql
CREATE TABLE papers (
    id                  SERIAL PRIMARY KEY,
    doi                 VARCHAR(255) UNIQUE,
    arxiv_id            VARCHAR(50),
    pmid                VARCHAR(20),
    title               TEXT NOT NULL,
    abstract            TEXT,
    year                INTEGER,
    publication_date    DATE,
    journal             VARCHAR(500),
    volume              VARCHAR(50),
    issue               VARCHAR(50),
    pages               VARCHAR(100),
    publisher           VARCHAR(255),
    open_access         BOOLEAN DEFAULT FALSE,
    retracted           BOOLEAN DEFAULT FALSE,
    retraction_note     TEXT,

    -- Impact metrics
    citation_count      INTEGER DEFAULT 0,
    impact_factor       FLOAT,
    altmetric_score     FLOAT,

    -- Quality metrics
    ocr_quality         FLOAT,  -- 0.0 to 1.0
    completeness_score  FLOAT,  -- 0.0 to 1.0
    quality_flags       JSONB,  -- {missing_sections: [], low_quality_pages: []}

    -- Timestamps
    created_at          TIMESTAMP DEFAULT NOW(),
    updated_at          TIMESTAMP DEFAULT NOW(),
    last_checked        TIMESTAMP,

    -- Full metadata JSONB for flexibility
    metadata            JSONB
);

CREATE INDEX idx_papers_doi ON papers(doi);
CREATE INDEX idx_papers_year ON papers(year);
CREATE INDEX idx_papers_journal ON papers(journal);
CREATE INDEX idx_papers_quality ON papers(completeness_score DESC);
CREATE INDEX idx_papers_citations ON papers(citation_count DESC);
```

---

### `authors`

```sql
CREATE TABLE authors (
    id                  SERIAL PRIMARY KEY,
    name                VARCHAR(255) NOT NULL,
    orcid               VARCHAR(19),  -- 0000-0002-1825-0097
    email               VARCHAR(255),
    affiliation         VARCHAR(500),
    h_index             INTEGER,
    total_citations     INTEGER,

    created_at          TIMESTAMP DEFAULT NOW(),
    updated_at          TIMESTAMP DEFAULT NOW(),

    metadata            JSONB
);

CREATE INDEX idx_authors_name ON authors(name);
CREATE INDEX idx_authors_orcid ON authors(orcid);
```

---

### `paper_authors`

Many-to-many relationship between papers and authors.

```sql
CREATE TABLE paper_authors (
    paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
    author_id           INTEGER REFERENCES authors(id) ON DELETE CASCADE,
    author_position     INTEGER,  -- 1=first, 2=second, etc.
    is_corresponding    BOOLEAN DEFAULT FALSE,

    PRIMARY KEY (paper_id, author_id)
);

CREATE INDEX idx_paper_authors_paper ON paper_authors(paper_id);
CREATE INDEX idx_paper_authors_author ON paper_authors(author_id);
```

---

### `topics`

Research domains and subtopics.

```sql
CREATE TABLE topics (
    id                  SERIAL PRIMARY KEY,
    name                VARCHAR(255) NOT NULL UNIQUE,
    parent_id           INTEGER REFERENCES topics(id),  -- For hierarchy
    description         TEXT,
    aliases             TEXT[],  -- ["IIT", "Integrated Information Theory"]

    created_at          TIMESTAMP DEFAULT NOW()
);

-- Core topics
INSERT INTO topics (name, description) VALUES
    ('Hard Problem of Consciousness', 'Explanatory gap between physical processes and subjective experience'),
    ('Integrated Information Theory', 'IIT - Tononi''s framework based on Φ'),
    ('Global Workspace Theory', 'GWT - Broadcasting model of consciousness'),
    ('Higher-Order Theories', 'HOT - Meta-representation theories'),
    ('Neural Correlates of Consciousness', 'NCC - Empirical markers'),
    ('Emergent Phenomena', 'Complexity, self-organization, criticality'),
    ('Time Perception', 'Temporal binding, duration estimation'),
    ('Predictive Processing', 'Free energy principle, predictive coding'),
    ('Quantum Consciousness', 'Penrose-Hameroff, quantum cognition'),
    ('AI Consciousness', 'Machine consciousness, substrate independence');
```

---

### `paper_topics`

```sql
CREATE TABLE paper_topics (
    paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
    topic_id            INTEGER REFERENCES topics(id) ON DELETE CASCADE,
    relevance_score     FLOAT DEFAULT 1.0,  -- 0.0 to 1.0
    assigned_by         VARCHAR(50),  -- 'manual', 'classifier', 'keyword'

    PRIMARY KEY (paper_id, topic_id)
);

CREATE INDEX idx_paper_topics_paper ON paper_topics(paper_id);
CREATE INDEX idx_paper_topics_topic ON paper_topics(topic_id);
CREATE INDEX idx_paper_topics_relevance ON paper_topics(relevance_score DESC);
```

---

### `sources`

Track where papers came from and what formats we have.

```sql
CREATE TABLE sources (
    id                  SERIAL PRIMARY KEY,
    paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
    source_type         VARCHAR(50) NOT NULL,  -- 'pdf', 'html', 'xml', 'api'
    source_url          TEXT,
    local_path          TEXT,
    file_size           BIGINT,
    file_hash           VARCHAR(64),  -- SHA256
    download_date       TIMESTAMP,
    download_status     VARCHAR(50),  -- 'success', 'failed', 'partial'
    error_message       TEXT,

    created_at          TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_sources_paper ON sources(paper_id);
CREATE INDEX idx_sources_type ON sources(source_type);
CREATE INDEX idx_sources_status ON sources(download_status);
```

---

### `citations`

Citation network (who cites whom).

```sql
CREATE TABLE citations (
    citing_paper_id     INTEGER REFERENCES papers(id) ON DELETE CASCADE,
    cited_paper_id      INTEGER REFERENCES papers(id) ON DELETE CASCADE,
    context             TEXT,  -- Text surrounding the citation
    section             VARCHAR(100),  -- 'introduction', 'methods', 'results'
    citation_type       VARCHAR(50),  -- 'supporting', 'contradicting', 'method'

    PRIMARY KEY (citing_paper_id, cited_paper_id)
);

CREATE INDEX idx_citations_citing ON citations(citing_paper_id);
CREATE INDEX idx_citations_cited ON citations(cited_paper_id);
```

---

### `structured_content`

Parsed paper sections.

```sql
CREATE TABLE structured_content (
    id                  SERIAL PRIMARY KEY,
    paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
    section_type        VARCHAR(100) NOT NULL,  -- 'abstract', 'introduction', etc.
    section_number      VARCHAR(20),  -- '2.1', '3.2.1'
    title               TEXT,
    content             TEXT NOT NULL,
    word_count          INTEGER,

    -- For figures/tables
    figure_number       VARCHAR(20),
    caption             TEXT,

    metadata            JSONB
);

CREATE INDEX idx_structured_paper ON structured_content(paper_id);
CREATE INDEX idx_structured_section ON structured_content(section_type);
```

---

### `entities`

Extracted entities (concepts, claims, methods).

```sql
CREATE TABLE entities (
    id                  SERIAL PRIMARY KEY,
    entity_type         VARCHAR(50) NOT NULL,  -- 'concept', 'claim', 'method', 'finding'
    name                VARCHAR(500) NOT NULL,
    canonical_form      VARCHAR(500),  -- Normalized version
    description         TEXT,

    created_at          TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_entities_type ON entities(entity_type);
CREATE INDEX idx_entities_name ON entities(name);
```

---

### `paper_entities`

Link entities to papers with context.

```sql
CREATE TABLE paper_entities (
    paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
    entity_id           INTEGER REFERENCES entities(id) ON DELETE CASCADE,
    context             TEXT,  -- Surrounding text
    confidence          FLOAT,  -- Extraction confidence
    frequency           INTEGER,  -- How many times mentioned

    PRIMARY KEY (paper_id, entity_id)
);

CREATE INDEX idx_paper_entities_paper ON paper_entities(paper_id);
CREATE INDEX idx_paper_entities_entity ON paper_entities(entity_id);
```

---

### `chunks`

Processed chunks ready for embedding.

```sql
CREATE TABLE chunks (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
    content_id          INTEGER REFERENCES structured_content(id),
    chunk_index         INTEGER NOT NULL,
    total_chunks        INTEGER,

    text                TEXT NOT NULL,
    word_count          INTEGER,
    char_count          INTEGER,

    -- Hierarchical context
    section_hierarchy   TEXT[],  -- ['Results', 'IIT Validation', 'Φ Measurement']

    -- Semantic metadata
    key_claims          TEXT[],
    cited_papers        TEXT[],  -- DOIs
    entities            TEXT[],

    -- Quality
    confidence_score    FLOAT,

    -- Embedding reference
    embedding_id        VARCHAR(100),  -- ID in vector store
    embedded_at         TIMESTAMP,

    created_at          TIMESTAMP DEFAULT NOW(),

    metadata            JSONB
);

CREATE INDEX idx_chunks_paper ON chunks(paper_id);
CREATE INDEX idx_chunks_embedded ON chunks(embedded_at) WHERE embedded_at IS NOT NULL;
```

---

### `quality_checks`

Track quality validation results.

```sql
CREATE TABLE quality_checks (
    id                  SERIAL PRIMARY KEY,
    paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
    check_type          VARCHAR(100) NOT NULL,  -- 'ocr_quality', 'completeness', 'duplication'
    status              VARCHAR(50),  -- 'passed', 'failed', 'warning'
    score               FLOAT,
    details             JSONB,
    checked_at          TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_quality_paper ON quality_checks(paper_id);
CREATE INDEX idx_quality_type ON quality_checks(check_type);
CREATE INDEX idx_quality_status ON quality_checks(status);
```

---

## Views

### `papers_with_stats`

Comprehensive paper view with calculated statistics.

```sql
CREATE VIEW papers_with_stats AS
SELECT
    p.*,
    COUNT(DISTINCT pa.author_id) as author_count,
    COUNT(DISTINCT pt.topic_id) as topic_count,
    COUNT(DISTINCT s.id) as source_count,
    COUNT(DISTINCT c.chunk_index) as chunk_count,
    COUNT(DISTINCT cit.cited_paper_id) as references_count,
    COUNT(DISTINCT cit2.citing_paper_id) as cited_by_count
FROM papers p
LEFT JOIN paper_authors pa ON p.id = pa.paper_id
LEFT JOIN paper_topics pt ON p.id = pt.paper_id
LEFT JOIN sources s ON p.id = s.paper_id
LEFT JOIN chunks c ON p.id = c.paper_id
LEFT JOIN citations cit ON p.id = cit.citing_paper_id
LEFT JOIN citations cit2 ON p.id = cit2.cited_paper_id
GROUP BY p.id;
```

---

### `high_quality_papers`

Papers that meet quality thresholds.

```sql
CREATE VIEW high_quality_papers AS
SELECT * FROM papers
WHERE
    completeness_score >= 0.8
    AND ocr_quality >= 0.9
    AND retracted = FALSE
    AND year >= 2000;
```

---

## Functions

### Update paper statistics

```sql
CREATE OR REPLACE FUNCTION update_paper_stats(paper_id_param INTEGER)
RETURNS VOID AS $$
BEGIN
    UPDATE papers
    SET
        citation_count = (
            SELECT COUNT(*) FROM citations WHERE cited_paper_id = paper_id_param
        ),
        updated_at = NOW()
    WHERE id = paper_id_param;
END;
$$ LANGUAGE plpgsql;
```

---

## Migrations

See `knowledge_graph/migrations/` for Alembic migration files.

---

## Backup Strategy

- **Daily**: Automated pg_dump of full database
- **Weekly**: Exported to JSON for portability
- **Monthly**: Archived to S3/cloud storage

---

## Performance Considerations

- All foreign keys have indexes
- Text search uses GIN indexes for JSONB
- Partitioning on `chunks` table by year if >10M rows
- Regular VACUUM and ANALYZE maintenance

---

**Last Updated:** 2025-10-05
**Schema Version:** 1.0.0
