"""
This script:
- Connects exclusively to Supabase.
- Uses Cloudflare BGE Large embeddings (1024 dimensions), not local Ollama.
- Preserves existing document-role assignments.
- Skips documents that already have chunks.
- Embeds only chunks with missing embeddings.
- Can safely resume after an interrupted run.
"""
import os
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv()

from app.models.rbac import Document, DocumentChunk, Role
from app.ingestion.text_ingestion import chunk_text
from app.ingestion.embedding_service import generate_embedding

DOCUMENTS = [
    # Company-wide
    (
        "Company-Wide Employee Handbook",
        "data/evaluation/txt/company_wide/Company_Wide_Employee_Handbook.txt",
        "public",
        ["admin", "hr_manager", "engineer", "employee"],
    ),
    (
        "Company-Wide Workplace Conduct and Respect",
        "data/evaluation/txt/company_wide/Company_Wide_Workplace_Conduct_and_Respect.txt",
        "public",
        ["admin", "hr_manager", "engineer", "employee"],
    ),
    (
        "Company-Wide IT and Information Security Basics",
        "data/evaluation/txt/company_wide/Company_Wide_IT_and_Information_Security_Basics.txt",
        "public",
        ["admin", "hr_manager", "engineer", "employee"],
    ),

    # Engineering
    (
        "Engineering Release and Change Management",
        "data/evaluation/txt/engineering/Engineering_Release_and_Change_Management.txt",
        "internal",
        ["admin", "engineer"],
    ),
    (
        "Engineering Incident Response and On-Call",
        "data/evaluation/txt/engineering/Engineering_Incident_Response_and_On_Call.txt",
        "internal",
        ["admin", "engineer"],
    ),
    (
        "Engineering Secure Development Standard",
        "data/evaluation/txt/engineering/Engineering_Secure_Development_Standard.txt",
        "internal",
        ["admin", "engineer"],
    ),

    # Finance
    (
        "Finance Expense and Reimbursement Policy",
        "data/evaluation/txt/finance/Finance_Expense_and_Reimbursement_Policy.txt",
        "confidential",
        ["admin"],
    ),
    (
        "Finance Budget and Purchase Approval",
        "data/evaluation/txt/finance/Finance_Budget_and_Purchase_Approval.txt",
        "confidential",
        ["admin"],
    ),
    (
        "Finance Month-End Close and Reporting",
        "data/evaluation/txt/finance/Finance_Month_End_Close_and_Reporting.txt",
        "confidential",
        ["admin"],
    ),

    # HR
    (
        "HR Employee Benefits",
        "data/evaluation/txt/hr/HR_Employee_Benefits.txt",
        "confidential",
        ["admin", "hr_manager"],
    ),
    (
        "HR Leave and Attendance Policy",
        "data/evaluation/txt/hr/HR_Leave_and_Attendance_Policy.txt",
        "confidential",
        ["admin", "hr_manager"],
    ),
    (
        "HR Recruitment and Onboarding",
        "data/evaluation/txt/hr/HR_Recruitment_and_Onboarding.txt",
        "confidential",
        ["admin", "hr_manager"],
    ),
]

def get_supabase_engine():
    database_url = os.getenv("SUPABASE_DATABASE_URL")

    if not database_url:
        raise RuntimeError("SUPABASE_DATABASE_URL is missing.")

    parsed = urlparse(database_url)

    if (
        not parsed.hostname
        or not parsed.hostname.endswith(".pooler.supabase.com")
        or parsed.path.lstrip("/") != "postgres"
    ):
        raise RuntimeError("Supabase connection safety check failed.")

    if os.getenv("EMBEDDING_PROVIDER", "").lower() != "cloudflare":
        raise RuntimeError(
            "Set EMBEDDING_PROVIDER=cloudflare before ingestion."
        )

    expected_model = "@cf/baai/bge-large-en-v1.5"
    configured_model = os.getenv(
        "CLOUDFLARE_EMBEDDING_MODEL",
        expected_model,
    )

    if configured_model != expected_model:
        raise RuntimeError(
            f"Expected embedding model {expected_model}, "
            f"got {configured_model}."
        )

    if not os.getenv("CLOUDFLARE_ACCOUNT_ID"):
        raise RuntimeError("CLOUDFLARE_ACCOUNT_ID is missing.")

    if not os.getenv("CLOUDFLARE_API_TOKEN"):
        raise RuntimeError("CLOUDFLARE_API_TOKEN is missing.")

    database_url = database_url.replace(
        "postgresql://",
        "postgresql+psycopg2://",
        1,
    )

    return create_engine(database_url, pool_pre_ping=True)

