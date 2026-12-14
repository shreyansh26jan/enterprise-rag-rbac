SELECT
    d.name AS document_name,
    r.name AS assigned_role
FROM documents d
JOIN document_roles dr
    ON d.id = dr.document_id
JOIN roles r
    ON r.id = dr.role_id
WHERE d.name IN (
    'Company-Wide Employee Handbook',
    'Company-Wide Workplace Conduct and Respect',
    'Company-Wide IT and Information Security Basics'
)
ORDER BY d.name, r.name;