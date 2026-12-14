"""
Chunk-level retrieval evaluation for Enterprise RAG with RBAC.

Inputs:
  data/evaluation/retrieval/chunk_candidates_001.json
  data/evaluation/retrieval/chunk_relevance_labels_001.json

Outputs (separate from document-level run_001, run_002, run_003):
  data/evaluation/retrieval/chunk_results/chunk_run_NNN.json
  data/evaluation/retrieval/chunk_results/chunk_evaluation_history.json
  data/evaluation/retrieval/chunk_results/chunk_comparison.json

Run from the repository root:
  python -m data.evaluation.retrieval.evaluate_chunk_relevance
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

BASE_DIR = Path(__file__).resolve().parent
# CANDIDATES_PATH = BASE_DIR / "chunk_candidates_001.json"
# LABELS_PATH = BASE_DIR / "chunk_relevance_labels_001.json"

CANDIDATES_PATH = BASE_DIR / "chunk_candidates_002.json"
LABELS_PATH = BASE_DIR / "chunk_relevance_labels_002.json"
OUTPUT_DIR = BASE_DIR / "chunk_results"

CONFIGURATIONS = ("vector", "keyword", "hybrid", "hybrid_reranked")
K = 3


def load_json(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Required input file not found: {path}")
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_question_labels(labels_data):
    """
    Supports the current annotation schema:
      {"questions": {"ENG02": {"relevant_chunk_ids": [...]}, ...}}

    Also supports list-based annotations and a direct question-ID mapping.
    """
    rows = (
        labels_data.get("details")
        or labels_data.get("annotations")
        or labels_data.get("questions")
    )

    result = {}

    if isinstance(rows, list):
        for row in rows:
            qid = row.get("question_id") or row.get("id")
            relevant = (
                row.get("relevant_chunk_ids")
                or row.get("relevant_chunks")
                or row.get("relevant")
                or []
            )
            if qid:
                result[qid] = {int(chunk_id) for chunk_id in relevant}

    elif isinstance(rows, dict):
        # Important: iterate the nested "questions" mapping, not the
        # top-level metadata in labels_data.
        for qid, row in rows.items():
            if not isinstance(row, dict):
                continue
            relevant = (
                row.get("relevant_chunk_ids")
                or row.get("relevant_chunks")
                or row.get("relevant")
                or []
            )
            result[qid] = {int(chunk_id) for chunk_id in relevant}

    elif isinstance(labels_data, dict):
        # Fallback for a direct {"ENG02": {...}, "ENG03": {...}} mapping.
        for qid, row in labels_data.items():
            if not isinstance(row, dict):
                continue
            relevant = (
                row.get("relevant_chunk_ids")
                or row.get("relevant_chunks")
                or row.get("relevant")
                or []
            )
            if relevant:
                result[qid] = {int(chunk_id) for chunk_id in relevant}

    if not result:
        raise ValueError(
            "No relevance labels found. Expected labels under 'questions', "
            "'details', or 'annotations'."
        )

    return result


def calculate_metrics(ranked_candidates, relevant_ids, k=K):
    top = ranked_candidates[:k]
    retrieved_ids = [int(candidate["chunk_id"]) for candidate in top]
    unique_retrieved = set(retrieved_ids)
    relevant_retrieved = [
        chunk_id for chunk_id in retrieved_ids if chunk_id in relevant_ids
    ]
    unique_relevant_retrieved = set(relevant_retrieved)

    # Fixed denominator K makes Precision@K comparable across questions.
    precision = len(unique_relevant_retrieved) / k if k else 0.0
    recall = (
        len(unique_relevant_retrieved) / len(relevant_ids)
        if relevant_ids else 0.0
    )

    first_relevant_rank = next(
        (
            rank
            for rank, chunk_id in enumerate(retrieved_ids, start=1)
            if chunk_id in relevant_ids
        ),
        None,
    )
    reciprocal_rank = (
        1.0 / first_relevant_rank if first_relevant_rank is not None else 0.0
    )

    return {
        "k": k,
        "retrieved_chunk_ids": retrieved_ids,
        "relevant_chunk_ids_retrieved": sorted(unique_relevant_retrieved),
        "relevant_chunks_retrieved": len(unique_relevant_retrieved),
        "total_labeled_relevant_chunks": len(relevant_ids),
        "precision_at_k": precision,
        "recall_at_k": recall,
        "first_relevant_rank": first_relevant_rank,
        "mrr_at_k": reciprocal_rank,
    }


def next_run_number(output_dir: Path) -> int:
    existing = []
    for path in output_dir.glob("chunk_run_*.json"):
        suffix = path.stem.removeprefix("chunk_run_")
        if suffix.isdigit():
            existing.append(int(suffix))
    return max(existing, default=0) + 1


def rounded(value):
    return round(value, 4)


def main():
    candidates_data = load_json(CANDIDATES_PATH)
    labels_data = load_json(LABELS_PATH)
    labels_by_question = get_question_labels(labels_data)

    candidate_diagnostic_id = candidates_data.get("diagnostic_id")
    label_diagnostic_id = labels_data.get("diagnostic_id")
    if candidate_diagnostic_id != label_diagnostic_id:
        raise ValueError(
            "Diagnostic ID mismatch: "
            f"candidates={candidate_diagnostic_id!r}, "
            f"labels={label_diagnostic_id!r}"
        )

    details = candidates_data.get("details")
    if not isinstance(details, list) or not details:
        raise ValueError("Candidate export must contain a non-empty 'details' list.")

    candidate_question_ids = {row["question_id"] for row in details}
    label_question_ids = set(labels_by_question)

    missing_labels = candidate_question_ids - label_question_ids
    extra_labels = label_question_ids - candidate_question_ids
    if missing_labels:
        raise ValueError(
            "Missing labels for: " + ", ".join(sorted(missing_labels))
        )
    if extra_labels:
        raise ValueError(
            "Labels exist for questions absent from candidate export: "
            + ", ".join(sorted(extra_labels))
        )

    question_results = []
    config_metrics = {name: [] for name in CONFIGURATIONS}
    unauthorized_count = 0
    missing_authorization_flags = 0

    for question in details:
        qid = question["question_id"]
        relevant_ids = labels_by_question[qid]
        per_config = {}

        for config in CONFIGURATIONS:
            config_data = question.get("configurations", {}).get(config)
            if not isinstance(config_data, dict):
                raise ValueError(f"{qid}: missing configuration {config!r}.")

            ranked = sorted(
                config_data.get("candidates", []),
                key=lambda item: int(item.get("rank", 10**9)),
            )

            for candidate in ranked:
                if "is_authorized" not in candidate:
                    missing_authorization_flags += 1
                elif candidate["is_authorized"] is False:
                    unauthorized_count += 1

            metrics = calculate_metrics(ranked, relevant_ids, K)
            per_config[config] = metrics
            config_metrics[config].append(metrics)

        question_results.append({
            "question_id": qid,
            "username": question.get("username"),
            "question": question.get("question"),
            "answerable": question.get("answerable"),
            "labeled_relevant_chunk_count": len(relevant_ids),
            "labeled_relevant_chunk_ids": sorted(relevant_ids),
            "configurations": per_config,
        })

    aggregate = {}
    for config, rows in config_metrics.items():
        aggregate[config] = {
            "questions_evaluated": len(rows),
            "macro_precision_at_3": rounded(
                mean(row["precision_at_k"] for row in rows)
            ),
            "macro_recall_at_3": rounded(
                mean(row["recall_at_k"] for row in rows)
            ),
            "mrr_at_3": rounded(
                mean(row["mrr_at_k"] for row in rows)
            ),
            "total_relevant_chunks_retrieved_at_3": sum(
                row["relevant_chunks_retrieved"] for row in rows
            ),
            "total_labeled_relevant_chunks": sum(
                row["total_labeled_relevant_chunks"] for row in rows
            ),
        }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    run_number = next_run_number(OUTPUT_DIR)
    run_id = f"chunk_run_{run_number:03d}"
    output_path = OUTPUT_DIR / f"{run_id}.json"

    result = {
        "run_id": run_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "evaluation_type": "chunk_level_retrieval",
        "benchmark_name": candidates_data.get("benchmark_name"),
        "benchmark_version": candidates_data.get("benchmark_version"),
        "diagnostic_id": candidate_diagnostic_id,
        "annotation_id": labels_data.get("annotation_id"),
        "metric_level": "chunk",
        "candidate_pool_size": candidates_data.get("diagnostic_candidate_k"),
        "k": K,
        "aggregation": "macro_average_across_labeled_questions",
        "metrics": ["precision_at_3", "recall_at_3", "mrr_at_3"],
        "rbac": {
            "source_export_verification": candidates_data.get("rbac", {}),
            "unauthorized_candidates_detected": unauthorized_count,
            "candidates_missing_authorization_flag": missing_authorization_flags,
            "note": (
                "This evaluates exported authorization flags only; it does "
                "not re-run the live RBAC query."
            ),
        },
        "aggregate": aggregate,
        "question_results": question_results,
        "interpretation_notes": [
            "This evaluates the diagnostic candidate export, not the production RAG top-k pipeline.",
            "Only the first three ranked chunks per configuration are scored.",
            "Precision@3 uses a fixed denominator of 3.",
            "Recall@3 uses the number of human-labeled relevant chunks for that question as its denominator.",
            "MRR@3 is zero when no labeled relevant chunk appears in the top three.",
            "Aggregate metrics are macro-averages across the five labeled questions.",
            "Metrics are provisional because the relevance labels are an initial human-judgment set.",
        ],
    }

    # Exclusive creation prevents overwriting an earlier serial run.
    with output_path.open("x", encoding="utf-8") as file:
        json.dump(result, file, indent=2, ensure_ascii=False)

    history_path = OUTPUT_DIR / "chunk_evaluation_history.json"
    history = load_json(history_path) if history_path.exists() else {
        "evaluation_type": "chunk_level_retrieval",
        "runs": [],
    }

    history["runs"].append({
        "run_id": run_id,
        "file": output_path.name,
        "created_at": result["created_at"],
        "diagnostic_id": result["diagnostic_id"],
        "annotation_id": result["annotation_id"],
        "aggregate": aggregate,
    })
    history_path.write_text(
        json.dumps(history, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    comparison_path = OUTPUT_DIR / "chunk_comparison.json"
    comparison = {
        "evaluation_type": "chunk_level_retrieval",
        "metric_level": "chunk",
        "runs": history["runs"],
        "latest_run_id": run_id,
        "latest_aggregate": aggregate,
    }
    comparison_path.write_text(
        json.dumps(comparison, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Saved: {output_path}")
    print(f"Updated: {history_path}")
    print(f"Updated: {comparison_path}")
    print("\nAggregate chunk-level metrics (macro average):")
    for config, values in aggregate.items():
        print(
            f"{config:18} "
            f"P@3={values['macro_precision_at_3']:.4f}  "
            f"R@3={values['macro_recall_at_3']:.4f}  "
            f"MRR@3={values['mrr_at_3']:.4f}"
        )
    print(f"\nQuestions evaluated: {len(question_results)}")
    print(f"Unauthorized candidate flags: {unauthorized_count}")
    print(f"Missing authorization flags: {missing_authorization_flags}")


if __name__ == "__main__":
    main()
