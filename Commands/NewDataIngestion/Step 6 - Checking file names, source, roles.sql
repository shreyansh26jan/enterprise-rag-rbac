SELECT
    d.id,
    d.name,
    d.source,
    STRING_AGG(DISTINCT r.name, ', ' ORDER BY r.name)
        AS assigned_roles,
    COUNT(DISTINCT dc.id) AS total_chunks,
    COUNT(DISTINCT dc.id)
        FILTER (WHERE dc.embedding IS NOT NULL) AS embedded_chunks
FROM documents d
LEFT JOIN document_roles dr
    ON d.id = dr.document_id
LEFT JOIN roles r
    ON dr.role_id = r.id
LEFT JOIN document_chunks dc
    ON d.id = dc.document_id
GROUP BY d.id, d.name, d.source
ORDER BY d.name;