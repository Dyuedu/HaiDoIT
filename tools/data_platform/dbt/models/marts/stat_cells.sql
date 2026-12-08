select * from {{ source('pipeline', 'cells') }} where snapshot_id = '{{ var("snapshot_id") }}'
