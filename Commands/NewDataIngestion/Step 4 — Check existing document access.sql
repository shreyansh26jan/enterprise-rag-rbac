SELECT
    d.id AS document_id,
    d.name AS document_name,
    d.source,
    d.classification,
    COALESCE(
        STRING_AGG(r.name, ', ' ORDER BY r.name),
        'No assigned roles'
    ) AS allowed_roles
FROM documents d
LEFT JOIN document_roles dr
    ON d.id = dr.document_id
LEFT JOIN roles r
    ON dr.role_id = r.id
GROUP BY
    d.id,
    d.name,
    d.source,
    d.classification
ORDER BY d.id;