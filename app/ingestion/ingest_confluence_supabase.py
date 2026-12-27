"""
The script will:
- Connect directly to Supabase using SUPABASE_DATABASE_URL.
- Fetch pages directly from the Confluence API.
- Assign admin to every Confluence page by default.
- Preserve any other role assignments already made manually.
- Preserve existing embeddings when page content hasn't changed.
- Recreate chunks and embeddings when page content changes.
- Generate Cloudflare embeddings using the 1024-dimensional model.
- Verify that all indexed Confluence chunks have embeddings.
"""
from pathlib import Path
from urllib.parse import urlparse
import os

from dotenv import load_dotenv

# Load the project .env explicitly.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=False)

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.rbac import Document, DocumentChunk, Role
from app.ingestion.confluence_client import ConfluenceClient
from app.ingestion.confluence_ingestion import (
    extract_page_text,
    _page_url,
)
from app.ingestion.text_ingestion import chunk_text
from app.ingestion.embedding_service import generate_embedding


def validate_configuration():
    """Validate Supabase, Cloudflare and Confluence configuration."""

    database_url = os.getenv("SUPABASE_DATABASE_URL")

    if not database_url:
        raise RuntimeError("SUPABASE_DATABASE_URL is missing.")

    parsed = urlparse(database_url)

    if not parsed.hostname or not parsed.hostname.endswith(
        ".pooler.supabase.com"
    ):
        raise RuntimeError(
            "Safety check failed: expected Supabase Session Pooler."
        )

    if parsed.path.rstrip("/") != "/postgres":
        raise RuntimeError(
            "Safety check failed: expected the postgres database."
        )

    if database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://",
            "postgresql+psycopg2://",
            1,
        )

    if os.getenv("EMBEDDING_PROVIDER", "").lower() != "cloudflare":
        raise RuntimeError("EMBEDDING_PROVIDER must be cloudflare.")

    expected_model = "@cf/baai/bge-large-en-v1.5"

    if os.getenv("CLOUDFLARE_EMBEDDING_MODEL") != expected_model:
        raise RuntimeError(
            f"CLOUDFLARE_EMBEDDING_MODEL must be {expected_model}."
        )

    required_variables = [
        "CLOUDFLARE_ACCOUNT_ID",
        "CLOUDFLARE_API_TOKEN",
        "CONFLUENCE_BASE_URL",
        "CONFLUENCE_EMAIL",
        "CONFLUENCE_API_TOKEN",
        "CONFLUENCE_SPACE_ID",
    ]

    missing = [
        key for key in required_variables
        if not os.getenv(key)
    ]

    if missing:
        raise RuntimeError(
            f"Missing required environment variables: {', '.join(missing)}"
        )

    classification = os.getenv(
        "CONFLUENCE_CLASSIFICATION", "internal"
    ).strip()

    allowed_classifications = {
        "public", "internal", "confidential", "restricted"
    }

    if classification not in allowed_classifications:
        raise ValueError(
            f"Invalid Confluence classification: {classification}"
        )

    return database_url, classification