def ingest_txt_documents():
    # Validate all files before making database changes.
    for name, file_path, classification, role_names in DOCUMENTS:
        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(
                f"Missing source file for {name}: {file_path}"
            )

        if not path.read_text(encoding="utf-8").strip():
            raise ValueError(f"Source file is empty: {file_path}")

    engine = get_supabase_engine()
    Session = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    db = Session()

    try:
        roles = {
            role.name: role
            for role in db.query(Role).all()
        }

        required_roles = {
            role
            for _, _, _, role_names in DOCUMENTS
            for role in role_names
        }

        missing_roles = required_roles - set(roles)

        if missing_roles:
            raise RuntimeError(
                f"Missing Supabase roles: {sorted(missing_roles)}"
            )

        total_chunks = 0
        total_embedded = 0

        for name, file_path, classification, role_names in DOCUMENTS:
            print(f"\nProcessing: {name}")

            document = (
                db.query(Document)
                .filter(Document.name == name)
                .first()
            )

            if document and document.source != "txt":
                raise ValueError(
                    f"Existing document has a different source: {name}"
                )

            if not document:
                document = Document(
                    name=name,
                    source="txt",
                    classification=classification,
                )
                db.add(document)
                db.flush()

            elif document.classification != classification:
                raise ValueError(
                    f"Classification mismatch for {name}: "
                    f"{document.classification} != {classification}"
                )

            # Preserve existing roles; add only intended roles.
            for role_name in role_names:
                role = roles[role_name]

                if role not in document.roles:
                    document.roles.append(role)

            db.flush()

            existing_chunks = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document.id
                )
                .count()
            )

            if existing_chunks == 0:
                content = Path(file_path).read_text(
                    encoding="utf-8"
                )

                chunks = chunk_text(
                    content,
                    chunk_size=500,
                    overlap=50,
                )

                if not chunks:
                    raise ValueError(
                        f"No chunks generated for {name}"
                    )

                for index, chunk_content in enumerate(chunks):
                    db.add(
                        DocumentChunk(
                            document_id=document.id,
                            content=chunk_content,
                            chunk_index=index,
                        )
                    )

                db.flush()
                print(f"Chunks created: {len(chunks)}")
            else:
                print(
                    f"Existing chunks found: {existing_chunks}. "
                    "Skipping chunk recreation."
                )

            # Embed missing chunks only.
            pending_chunks = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document.id,
                    DocumentChunk.embedding.is_(None),
                )
                .all()
            )

            print(
                f"Chunks requiring embeddings: {len(pending_chunks)}"
            )

            embedded = 0

            for chunk in pending_chunks:
                chunk.embedding = generate_embedding(chunk.content)
                embedded += 1

            # Commit each document separately so ingestion can resume.
            db.commit()

            total_chunks += (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document.id
                )
                .count()
            )
            total_embedded += embedded

            print(f"Embeddings generated: {embedded}")
            print("Document committed successfully.")

        print("\n===== TXT INGESTION SUMMARY =====")
        print(f"Documents processed: {len(DOCUMENTS)}")
        print(f"Total chunks: {total_chunks}")
        print(f"New embeddings generated: {total_embedded}")

        missing_embeddings = (
            db.query(DocumentChunk)
            .join(Document)
            .filter(
                Document.source == "txt",
                DocumentChunk.embedding.is_(None),
            )
            .count()
        )

        print(f"TXT chunks still missing embeddings: {missing_embeddings}")

        if missing_embeddings:
            raise RuntimeError(
                "Some TXT chunks still have missing embeddings."
            )

        print("Supabase TXT ingestion completed successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
        engine.dispose()

if __name__ == "__main__":
    ingest_txt_documents()