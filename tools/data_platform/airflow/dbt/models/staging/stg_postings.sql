-- Bản mới nhất của mỗi tin (source, job_url).
with parsed as (
  select
    source,
    job_url,
    concat(source, '|', job_url) as posting_key,
    cast(snapshot_id as date) as seen_snapshot,
    ingested_at,
    line_no,
    json_value(payload, '$.title') as title,
    json_value(payload, '$.company') as company,
    json_value(payload, '$.location') as location,
    json_value(payload, '$.salary') as salary_text
  from {{ source('haido_raw', 'bronze_postings') }}
  where job_url is not null
)
select * except (rn)
from (
  select *, row_number() over (
    partition by posting_key order by seen_snapshot desc, ingested_at desc, line_no desc
  ) as rn
  from parsed
)
where rn = 1
