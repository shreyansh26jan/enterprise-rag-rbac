# Retrieval Evaluation — Enterprise RAG with RBAC

## 1. Objective

The retrieval evaluation was conducted to assess the relevance of retrieved documents and chunks, compare different retrieval strategies, and verify that retrieval respects role-based document access restrictions.

The evaluation is an engineering benchmark using a project-specific dataset. It is not intended to represent every possible enterprise query.

## 2. Evaluation dataset

The document collection covers four information areas:

- Human Resources
- Engineering
- Finance
- Company-wide information

Documents were ingested from three sources:

- TXT files
- PDF files
- Confluence pages

The document-level benchmark contains 20 questions: 18 answerable questions and 2 intentionally unanswerable questions. Queries were executed using users with different roles and document permissions.

## 3. Retrieval strategies compared

Four configurations were evaluated:

1. **Vector search:** Semantic similarity using document embeddings.
2. **Keyword search:** Lexical matching against document chunk text.
3. **Hybrid search:** Combines vector and keyword rankings using Reciprocal Rank Fusion (RRF).
4. **Hybrid search with reranking:** Uses a CrossEncoder model to reorder the hybrid candidate results.

The final document-level and chunk-level metrics were calculated at K=3.

## 4. Document-level evaluation

Metrics from the saved document-level evaluation runs:

| Run | Strategy | Precision@3 | Recall@3 | MRR |
|---|---|---:|---:|---:|
| run_002 | Vector | 0.5185 | 0.7037 | 0.8611 |
| run_002 | Keyword | 0.3704 | 0.5185 | 0.6944 |
| run_002 | Hybrid | 0.4074 | 0.5741 | 0.8056 |
| run_002 | Hybrid + reranker | 0.4259 | 0.5926 | 0.8056 |
| run_003 | Vector | 0.5741 | 0.7685 | 0.9722 |
| run_003 | Keyword | 0.4259 | 0.5833 | 0.7685 |
| run_003 | Hybrid | 0.4630 | 0.6389 | 0.9167 |
| run_003 | Hybrid + reranker | 0.4815 | 0.6574 | 0.9167 |

No unauthorized retrieval results were recorded in either run.

**Observation:** Vector search achieved the strongest aggregate results in the recorded document-level evaluations. Hybrid retrieval with reranking performed better than keyword-only retrieval, but did not outperform vector search.

Run 002 and Run 003 used different benchmark versions and expected-document annotations. Their score differences should therefore not be interpreted as a controlled measurement of algorithm improvement.

## 5. Chunk-level diagnostic evaluation

A separate diagnostic evaluated chunk relevance for five questions:

- ENG02 — Production incident handling
- ENG03 — Developer security practices
- ENG04 — Release and change management
- FIN02 — Expense reimbursement
- CW03 — Employee information security

Candidate chunks were exported from each retrieval strategy and manually labelled according to whether they directly or materially supported the corresponding question.

| Diagnostic run | Strategy | Precision@3 | Macro Recall@3 | MRR@3 |
|---|---|---:|---:|---:|
| chunk_run_001 | Vector | 0.8667 | 0.2469 | 1.0000 |
| chunk_run_001 | Keyword | 0.5333 | 0.1479 | 0.7000 |
| chunk_run_001 | Hybrid | 0.8667 | 0.2469 | 1.0000 |
| chunk_run_001 | Hybrid + reranker | 0.8667 | 0.2469 | 1.0000 |
| chunk_run_002 | Vector | 0.8667 | 0.2784 | 1.0000 |
| chunk_run_002 | Keyword | 0.4667 | 0.1419 | 0.7000 |
| chunk_run_002 | Hybrid | 0.8000 | 0.2617 | 1.0000 |
| chunk_run_002 | Hybrid + reranker | 0.8000 | 0.2617 | 1.0000 |

**Observation:** Vector retrieval was strongest in the second chunk-level diagnostic. Hybrid retrieval remained competitive, while keyword-only retrieval had lower scores. The reranker did not produce an aggregate improvement over hybrid retrieval in these runs.

The second diagnostic used revised relevance labels and a newer candidate export. The two diagnostic runs are not a controlled algorithm-only comparison.

## 6. RBAC validation

Role-based access was checked during retrieval evaluation.

The configured access model restricts:

- HR documents to authorised HR users and administrators.
- Engineering documents to authorised Engineering users and administrators.
- Finance documents to administrators.
- Company-wide documents to all configured roles.

The saved document-level and chunk-level evaluation artifacts recorded zero unauthorized retrieval results.

## 7. Metric definitions

- **Precision@3:** Fraction of the top three retrieved results that are relevant.
- **Recall@3:** Fraction of labelled relevant results retrieved within the top three.
- **MRR:** Mean Reciprocal Rank, measuring how highly the first relevant result appears.
- **Macro Recall@3:** Recall calculated per question and averaged across the evaluated questions.

A high MRR does not mean that every retrieved result is relevant; it means that the first relevant result appears near the top.

## 8. Evaluation artifacts

The evaluation history is preserved through serialised JSON files, including:

- `benchmark_1_0.json` and `benchmark_1_1.json`
- `results/run_002/` and `results/run_003/`
- `evaluation_history.json`
- `comparison.json`
- `chunk_candidates_001.json` and `chunk_candidates_002.json`
- `chunk_relevance_labels_001.json` and `chunk_relevance_labels_002.json`
- `chunk_run_001.json` and `chunk_run_002.json`
- `chunk_evaluation_history.json`
- `chunk_comparison.json`

These artifacts preserve benchmark definitions, candidate results, per-question metrics and aggregate comparisons.

## 9. Limitations and conclusion

The benchmark is relatively small, and chunk relevance labels are based on manual project-specific judgements. The results should not be interpreted as universal retrieval performance guarantees.

The recorded evaluations show that vector retrieval performed best on the current benchmark. Hybrid retrieval with reranking remains the implementation used by the current RAG pipeline and will be retained as the release baseline pending deployment validation.

The next development priority is production-readiness verification and deployment, rather than further open-ended retrieval tuning.