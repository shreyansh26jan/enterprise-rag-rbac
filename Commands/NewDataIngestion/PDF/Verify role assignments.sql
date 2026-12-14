SELECT
    d.name AS document_name,
    r.name AS assigned_role
FROM documents d
JOIN document_roles dr
    ON dr.document_id = d.id
JOIN roles r
    ON r.id = dr.role_id
WHERE d.source = 'pdf'
  AND d.name IN (
    'HR Operations and Employee Procedures',
    'Engineering Architecture and Technical Standards',
    'Finance Controls and Financial Procedures',
    'Company-Wide Employee Policies'
  )
ORDER BY d.name, r.name;