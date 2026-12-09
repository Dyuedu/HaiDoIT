-- Mỗi ngày, tổng tỷ trọng các thành phố phải xấp xỉ 1.
select snapshot_date, sum(share) as total
from {{ ref('mart_city_share_daily') }}
group by 1
having abs(sum(share) - 1) > 0.01
