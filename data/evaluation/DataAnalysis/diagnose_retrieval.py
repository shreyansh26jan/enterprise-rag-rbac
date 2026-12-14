
from app.db.database import SessionLocal
from app.retrieval.vector_search import similarity_search
from app.retrieval.keyword_search import keyword_search
from app.retrieval.hybrid_search import hybrid_search
from app.retrieval.reranker import rerank_results


TOP_K = 20

TEST_CASES = [
    {
        "id": "ENG02",
        "username": "shreyansh",
        "query": "What is the expected process for handling production incidents?",
        "expected_document": "Engineering Incident Response and On-Call",
    },
    {
        "id": "FIN02",
        "username": "admin",
        "query": "How should employees submit expense reimbursement requests?",
        "expected_document": "Finance Expense and Reimbursement Policy",
    },
]


def print_results(stage, results, expected_document):
    print(f"\n{'=' * 100}")
    print(f"{stage} — {len(results)} results")
    print("=" * 100)

    found_rank = None

    for rank, result in enumerate(results, start=1):
        document = result["document_name"]

        if document == expected_document and found_rank is None:
            found_rank = rank

        print(f"\nRank: {rank}")
        print(f"Document: {document}")
        print(f"Chunk ID: {result['chunk_id']}")

        if "distance" in result:
            print(f"Vector distance: {result.get('distance')}")

        if "vector_score" in result:
            print(f"Vector score: {result.get('vector_score')}")

        if "keyword_score" in result:
            print(f"Keyword score: {result.get('keyword_score')}")

        if "score" in result:
            print(f"Hybrid RRF score: {result.get('score')}")

        if "rerank_score" in result:
            print(f"Reranker score: {result.get('rerank_score')}")

        content = result.get("content", "")
        print(f"Content preview: {content[:250].replace(chr(10), ' ')}")

    print("\nExpected document:", expected_document)
    print("Expected document rank:", found_rank or "NOT FOUND")


def run_diagnostics():
    db = SessionLocal()

    try:
        for case in TEST_CASES:
            print("\n\n")
            print("#" * 110)
            print(f"TEST CASE: {case['id']}")
            print(f"User: {case['username']}")
            print(f"Question: {case['query']}")
            print("#" * 110)

            username = case["username"]
            query = case["query"]
            expected = case["expected_document"]

            # 1. Vector search
            vector_results = similarity_search(
                db, username, query, top_k=TOP_K
            )
            print_results("VECTOR SEARCH", vector_results, expected)

            # 2. Keyword search
            keyword_results = keyword_search(
                db, username, query, top_k=TOP_K
            )
            print_results("KEYWORD SEARCH", keyword_results, expected)

            # 3. Hybrid search before reranking
            hybrid_results = hybrid_search(
                db, username, query, top_k=TOP_K
            )
            print_results("HYBRID SEARCH", hybrid_results, expected)

            # 4. CrossEncoder reranking
            reranked_results = rerank_results(
                query, hybrid_results, top_k=TOP_K
            )
            print_results("HYBRID + RERANKER", reranked_results, expected)

    finally:
        db.close()


if __name__ == "__main__":
    print("Started:\n")
    import sys
    from pathlib import Path
    from datetime import datetime

    output_file = Path("diagnostic_results.txt")

    with output_file.open("w", encoding="utf-8") as file:
        original_stdout = sys.stdout

        try:
            sys.stdout = file
            run_diagnostics()
        finally:
            sys.stdout = original_stdout

    print("Diagnostic run completed.")
    print(f"Full results saved to: {output_file.resolve()}")