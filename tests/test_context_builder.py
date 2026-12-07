
from app.generation.context_builder import build_context


def test_context_includes_citation_id_and_document_name():
    results = [
        {
            "citation_id": "S1",
            "document_name": "HR Policy",
            "content": "Employees are entitled to annual leave.",
        }
    ]

    context = build_context(results)

    assert "[S1]" in context
    assert "HR Policy" in context
    assert "annual leave" in context


def test_context_includes_page_and_source_metadata():
    results = [
        {
            "citation_id": "S1",
            "document_name": "HR Policy",
            "page_number": 4,
            "source": "pdf",
            "source_url": "https://example.com/hr-policy",
            "content": "Annual leave policy.",
        }
    ]

    context = build_context(results)

    assert "Page: 4" in context
    assert "Source type: pdf" in context
    assert "https://example.com/hr-policy" in context


def test_context_supports_results_without_citation_id():
    results = [
        {
            "document_name": "HR Policy",
            "content": "Annual leave policy.",
        }
    ]

    context = build_context(results)

    assert "[S1]" in context


def test_context_skips_empty_content():
    results = [
        {
            "citation_id": "S1",
            "document_name": "HR Policy",
            "content": "   ",
        }
    ]

    assert build_context(results) == ""


def test_context_handles_empty_results():
    assert build_context([]) == ""

# from app.generation.context_builder import build_context


def test_build_context():
    results = [
        {
            "document_name": "HR Policy",
            "chunk_id": 1,
            "content": "Employees are entitled to annual leave.",
            "vector_score": 0.8,
            "keyword_score": 1.0,
            "score": 0.86,
        },
        {
            "document_name": "Company Handbook",
            "chunk_id": 2,
            "content": "Employees must follow the leave approval process.",
            "vector_score": 0.7,
            "keyword_score": 0.5,
            "score": 0.64,
        },
    ]

    context = build_context(results)

    assert "HR Policy" in context
    assert "Employees are entitled to annual leave." in context
    assert "Company Handbook" in context
    assert "leave approval process" in context


def test_build_context_empty_results():
    assert build_context([]) == ""


def test_build_context_skips_empty_content():
    results = [
        {
            "document_name": "HR Policy",
            "chunk_id": 1,
            "content": "",
        }
    ]

    assert build_context(results) == ""