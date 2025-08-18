SELECT 
    event_type,
    database,
    table,
    partition_id,
    rows,
    bytes_uncompressed,
    bytes_compressed,
    event_time
FROM system.part_log 
ORDER BY event_time DESC
LIMIT 10 