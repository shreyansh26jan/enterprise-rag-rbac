SELECT DISTINCT
    department
FROM projects
WHERE department IS NOT NULL
ORDER BY department;