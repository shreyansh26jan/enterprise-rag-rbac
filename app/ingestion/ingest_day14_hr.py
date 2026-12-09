
from pathlib import Path

from app.db.database import SessionLocal
from app.models.rbac import Document, DocumentChunk, Role
from app.ingestion.text_ingestion import ingest_document
from app.ingestion.embedding_service import generate_embedding


HR_DOCUMENTS = {
    "HR Employee Benefits": (
        "data/evaluation/txt/hr/HR_Employee_Benefits.txt"
    ),
    "HR Leave and Attendance Policy": (
        "data/evaluation/txt/hr/HR_Leave_and_Attendance_Policy.txt"
    ),
    "HR Recruitment and Onboarding": (
        "data/evaluation/txt/hr/HR_Recruitment_and_Onboarding.txt"
    ),
}

REQUIRED_ROLES = ["admin", "hr_manager"]


def ingest_hr_documents():
    db = SessionLocal()

    try:
        # 1. Validate files
        for file_path in HR_DOCUMENTS.values():
            if not Path(file_path).is_file():
                raise FileNotFoundError(
                    f"Document file not found: {file_path}"
                )

        # 2. Validate required roles
        roles = {
            role.name: role
            for role in db.query(Role)
            .filter(Role.name.in_(REQUIRED_ROLES))
            .all()
        }

        missing_roles = set(REQUIRED_ROLES) - set(roles)

        if missing_roles:
            raise ValueError(
                f"Missing roles in database: {missing_roles}"
            )

        documents = {}

        # 3. Register documents and assign roles
        for document_name, file_path in HR_DOCUMENTS.items():
            document = (
                db.query(Document)
                .filter(Document.name == document_name)
                .first()
            )

            if document and document.source != "txt":
                raise ValueError(
                    f"Document name already exists with a "
                    f"different source: {document_name}"
                )

            if not document:
                document = Document(
                    name=document_name,
                    source="txt",
                    classification="confidential",
                )
                db.add(document)
                db.flush()

            for role_name in REQUIRED_ROLES:
                role = roles[role_name]

                if role not in document.roles:
                    document.roles.append(role)

            documents[document_name] = (
                document.id,
                file_path,
            )

        db.commit()

        print("\nDocument registration and role assignment:")
        for name, (document_id, _) in documents.items():
            print(f"{name}: document ID {document_id}")

        # 4. Create chunks only when a document has none
        print("\nText ingestion:")

        for document_name, (document_id, file_path) in documents.items():
            chunk_count = (
                db.query(DocumentChunk)
                .filter(DocumentChunk.document_id == document_id)
                .count()
            )

            if chunk_count == 0:
                count = ingest_document(
                    db,
                    document_name,
                    file_path,
                )
                print(f"{document_name}: {count} chunks created")
            else:
                print(
                    f"{document_name}: already has "
                    f"{chunk_count} chunks; skipping re-ingestion"
                )

        # 5. Generate embeddings only for these HR documents
        document_ids = [
            document_id
            for document_id, _ in documents.values()
        ]

        chunks = (
            db.query(DocumentChunk)
            .filter(
                DocumentChunk.document_id.in_(document_ids),
                DocumentChunk.embedding.is_(None),
            )
            .all()
        )

        print(f"\nHR chunks requiring embeddings: {len(chunks)}")

        for chunk in chunks:
            chunk.embedding = generate_embedding(chunk.content)
            print(f"Embedded chunk ID: {chunk.id}")

        db.commit()

        print("\nHR document ingestion completed successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    ingest_hr_documents()
