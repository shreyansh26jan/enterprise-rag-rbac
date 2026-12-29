
import os

_reranker = None


def get_reranker():
    """
    Load and cache the CrossEncoder model.
    """

    global _reranker

    if _reranker is None:
        from sentence_transformers import CrossEncoder

        model_name = os.getenv(
            "RERANKER_MODEL",
            "cross-encoder/ms-marco-MiniLM-L-6-v2",
        )

        _reranker = CrossEncoder(
            model_name,
            device="cpu",
        )

    return _reranker


def rerank_results(
    query: str,
    results: list[dict],
    top_k: int = 3,
) -> list[dict]:
    """
    Optionally rerank already-authorized retrieval results.

    RERANKER_ENABLED defaults to true to preserve local behavior.
    Set it to false on resource-constrained deployments.
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    if not results:
        return []

    reranker_enabled = (
        os.getenv("RERANKER_ENABLED", "true").strip().lower()
        in {"true", "1", "yes", "on"}
    )

    if not reranker_enabled:
        return results[:top_k]

    model = get_reranker()

    pairs = [
        (query, result["content"])
        for result in results
    ]

    scores = model.predict(pairs)

    reranked = []

    for result, score in zip(results, scores):
        updated_result = result.copy()
        updated_result["rerank_score"] = float(score)
        reranked.append(updated_result)

    reranked.sort(
        key=lambda item: item["rerank_score"],
        reverse=True,
    )

    return reranked[:top_k]

# import os

# _reranker = None


# def rerank_results(
#     query: str,
#     results: list[dict],
#     top_k: int = 3,
# ) -> list[dict]:
#     """
#     Optionally rerank already-authorized retrieval results.

#     RERANKER_ENABLED defaults to true to preserve local behavior.
#     Set it to false on resource-constrained deployments.
#     """

#     global _reranker

#     if not query or not query.strip():
#         raise ValueError("Query cannot be empty.")

#     if top_k < 1:
#         raise ValueError("top_k must be at least 1.")

#     if not results:
#         return []

#     reranker_enabled = (
#         os.getenv("RERANKER_ENABLED", "true").strip().lower()
#         in {"true", "1", "yes", "on"}
#     )

#     if not reranker_enabled:
#         return results[:top_k]

#     if _reranker is None:
#         from sentence_transformers import CrossEncoder

#         model_name = os.getenv(
#             "RERANKER_MODEL",
#             "cross-encoder/ms-marco-MiniLM-L-6-v2",
#         )

#         _reranker = CrossEncoder(
#             model_name,
#             device="cpu",
#         )

#     pairs = [
#         (query, result["content"])
#         for result in results
#     ]

#     scores = _reranker.predict(pairs)

#     reranked = []

#     for result, score in zip(results, scores):
#         updated_result = result.copy()
#         updated_result["rerank_score"] = float(score)
#         reranked.append(updated_result)

#     reranked.sort(
#         key=lambda item: item["rerank_score"],
#         reverse=True,
#     )

#     return reranked[:top_k]

# from sentence_transformers import CrossEncoder

# MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"

# # Load the model once and reuse it.
# _reranker = None

# def get_reranker() -> CrossEncoder:
#     global _reranker

#     if _reranker is None:
#         _reranker = CrossEncoder(
#             MODEL_NAME,
#             device="cpu",
#         )

#     return _reranker

# def rerank_results(
#     query: str,
#     results: list[dict],
#     top_k: int = 3,
# ) -> list[dict]:
#     """
#     Rerank retrieved chunks using a cross-encoder.

#     The input results must already have passed RBAC
#     authorization checks.
#     """

#     if not query or not query.strip():
#         raise ValueError("Query cannot be empty.")

#     if top_k < 1:
#         raise ValueError("top_k must be at least 1.")

#     if not results:
#         return []

#     model = get_reranker()

#     pairs = [
#         (query, result["content"])
#         for result in results
#     ]

#     scores = model.predict(pairs)

#     reranked = []

#     for result, score in zip(results, scores):
#         updated_result = result.copy()
#         updated_result["rerank_score"] = float(score)
#         reranked.append(updated_result)

#     reranked.sort(
#         key=lambda item: item["rerank_score"],
#         reverse=True,
#     )

#     return reranked[:top_k]