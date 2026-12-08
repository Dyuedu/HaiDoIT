select * from {{ source('pipeline', 'lifecycle') }} where snapshot_id = '{{ var("snapshot_id") }}'
