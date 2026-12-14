SELECT
    d.name AS document_name,
    r.name AS assigned_role
FROM documents d
JOIN document_roles dr ON d.id = dr.document_id
JOIN roles r ON r.id = dr.role_id
WHERE d.name IN (
    'HR Employee Benefits',
    'HR Leave and Attendance Policy',
    'HR Recruitment and Onboarding'
)
ORDER BY d.name, r.name;