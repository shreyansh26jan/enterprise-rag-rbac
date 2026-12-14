The first chunk-level evaluation completed successfully, and the RBAC checks are clean:
- 5 questions evaluated across all four retrieval configurations.
- 0 unauthorized candidates and 0 missing authorization flags.
- Vector, hybrid and hybrid-reranked have identical aggregate metrics.
- Keyword retrieval is weaker on all three reported metrics.
One important distinction: these results are for the top 3 chunks from the diagnostic export, not the live production RAG pipeline.
1. Aggregate results
Configuration	P@3	R@3	MRR@3
Vector	0.8667	0.2469	1.0000
Keyword	0.5333	0.1479	0.7000
Hybrid	0.8667	0.2469	1.0000
Hybrid + reranker	0.8667	0.2469	1.0000

Initial interpretation:
- Vector is a strong baseline.
- Hybrid has not demonstrated an aggregate improvement over vector.
- Reranking has not demonstrated an aggregate improvement over hybrid.
- Keyword alone is less effective for this particular question set.
However, the perfect MRR of 1.0 for three configurations means each retrieved at least one relevant chunk at rank 1 for every question. It does not mean they retrieved all the evidence needed to answer those questions.
2. Why Recall@3 is relatively low
Your annotation set contains 53 relevant chunks across five questions. But each configuration can return only 15 chunks in total (3 × 5 questions).

Even if all 15 retrieved chunks were relevant, the maximum possible micro recall across the complete annotation set would be:
\[
\frac{15}{53} \approx 0.283
\]

Your macro Recall@3 of 0.2469 is therefore not necessarily a poor result. The annotation set deliberately includes multiple relevant chunks per question, while evaluation considers only three per question.
3. What we should investigate next
I don't want to conclude that reranking has no effect just because the aggregate metrics are identical.

We need to compare the actual retrieved chunk IDs question by question.

In particular:
Question	What to investigate
ENG02	Are incident-response chunks 957 and 958 in the top 3 now?
ENG03	Does reranking still push Secure Development Standard chunks down?
ENG04	Does reranking retain its improvement?
FIN02	Are expense-policy chunks ranked above irrelevant HR chunks?
CW03	Are dedicated IT security chunks ranked above general employee information?

4. Next action
Please upload:

data/evaluation/retrieval/chunk_results/chunk_run_001.json

I want to inspect its complete question-level results and retrieved chunk IDs.

Then we'll create a comparison showing:
- Which chunks each method retrieves.
- Which relevant chunks are gained or lost after hybrid fusion.
- Which relevant chunks are gained or lost after reranking.
- Whether the ranking changes are meaningful or merely metric-equivalent.
Our next milestone is to identify the actual retrieval bottleneck before changing the algorithm. We should preserve this first evaluation as our chunk-level baseline.

We’ll reconcile all five questions together—ENG02, ENG03, ENG04, FIN02 and CW03—in one audit, rather than stopping after each question.

I’ll check both sides of the evaluation: whether the benchmark’s expected documents are complete, and whether each chunk label is supported by the actual chunk content. Historical files and chunk_run_001 will remain unchanged; corrections will be saved as new versions.## 1. Consolidated audit findings

The diagnostic export contains all five questions, the four retrieval configurations, and the candidate chunk text. The original chunk-level run confirms the labels and scores used in the first evaluation. chunk_candidates_001.json
 chunk_run_001.json

Question	Finding	Proposed correction
ENG02 – Incident handling	Chunks 1083 and 1084 contain incident-management guidance from Engineering Standards and Development Practices. Chunk 999 is security-related, not incident-handling guidance.	Add the missing document to the benchmark; remove chunk 999 from labels.
ENG03 – Developer security	Chunks 1081 and 1082 contain relevant code-review and security-testing guidance. Chunk 1080 is mostly development workflow and ticketing.	Add the missing document; remove chunk 1080.
ENG04 – Release/change management	Chunk 1083 contains deployment and release-management guidance. Chunks 1080–1082 concern workflow, code review and testing rather than the release-management process itself. Chunk 1085 is documentation guidance.	Add the missing document; remove chunks 1080, 1081, 1082 and 1085.
FIN02 – Expense reimbursement	The existing labels cover the expense policy, financial procedures and Finance Operations guidance. Chunk 1004 is borderline, but its opening exception-approval content is relevant to reimbursement exclusions.	Keep the existing expected documents and labels for now.
CW03 – Employee security	Chunks 1075–1078 contain relevant security guidance from Company-Wide Employee Information, which is missing from the expected-document list.	Add the missing document; keep the current labels.
2. Revised benchmark expected documents
Make these changes in benchmark_1_2.json:
Question	Add to expected_documents
ENG02	Engineering Standards and Development Practices
ENG03	Engineering Standards and Development Practices
ENG04	Engineering Standards and Development Practices
CW03	Company-Wide Employee Information
FIN02	No change
This is important: document-level evaluation was previously penalizing retrieval of relevant documents simply because they were absent from the expected-document list.
3. Revised chunk relevance labels
Create chunk_relevance_labels_002.json with the following corrected labels. These are the proposed binary relevance judgments after the audit.
{
  "questions": {
    "ENG02": {
      "relevant_chunk_ids": [
        956, 957, 958, 997, 998, 1083, 1084
      ]
    },
    "ENG03": {
      "relevant_chunk_ids": [
        961, 962, 963, 964,
        990, 992, 993, 994, 995, 999,
        1081, 1082
      ]
    },
    "ENG04": {
      "relevant_chunk_ids": [
        951, 952, 953, 954,
        994, 995, 996, 997,
        1083
      ]
    },
    "FIN02": {
      "relevant_chunk_ids": [
        965, 966, 967,
        1002, 1003, 1004,
        1087, 1088
      ]
    },
    "CW03": {
      "relevant_chunk_ids": [
        947, 948, 949, 950,
        1018, 1019, 1020,
        1075, 1076, 1077, 1078
      ]
    }
  }
}
47 proposed relevant chunks
 Previously 53; six labels removed as not sufficiently relevant to their question.

The main principle is that a chunk should be labelled relevant because its actual content helps answer the question—not simply because it belongs to an otherwise relevant document.
4. Create the new historical versions
Run these commands from your repository root in PowerShell:
Copy-Item data/evaluation/retrieval/benchmark_1_1.json `
          data/evaluation/retrieval/benchmark_1_2.json

Copy-Item data/evaluation/retrieval/chunk_relevance_labels_001.json `
          data/evaluation/retrieval/chunk_relevance_labels_002.json
Then edit the two new files:
1. In benchmark_1_2.json, add the four missing expected documents listed above.
2. In chunk_relevance_labels_002.json, replace the five question label lists with the corrected lists above.
3. Preserve the original files without modification.
5. Before the next evaluation
There is one necessary code change: the chunk evaluator currently hardcodes chunk_relevance_labels_001.json. Update its label path to:
LABELS_PATH = BASE_DIR / "chunk_relevance_labels_002.json"
Also update the evaluator's recorded benchmark metadata to version 1.2, and ensure the output records annotation ID chunk_relevance_labels_002.

Do not run the evaluator yet. First verify the new files and evaluator configuration. The next chunk-level evaluation must create chunk_run_002.json, not overwrite chunk_run_001.json or create a document-level run.

Our evaluation history will then distinguish the original provisional annotation from the corrected annotation. This is essential: any metric change between those runs will partly reflect better ground-truth labels, not necessarily a retrieval improvement.

Once you have made the two copies and edits, share the updated files or their contents. I’ll validate the benchmark, annotation consistency, and evaluator configuration before we run the next experiment.