"""
The script will:
- Connect to Supabase using psycopg2.
- Register the four PDF documents.
- Assign the intended RBAC roles.
- Extract page-aware chunks.
- Generate Cloudflare embeddings.
- Verify that no PDF chunks are missing embeddings.

We'll reuse only two useful components:
- PdfReader for page-by-page PDF extraction.
- chunk_text() for consistent chunking (500 characters, 50-character overlap).
The new Supabase script will create chunks directly, preserve page numbers, and never clear existing chunks."""
from pathlib import Path
import os

from dotenv import load_dotenv

# Load the repository's .env explicitly.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=False)

from pypdf import PdfReader
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.rbac import Document, DocumentChunk, Role
from app.ingestion.text_ingestion import chunk_text
from app.ingestion.embedding_service import generate_embedding


PDF_DOCUMENTS = {
    "HR Operations and Employee Procedures": {
        "file_path": "data/evaluation/pdf/hr/HR_Operations_and_Employee_Procedures.pdf",
        "classification": "confidential",
        "roles": ["admin", "hr_manager"],
    },
    "Engineering Architecture and Technical Standards": {
        "file_path": "data/evaluation/pdf/engineering/Engineering_Architecture_and_Technical_Standards.pdf",
        "classification": "internal",
        "roles": ["admin", "engineer"],
    },
    "Finance Controls and Financial Procedures": {
        "file_path": "data/evaluation/pdf/finance/Finance_Controls_and_Financial_Procedures.pdf",
        "classification": "confidential",
        "roles": ["admin"],
    },
    "Company-Wide Employee Policies": {
        "file_path": "data/evaluation/pdf/company_wide/Company_Wide_Employee_Policies.pdf",
        "classification": "public",
        "roles": ["admin", "hr_manager", "engineer", "employee"],
    },
}


