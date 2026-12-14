SELECT
    d.id,
    d.name,
    d.source,
    d.classification,
    COUNT(dc.id) AS total_chunks,
    COUNT(dc.embedding) AS embedded_chunks
FROM documents d
LEFT JOIN document_chunks dc
    ON d.id = dc.document_id
WHERE d.name IN (
    'Engineering Release and Change Management',
    'Engineering Incident Response and On-Call',
    'Engineering Secure Development Standard',
    'Finance Expense and Reimbursement Policy',
    'Finance Budget and Purchase Approval',
    'Finance Month-End Close and Reporting'
)
GROUP BY d.id, d.name, d.source, d.classification
ORDER BY d.id;