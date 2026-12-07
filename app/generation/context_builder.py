def build_context(results: list[dict]) -> str:
    """Build labeled, provenance-aware evidence for the LLM."""

    if not results:
        return ""

    context_parts = []

    for index, result in enumerate(results, start=1):
        content = result.get("content", "").strip()
        if not content:
            continue

        citation_id = result.get("citation_id", f"S{index}")
    # for result in results:
    #     content = result.get("content", "").strip()
    #     if not content:
    #         continue

    #     citation_id = result["citation_id"]
        document_name = result.get("document_name") or "Unknown Document"

        metadata = [f"Source: {document_name}"]

        page_number = result.get("page_number")
        if page_number is not None:
            metadata.append(f"Page: {page_number}")

        source = result.get("source")
        if source:
            metadata.append(f"Source type: {source}")

        source_url = result.get("source_url")
        if source_url:
            metadata.append(f"Source URL: {source_url}")

        context_parts.append(
            f"[{citation_id}]\n"
            f"{'\n'.join(metadata)}\n"
            f"Content:\n{content}"
        )

    return "\n\n---\n\n".join(context_parts)