def main():
    database_url = os.getenv("SUPABASE_DATABASE_URL")

    if not database_url:
        raise RuntimeError("SUPABASE_DATABASE_URL is missing.")

    if ".pooler.supabase.com" not in database_url:
        raise RuntimeError(
            "Safety check failed: expected a Supabase Session Pooler URL."
        )

    if "dbname=postgres" in database_url:
        pass
    elif not database_url.rstrip("/").endswith("/postgres"):
        raise RuntimeError(
            "Safety check failed: expected the Supabase postgres database."
        )

    if os.getenv("EMBEDDING_PROVIDER", "").lower() != "cloudflare":
        raise RuntimeError("EMBEDDING_PROVIDER must be cloudflare.")

    expected_model = "@cf/baai/bge-large-en-v1.5"
    actual_model = os.getenv("CLOUDFLARE_EMBEDDING_MODEL")

    if actual_model != expected_model:
        raise RuntimeError(
            f"Expected embedding model {expected_model}, got {actual_model}."
        )

    if not os.getenv("CLOUDFLARE_ACCOUNT_ID"):
        raise RuntimeError("CLOUDFLARE_ACCOUNT_ID is missing.")

    if not os.getenv("CLOUDFLARE_API_TOKEN"):
        raise RuntimeError("CLOUDFLARE_API_TOKEN is missing.")

    # Validate all source PDFs before connecting or modifying the database.
    print("\nValidating PDF files...")

    for name, config in PDF_DOCUMENTS.items():
        path = PROJECT_ROOT / config["file_path"]

        if not path.is_file():
            raise FileNotFoundError(f"PDF not found for {name}: {path}")

        if path.suffix.lower() != ".pdf" or path.stat().st_size == 0:
            raise ValueError(f"Invalid or empty PDF: {path}")

    print("All four PDF files found.")
    database_url = database_url.replace(
        "postgresql://",
        "postgresql+psycopg2://",
        1,
    )
    engine = create_engine(database_url, pool_pre_ping=True)
    Session = sessionmaker(bind=engine, autoflush=False)
    db = Session()

    try:
        required_roles = {
            role
            for config in PDF_DOCUMENTS.values()
            for role in config["roles"]
        }

        roles = {
            role.name: role
            for role in db.query(Role)
            .filter(Role.name.in_(required_roles))
            .all()
        }

        missing_roles = required_roles - set(roles)

        if missing_roles:
            raise RuntimeError(f"Missing Supabase roles: {missing_roles}")

        total_chunks = 0
        total_new_embeddings = 0

        for document_name, config in PDF_DOCUMENTS.items():
            print(f"\nProcessing: {document_name}")

            file_path = PROJECT_ROOT / config["file_path"]

            document = (
                db.query(Document)
                .filter(Document.name == document_name)
                .first()
            )

            if document and document.source != "pdf":
                raise ValueError(
                    f"{document_name} already exists with "
                    f"source={document.source!r}, not 'pdf'."
                )

            if not document:
                document = Document(
                    name=document_name,
                    source="pdf",
                    classification=config["classification"],
                )
                db.add(document)
                db.flush()
            else:
                document.classification = config["classification"]

            # Set exact intended roles for these PDF documents.
            document.roles = [
                roles[role_name] for role_name in config["roles"]
            ]

            db.commit()
            document_id = document.id

            existing_chunks = (
                db.query(DocumentChunk)
                .filter(DocumentChunk.document_id == document_id)
                .count()
            )

            if existing_chunks == 0:
                reader = PdfReader(str(file_path))
                chunk_index = 0
                created_chunks = 0

                for page_number, page in enumerate(reader.pages, start=1):
                    page_text = page.extract_text() or ""

                    if not page_text.strip():
                        continue

                    page_chunks = chunk_text(page_text)

                    for content in page_chunks:
                        if not content.strip():
                            continue

                        db.add(
                            DocumentChunk(
                                document_id=document_id,
                                content=content,
                                chunk_index=chunk_index,
                                page_number=page_number,
                            )
                        )

                        chunk_index += 1
                        created_chunks += 1

                if created_chunks == 0:
                    raise ValueError(
                        f"No extractable text found in {document_name}. "
                        "The PDF may be scanned or image-only."
                    )

                db.commit()
                print(f"Chunks created: {created_chunks}")

            else:
                print(
                    f"Existing chunks preserved: {existing_chunks}"
                )

            # Embed missing chunks only. Existing embeddings are preserved.
            chunks = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document_id,
                    DocumentChunk.embedding.is_(None),
                )
                .order_by(DocumentChunk.chunk_index)
                .all()
            )

            print(f"Chunks requiring embeddings: {len(chunks)}")

            generated = 0

            for chunk in chunks:
                chunk.embedding = generate_embedding(chunk.content)
                generated += 1

                if generated % 10 == 0:
                    db.commit()
                    print(f"Embeddings generated: {generated}")

            db.commit()

            total_chunks += (
                db.query(DocumentChunk)
                .filter(DocumentChunk.document_id == document_id)
                .count()
            )
            total_new_embeddings += generated

            print(f"Embeddings generated: {generated}")
            print("Document committed successfully.")

        # Final verification for all four PDFs.
        print("\n===== PDF INGESTION SUMMARY =====")

        missing_embeddings = 0

        for document_name in PDF_DOCUMENTS:
            document = (
                db.query(Document)
                .filter(Document.name == document_name)
                .first()
            )

            count = (
                db.query(DocumentChunk)
                .filter(DocumentChunk.document_id == document.id)
                .count()
            )

            embedded = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document.id,
                    DocumentChunk.embedding.isnot(None),
                )
                .count()
            )

            missing_embeddings += count - embedded

            print(
                f"{document_name}\n"
                f"  Document ID: {document.id}\n"
                f"  Total chunks: {count}\n"
                f"  Embedded chunks: {embedded}\n"
            )

        print(f"Total chunks: {total_chunks}")
        print(f"New embeddings generated: {total_new_embeddings}")
        print(f"Chunks missing embeddings: {missing_embeddings}")

        if missing_embeddings:
            raise RuntimeError(
                "PDF ingestion incomplete: some chunks lack embeddings."
            )

        print("\nSupabase PDF ingestion completed successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
        engine.dispose()


if __name__ == "__main__":
    main()
