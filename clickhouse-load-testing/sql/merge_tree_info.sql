SELECT 
    database,
    table,
    engine,
    total_rows,
    total_bytes,
    total_parts
FROM system.tables 
WHERE engine LIKE '%MergeTree%'
ORDER BY total_bytes DESC
LIMIT 10 