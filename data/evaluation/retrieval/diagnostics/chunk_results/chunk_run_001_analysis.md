## Analysis of chunk_run_001.json
The first chunk-level evaluation is complete and internally consistent: vector, hybrid and hybrid+rereanking have identical aggregate metrics, but they do not retrieve identical chunks. The per-question results reveal where each method helps or hurts.
1. Aggregate results
Benchmark 1.1 · 5 questions · top 3 chunks · provisional human labels
Configuration	Precision@3	Recall@3	MRR@3	Relevant chunks retrieved
Vector	0.8667	0.2469	1.0000	13
Keyword	0.5333	0.1479	0.7000	8
Hybrid	0.8667	0.2469	1.0000	13
Hybrid + reranker	0.8667	0.2469	1.0000	13

The key distinction: identical aggregate scores do not mean identical rankings or retrieved content. The reranker changes chunk selection in several questions, but those changes happen to preserve the same number of relevant chunks in the top three.
2. Per-question comparison
Question	Vector relevant	Hybrid relevant	Reranked relevant	Finding
ENG02 – Incidents	2/3	2/3	2/3	No improvement in coverage
ENG03 – Developer security	3/3	3/3	3/3	Different relevant chunks selected
ENG04 – Releases	3/3	3/3	3/3	All three retain full top-3 relevance
FIN02 – Expenses	2/3	2/3	2/3	No improvement in coverage
CW03 – Employee security	3/3	3/3	3/3	Reranker swaps one relevant chunk for another

Where the rankings actually differ:
- ENG02: Hybrid retrieves [998, 1083, 945]; reranked retrieves [998, 952, 997]. Both have two relevant chunks, but they select different ones.
- ENG03: Hybrid retrieves [1081, 999, 1080]; reranked retrieves [1081, 1080, 1082]. Both are fully relevant, but the reranker replaces chunk 999 with 1082.
- ENG04: Hybrid retrieves [996, 952, 994]; reranked retrieves [951, 1083, 996]. Both retrieve three relevant chunks.
- FIN02: Hybrid retrieves [1002, 903, 1087]; reranked retrieves [1002, 1088, 906]. Both retrieve two relevant chunks.
- CW03: Hybrid retrieves [1019, 1020, 1077]; reranked retrieves [1019, 1020, 1076]. Both retrieve three relevant chunks.
Keyword search is notably weaker on ENG02 and ENG04. On ENG02 it retrieves no labeled-relevant chunks in its top three.
3. Two important findings beyond the metrics
A. The chunk-level results complicate our earlier ENG03 diagnosis.

At document level, the reranker appeared to hurt ENG03 because it did not return the benchmark's expected documents. At chunk level, however, the reranker returns three chunks labelled relevant: 1081, 1080 and 1082.

Those chunks belong to Engineering Standards and Development Practices, rather than the two documents listed in the original benchmark's expected_documents.

This exposes a ground-truth consistency issue: our document-level benchmark and chunk-level relevance annotations may be using different definitions of relevance. We should reconcile that before declaring the reranker successful or unsuccessful.

B. Recall@3 is constrained by the annotation size.

There are 8–13 labelled relevant chunks per question, but we evaluate only three positions. Even a perfect top-three ranking would have a maximum macro Recall@3 of approximately 0.2969 for these five questions.

The current 0.2469 is therefore much closer to that ceiling than the raw recall number initially suggests. Precision@3 and the actual chunk identities are more informative for this particular top-three experiment.
4. RBAC and evaluation integrity
- Unauthorized candidates detected: 0
- Candidates missing authorization flags: 0
- The export reports that its authorization verification passed.
One qualification: the file explicitly says this checks exported authorization flags; it does not independently rerun the live RBAC SQL query. So this is a useful diagnostic check, not a fresh end-to-end RBAC test.
5. What we should do next
I recommend not changing RRF, candidate pool size, or the reranker yet.

First, reconcile the relevance labels with the document-level benchmark. Then inspect the actual text and reranker scores for the chunks where methods differ—particularly ENG02, ENG03 and FIN02.

The next investigation should answer:
1. Are the labelled chunks genuinely useful for answering the question, or merely topically related?
2. Are relevant chunks being lost during hybrid fusion, or are they already present and then demoted by the CrossEncoder?
3. Does the reranker improve the ordering of genuinely useful chunks, even when document-level metrics do not show it?
Current conclusion: Vector and hybrid are tied on this small chunk-level sample. Reranking changes the selected chunks but does not improve aggregate top-three relevance. Keyword search is weaker. We do not yet have enough evidence to select a winning retrieval architecture.

Keep chunk_run_001.json as the first immutable chunk-level evaluation run. The next experiment should become chunk_run_002.json, not overwrite this one.

I suggest we now reconcile the five questions' chunk labels against their expected documents, starting with ENG03, before designing the next retrieval experiment.