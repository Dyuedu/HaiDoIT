-- Lần ghi cuối của file seen cho mỗi nguồn mỗi ngày.
select * except (rn)
from (
  select
    source,
    cast(snapshot_id as date) as snapshot_date,
    listing_complete,
    unresolved,
    error,
    job_urls,
    row_number() over (partition by source, snapshot_id order by ingested_at desc) as rn
  from {{ source('haido_raw', 'bronze_listings') }}
)
where rn = 1
