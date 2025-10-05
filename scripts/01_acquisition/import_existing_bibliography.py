#!/usr/bin/env python3
"""
Import Existing TIC Bibliography into QUALIA
=============================================
Imports 2,011 citations from TIC/bibliography/bibliography.json into PostgreSQL.

Usage:
    python scripts/01_acquisition/import_existing_bibliography.py \
        --source /path/to/TIC/bibliography/bibliography.json
"""

import json
import psycopg2
import argparse
from pathlib import Path
from datetime import datetime
import os

# Database configuration
DB_NAME = os.getenv("QUALIA_DB_NAME", "qualia_bibliography")
DB_USER = os.getenv("QUALIA_DB_USER", os.getenv("USER"))
DB_PASSWORD = os.getenv("QUALIA_DB_PASSWORD", "")
DB_HOST = os.getenv("QUALIA_DB_HOST", "localhost")
DB_PORT = os.getenv("QUALIA_DB_PORT", "5432")


def get_connection():
    """Get database connection."""
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )


def get_or_create_author(cursor, author_name):
    """Get existing author ID or create new one."""
    # Check if exists
    cursor.execute(
        "SELECT id FROM authors WHERE name = %s",
        (author_name,)
    )
    result = cursor.fetchone()

    if result:
        return result[0]

    # Create new
    cursor.execute(
        "INSERT INTO authors (name) VALUES (%s) RETURNING id",
        (author_name,)
    )
    return cursor.fetchone()[0]


def import_citation(cursor, citation_data):
    """Import a single citation."""
    try:
        # Insert paper
        cursor.execute("""
            INSERT INTO papers (
                doi, arxiv_id, pmid, title, abstract, year,
                journal, volume, issue, pages, publisher,
                open_access, metadata, created_at
            ) VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s
            )
            ON CONFLICT (doi) DO UPDATE SET
                title = EXCLUDED.title,
                updated_at = NOW()
            RETURNING id
        """, (
            citation_data.get('doi'),
            citation_data.get('arxiv_id'),
            citation_data.get('pmid'),
            citation_data.get('title', 'Untitled'),
            citation_data.get('abstract'),
            citation_data.get('year'),
            citation_data.get('journal'),
            citation_data.get('volume'),
            citation_data.get('issue'),
            citation_data.get('pages'),
            citation_data.get('publisher'),
            False,  # open_access (will check later)
            json.dumps(citation_data),  # Store full original data
            citation_data.get('extracted_at', datetime.now().isoformat())
        ))

        paper_id = cursor.fetchone()[0]

        # Insert authors
        authors = citation_data.get('authors', [])
        for position, author_name in enumerate(authors, 1):
            if author_name:
                author_id = get_or_create_author(cursor, author_name)
                cursor.execute("""
                    INSERT INTO paper_authors (paper_id, author_id, author_position)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (paper_id, author_id) DO NOTHING
                """, (paper_id, author_id, position))

        # Insert sources
        sources = []

        # PDF source
        if citation_data.get('pdf_local_path'):
            sources.append({
                'type': 'pdf',
                'url': citation_data.get('pdf_url'),
                'path': citation_data.get('pdf_local_path'),
                'status': citation_data.get('download_status', 'downloaded')
            })

        # URL source (HTML)
        if citation_data.get('url'):
            sources.append({
                'type': 'html',
                'url': citation_data.get('url'),
                'path': None,
                'status': 'pending'
            })

        for source in sources:
            cursor.execute("""
                INSERT INTO sources (
                    paper_id, source_type, source_url, local_path, download_status
                ) VALUES (%s, %s, %s, %s, %s)
            """, (
                paper_id,
                source['type'],
                source.get('url'),
                source.get('path'),
                source.get('status', 'pending')
            ))

        return paper_id

    except Exception as e:
        print(f"   ⚠️  Error importing citation: {e}")
        return None


def import_bibliography(source_file):
    """Import entire bibliography."""
    print("="*80)
    print("IMPORTING TIC BIBLIOGRAPHY INTO QUALIA")
    print("="*80)

    # Load source data
    print(f"\n📂 Loading: {source_file}")
    with open(source_file, 'r') as f:
        bibliography = json.load(f)

    print(f"   ✓ Found {len(bibliography)} citations")

    # Connect to database
    conn = get_connection()
    cursor = conn.cursor()

    # Import statistics
    stats = {
        'total': len(bibliography),
        'imported': 0,
        'updated': 0,
        'failed': 0,
        'with_pdf': 0,
        'with_metadata': 0
    }

    print(f"\n📥 Importing citations...")

    for citation_id, citation_data in bibliography.items():
        paper_id = import_citation(cursor, citation_data)

        if paper_id:
            stats['imported'] += 1

            if citation_data.get('pdf_local_path'):
                stats['with_pdf'] += 1
            if citation_data.get('enriched_at'):
                stats['with_metadata'] += 1

            if stats['imported'] % 100 == 0:
                print(f"   Progress: {stats['imported']}/{stats['total']}")
                conn.commit()  # Commit periodically
        else:
            stats['failed'] += 1

    # Final commit
    conn.commit()

    # Get final counts
    cursor.execute("SELECT COUNT(*) FROM papers")
    total_papers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM authors")
    total_authors = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM sources WHERE download_status = 'downloaded'")
    downloaded_sources = cursor.fetchone()[0]

    # Summary
    print("\n" + "="*80)
    print("✅ IMPORT COMPLETE")
    print("="*80)
    print(f"\n📊 Statistics:")
    print(f"   Citations processed: {stats['total']}")
    print(f"   Successfully imported: {stats['imported']}")
    print(f"   Failed: {stats['failed']}")
    print(f"   With PDFs: {stats['with_pdf']}")
    print(f"   With metadata: {stats['with_metadata']}")
    print(f"\n📚 Database totals:")
    print(f"   Papers: {total_papers}")
    print(f"   Authors: {total_authors}")
    print(f"   Downloaded sources: {downloaded_sources}")
    print()

    cursor.close()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Import TIC bibliography into QUALIA")
    parser.add_argument(
        "--source",
        default="/Users/grey/War/projects/TIC/bibliography/bibliography.json",
        help="Path to bibliography.json"
    )

    args = parser.parse_args()

    source_file = Path(args.source)
    if not source_file.exists():
        print(f"❌ Error: Source file not found: {source_file}")
        return

    import_bibliography(source_file)


if __name__ == "__main__":
    main()
