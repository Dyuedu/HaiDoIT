-- Số tin đang hiển thị của mỗi nguồn mỗi ngày, và lượt liệt kê có trọn không.
-- day_all_sources: ngày đó có đủ nguồn không (lọc ngày này trước khi vẽ tổng theo thời gian).
with per_source as (
  select
    l.snapshot_date,
    l.source,
    l.listing_complete,
    l.unresolved,
    array_length(l.job_urls) as active_postings,
    countif(p.posting_key is not null) as with_details
  from {{ ref('stg_listings') }} as l
  left join unnest(l.job_urls) as job_url
  left join {{ ref('stg_postings') }} as p
    on p.source = l.source and p.job_url = job_url
  group by 1, 2, 3, 4, 5
)
select s.*, c.all_sources as day_all_sources
from per_source as s
join {{ ref('mart_daily_coverage') }} as c using (snapshot_date)
