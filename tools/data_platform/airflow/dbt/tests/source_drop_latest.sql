-- Ngày mới nhất: nguồn nào tụt quá max_drop so với ngày trước (kể cả biến mất) thì báo lỗi.
-- Chỉ xét ngày mới nhất để lịch sử cũ (ngày thiếu TopCV) không làm đỏ mọi lần build.
with days as (
  select max(snapshot_date) as latest,
         max(if(snapshot_date < (select max(snapshot_date) from {{ ref('mart_active_postings_daily') }}), snapshot_date, null)) as previous
  from {{ ref('mart_active_postings_daily') }}
),
prev as (
  select source, active_postings from {{ ref('mart_active_postings_daily') }}, days where snapshot_date = days.previous
),
cur as (
  select source, active_postings from {{ ref('mart_active_postings_daily') }}, days where snapshot_date = days.latest
)
select p.source, p.active_postings as previous, coalesce(c.active_postings, 0) as latest
from prev as p
left join cur as c using (source)
where coalesce(c.active_postings, 0) < p.active_postings * (1 - {{ var('max_drop') }})
