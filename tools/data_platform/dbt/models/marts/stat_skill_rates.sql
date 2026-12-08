-- SQL owns this aggregation; expected_skill_rates is never read by this model.
{{ config(
    materialized='incremental' if target.type == 'bigquery' else 'table',
    incremental_strategy='merge',
    unique_key=['snapshot_id', 'role', 'branch', 'seniority', 'years', 'scope', 'skill'],
    on_schema_change='fail'
) }}
with scanned as (
    select snapshot_id, role, branch, seniority, years, scope,
           count(distinct case when scanned then cluster_id end) as n_scanned
    from {{ source('pipeline', 'cell_members') }}
    group by snapshot_id, role, branch, seniority, years, scope
), mentions as (
    select snapshot_id, role, branch, seniority, years, scope, skill,
           count(distinct cluster_id) as n_with
    from {{ source('pipeline', 'cluster_skills') }}
    group by snapshot_id, role, branch, seniority, years, scope, skill
)
select c.snapshot_id, c.role, c.branch, c.seniority, c.years, c.scope, v.skill,
       coalesce(m.n_with, 0) as n_with, coalesce(s.n_scanned, 0) as n_scanned,
       case when coalesce(s.n_scanned, 0) = 0 then 0.0
            else 1.0 * coalesce(m.n_with, 0) / s.n_scanned end as rate,
       v.vocab_version
from {{ ref('stg_skill_cells') }} c
cross join {{ source('pipeline', 'vocabulary') }} v
left join scanned s using (snapshot_id, role, branch, seniority, years, scope)
left join mentions m using (snapshot_id, role, branch, seniority, years, scope, skill)
