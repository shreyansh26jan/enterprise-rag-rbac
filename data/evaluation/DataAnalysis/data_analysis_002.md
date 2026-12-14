# Run - 002
Our current reference metrics are:
Configuration	Precision@3	Recall@3	MRR@3
Vector	0.5185	0.7037	0.8611
Keyword	0.3704	0.5185	0.6944
Hybrid	0.4074	0.5741	0.8056
Hybrid + reranking	0.4259	0.5926	0.8056


All configurations had zero unauthorized results.
1. Analyse run_002 question-level results
   Inspect results/run_002/results.json to identify:
   - Questions where vector search performs poorly.
   - Questions where hybrid improves over vector.
   - Questions where reranking improves or damages ranking.
   - Differences between HR, Engineering, Finance and Company-wide queries.
   Output: A question-level error analysis and domain-wise performance table.
   (Next task)
2. Validate benchmark relevance labels
   Check whether the expected documents genuinely contain evidence relevant to each question. Incorrect relevance labels can make good retrieval look bad.
   Output: A validated benchmark.json, with a version increment if labels change.
3. Identify retrieval bottlenecks
   Investigate:
   - Vector similarity and candidate selection.
   - Keyword matching quality.
   - Hybrid fusion and candidate depth.
   - CrossEncoder reranking behaviour.
   - Duplicate chunks and repeated documents.
   Output: A prioritised list of improvements, supported by the evaluation results.
4. Implement one improvement at a time
   Keep the original vector, keyword, hybrid and reranked implementations available as comparison baselines. Avoid changing multiple retrieval components simultaneously.
   Output: Tested code changes and regression tests.

## Issue

1. Domain-wise performance
I recalculated the metrics from the individual question records, excluding the two unanswerable questions.
Domain	Configuration	P@3	R@3	MRR@3
HR	Vector	0.583	0.875	1.000
HR	Hybrid + reranking	0.583	0.875	1.000
Engineering	Vector	0.500	0.750	0.750
Engineering	Hybrid + reranking	0.333	0.500	0.500
Finance	Vector	0.583	0.750	0.625
Finance	Hybrid + reranking	0.417	0.583	0.625
Company-wide	Vector	0.417	0.542	1.000
Company-wide	Hybrid + reranking	0.333	0.458	1.000


The vector configuration is the strongest overall. Engineering and Company-wide retrieval deserve particular attention.
2. The most important question-level failures
These are the issues I would prioritise.

ENG02 — Production incident handling (Critical)

Question: What is the expected process for handling production incidents?

Expected document: Engineering Incident Response and On-Call
Configuration	Relevant documents retrieved
Vector	0
Keyword	0
Hybrid	0
Hybrid + reranking	0


Observation: None of the four retrieval approaches finds the expected document. This is our clearest retrieval failure.
FIN02 — Expense reimbursement (Critical)

Question: How should employees submit expense reimbursement requests?

Expected document: Finance Expense and Reimbursement Policy
Configuration	Relevant documents retrieved
Vector	0
Keyword	0
Hybrid	0
Hybrid + reranking	0


Observation: All approaches miss the expected document. We need to establish whether the document actually contains the expected answer and whether its chunks are searchable.
ENG03 — Developer security practices (Needs investigation)

Vector retrieves both expected documents, but hybrid + reranking retrieves neither.

Observation: Reranking is potentially damaging a good candidate set.
ENG04 — Release and change management (Reranking helps)

Vector retrieves both expected documents. Hybrid alone retrieves only one, while hybrid + reranking retrieves both.

Observation: Reranking can help, but its impact is query-dependent.

These findings come directly from the question-level records.
3. What else did I notice?
A. Repeated chunks are reducing document diversity.

Some searches return three chunks but only one or two unique documents.

For example, ENG03 vector search returns three chunks from two unique documents. This is not necessarily bad for answer generation: several chunks from one document can contain useful evidence. However, it limits document diversity under our current document-level evaluation.

We should investigate this before implementing document-level deduplication in production.

B. Hybrid retrieval is not consistently combining the strengths of its components.
- HR01: reranking restores the three relevant documents.
- ENG03: reranking loses the relevant documents.
- ENG04: reranking improves the results.
- FIN02: reranking cannot recover the missing expected document.
This suggests that we should inspect the candidate pool before changing RRF or CrossEncoder settings.

C. Unanswerable queries still retrieve documents.

Both NEG01 and NEG02 return documents across the configurations.

That is expected from retrieval without a relevance threshold. It is not proof of an LLM abstention failure. We need a separate answer-generation evaluation.
4. My proposed next steps
I would proceed in this order:
1. Verify that the expected documents for ENG02 and FIN02 actually contain the relevant information.
2. Inspect their ingested chunks and embeddings.
3. Inspect the hybrid candidate pool before reranking, particularly for ENG03 and ENG04.
4. Identify whether the issue is document content, chunking, embeddings, candidate selection, or ranking.
5. Make one targeted improvement and run run_003.
We should also improve the evaluation diagnostics so future runs retain chunk IDs, document IDs, ranking positions, retrieval scores and reranker scores. The current results file tells us which documents were retrieved, but not enough about why.   

## Final Inference-
This confirms that both expected documents contain the information their benchmark questions are testing. The ENG02 and FIN02 misses are retrieval failures, not missing-source-content failures.
1. Source-content validation
Benchmark case	Expected document	Evidence in ingested chunks
ENG02 – Production incidents	Engineering Incident Response and On-Call	Chunk 956: severity levels; 957: acknowledgement targets and incident command; 958: escalation and post-incident review; 959–960: action items and communications.
FIN02 – Expense reimbursement	Finance Expense and Reimbursement Policy	Chunk 965: scope and submission deadline; 966: required evidence and approval; 967: reimbursement timing and limits; 968: corrections and disputes.

The chunks also appear to preserve continuity across boundaries: for example, the acknowledgement section continues from chunk 956 into 957, and the expense submission deadline continues from chunk 965 into 966.
2. What this tells us about the retrieval problem
The two benchmark questions are:
- ENG02: “What is the expected process for handling production incidents?”
- FIN02: “How should employees submit expense reimbursement requests?”
Both are reasonable semantic matches for their expected documents. However, the wording differs from some of the policy language:
- ENG02 says production incidents and handling; the policy uses incident response, SEV levels, acknowledgement, escalation, and incident command.
- FIN02 says expense reimbursement requests; the policy also uses expense claim, claimant, supporting evidence, and reimbursement cycle.
This makes the cases useful tests of semantic retrieval, not just exact keyword matching.
3. Next diagnostic: inspect the top 20 candidates
Before changing chunking, embeddings, hybrid fusion, or reranking, we need to establish whether the expected documents enter the candidate pool at all.

For each question, inspect:
1. Vector search top 20.
2. Keyword search top 20.
3. Hybrid search top 20 before reranking.
4. Hybrid search top 20 after reranking, if available.
Include these fields for every result:
- Rank
- Document name and document ID
- Chunk ID
- Vector distance or similarity score
- Keyword score
- Hybrid score
- Reranker score, where applicable
How we'll interpret the results:
Observation	Likely problem
Expected document absent from vector top 20	Embedding or semantic retrieval issue
Present in vector top 20 but absent from hybrid top 20	Fusion or candidate-selection issue
Present before reranking but absent after reranking	Reranker issue
Present in top 20 but not top 3	Ranking or cutoff issue