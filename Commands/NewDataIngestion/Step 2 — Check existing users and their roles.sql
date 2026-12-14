SELECT
    u.id AS user_id,
    u.username,
    u.email,
    u.is_active,
    COALESCE(
        STRING_AGG(r.name, ', ' ORDER BY r.name),
        'No assigned role'
    ) AS roles
FROM users u
LEFT JOIN user_roles ur
    ON u.id = ur.user_id
LEFT JOIN roles r
    ON ur.role_id = r.id
GROUP BY
    u.id,
    u.username,
    u.email,
    u.is_active
ORDER BY u.id;