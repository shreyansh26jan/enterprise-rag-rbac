
import json
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict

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
BENCHMARK_PATH = BASE_DIR / "benchmark_1_1.json"
RESULTS_DIR = BASE_DIR / "results"

K = 3
CANDIDATE_K = 9

HISTORY_PATH = RESULTS_DIR / "evaluation_history.json"
COMPARISON_PATH = RESULTS_DIR / "comparison.json"
LEGACY_PATH = RESULTS_DIR / "baseline.json"


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def load_json(path, default):
    if not path.exists():
        return default

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def migrate_legacy_baseline():
    """
    Preserve the original baseline.json as a historical,
    preliminary run. Its old metrics are not treated as
    corrected document-level metrics.
    """
    if not LEGACY_PATH.exists():
        return

    run_001 = RESULTS_DIR / "run_001"

    if run_001.exists():
        return

    legacy = load_json(LEGACY_PATH, {})

    if not legacy:
        return

    run_001.mkdir(parents=True, exist_ok=True)

    legacy["run_id"] = "run_001"
    legacy["status"] = "historical_preliminary"
    legacy["metric_definition"] = (
        "Original metric calculation; not directly comparable "
        "with corrected document-level metrics."
    )

    save_json(run_001 / "results.json", legacy)

    legacy_summary = {
        "run_id": "run_001",
        "status": "historical_preliminary",
        "benchmark_name": legacy.get("benchmark_name"),
        "benchmark_version": legacy.get("version"),
        "summary": legacy.get("summary", {}),
        "note": (
            "Preserved from the original baseline.json. "
            "Do not compare these metric values directly "
            "with corrected runs."
        ),
    }

    save_json(run_001 / "summary.json", legacy_summary)

    history = load_json(HISTORY_PATH, {"runs": []})

    history["runs"].append({
        "run_id": "run_001",
        "status": "historical_preliminary",
        "timestamp": None,
        "summary_path": "run_001/summary.json",
        "results_path": "run_001/results.json",
    })

    save_json(HISTORY_PATH, history)

    print("Preserved original baseline as run_001.")


def get_next_run_id():
    existing_numbers = []

    for path in RESULTS_DIR.glob("run_*"):
        if path.is_dir():
            try:
                number = int(path.name.split("_")[1])
                existing_numbers.append(number)
            except (IndexError, ValueError):
                continue

    next_number = max(existing_numbers, default=0) + 1

    return f"run_{next_number:03d}"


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
        return set()

    role_ids = [role.id for role in user.roles]

    if not role_ids:
        return set()

    documents = (
        db.query(Document.id)
        .filter(
            Document.roles.any(Role.id.in_(role_ids))
        )
        .all()
    )

    return {row[0] for row in documents}


def get_chunk_document_mapping(db, results):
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
        )
        .filter(DocumentChunk.id.in_(chunk_ids))
        .all()
    )

    return {
        chunk_id: document_id
        for chunk_id, document_id in rows
    }


def calculate_metrics(results, expected_documents):
    """
    Document-level metrics.

    Multiple chunks from the same document count as one
    retrieved document. Ranking is based on the first
    appearance of that document.
    """

    unique_documents = []
    seen_documents = set()

    for result in results:
        document_name = result["document_name"]

        if document_name not in seen_documents:
            seen_documents.add(document_name)
            unique_documents.append(document_name)

    expected = set(expected_documents)

    relevant_ranks = [
        rank
        for rank, name in enumerate(
            unique_documents[:K],
            start=1,
        )
        if name in expected
    ]

    relevant_count = len(
        set(unique_documents[:K]) & expected
    )

    precision = relevant_count / K if K else 0.0

    recall = (
        relevant_count / len(expected)
        if expected
        else None
    )

    reciprocal_rank = (
        1 / relevant_ranks[0]
        if relevant_ranks
        else 0.0
    )

    return {
        "retrieved_documents": unique_documents,
        "retrieved_chunks": len(results),
        "unique_documents_retrieved": len(unique_documents),
        "relevant_documents_retrieved": relevant_count,
        "precision_at_k": precision,
        "recall_at_k": recall,
        "reciprocal_rank": reciprocal_rank,
    }


