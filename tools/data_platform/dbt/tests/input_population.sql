select c.snapshot_id, c.role, c.branch, c.seniority, c.years, c.scope
from {{ ref('stg_skill_cells') }} c
left join {{ source('pipeline', 'cell_members') }} m
using (snapshot_id, role, branch, seniority, years, scope)
group by c.snapshot_id, c.role, c.branch, c.seniority, c.years, c.scope, c.n
having count(distinct m.cluster_id) <> c.n
