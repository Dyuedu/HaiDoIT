select 1 as missing_snapshot
where not exists (select 1 from {{ ref('stat_cells') }} where snapshot_id = '{{ var("snapshot_id") }}')
