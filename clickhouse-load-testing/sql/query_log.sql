SELECT 
    query,
    type,
    duration_ms,
    read_rows,
    read_bytes,
    written_rows,
    written_bytes,
    memory_usage,
    query_start_time
FROM system.query_log 
WHERE type = 'QueryFinish'
ORDER BY query_start_time DESC
LIMIT 10 