SELECT
    department,
    name AS project_name,
    status
FROM projects
ORDER BY department, name;