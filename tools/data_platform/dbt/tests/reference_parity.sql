select coalesce(a.skill, b.skill) as skill
from {{ ref('stat_skill_rates') }} a
full outer join {{ source('pipeline', 'expected_skill_rates') }} b
using (snapshot_id, role, branch, seniority, years, scope, skill)
where a.skill is null or b.skill is null or a.n_with <> b.n_with or a.n_scanned <> b.n_scanned
   or abs(a.rate - b.rate) > 0.000000001 or a.vocab_version <> b.vocab_version
