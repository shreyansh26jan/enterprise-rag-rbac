I've reviewed the Run 003 question-level results and summary. The improvement is real in the retrieval measurements, and the detailed results reveal something important: vector search is consistently stronger, but the best retrieval method varies by domain and question type. Hybrid reranking is not yet reliable enough to be our default.
1. Domain-level analysis
I calculated the domain-level averages from the 18 answerable questions in Run 003.
Domain	Configuration	Precision@3	Recall@3	MRR
HR	Vector	0.583	0.875	1.000
	Keyword	0.417	0.667	0.875
	Hybrid	0.500	0.792	1.000
	Hybrid reranked	0.583	0.875	1.000
Engineering	Vector	0.583	0.875	1.000
	Keyword	0.333	0.500	0.583
	Hybrid	0.417	0.625	0.750
	Hybrid reranked	0.417	0.625	0.750
Finance	Vector	0.750	0.917	0.875
	Keyword	0.500	0.667	0.875
	Hybrid	0.583	0.750	0.875
	Hybrid reranked	0.583	0.750	0.875
Company-wide	Vector	0.417	0.542	1.000
	Keyword	0.417	0.542	0.750
	Hybrid	0.333	0.458	1.000
	Hybrid reranked	0.333	0.458	1.000
Cross-domain	Vector	0.500	0.500	1.000
	Keyword	0.500	0.500	0.750
	Hybrid	0.500	0.500	1.000
	Hybrid reranked	0.500	0.500	1.000

Observations:
- Finance is the strongest domain for vector retrieval.
- Engineering has a substantial gap between vector and keyword retrieval.
- HR benefits from both vector retrieval and reranking.
- Company-wide retrieval is the weakest domain across configurations.
- Cross-domain retrieval is difficult for all methods, particularly in recall.
2. Important question-level findings
A. Engineering: reranking can seriously hurt retrieval
ENG03 regression
Question: What security practices should developers follow when writing application code?
Configuration	Relevant documents retrieved	Precision@3
Vector	2 of 2	0.667
Keyword	1 of 2	0.333
Hybrid	1 of 2	0.333
Hybrid reranked	0 of 2	0.000

The reranker completely loses both expected documents in the final top three.

Compare that with ENG04:
- Vector retrieves both expected documents.
- Hybrid retrieves one.
- Hybrid reranked retrieves both.
This confirms that reranking can help or hurt depending on the question. We should not assume that adding a CrossEncoder automatically improves retrieval.
B. ENG02: benchmark correction helped measure relevance more accurately
The updated benchmark now recognizes two relevant documents:
- Engineering Incident Response and On-Call
- Engineering Architecture and Technical Standards
All four configurations retrieve the Architecture document, but none retrieves the Incident Response document in the final top three.

This is an important distinction: the result is no longer a complete miss, but we still have a retrieval coverage gap.
C. FIN02: two of three expected documents are retrieved
All configurations retrieve:
- Finance Operations and Controls
- Finance Controls and Financial Procedures
None retrieves Finance Expense and Reimbursement Policy in the final top three.

This is better than Run 002's original single-document relevance evaluation, but the specific policy document remains absent from the top three.
D. Company-wide: a clear improvement opportunity
Consider CW03:

Question: What information security practices should employees follow?

The expected documents are:
- Company-Wide IT and Information Security Basics
- Company-Wide Employee Policies
All configurations retrieve Employee Policies, but none retrieves the IT and Information Security Basics document.

This suggests we should inspect the underlying chunks and query-document similarity rather than immediately changing the search algorithm.
3. What about unanswerable questions?
Both NEG01 and NEG02 return documents across all four configurations.

This is not automatically a retrieval-metric failure: unanswerable questions are deliberately excluded from Precision, Recall and MRR.

However, it highlights a separate requirement for the RAG application:

The assistant must recognize when retrieved context does not contain sufficient evidence to answer.

We should evaluate this separately through:
- Whether the generated answer abstains.
- Whether it invents unsupported facts.
- Whether it cites irrelevant documents as evidence.
- Whether it correctly explains that the information is unavailable.
We should not introduce a retrieval threshold just because unanswerable questions return nearest-neighbour results.
4. Current technical assessment
Vector search
Current leader

Strongest overall results. It should remain our comparison baseline.
Keyword search
Needs improvement

Useful as a complementary retrieval method, but weaker on Engineering and Finance.
Hybrid search
Needs investigation

Better than keyword alone overall, but still behind vector search.
Hybrid + reranking
Inconsistent

Modest aggregate gains over hybrid, but the ENG03 regression is significant.
RBAC
Passed

Zero unauthorized results in all configurations.
One qualification: our evaluation is at the document level, not the chunk level. A document may be relevant even when the retrieved chunk does not contain the exact evidence needed. Conversely, a document counted as relevant may contain several irrelevant chunks. We need chunk-level evaluation before making strong claims about answer-bearing retrieval quality.
5. Recommended next work: Day 1 of retrieval optimization
I recommend this sequence rather than immediately changing production code.
1. Freeze Run 003 as an evaluation checkpoint
   
   Preserve all existing artifacts. Do not modify Run 001, 002 or 003.
2. Add chunk-level relevance evaluation
   
   Label relevant chunks for a focused subset of questions, starting with ENG02, ENG03, ENG04, FIN02 and CW03.
3. Investigate reranker failures
   
   Inspect the actual query-chunk pairs and CrossEncoder scores for ENG03, ENG04 and ENG02.
4. Investigate company-wide retrieval
   
   Examine why CW01 and CW03 miss expected documents, including the text and embeddings of the relevant chunks.
5. Evaluate abstention separately
   
   Build a small answer-generation evaluation set for NEG01 and NEG02, including citation correctness and unsupported claims.
6. Run the next benchmark only after changes are justified
   
   Increment the benchmark or evaluation version when labels or evaluation methodology change. Keep the same RBAC checks.
6. My recommendation
Do not change hybrid_search.py, reranker.py or rag_service.py yet. We have evidence of weaknesses, but not enough evidence to identify a single production-code fix.

The next concrete task should be chunk-level relevance evaluation, because it will tell us whether the issue is candidate retrieval, document diversity, chunk selection or reranking.

Run 003 is now a preserved checkpoint, with benchmark version 1.1 and complete run history. This gives us a defensible baseline for the next optimization stage.