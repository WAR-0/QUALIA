#!/usr/bin/env python3
"""
Initialize QUALIA PostgreSQL Database
=====================================
Creates all tables, indexes, and initial data.

Usage:
    python scripts/01_acquisition/init_database.py
"""

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import os
from pathlib import Path

# Database configuration
DB_NAME = os.getenv("QUALIA_DB_NAME", "qualia_bibliography")
DB_USER = os.getenv("QUALIA_DB_USER", os.getenv("USER"))
DB_PASSWORD = os.getenv("QUALIA_DB_PASSWORD", "")
DB_HOST = os.getenv("QUALIA_DB_HOST", "localhost")
DB_PORT = os.getenv("QUALIA_DB_PORT", "5432")


def create_database():
    """Create the database if it doesn't exist."""
    print(f"Creating database: {DB_NAME}")

    # Connect to PostgreSQL server
    conn = psycopg2.connect(
        dbname="postgres",
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = conn.cursor()

    # Check if database exists
    cursor.execute(
        "SELECT 1 FROM pg_database WHERE datname = %s",
        (DB_NAME,)
    )

    if cursor.fetchone():
        print(f"   ✓ Database '{DB_NAME}' already exists")
    else:
        cursor.execute(f'CREATE DATABASE {DB_NAME}')
        print(f"   ✓ Database '{DB_NAME}' created")

    cursor.close()
    conn.close()


def get_connection():
    """Get connection to QUALIA database."""
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )


def create_tables(conn):
    """Create all tables."""
    print("\nCreating tables...")

    cursor = conn.cursor()

    # Papers table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS papers (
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

            citation_count      INTEGER DEFAULT 0,
            impact_factor       FLOAT,
            altmetric_score     FLOAT,

            ocr_quality         FLOAT,
            completeness_score  FLOAT,
            quality_flags       JSONB,

            created_at          TIMESTAMP DEFAULT NOW(),
            updated_at          TIMESTAMP DEFAULT NOW(),
            last_checked        TIMESTAMP,

            metadata            JSONB
        )
    """)
    print("   ✓ papers")

    # Authors table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS authors (
            id                  SERIAL PRIMARY KEY,
            name                VARCHAR(255) NOT NULL,
            orcid               VARCHAR(19),
            email               VARCHAR(255),
            affiliation         VARCHAR(500),
            h_index             INTEGER,
            total_citations     INTEGER,
            created_at          TIMESTAMP DEFAULT NOW(),
            updated_at          TIMESTAMP DEFAULT NOW(),
            metadata            JSONB
        )
    """)
    print("   ✓ authors")

    # Paper-Authors junction
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS paper_authors (
            paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
            author_id           INTEGER REFERENCES authors(id) ON DELETE CASCADE,
            author_position     INTEGER,
            is_corresponding    BOOLEAN DEFAULT FALSE,
            PRIMARY KEY (paper_id, author_id)
        )
    """)
    print("   ✓ paper_authors")

    # Topics table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS topics (
            id                  SERIAL PRIMARY KEY,
            name                VARCHAR(255) NOT NULL UNIQUE,
            parent_id           INTEGER REFERENCES topics(id),
            description         TEXT,
            aliases             TEXT[],
            created_at          TIMESTAMP DEFAULT NOW()
        )
    """)
    print("   ✓ topics")

    # Paper-Topics junction
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS paper_topics (
            paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
            topic_id            INTEGER REFERENCES topics(id) ON DELETE CASCADE,
            relevance_score     FLOAT DEFAULT 1.0,
            assigned_by         VARCHAR(50),
            PRIMARY KEY (paper_id, topic_id)
        )
    """)
    print("   ✓ paper_topics")

    # Sources table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sources (
            id                  SERIAL PRIMARY KEY,
            paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
            source_type         VARCHAR(50) NOT NULL,
            source_url          TEXT,
            local_path          TEXT,
            file_size           BIGINT,
            file_hash           VARCHAR(64),
            download_date       TIMESTAMP,
            download_status     VARCHAR(50),
            error_message       TEXT,
            created_at          TIMESTAMP DEFAULT NOW()
        )
    """)
    print("   ✓ sources")

    # Citations network
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS citations (
            citing_paper_id     INTEGER REFERENCES papers(id) ON DELETE CASCADE,
            cited_paper_id      INTEGER REFERENCES papers(id) ON DELETE CASCADE,
            context             TEXT,
            section             VARCHAR(100),
            citation_type       VARCHAR(50),
            PRIMARY KEY (citing_paper_id, cited_paper_id)
        )
    """)
    print("   ✓ citations")

    # Structured content
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS structured_content (
            id                  SERIAL PRIMARY KEY,
            paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
            section_type        VARCHAR(100) NOT NULL,
            section_number      VARCHAR(20),
            title               TEXT,
            content             TEXT NOT NULL,
            word_count          INTEGER,
            figure_number       VARCHAR(20),
            caption             TEXT,
            metadata            JSONB
        )
    """)
    print("   ✓ structured_content")

    # Quality checks
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quality_checks (
            id                  SERIAL PRIMARY KEY,
            paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
            check_type          VARCHAR(100) NOT NULL,
            status              VARCHAR(50),
            score               FLOAT,
            details             JSONB,
            checked_at          TIMESTAMP DEFAULT NOW()
        )
    """)
    print("   ✓ quality_checks")

    # Processing log
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS processing_log (
            id                  SERIAL PRIMARY KEY,
            paper_id            INTEGER REFERENCES papers(id) ON DELETE CASCADE,
            stage               VARCHAR(50) NOT NULL,
            status              VARCHAR(50),
            message             TEXT,
            processing_time     FLOAT,
            processed_at        TIMESTAMP DEFAULT NOW()
        )
    """)
    print("   ✓ processing_log")

    conn.commit()