def check_unauthorized_results(db, username, results):
    authorized_ids = get_authorized_document_ids(
        db,
        username,
    )

    chunk_mapping = get_chunk_document_mapping(
        db,
        results,
    )

    unauthorized = []

    for result in results:
        chunk_id = result.get("chunk_id")
        document_id = chunk_mapping.get(chunk_id)

        if (
            document_id is None
            or document_id not in authorized_ids
        ):
            unauthorized.append({
                "document_name": result.get("document_name"),
                "chunk_id": chunk_id,
                "document_id": document_id,
            })

    return unauthorized


def calculate_summary(records):
    answerable_records = [
        record
        for record in records
        if record["answerable"]
    ]

    answerable_count = len(answerable_records)
    total_count = len(records)

    def average(field):
        if not answerable_count:
            return None

        return round(
            sum(
                record[field]
                for record in answerable_records
            ) / answerable_count,
            4,
        )

    return {
        "total_questions": total_count,
        "answerable_questions": answerable_count,
        "unanswerable_questions": (
            total_count - answerable_count
        ),
        "mean_precision_at_k": average("precision_at_k"),
        "mean_recall_at_k": average("recall_at_k"),
        "mean_reciprocal_rank": average("reciprocal_rank"),
        "unauthorized_results": sum(
            len(record["unauthorized_results"])
            for record in records
        ),
        "questions_with_unauthorized_results": sum(
            bool(record["unauthorized_results"])
            for record in records
        ),
    }


def build_comparison(history):
    comparison_runs = []

    for run in history["runs"]:
        if run.get("status") != "completed":
            continue

        summary = run.get("summary", {})

        comparison_runs.append({
            "run_id": run["run_id"],
            "timestamp": run["timestamp"],
            "benchmark_version": run.get("benchmark_version"),
            "configurations": summary,
        })

    comparison = {
        "description": (
            "Chronological comparison of completed retrieval "
            "evaluation runs. Historical preliminary runs are "
            "excluded from corrected metric comparisons."
        ),
        "runs": comparison_runs,
    }

    save_json(COMPARISON_PATH, comparison)


