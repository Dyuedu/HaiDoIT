select r.* from {{ ref('stat_skill_rates') }} r
join {{ ref('stat_cells') }} c using (snapshot_id, role, branch, seniority, years, scope)
where r.n_with < 0 or r.n_with > r.n_scanned or r.n_scanned > c.n
   or r.rate < 0 or r.rate > 1
   or abs(r.rate - case when r.n_scanned = 0 then 0.0 else 1.0 * r.n_with / r.n_scanned end) > 0.000000001
