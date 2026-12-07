import re

from sqlalchemy import case, or_
from sqlalchemy.orm import Session

from app.models.rbac import Document, DocumentChunk, Role, User


def keyword_search(
    db: Session,
    username: str,
    query: str,
    top_k: int = 3,
) -> list[dict]:
    """
    Search document chunks using keyword matching.

    Results are ranked by the number of query terms
    matched in each chunk.

    Only chunks belonging to documents authorized
    for the given user are returned.
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    user = (
        db.query(User)
        .filter(
            User.username == username,
            User.is_active.is_(True),
        )
        .first()
    )

    if user is None or not user.roles:
        return []

    role_ids = [role.id for role in user.roles]

    terms = list(dict.fromkeys(re.findall(r"\w+", query.lower())))

    if not terms:
        return []

    conditions = [
        DocumentChunk.content.ilike(f"%{term}%")
        for term in terms
    ]

    relevance_score = sum(
        case(
            (condition, 1),
            else_=0,
        )
        for condition in conditions
    )

    results = (
        db.query(
            DocumentChunk,
            Document.name.label("document_name"),
            Document.source.label("source"),
            Document.source_id.label("source_id"),
            Document.source_url.label("source_url"),
        )
        .join(
            Document,
            DocumentChunk.document_id == Document.id,
        )
        .filter(
            or_(*conditions),
            Document.roles.any(Role.id.in_(role_ids)),
        )
        .order_by(
            relevance_score.desc(),
            DocumentChunk.id.asc(),
        )
        .limit(top_k)
        .all()
    )

    return [
        {
            "document_name": document_name,
            "chunk_id": chunk.id,
            "content": chunk.content,
            "page_number": chunk.page_number,
            "source": source,
            "source_id": source_id,
            "source_url": source_url,
        }
        for (
            chunk,
            document_name,
            source,
            source_id,
            source_url,
        ) in results
    ]