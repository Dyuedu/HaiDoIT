-- Quy mô thị trường mỗi ngày: số tin hiển thị, số tin sau khi gộp trùng chéo nguồn.
with active as (
  select l.snapshot_date, concat(l.source, '|', job_url) as posting_key
  from {{ ref('stg_listings') }} as l, unnest(l.job_urls) as job_url
)
select
  a.snapshot_date,
  count(*) as active_postings,
  count(distinct coalesce(k.cluster_id, concat('p:', a.posting_key))) as unique_postings,
  round(1 - count(distinct coalesce(k.cluster_id, concat('p:', a.posting_key))) / count(*), 4) as duplicate_share,
  any_value(d.all_sources) as day_all_sources
from active as a
left join {{ ref('stg_posting_clusters') }} as k on k.posting_key = a.posting_key
join {{ ref('mart_daily_coverage') }} as d using (snapshot_date)
group by 1
