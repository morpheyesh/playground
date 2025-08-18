SELECT 
    name,
    value,
    description
FROM system.settings 
WHERE name LIKE '%memory%' OR name LIKE '%thread%'
LIMIT 10 