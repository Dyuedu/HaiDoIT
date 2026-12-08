select * from {{ source('pipeline', 'city_shares') }} where snapshot_id = '{{ var("snapshot_id") }}'
