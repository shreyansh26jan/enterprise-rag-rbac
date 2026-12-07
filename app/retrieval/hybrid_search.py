
from sqlalchemy.orm import Session

from app.retrieval.keyword_search import keyword_search
from app.retrieval.vector_search import similarity_search


# RRF constant. A larger value reduces the influence of
# small differences in the ranks of individual results.
RRF_K = 60


def hybrid_search(
    db: Session,
    username: str,
    query: str,
    top_k: int = 3,
) -> list[dict]:
    """
    Combine vector and keyword search results using
    Reciprocal Rank Fusion.

    Both underlying searches independently enforce RBAC.
    Only authorized chunks are included in the hybrid
    result set.
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    vector_results = similarity_search(
        db,
        username,
        query,
        top_k=top_k,
    )

    keyword_results = keyword_search(
        db,
        username,
        query,
        top_k=top_k,
    )

    combined = {}

    # Add vector results.
    for rank, result in enumerate(vector_results, start=1):
        chunk_id = result["chunk_id"]

        combined[chunk_id] = {
            "document_name": result["document_name"],
            "chunk_id": chunk_id,
            "content": result["content"],
            "distance": result["distance"],
            "vector_score": 1 / (1 + result["distance"]),
            "keyword_score": 0.0,
            "score": 1 / (RRF_K + rank),
            "page_number": result.get("page_number"),
            "source": result.get("source"),
            "source_id": result.get("source_id"),
            "source_url": result.get("source_url"),
        }

    # Add keyword results.
    for rank, result in enumerate(keyword_results, start=1):
        chunk_id = result["chunk_id"]

        keyword_rrf_score = 1 / (RRF_K + rank)

        if chunk_id not in combined:
            combined[chunk_id] = {
                "document_name": result["document_name"],
                "chunk_id": chunk_id,
                "content": result["content"],
                "distance": None,
                "vector_score": 0.0,
                "keyword_score": 1 / rank,
                "score": keyword_rrf_score,
                "page_number": result.get("page_number"),
                "source": result.get("source"),
                "source_id": result.get("source_id"),
                "source_url": result.get("source_url"),
            }
        else:
            # Keep metadata from either search result.
            for key in (
                "page_number",
                "source",
                "source_id",
                "source_url",
            ):
                if combined[chunk_id].get(key) is None:
                    combined[chunk_id][key] = result.get(key)
            combined[chunk_id]["keyword_score"] = 1 / rank
            combined[chunk_id]["score"] += keyword_rrf_score

    results = sorted(
        combined.values(),
        key=lambda item: item["score"],
        reverse=True,
    )

    return results[:top_k]
