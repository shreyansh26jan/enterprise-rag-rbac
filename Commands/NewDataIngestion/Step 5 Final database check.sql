SELECT
    department,
    COUNT(*) AS project_count,
    STRING_AGG(name, ', ' ORDER BY name) AS projects
FROM projects
GROUP BY department
ORDER BY department;