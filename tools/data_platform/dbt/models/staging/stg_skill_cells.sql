select * from {{ source('pipeline', 'cells') }}
where scope = 'vn' and years = 'any'
  and snapshot_id = '{{ var("snapshot_id") }}'
