SELECT
    d.name,
    dc.page_number,
    COUNT(*) AS chunks_on_page
FROM documents d
JOIN document_chunks dc
    ON dc.document_id = d.id
WHERE d.source = 'pdf'
GROUP BY d.name, dc.page_number
ORDER BY d.name, dc.page_number;