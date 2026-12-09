select posting_key, source, job_url, cluster_id, cluster_size, n_sources
from {{ source('haido_silver', 'posting_clusters') }}
