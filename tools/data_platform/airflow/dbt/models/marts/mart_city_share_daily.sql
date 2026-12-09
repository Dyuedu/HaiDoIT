-- Tỷ trọng tin đang hiển thị theo thành phố mỗi ngày, đã gộp tin trùng chéo nguồn.
-- Tin chưa có cụm (mới hơn lần chạy Spark gần nhất) được tính là một cụm riêng.
with active as (
  select l.snapshot_date, l.source, job_url, concat(l.source, '|', job_url) as posting_key
  from {{ ref('stg_listings') }} as l, unnest(l.job_urls) as job_url
),
labelled as (
  select
    a.snapshot_date,
    coalesce(k.cluster_id, concat('p:', a.posting_key)) as cluster_id,
    case
      when p.location is null then 'Không rõ'
      when regexp_contains(lower(p.location), r'hà nội|ha noi|hanoi') then 'Hà Nội'
      when regexp_contains(lower(p.location), r'hồ chí minh|ho chi minh|hcm|sài gòn|saigon') then 'TP.HCM'
      when regexp_contains(lower(p.location), r'đà nẵng|da nang|danang') then 'Đà Nẵng'
      else 'Khác'
    end as city
  from active as a
  left join {{ ref('stg_postings') }} as p on p.posting_key = a.posting_key
  left join {{ ref('stg_posting_clusters') }} as k on k.posting_key = a.posting_key
),
counted as (
  select snapshot_date, city, count(distinct cluster_id) as postings, count(*) as postings_raw
  from labelled
  group by 1, 2
)
select
  c.snapshot_date,
  c.city,
  c.postings,
  c.postings_raw,
  round(c.postings / sum(c.postings) over (partition by c.snapshot_date), 4) as share,
  d.all_sources as day_all_sources
from counted as c
join {{ ref('mart_daily_coverage') }} as d using (snapshot_date)
