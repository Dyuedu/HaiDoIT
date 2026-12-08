select snapshot_id, role, branch, seniority, years, scope, skill
from {{ ref('stat_skill_rates') }}
group by snapshot_id, role, branch, seniority, years, scope, skill having count(*) <> 1
