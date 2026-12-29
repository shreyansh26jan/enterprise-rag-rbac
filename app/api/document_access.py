
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, selectinload

from app.api.document_access_schemas import (
    DocumentRoleAssignmentRequest,
    DocumentRoleAssignmentResponse,
    DocumentInventoryItem,
    DocumentInventoryResponse,
    DocumentAccessAuditItem,
    DocumentAccessAuditResponse,
)
from app.auth.authorization import user_has_permission
from app.db.database import get_db
from app.models.rbac import Document, Role
from app.models.audit import DocumentAccessAudit
from app.security.dependencies import get_current_username

DOCUMENT_MANAGE_ACCESS = "document:manage_access"


router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Document Access"],
)


@router.get(
    "",
    response_model=DocumentInventoryResponse,
)
def list_documents(
    db: Session = Depends(get_db),
    username: str = Depends(get_current_username),
):
    if not user_has_permission(
        db,
        username,
        DOCUMENT_MANAGE_ACCESS,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view the document inventory.",
        )

    documents = (
        db.query(Document)
        .options(selectinload(Document.roles))
        .order_by(Document.id)
        .all()
    )

    inventory = [
        DocumentInventoryItem(
            id=document.id,
            name=document.name,
            source=document.source,
            source_id=document.source_id,
            source_url=document.source_url,
            classification=document.classification,
            roles=sorted(role.name for role in document.roles),
        )
        for document in documents
    ]

    return DocumentInventoryResponse(
        total=len(inventory),
        documents=inventory,
    )


@router.get(
    "/access-audit",
    response_model=DocumentAccessAuditResponse,
)
def list_document_access_audit(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    username: str = Depends(get_current_username),
):
    """
    Retrieve document access audit history.

    Only users with document:manage_access permission
    can view audit events.
    """

    if not user_has_permission(
        db,
        username,
        DOCUMENT_MANAGE_ACCESS,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view document access audit logs.",
        )

    total = db.query(DocumentAccessAudit).count()

    events = (
        db.query(DocumentAccessAudit)
        .order_by(
            DocumentAccessAudit.created_at.desc(),
            DocumentAccessAudit.id.desc(),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )

    audit_items = [
        DocumentAccessAuditItem(
            id=event.id,
            action=event.action,
            actor_username=event.actor_username,
            document_id=event.document_id,
            document_name=event.document_name,
            role_name=event.role_name,
            created_at=event.created_at,
        )
        for event in events
    ]

    return DocumentAccessAuditResponse(
        total=total,
        limit=limit,
        offset=offset,
        events=audit_items,
    )

@router.post(
    "/{document_id}/roles",
    response_model=DocumentRoleAssignmentResponse,
)

def assign_document_role(
    document_id: int,
    request: DocumentRoleAssignmentRequest,
    db: Session = Depends(get_db),
    username: str = Depends(get_current_username),
):
    if not user_has_permission(
        db,
        username,
        DOCUMENT_MANAGE_ACCESS,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to manage document access.",
        )

    document = (
        db.query(Document)
        .filter(Document.id == document_id)
        .first()
    )

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    role = (
        db.query(Role)
        .filter(Role.name == request.role_name)
        .first()
    )

    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found.",
        )

    # Do not create audit events for duplicate assignments.
    if role in document.roles:
        return {
            "document_id": document.id,
            "document_name": document.name,
            "role_name": role.name,
            "assigned": False,
        }

    document.roles.append(role)

    audit_event = DocumentAccessAudit(
        action="GRANT",
        actor_username=username,
        document_id=document.id,
        document_name=document.name,
        role_name=role.name,
    )

    db.add(audit_event)

    try:
        # Permission change and audit event commit together.
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "document_id": document.id,
        "document_name": document.name,
        "role_name": role.name,
        "assigned": True,
    }


@router.delete(
    "/{document_id}/roles/{role_name}",
    response_model=DocumentRoleAssignmentResponse,
)
def revoke_document_role(
    document_id: int,
    role_name: str,
    db: Session = Depends(get_db),
    username: str = Depends(get_current_username),
):
    if not user_has_permission(
        db,
        username,
        DOCUMENT_MANAGE_ACCESS,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to manage document access.",
        )

    document = (
        db.query(Document)
        .filter(Document.id == document_id)
        .first()
    )

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    role_name = role_name.strip()

    role = (
        db.query(Role)
        .filter(Role.name == role_name)
        .first()
    )

    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found.",
        )

    # Do not create audit events for duplicate revocations.
    if role not in document.roles:
        return {
            "document_id": document.id,
            "document_name": document.name,
            "role_name": role.name,
            "assigned": False,
        }

    document.roles.remove(role)

    audit_event = DocumentAccessAudit(
        action="REVOKE",
        actor_username=username,
        document_id=document.id,
        document_name=document.name,
        role_name=role.name,
    )

    db.add(audit_event)

    try:
        # Permission change and audit event commit together.
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "document_id": document.id,
        "document_name": document.name,
        "role_name": role.name,
        "assigned": False,
    }
