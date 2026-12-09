
from pathlib import Path

from app.db.database import SessionLocal
from app.models.rbac import Document, DocumentChunk, Role
from app.ingestion.pdf_ingestion import ingest_pdf
from app.ingestion.embedding_service import generate_embedding

PDF_DOCUMENTS = {
    "HR Operations and Employee Procedures": {
        "file_path": (
            "data/evaluation/pdf/hr/"
            "HR_Operations_and_Employee_Procedures.pdf"
        ),
        "classification": "confidential",
        "roles": ["admin", "hr_manager"],
    },

    "Engineering Architecture and Technical Standards": {
        "file_path": (
            "data/evaluation/pdf/engineering/"
            "Engineering_Architecture_and_Technical_Standards.pdf"
        ),
        "classification": "internal",
        "roles": ["admin", "engineer"],
    },

    "Finance Controls and Financial Procedures": {
        "file_path": (
            "data/evaluation/pdf/finance/"
            "Finance_Controls_and_Financial_Procedures.pdf"
        ),
        "classification": "confidential",
        "roles": ["admin"],
    },

    "Company-Wide Employee Policies": {
        "file_path": (
            "data/evaluation/pdf/company_wide/"
            "Company_Wide_Employee_Policies.pdf"
        ),
        "classification": "public",
        "roles": [
            "admin",
            "hr_manager",
            "engineer",
            "employee",
        ],
    },
}

def ingest_day15_pdfs():

    db = SessionLocal()

    try:
        # -------------------------------------------------
        # 1. Validate all PDF files
        # -------------------------------------------------

        print("\nValidating PDF files...")

        for document_name, config in PDF_DOCUMENTS.items():

            path = Path(config["file_path"])

            if not path.is_file():
                raise FileNotFoundError(
                    f"PDF not found for {document_name}: {path}"
                )

            if path.suffix.lower() != ".pdf":
                raise ValueError(
                    f"Expected a PDF file: {path}"
                )

        print("All four PDF files found.")

        # -------------------------------------------------
        # 2. Fetch existing roles
        # -------------------------------------------------

        required_roles = {
            role_name
            for config in PDF_DOCUMENTS.values()
            for role_name in config["roles"]
        }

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

        # -------------------------------------------------
        # 3. Register documents and assign roles
        # -------------------------------------------------

        print("\nRegistering PDF documents...")

        registered_documents = {}

        for document_name, config in PDF_DOCUMENTS.items():

            document = (
                db.query(Document)
                .filter(Document.name == document_name)
                .first()
            )

            if document and document.source != "pdf":
                raise ValueError(
                    f"Document '{document_name}' already exists "
                    f"with source='{document.source}'. "
                    "Check the existing record before proceeding."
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

            # Set the exact intended roles for these PDF documents.
            document.roles = [
                roles[role_name]
                for role_name in config["roles"]
            ]

            registered_documents[document_name] = document.id

            print(
                f"Registered: {document_name} "
                f"(ID: {document.id})"
            )

        db.commit()

        # -------------------------------------------------
        # 4. Extract PDF text and create chunks
        # -------------------------------------------------

        print("\nStarting PDF ingestion...")

        for document_name, config in PDF_DOCUMENTS.items():

            document_id = registered_documents[document_name]

            existing_chunks = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document_id
                )
                .count()
            )

            if existing_chunks > 0:

                print(
                    f"Skipping {document_name}: "
                    f"{existing_chunks} existing chunks found."
                )

                continue

            count = ingest_pdf(
                db=db,
                document_name=document_name,
                file_path=config["file_path"],
            )

            if count == 0:
                raise ValueError(
                    f"No text chunks extracted from {document_name}. "
                    "Check whether the PDF contains selectable text."
                )

            print(
                f"{document_name}: {count} chunks created."
            )

        # -------------------------------------------------
        # 5. Generate embeddings for these four PDFs only
        # -------------------------------------------------

        print("\nGenerating embeddings...")

        pdf_document_ids = list(
            registered_documents.values()
        )

        chunks = (
            db.query(DocumentChunk)
            .filter(
                DocumentChunk.document_id.in_(pdf_document_ids),
                DocumentChunk.embedding.is_(None),
            )
            .all()
        )

        print(
            f"PDF chunks requiring embeddings: {len(chunks)}"
        )

        for chunk in chunks:

            chunk.embedding = generate_embedding(
                chunk.content
            )

            print(
                f"Embedded chunk ID: {chunk.id}"
            )

        db.commit()

        # -------------------------------------------------
        # 6. Final summary
        # -------------------------------------------------

        print("\nPDF ingestion summary")
        print("-" * 50)

        for document_name, document_id in registered_documents.items():

            total_chunks = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document_id
                )
                .count()
            )

            embedded_chunks = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document_id,
                    DocumentChunk.embedding.isnot(None),
                )
                .count()
            )

            print(
                f"{document_name}\n"
                f"  Document ID: {document_id}\n"
                f"  Total chunks: {total_chunks}\n"
                f"  Embedded chunks: {embedded_chunks}\n"
            )

        print("All PDF ingestion operations completed.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

if __name__ == "__main__":
    ingest_day15_pdfs()