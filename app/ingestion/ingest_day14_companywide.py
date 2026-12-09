
from pathlib import Path

from app.db.database import SessionLocal
from app.models.rbac import Document, DocumentChunk, Role
from app.ingestion.text_ingestion import ingest_document
from app.ingestion.embedding_service import generate_embedding


COMPANY_DOCUMENTS = {
    "Company-Wide Employee Handbook": (
        "data/evaluation/txt/company_wide/"
        "Company_Wide_Employee_Handbook.txt"
    ),
    "Company-Wide Workplace Conduct and Respect": (
        "data/evaluation/txt/company_wide/"
        "Company_Wide_Workplace_Conduct_and_Respect.txt"
    ),
    "Company-Wide IT and Information Security Basics": (
        "data/evaluation/txt/company_wide/"
        "Company_Wide_IT_and_Information_Security_Basics.txt"
    ),
}

REQUIRED_ROLES = [
    "admin",
    "hr_manager",
    "engineer",
    "employee",
]


def ingest_company_documents():
    db = SessionLocal()

    try:
        # 1. Validate all source files
        for file_path in COMPANY_DOCUMENTS.values():
            if not Path(file_path).is_file():
                raise FileNotFoundError(
                    f"File not found: {file_path}"
                )

        # 2. Validate existing roles
        roles = {
            role.name: role
            for role in db.query(Role)
            .filter(Role.name.in_(REQUIRED_ROLES))
            .all()
        }

        missing_roles = set(REQUIRED_ROLES) - set(roles)

        if missing_roles:
            raise ValueError(
                f"Missing database roles: {missing_roles}"
            )

        documents = {}

        # 3. Register documents and assign all employee roles
        for document_name, file_path in COMPANY_DOCUMENTS.items():

            document = (
                db.query(Document)
                .filter(Document.name == document_name)
                .first()
            )

            if document and document.source != "txt":
                raise ValueError(
                    f"Existing document has a different source: "
                    f"{document_name}"
                )

            if not document:
                document = Document(
                    name=document_name,
                    source="txt",
                    classification="public",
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

        print("\nDocument registration completed.")

        # 4. Create chunks
        for document_name, (document_id, file_path) in documents.items():

            existing_chunks = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document_id
                )
                .count()
            )

            if existing_chunks == 0:
                count = ingest_document(
                    db,
                    document_name,
                    file_path,
                )

                print(
                    f"{document_name}: {count} chunks created"
                )
            else:
                print(
                    f"{document_name}: {existing_chunks} "
                    "existing chunks. Skipping ingestion."
                )

        # 5. Generate embeddings only for these documents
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

        print(
            f"\nCompany-wide chunks requiring embeddings: "
            f"{len(chunks)}"
        )

        for chunk in chunks:
            chunk.embedding = generate_embedding(chunk.content)

            print(f"Embedded chunk ID: {chunk.id}")

        db.commit()

        print(
            "\nCompany-wide document ingestion "
            "completed successfully."
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    ingest_company_documents()
