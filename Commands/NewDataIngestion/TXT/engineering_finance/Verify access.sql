SELECT
    u.username,
    d.name AS document_name,
    EXISTS (
        SELECT 1
        FROM user_roles ur
        JOIN document_roles dr
            ON dr.role_id = ur.role_id
        WHERE ur.user_id = u.id
          AND dr.document_id = d.id
    ) AS can_access
FROM users u
CROSS JOIN documents d
WHERE u.username IN (
    'admin',
    'anjali',
    'shreyansh',
    'raj'
)
AND d.name IN (
    'Engineering Release and Change Management',
    'Engineering Incident Response and On-Call',
    'Engineering Secure Development Standard',
    'Finance Expense and Reimbursement Policy',
    'Finance Budget and Purchase Approval',
    'Finance Month-End Close and Reporting'
)
ORDER BY u.username, d.name;