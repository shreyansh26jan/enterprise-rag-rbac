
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

    # Retrieve more candidates than the final number
    # of chunks required by the LLM.
    candidate_k = top_k * 3

    candidates = hybrid_search(
        db=db,
        username=username,
        query=question.strip(),
        top_k=candidate_k,
    )

    if not candidates:
        return {
            "answer": (
                "I couldn't find relevant information in "
                "the documents you are authorized to access."
            ),
            "sources": [],
        }

    # Rerank only the already-authorized candidates.
    results = rerank_results(
        query=question.strip(),
        results=candidates,
        top_k=top_k,
    )

    if not results:
        return {
            "answer": (
                "I couldn't find relevant information in "
                "the documents you are authorized to access."
            ),
            "sources": [],
        }

    prompt = build_rag_prompt(
        results=results,
        question=question.strip(),
    )

    answer = generate_answer(prompt)

    sources = list(
        dict.fromkeys(
            result["document_name"]
            for result in results
            if result.get("document_name")
        )
    )

    return {
        "answer": answer,
        "sources": sources,
    }
