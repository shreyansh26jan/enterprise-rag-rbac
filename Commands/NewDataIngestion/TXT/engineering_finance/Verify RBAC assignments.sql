SELECT
    d.name AS document_name,
    r.name AS assigned_role
FROM documents d
JOIN document_roles dr
    ON d.id = dr.document_id
JOIN roles r
    ON r.id = dr.role_id
WHERE d.name IN (
    'Engineering Release and Change Management',
    'Engineering Incident Response and On-Call',
    'Engineering Secure Development Standard',
    'Finance Expense and Reimbursement Policy',
    'Finance Budget and Purchase Approval',
    'Finance Month-End Close and Reporting'
)
ORDER BY d.name, r.name;