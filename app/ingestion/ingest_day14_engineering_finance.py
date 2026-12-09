
from pathlib import Path

from app.db.database import SessionLocal
from app.models.rbac import Document, DocumentChunk, Role
from app.ingestion.text_ingestion import ingest_document
from app.ingestion.embedding_service import generate_embedding


ENGINEERING_DOCUMENTS = {
    "Engineering Release and Change Management": (
        "data/evaluation/txt/engineering/"
        "Engineering_Release_and_Change_Management.txt"
    ),
    "Engineering Incident Response and On-Call": (
        "data/evaluation/txt/engineering/"
        "Engineering_Incident_Response_and_On_Call.txt"
    ),
    "Engineering Secure Development Standard": (
        "data/evaluation/txt/engineering/"
        "Engineering_Secure_Development_Standard.txt"
    ),
}

FINANCE_DOCUMENTS = {
    "Finance Expense and Reimbursement Policy": (
        "data/evaluation/txt/finance/"
        "Finance_Expense_and_Reimbursement_Policy.txt"
    ),
    "Finance Budget and Purchase Approval": (
        "data/evaluation/txt/finance/"
        "Finance_Budget_and_Purchase_Approval.txt"
    ),
    "Finance Month-End Close and Reporting": (
        "data/evaluation/txt/finance/"
        "Finance_Month_End_Close_and_Reporting.txt"
    ),
}

DOCUMENT_ROLE_MAPPING = {
    **{
        name: ["admin", "engineer"]
        for name in ENGINEERING_DOCUMENTS
    },
    **{
        name: ["admin"]
        for name in FINANCE_DOCUMENTS
    },
}

ALL_DOCUMENTS = {
    **ENGINEERING_DOCUMENTS,
    **FINANCE_DOCUMENTS,
}


def ingest_engineering_finance():
    db = SessionLocal()

    try:
        # 1. Validate all six files before making database changes
        for document_name, file_path in ALL_DOCUMENTS.items():
            if not Path(file_path).is_file():
                raise FileNotFoundError(
                    f"File not found for {document_name}: {file_path}"
                )

        # 2. Fetch and validate existing roles
        required_roles = {"admin", "engineer"}

        roles = {
            role.name: role
            for role in db.query(Role)
            .filter(Role.name.in_(required_roles))
            .all()
        }

        missing_roles = required_roles - set(roles)

        if missing_roles:
            raise ValueError(
                f"Missing database roles: {missing_roles}"
            )

        documents = {}

        # 3. Register documents and assign access
        for document_name, file_path in ALL_DOCUMENTS.items():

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
                classification = (
                    "internal"
                    if document_name.startswith("Engineering")
                    else "confidential"
                )

                document = Document(
                    name=document_name,
                    source="txt",
                    classification=classification,
                )

                db.add(document)
                db.flush()

            # Add only the intended roles.
            # Do not remove any existing role assignments automatically.
            for role_name in DOCUMENT_ROLE_MAPPING[document_name]:
                role = roles[role_name]

                if role not in document.roles:
                    document.roles.append(role)

            documents[document_name] = (
                document.id,
                file_path,
            )

        db.commit()

        print("\nDocument registration and role assignment completed.")

        # 4. Ingest text into chunks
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
                    f"{document_name}: {existing_chunks} existing "
                    "chunks. Skipping ingestion."
                )

        # 5. Generate embeddings only for these six documents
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
            f"\nChunks requiring embeddings: {len(chunks)}"
        )

        for chunk in chunks:
            chunk.embedding = generate_embedding(chunk.content)
            print(f"Embedded chunk ID: {chunk.id}")

        db.commit()

        print(
            "\nEngineering and Finance ingestion completed successfully."
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    ingest_engineering_finance()
