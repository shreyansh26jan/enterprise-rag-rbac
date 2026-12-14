SELECT
    d.id,
    d.name,
    d.classification,
    COUNT(dc.id) AS total_chunks,
    COUNT(dc.embedding) AS embedded_chunks
FROM documents d
LEFT JOIN document_chunks dc
    ON d.id = dc.document_id
WHERE d.name IN (
    'Company-Wide Employee Handbook',
    'Company-Wide Workplace Conduct and Respect',
    'Company-Wide IT and Information Security Basics'
)
GROUP BY d.id, d.name, d.classification
ORDER BY d.id;