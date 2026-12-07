
from unittest.mock import patch

import pytest

from app.retrieval.reranker import rerank_results

def test_reranker_sorts_by_relevance():
    results = [
        {
            "chunk_id": 1,
            "content": "The company provides engineering services.",
        },
        {
            "chunk_id": 2,
            "content": "Employees are entitled to annual leave.",
        },
    ]

    mock_scores = [0.2, 0.9]

    with patch(
        "app.retrieval.reranker.get_reranker"
    ) as mock_model:
        mock_model.return_value.predict.return_value = mock_scores

        reranked = rerank_results(
            "What is the employee leave policy?",
            results,
            top_k=2,
        )

    assert reranked[0]["chunk_id"] == 2
    assert reranked[1]["chunk_id"] == 1
    assert reranked[0]["rerank_score"] == 0.9

def test_reranker_returns_empty_results():
    assert rerank_results(
        "employee leave policy",
        [],
    ) == []

def test_reranker_rejects_empty_query():
    with pytest.raises(ValueError, match="Query cannot be empty"):
        rerank_results(" ", [])

def test_reranker_rejects_invalid_top_k():
    with pytest.raises(ValueError, match="top_k must be at least 1"):
        rerank_results(
            "employee leave policy",
            [],
            top_k=0,
        )