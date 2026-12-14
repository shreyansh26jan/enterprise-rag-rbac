SELECT
    d.id,
    d.name,
    d.source_id,
    d.source_url,
    d.classification,
    COUNT(DISTINCT dc.id) AS total_chunks,
    COUNT(DISTINCT CASE
        WHEN dc.embedding IS NOT NULL THEN dc.id
    END) AS embedded_chunks,
    STRING_AGG(DISTINCT r.name, ', ') AS assigned_roles
FROM documents d
LEFT JOIN document_chunks dc
    ON dc.document_id = d.id
LEFT JOIN document_roles dr
    ON dr.document_id = d.id
LEFT JOIN roles r
    ON r.id = dr.role_id
WHERE d.source = 'confluence'
GROUP BY
    d.id, d.name, d.source_id,
    d.source_url, d.classification
ORDER BY d.id;