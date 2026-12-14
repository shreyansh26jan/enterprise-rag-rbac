
import json
from pathlib import Path
from datetime import datetime, timezone

from app.db.database import SessionLocal
from app.models.rbac import (
    User,
    Document,
    DocumentChunk,
    Role,
)

from app.retrieval.vector_search import similarity_search
from app.retrieval.keyword_search import keyword_search
from app.retrieval.hybrid_search import hybrid_search
from app.retrieval.reranker import rerank_results


BASE_DIR = Path(__file__).resolve().parent
BENCHMARK_PATH = BASE_DIR / "benchmark_1_2.json"
DIAGNOSTICS_DIR = BASE_DIR / "diagnostics"

QUESTION_IDS = {
    "ENG02",
    "ENG03",
    "ENG04",
    "FIN02",
    "CW03",
}

# Diagnostic candidate pool, not a production setting.
DIAGNOSTIC_K = 20


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def get_next_diagnostic_path():
    DIAGNOSTICS_DIR.mkdir(parents=True, exist_ok=True)

    existing_numbers = []

    for path in DIAGNOSTICS_DIR.glob(
        "chunk_candidates_*.json"
    ):
        try:
            number = int(
                path.stem.split("_")[-1]
            )
            existing_numbers.append(number)
        except ValueError:
            continue

    next_number = max(existing_numbers, default=0) + 1

    return (
        DIAGNOSTICS_DIR
        / f"chunk_candidates_{next_number:03d}.json"
    )


def get_authorized_document_ids(db, username):
    user = (
        db.query(User)
        .filter(
            User.username == username,
            User.is_active.is_(True),
        )
        .first()
    )

    if not user:
        raise ValueError(
            f"Active user not found: {username}"
        )

    role_ids = [role.id for role in user.roles]

    if not role_ids:
        return set()

    rows = (
        db.query(Document.id)
        .filter(
            Document.roles.any(
                Role.id.in_(role_ids)
            )
        )
        .all()
    )

    return {row[0] for row in rows}


def get_chunk_metadata(db, results):
    chunk_ids = {
        result["chunk_id"]
        for result in results
        if result.get("chunk_id") is not None
    }

    if not chunk_ids:
        return {}

    rows = (
        db.query(
            DocumentChunk.id,
            DocumentChunk.document_id,
            DocumentChunk.content,
            Document.name,
        )
        .join(
            Document,
            DocumentChunk.document_id == Document.id,
        )
        .filter(
            DocumentChunk.id.in_(chunk_ids)
        )
        .all()
    )

    return {
        chunk_id: {
            "document_id": document_id,
            "document_name": document_name,
            "content": content,
        }
        for (
            chunk_id,
            document_id,
            content,
            document_name,
        ) in rows
    }


def serialize_candidates(
    results,
    metadata,
    authorized_document_ids,
):
    candidates = []
    violations = []

    for rank, result in enumerate(results, start=1):
        chunk_id = result.get("chunk_id")

        if chunk_id not in metadata:
            raise ValueError(
                f"Chunk {chunk_id} not found in database."
            )

        chunk = metadata[chunk_id]
        document_id = chunk["document_id"]

        is_authorized = (
            document_id in authorized_document_ids
        )

        if not is_authorized:
            violations.append({
                "chunk_id": chunk_id,
                "document_id": document_id,
                "document_name": chunk["document_name"],
            })

        candidates.append({
            "rank": rank,
            "chunk_id": chunk_id,
            "document_id": document_id,
            "document_name": chunk["document_name"],
            "content": chunk["content"],
            "is_authorized": is_authorized,
            "hybrid_score": result.get("hybrid_score"),
            "vector_distance": result.get("vector_distance"),
            "keyword_score": result.get("keyword_score"),
            "rerank_score": result.get("rerank_score"),
        })

    return candidates, violations


def evaluate_diagnostics():
    benchmark = load_json(BENCHMARK_PATH)

    questions = [
        item
        for item in benchmark["questions"]
        if item["id"] in QUESTION_IDS
    ]

    found_ids = {item["id"] for item in questions}
    missing_ids = QUESTION_IDS - found_ids

    if missing_ids:
        raise ValueError(
            f"Questions missing from benchmark: {missing_ids}"
        )

    output_path = get_next_diagnostic_path()

    all_question_results = []
    all_violations = []

    db = SessionLocal()

    try:
        for item in questions:
            question_id = item["id"]
            username = item["username"]
            question = item["question"]

            print(
                f"\nProcessing {question_id} "
                f"({username})..."
            )

            authorized_ids = get_authorized_document_ids(
                db,
                username,
            )

            # Retrieve a larger diagnostic candidate pool.
            vector_results = similarity_search(
                db,
                username,
                question,
                top_k=DIAGNOSTIC_K,
            )

            keyword_results = keyword_search(
                db,
                username,
                question,
                top_k=DIAGNOSTIC_K,
            )

            hybrid_candidates = hybrid_search(
                db,
                username,
                question,
                top_k=DIAGNOSTIC_K,
            )

            # Rerank the complete hybrid candidate pool.
            reranked_results = rerank_results(
                query=question,
                results=hybrid_candidates,
                top_k=DIAGNOSTIC_K,
            )

            configurations = {
                "vector": vector_results,
                "keyword": keyword_results,
                "hybrid": hybrid_candidates,
                "hybrid_reranked": reranked_results,
            }

            # Fetch all chunk content in one database query.
            combined_results = [
                result
                for results in configurations.values()
                for result in results
            ]

            metadata = get_chunk_metadata(
                db,
                combined_results,
            )

            question_configurations = {}

            for config_name, results in configurations.items():
                candidates, violations = serialize_candidates(
                    results,
                    metadata,
                    authorized_ids,
                )

                all_violations.extend([
                    {
                        "question_id": question_id,
                        "configuration": config_name,
                        **violation,
                    }
                    for violation in violations
                ])

                question_configurations[config_name] = {
                    "candidate_count": len(candidates),
                    "candidates": candidates,
                }

                print(
                    f"  {config_name}: "
                    f"{len(candidates)} candidates"
                )

            all_question_results.append({
                "question_id": question_id,
                "username": username,
                "question": question,
                "expected_documents": item["expected_documents"],
                "answerable": item["answerable"],
                "configurations": question_configurations,
            })

    finally:
        db.close()

    # Never save an export containing unauthorized chunks.
    if all_violations:
        raise RuntimeError(
            "RBAC verification failed. "
            f"Unauthorized chunks: {all_violations}"
        )

    output = {
        "diagnostic_id": output_path.stem,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "benchmark_name": benchmark["benchmark_name"],
        "benchmark_version": benchmark["version"],
        "benchmark_file": BENCHMARK_PATH.name,
        "metric_level": "chunk",
        "question_ids": sorted(QUESTION_IDS),
        "diagnostic_candidate_k": DIAGNOSTIC_K,
        "configurations": [
            "vector",
            "keyword",
            "hybrid",
            "hybrid_reranked",
        ],
        "rbac": {
            "verification": "passed",
            "unauthorized_results": 0,
        },
        "relevance_labels": (
            "Not assigned yet. Full chunk text is provided "
            "for manual relevance annotation."
        ),
        "details": all_question_results,
    }

    save_json(output_path, output)

    print("\n========== DIAGNOSTIC EXPORT COMPLETE ==========")
    print(f"Questions: {len(all_question_results)}")
    print("RBAC verification: PASSED")
    print(f"Saved: {output_path}")


if __name__ == "__main__":
    evaluate_diagnostics()
