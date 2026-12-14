SELECT
    u.username,
    d.name AS document_name,
    BOOL_OR(ur.role_id = dr.role_id) AS can_access
FROM users u
CROSS JOIN documents d
LEFT JOIN user_roles ur
    ON ur.user_id = u.id
LEFT JOIN document_roles dr
    ON dr.document_id = d.id
WHERE d.id IN (412, 413, 414)
GROUP BY u.username, d.id, d.name
ORDER BY d.id, u.username;