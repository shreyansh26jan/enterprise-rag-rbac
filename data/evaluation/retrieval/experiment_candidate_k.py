import json
from pathlib import Path
from datetime import datetime, timezone

from app.db.database import SessionLocal
from app.retrieval.hybrid_search import hybrid_search
from app.retrieval.reranker import rerank_results


CANDIDATE_K_VALUES = [9, 15, 20]
FINAL_K = 3

CASES = [
    {
        "question_id": "ENG02",
        "username": "shreyansh",
        "question": "What is the expected process for handling production incidents?",
        "expected_document": "Engineering Incident Response and On-Call",
    },
    {
        "question_id": "FIN02",
        "username": "admin",
        "question": "How should employees submit expense reimbursement requests?",
        "expected_document": "Finance Expense and Reimbursement Policy",
    },
]


def unique_documents(results):
    """Return document names in their first-retrieved order."""
    documents = []

    for result in results:
        name = result["document_name"]

        if name not in documents:
            documents.append(name)

    return documents


def find_document_rank(results, expected_document):
    """Return the rank of the first chunk from the expected document."""
    for rank, result in enumerate(results, start=1):
        if result["document_name"] == expected_document:
            return rank

    return None


def serialize_results(results):
    serialized = []

    for rank, result in enumerate(results, start=1):
        serialized.append({
            "rank": rank,
            "document_name": result["document_name"],
            "chunk_id": result["chunk_id"],
            "hybrid_score": float(result["score"]),
            "vector_distance": (
                float(result["distance"])
                if result.get("distance") is not None
                else None
            ),
            "rerank_score": (
                float(result["rerank_score"])
                if result.get("rerank_score") is not None
                else None
            ),
            "content_preview": result["content"][:350],
        })

    return serialized


def run_experiment():
    db = SessionLocal()
    experiment_results = []

    try:
        for case in CASES:
            print("\n" + "=" * 90)
            print(f"{case['question_id']} | {case['username']}")
            print(f"Question: {case['question']}")
            print(f"Expected document: {case['expected_document']}")
            print("=" * 90)

            for candidate_k in CANDIDATE_K_VALUES:
                print(f"\n--- candidate_k = {candidate_k} ---")

                candidates = hybrid_search(
                    db=db,
                    username=case["username"],
                    query=case["question"],
                    top_k=candidate_k,
                )

                # Without reranking: take the first three hybrid results.
                hybrid_top3 = candidates[:FINAL_K]

                # With reranking: rerank the entire candidate pool,
                # then take the first three.
                reranked = rerank_results(
                    query=case["question"],
                    results=candidates,
                    top_k=candidate_k,
                )

                reranked_top3 = reranked[:FINAL_K]

                expected_rank_before = find_document_rank(
                    candidates,
                    case["expected_document"],
                )

                expected_rank_after = find_document_rank(
                    reranked,
                    case["expected_document"],
                )

                print(
                    f"Expected document rank in candidate pool: "
                    f"{expected_rank_before}"
                )
                print(
                    f"Expected document rank after reranking: "
                    f"{expected_rank_after}"
                )

                print("\nHybrid top 3:")
                for rank, result in enumerate(hybrid_top3, start=1):
                    print(
                        f"{rank}. {result['document_name']} "
                        f"(chunk {result['chunk_id']})"
                    )

                print("\nReranked top 3:")
                for rank, result in enumerate(reranked_top3, start=1):
                    print(
                        f"{rank}. {result['document_name']} "
                        f"(chunk {result['chunk_id']}, "
                        f"rerank score: {result.get('rerank_score')})"
                    )

                experiment_results.append({
                    "question_id": case["question_id"],
                    "username": case["username"],
                    "question": case["question"],
                    "expected_document": case["expected_document"],
                    "candidate_k": candidate_k,
                    "candidate_count": len(candidates),
                    "expected_document_candidate_rank": expected_rank_before,
                    "expected_document_reranked_rank": expected_rank_after,
                    "hybrid_top3": unique_documents(hybrid_top3),
                    "reranked_top3": unique_documents(reranked_top3),
                    "expected_in_hybrid_top3": (
                        case["expected_document"]
                        in unique_documents(hybrid_top3)
                    ),
                    "expected_in_reranked_top3": (
                        case["expected_document"]
                        in unique_documents(reranked_top3)
                    ),
                    "all_candidates": serialize_results(candidates),
                    "all_reranked_candidates": serialize_results(reranked),
                })

        output = {
            "experiment": "candidate_pool_size_comparison",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "candidate_k_values": CANDIDATE_K_VALUES,
            "final_k": FINAL_K,
            "note": (
                "Diagnostic experiment only. Does not modify production "
                "configuration or official evaluation run history."
            ),
            "results": experiment_results,
        }

        output_path = (
            Path("data/evaluation/retrieval")
            / "candidate_pool_experiment.json"
        )

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w", encoding="utf-8") as file:
            json.dump(output, file, indent=4, ensure_ascii=False)

        print("\n" + "=" * 90)
        print("EXPERIMENT COMPLETED")
        print(f"Results saved to: {output_path.resolve()}")
        print("=" * 90)

    finally:
        db.close()


if __name__ == "__main__":
    run_experiment()