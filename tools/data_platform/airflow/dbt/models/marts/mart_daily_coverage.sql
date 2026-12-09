-- Mỗi ngày có đủ nguồn không. Ngày thiếu nguồn (vd. TopCV) làm lệch tổng và tỷ trọng.
select
  snapshot_date,
  count(*) as sources_present,
  countif(listing_complete) as sources_complete,
  count(*) = {{ var('expected_sources') }} as all_sources,
  count(*) = {{ var('expected_sources') }} and countif(listing_complete) = count(*) as all_complete,
  array_agg(source order by source) as sources
from {{ ref('stg_listings') }}
group by 1