def evaluate():
    benchmark = load_json(BENCHMARK_PATH, None)

    if benchmark is None:
        raise FileNotFoundError(
            f"Benchmark not found: {BENCHMARK_PATH}"
        )

    questions = benchmark["questions"]

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Preserve the original baseline before starting
    # the corrected evaluation sequence.
    migrate_legacy_baseline()

    run_id = get_next_run_id()
    run_dir = RESULTS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=False)

    timestamp = datetime.now(timezone.utc).isoformat()

    all_results = []

    db = SessionLocal()

    try:
        for item in questions:
            username = item["username"]
            question = item["question"]
            expected = item["expected_documents"]
            answerable = item["answerable"]

            authorized_ids = get_authorized_document_ids(
                db,
                username,
            )

            # A: Vector search
            vector_results = similarity_search(
                db,
                username,
                question,
                top_k=K,
            )

            # B: Keyword search
            keyword_results = keyword_search(
                db,
                username,
                question,
                top_k=K,
            )

            # C and D: Hybrid retrieval
            hybrid_candidates = hybrid_search(
                db,
                username,
                question,
                top_k=CANDIDATE_K,
            )

            # Hybrid without CrossEncoder reranking
            hybrid_results = hybrid_candidates[:K]

            # Hybrid with CrossEncoder reranking
            hybrid_reranked_results = rerank_results(
                query=question,
                results=hybrid_candidates,
                top_k=K,
            )

            configurations = {
                "vector": vector_results,
                "keyword": keyword_results,
                "hybrid": hybrid_results,
                "hybrid_reranked": hybrid_reranked_results,
            }

            for config_name, results in configurations.items():

                # Check RBAC for every returned chunk.
                unauthorized = check_unauthorized_results(
                    db,
                    username,
                    results,
                )

                if answerable:
                    metrics = calculate_metrics(
                        results,
                        expected,
                    )
                else:
                    # Relevance metrics are not meaningful
                    # for questions with no expected documents.
                    metrics = {
                        "retrieved_documents": list(dict.fromkeys(
                            result["document_name"]
                            for result in results
                        )),
                        "retrieved_chunks": len(results),
                        "unique_documents_retrieved": len(
                            set(
                                result["document_name"]
                                for result in results
                            )
                        ),
                        "relevant_documents_retrieved": None,
                        "precision_at_k": None,
                        "recall_at_k": None,
                        "reciprocal_rank": None,
                    }

                record = {
                    "question_id": item["id"],
                    "username": username,
                    "configuration": config_name,
                    "question": question,
                    "answerable": answerable,
                    "expected_documents": expected,
                    "unauthorized_results": unauthorized,
                    **metrics,
                }

                all_results.append(record)

                print(
                    f"{item['id']} | {config_name} | "
                    f"Precision: {metrics['precision_at_k']} | "
                    f"Recall: {metrics['recall_at_k']} | "
                    f"MRR: {metrics['reciprocal_rank']} | "
                    f"Unauthorized: {len(unauthorized)}"
                )

    finally:
        db.close()

    # Aggregate each retrieval configuration separately.
    grouped_records = defaultdict(list)

    for record in all_results:
        grouped_records[
            record["configuration"]
        ].append(record)

    summary = {
        config_name: calculate_summary(records)
        for config_name, records in grouped_records.items()
    }

    results_output = {
        "run_id": run_id,
        "timestamp": timestamp,
        "benchmark_name": benchmark["benchmark_name"],
        "benchmark_version": benchmark["version"],
        "benchmark_file": BENCHMARK_PATH.name,
        "metric_level": "document",
        "k": K,
        "candidate_k": CANDIDATE_K,
        "metric_definitions": {
            "precision_at_k": (
                "Relevant unique documents in top K / K"
            ),
            "recall_at_k": (
                "Relevant unique documents in top K / "
                "total expected relevant documents"
            ),
            "mrr": (
                "Reciprocal rank of the first relevant "
                "unique document within top K"
            ),
            "unanswerable_questions": (
                "Excluded from relevance metric averages"
            ),
        },
        "details": all_results,
    }

    summary_output = {
        "run_id": run_id,
        "timestamp": timestamp,
        "benchmark_name": benchmark["benchmark_name"],
        "benchmark_version": benchmark["version"],
        "benchmark_file": BENCHMARK_PATH.name,
        "metric_level": "document",
        "k": K,
        "summary": summary,
    }

    # Save this run independently. Never overwrite older runs.
    save_json(run_dir / "results.json", results_output)
    save_json(run_dir / "summary.json", summary_output)

    # Update chronological evaluation history.
    history = load_json(HISTORY_PATH, {"runs": []})

    history["runs"].append({
        "run_id": run_id,
        "status": "completed",
        "timestamp": timestamp,
        "benchmark_name": benchmark["benchmark_name"],
        "benchmark_version": benchmark["version"],
        "benchmark_file": BENCHMARK_PATH.name,
        "summary_path": f"{run_id}/summary.json",
        "results_path": f"{run_id}/results.json",
        "summary": summary,
    })

    save_json(HISTORY_PATH, history)

    # Regenerate cumulative comparison.
    build_comparison(history)

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Run: {run_id}")
    print(f"Metric level: document")
    print(f"Questions: {len(questions)}")

    for config_name, metrics in summary.items():
        print(f"\n{config_name}")
        print(
            f"Precision@{K}: "
            f"{metrics['mean_precision_at_k']}"
        )
        print(
            f"Recall@{K}: "
            f"{metrics['mean_recall_at_k']}"
        )
        print(
            f"MRR@{K}: "
            f"{metrics['mean_reciprocal_rank']}"
        )
        print(
            "Unauthorized results:",
            metrics["unauthorized_results"],
        )

    print("\nSaved files:")
    print(run_dir / "results.json")
    print(run_dir / "summary.json")
    print(HISTORY_PATH)
    print(COMPARISON_PATH)


if __name__ == "__main__":
    evaluate()