def main():
    print("\n===== CONFLUENCE SUPABASE INGESTION =====")

    database_url, classification = validate_configuration()

    space_id = os.getenv("CONFLUENCE_SPACE_ID").strip()
    limit = int(os.getenv("CONFLUENCE_PAGE_LIMIT", "50"))

    if not 1 <= limit <= 250:
        raise ValueError(
            "CONFLUENCE_PAGE_LIMIT must be between 1 and 250."
        )

    print("Supabase configuration validated.")
    print("Cloudflare embedding configuration validated.")
    print(f"Confluence classification: {classification}")
    print(f"Confluence page limit: {limit}")

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
    )

    Session = sessionmaker(
        bind=engine,
        autoflush=False,
    )

    db = Session()

    try:
        # -------------------------------------------------
        # 1. Fetch admin role
        # -------------------------------------------------

        admin_role = (
            db.query(Role)
            .filter(Role.name == "admin")
            .first()
        )

        if admin_role is None:
            raise RuntimeError(
                "Admin role not found in Supabase."
            )

        # -------------------------------------------------
        # 2. Connect to Confluence and fetch pages
        # -------------------------------------------------

        print("\nConnecting to Confluence...")

        client = ConfluenceClient()

        pages = client.get_pages(
            space_id=space_id,
            limit=limit,
        )

        print(f"Pages fetched from Confluence: {len(pages)}")

        if not pages:
            print("No pages returned. Nothing to ingest.")
            return

        # -------------------------------------------------
        # 3. Process pages individually
        # -------------------------------------------------

        processed_pages = 0
        skipped_pages = 0
        created_documents = 0
        updated_documents = 0
        unchanged_documents = 0
        total_chunks = 0
        total_new_embeddings = 0
        processed_document_ids = []

        seen_page_ids = set()

        for page in pages:
            page_id = str(page.get("id") or "").strip()
            title = str(page.get("title") or "").strip()

            if not page_id or not title:
                print("Skipping page with missing ID or title.")
                skipped_pages += 1
                continue

            if page_id in seen_page_ids:
                print(f"Skipping duplicate page ID: {page_id}")
                skipped_pages += 1
                continue

            seen_page_ids.add(page_id)

            content = extract_page_text(page)

            if not content.strip():
                print(f"Skipping empty page: {title}")
                skipped_pages += 1
                continue

            print(f"\nProcessing: {title}")
            print(f"Confluence page ID: {page_id}")

            new_chunks = [
                chunk.strip()
                for chunk in chunk_text(content)
                if chunk.strip()
            ]

            if not new_chunks:
                print("No chunks generated. Skipping page.")
                skipped_pages += 1
                continue

            document = (
                db.query(Document)
                .filter(
                    Document.source == "confluence",
                    Document.source_id == page_id,
                )
                .first()
            )

            if document is None:
                document = Document(
                    name=title,
                    source="confluence",
                    source_id=page_id,
                    source_url=_page_url(client, page),
                    classification=classification,
                )

                db.add(document)
                db.flush()

                created_documents += 1
                print("New Confluence document registered.")

            else:
                document.name = title
                document.source_url = _page_url(client, page)
                document.classification = classification

                updated_documents += 1
                print("Existing Confluence document found.")

            # Always guarantee admin access.
            # Preserve any manually assigned roles.
            if all(
                role.name != "admin"
                for role in document.roles
            ):
                document.roles.append(admin_role)
                print("Admin role assigned.")

            existing_chunks = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document.id
                )
                .order_by(DocumentChunk.chunk_index)
                .all()
            )

            existing_content = [
                chunk.content for chunk in existing_chunks
            ]

            # Preserve existing chunks and embeddings if unchanged.
            if existing_content == new_chunks:
                print(
                    f"Content unchanged: preserving "
                    f"{len(existing_chunks)} existing chunks."
                )

                missing_chunks = [
                    chunk for chunk in existing_chunks
                    if chunk.embedding is None
                ]

                for chunk in missing_chunks:
                    chunk.embedding = generate_embedding(chunk.content)

                if missing_chunks:
                    db.commit()
                    total_new_embeddings += len(missing_chunks)
                    print(
                        f"Recovered missing embeddings: "
                        f"{len(missing_chunks)}"
                    )
                else:
                    db.commit()

                unchanged_documents += 1
                processed_document_ids.append(document.id)
                processed_pages += 1
                continue

            # Replace chunks only when the actual content changes.
            if existing_chunks:
                db.query(DocumentChunk).filter(
                    DocumentChunk.document_id == document.id
                ).delete(synchronize_session=False)

                db.flush()

                print("Previous chunks replaced because content changed.")

            new_document_chunks = []

            for index, chunk_content in enumerate(new_chunks):
                chunk = DocumentChunk(
                    document_id=document.id,
                    content=chunk_content,
                    chunk_index=index,
                )

                db.add(chunk)
                new_document_chunks.append(chunk)

            db.flush()

            print(f"Chunks created: {len(new_document_chunks)}")

            # -------------------------------------------------
            # 4. Generate embeddings
            # -------------------------------------------------

            print("Generating Cloudflare embeddings...")

            generated = 0

            for chunk in new_document_chunks:
                chunk.embedding = generate_embedding(chunk.content)
                generated += 1

                if generated % 10 == 0:
                    print(f"Embeddings generated: {generated}")

            # Commit page independently for resumability.
            db.commit()

            total_chunks += len(new_document_chunks)
            total_new_embeddings += generated
            processed_document_ids.append(document.id)
            processed_pages += 1

            print(f"Embeddings generated: {generated}")
            print("Page committed successfully.")

        # -------------------------------------------------
        # 5. Final verification
        # -------------------------------------------------

        print("\n===== CONFLUENCE INGESTION SUMMARY =====")

        missing_embeddings = 0
        verified_chunks = 0

        for document_id in processed_document_ids:
            document = db.get(Document, document_id)

            chunk_count = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document_id
                )
                .count()
            )

            embedded_count = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document_id,
                    DocumentChunk.embedding.isnot(None),
                )
                .count()
            )

            admin_assigned = any(
                role.name == "admin"
                for role in document.roles
            )

            missing_embeddings += chunk_count - embedded_count
            verified_chunks += chunk_count

            print(
                f"{document.name}\n"
                f"  Document ID: {document.id}\n"
                f"  Chunks: {chunk_count}\n"
                f"  Embedded: {embedded_count}\n"
                f"  Admin access: {admin_assigned}\n"
            )

            if not admin_assigned:
                raise RuntimeError(
                    f"Admin role missing for {document.name}"
                )

        print("----------------------------------------")
        print(f"Pages processed: {processed_pages}")
        print(f"Pages skipped: {skipped_pages}")
        print(f"New documents: {created_documents}")
        print(f"Existing documents encountered: {updated_documents}")
        print(f"Unchanged documents: {unchanged_documents}")
        print(f"Chunks verified: {verified_chunks}")
        print(f"New embeddings generated: {total_new_embeddings}")
        print(f"Chunks missing embeddings: {missing_embeddings}")

        if missing_embeddings:
            raise RuntimeError(
                "Some Confluence chunks are missing embeddings."
            )

        print(
            "\nSupabase Confluence ingestion completed successfully."
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
        engine.dispose()


if __name__ == "__main__":
    main()
