SELECT 
    query_id,
    user,
    query,
    elapsed,
    memory_usage,
    read_rows,
    read_bytes
FROM system.processes 
ORDER BY elapsed DESC
LIMIT 5 