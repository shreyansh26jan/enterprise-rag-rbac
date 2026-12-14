SELECT
    d.id,
    d.name,
    d.source,
    d.classification,
    COUNT(dc.id) AS total_chunks,
    COUNT(dc.embedding) AS embedded_chunks,
    COUNT(DISTINCT dc.page_number) AS total_pages
FROM documents d
LEFT JOIN document_chunks dc
    ON d.id = dc.document_id
WHERE d.source = 'pdf'
  AND d.name IN (
    'HR Operations and Employee Procedures',
    'Engineering Architecture and Technical Standards',
    'Finance Controls and Financial Procedures',
    'Company-Wide Employee Policies'
  )
GROUP BY
    d.id,
    d.name,
    d.source,
    d.classification
ORDER BY d.id;