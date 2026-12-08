select * from {{ source('pipeline', 'sources') }} where snapshot_id = '{{ var("snapshot_id") }}'
