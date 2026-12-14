What the diagnostics reveal
Question	Main finding
ENG02 – Incident handling	The vector search finds the strongest incident-response chunks, but hybrid ranking pushes them down. Reranking pushes them even further down.
ENG03 – Developer security	Hybrid retrieval finds relevant security chunks, but reranking favors general development-practice chunks over the dedicated Secure Development Standard.
ENG04 – Release management	Reranking helps: the dedicated Release and Change Management chunks rise to the top.
FIN02 – Expense reimbursement	Relevant Finance chunks are retrieved, but unrelated HR Benefits chunks also rank highly.
CW03 – Employee security	Relevant security chunks are present, but reranking puts general employee-information chunks above the dedicated IT Security material.
Three important conclusions
1. The reranker is inconsistent. It helps ENG04 but hurts ENG02 and ENG03. We should not assume reranking always improves retrieval.
2. Hybrid retrieval has a ranking problem, not simply a missing-data problem. For example, ENG02's incident-response chunks 957 and 958 are already in the hybrid candidate pool, at ranks 7 and 6 respectively.
3. Document-level evaluation hides important differences. Chunk-level metrics will show whether the system retrieves the right evidence, even when the document itself is technically correct.
Next step
The annotations are an initial human-judgment set, not yet a gold-standard benchmark. In particular, borderline chunks should be reviewed before we rely on the metrics.

Next, we should build a separate evaluate_chunk_relevance.py that:
- Reads chunk_candidates_001.json and the annotation file.
- Calculates chunk-level Precision@3, Recall@3 and MRR.
- Compares vector, keyword, hybrid and hybrid-reranked retrieval.
- Reports question-level results and aggregate results.
- Saves a serially numbered evaluation artifact without modifying run_001–run_003 or creating run_004.
This will give us a measurable basis for deciding whether to improve candidate generation, hybrid fusion, or the reranker.