def create_indexes(conn):
    """Create indexes for performance."""
    print("\nCreating indexes...")

    cursor = conn.cursor()

    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_papers_doi ON papers(doi)",
        "CREATE INDEX IF NOT EXISTS idx_papers_year ON papers(year)",
        "CREATE INDEX IF NOT EXISTS idx_papers_journal ON papers(journal)",
        "CREATE INDEX IF NOT EXISTS idx_papers_quality ON papers(completeness_score DESC)",
        "CREATE INDEX IF NOT EXISTS idx_authors_name ON authors(name)",
        "CREATE INDEX IF NOT EXISTS idx_authors_orcid ON authors(orcid)",
        "CREATE INDEX IF NOT EXISTS idx_paper_authors_paper ON paper_authors(paper_id)",
        "CREATE INDEX IF NOT EXISTS idx_paper_authors_author ON paper_authors(author_id)",
        "CREATE INDEX IF NOT EXISTS idx_paper_topics_paper ON paper_topics(paper_id)",
        "CREATE INDEX IF NOT EXISTS idx_paper_topics_topic ON paper_topics(topic_id)",
        "CREATE INDEX IF NOT EXISTS idx_sources_paper ON sources(paper_id)",
        "CREATE INDEX IF NOT EXISTS idx_sources_type ON sources(source_type)",
        "CREATE INDEX IF NOT EXISTS idx_citations_citing ON citations(citing_paper_id)",
        "CREATE INDEX IF NOT EXISTS idx_citations_cited ON citations(cited_paper_id)",
        "CREATE INDEX IF NOT EXISTS idx_structured_paper ON structured_content(paper_id)",
        "CREATE INDEX IF NOT EXISTS idx_quality_paper ON quality_checks(paper_id)",
    ]

    for idx in indexes:
        cursor.execute(idx)
        print(f"   ✓ {idx.split('idx_')[1].split()[0]}")

    conn.commit()


def insert_core_topics(conn):
    """Insert core research topics."""
    print("\nInserting core topics...")

    cursor = conn.cursor()

    topics = [
        ("Hard Problem of Consciousness", "Explanatory gap between physical processes and subjective experience"),
        ("Integrated Information Theory", "IIT - Tononi's framework based on Φ"),
        ("Global Workspace Theory", "GWT - Broadcasting model of consciousness"),
        ("Higher-Order Theories", "HOT - Meta-representation theories"),
        ("Neural Correlates of Consciousness", "NCC - Empirical markers"),
        ("Emergent Phenomena", "Complexity, self-organization, criticality"),
        ("Time Perception", "Temporal binding, duration estimation"),
        ("Predictive Processing", "Free energy principle, predictive coding"),
        ("Quantum Consciousness", "Penrose-Hameroff, quantum cognition"),
        ("AI Consciousness", "Machine consciousness, substrate independence"),
        ("Attention", "Selective attention, attentional mechanisms"),
        ("Working Memory", "Short-term memory, cognitive load"),
        ("Phenomenology", "First-person experience, qualia"),
        ("Neural Networks", "Deep learning, artificial neural systems"),
        ("Information Theory", "Shannon entropy, mutual information"),
    ]

    for name, description in topics:
        cursor.execute("""
            INSERT INTO topics (name, description)
            VALUES (%s, %s)
            ON CONFLICT (name) DO NOTHING
        """, (name, description))
        print(f"   ✓ {name}")

    conn.commit()


def main():
    """Main initialization process."""
    print("="*80)
    print("QUALIA DATABASE INITIALIZATION")
    print("="*80)

    try:
        # Create database
        create_database()

        # Connect to database
        conn = get_connection()

        # Create schema
        create_tables(conn)
        create_indexes(conn)
        insert_core_topics(conn)

        # Summary
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM topics")
        topic_count = cursor.fetchone()[0]

        print("\n" + "="*80)
        print("✅ INITIALIZATION COMPLETE")
        print("="*80)
        print(f"\nDatabase: {DB_NAME}")
        print(f"Topics loaded: {topic_count}")
        print(f"\nConnection string:")
        print(f"  postgresql://{DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME}")
        print()

        conn.close()

    except Exception as e:
        print(f"\n❌ Error: {e}")
        raise


if __name__ == "__main__":
    main()
