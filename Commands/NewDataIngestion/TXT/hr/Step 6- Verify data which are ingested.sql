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
    'HR Employee Benefits',
    'HR Leave and Attendance Policy',
    'HR Recruitment and Onboarding'
)
GROUP BY d.id, d.name, d.source, d.classification
ORDER BY d.id;