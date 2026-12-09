from sqlalchemy.orm import Session

from app.generation.generator import build_rag_prompt
from app.generation.llm_service import generate_answer
from app.retrieval.hybrid_search import hybrid_search
from app.retrieval.reranker import rerank_results


def answer_question(
    db: Session,
    username: str,
    question: str,
    top_k: int = 3,
) -> dict:
    """
    Answer a question using RBAC-aware hybrid retrieval,
    cross-encoder reranking and the configured LLM.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    candidate_k = top_k * 3

    candidates = hybrid_search(
        db=db,
        username=username,
        query=question.strip(),
        top_k=candidate_k,
    )

    no_results_response = {
        "answer": (
            "I couldn't find relevant information in "
            "the documents you are authorized to access."
        ),
        "sources": [],
        "citations": [],
    }

    if not candidates:
        return no_results_response

    # Rerank only the already-authorized candidates.
    results = rerank_results(
        query=question.strip(),
        results=candidates,
        top_k=top_k,
    )

    if not results:
        return no_results_response

    # Assign labels after reranking so prompt labels and returned
    # citations refer to the exact same selected evidence.
    labeled_results = []
    citations = []

    for result in results:
        if not result.get("content", "").strip():
            continue

        citation_id = f"S{len(citations) + 1}"
        labeled_result = {**result, "citation_id": citation_id}
        labeled_results.append(labeled_result)

        citations.append(
            {
                "id": citation_id,
                "document_name": result.get("document_name"),
                "page_number": result.get("page_number"),
                "source": result.get("source"),
                "source_id": result.get("source_id"),
                "source_url": result.get("source_url"),
                "chunk_id": result.get("chunk_id"),
            }
        )

    if not labeled_results:
        return no_results_response

    prompt = build_rag_prompt(
        results=labeled_results,
        question=question.strip(),
    )
    # print("\n========== FINAL RAG PROMPT ==========")
    # print(prompt)
    # print("========== END FINAL RAG PROMPT ==========\n")
    answer = generate_answer(prompt)

    sources = list(
        dict.fromkeys(
            citation["document_name"]
            for citation in citations
            if citation.get("document_name")
        )
    )

    return {
        "answer": answer,
        "sources": sources,
        "citations": citations,
    }