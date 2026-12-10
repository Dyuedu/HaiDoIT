"""Bảng của schema `haido` (Story 1.4, #93). Phải khớp migration `0002_haido_snapshot`, `0003_haido_city_share`, `0004_haido_stat_sources`, `0005_haido_city_share_level` và `0006_haido_years_filter` và `0009_haido_skill_rates` (về sau: 0012, 0017, `0018_haido_posting_distributions`, `0019_haido_fact_salary`).

Chỉ `haido_core/steps/` ghi các bảng này. `haido_api` không đọc `job_*` (AD-5, AD-7).
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

SCHEMA = "haido"

metadata = sa.MetaData(schema=SCHEMA)

snapshots = sa.Table(
    "snapshots",
    metadata,
    sa.Column("snapshot_id", sa.Date(), primary_key=True),
    sa.Column("status", sa.Text(), nullable=False, server_default="open"),
    sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    sa.Column("closed_at", sa.DateTime(timezone=True)),
    sa.Column("sources_failed", sa.ARRAY(sa.Text()), nullable=False, server_default=sa.text("'{}'::text[]")),
    sa.Column("theta_version", sa.Text()),
    sa.Column("removals_through", sa.BigInteger()),
)

removal_requests = sa.Table(
    "removal_requests",
    metadata,
    sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
    sa.Column("source", sa.Text(), nullable=False),
    sa.Column("source_url", sa.Text(), nullable=False),
    sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("effective_snapshot", sa.Date(), nullable=False),
    sa.Column("responded_at", sa.DateTime(timezone=True)),
    sa.UniqueConstraint("source", "source_url", name="removal_requests_source_url_key"),
)

pipeline_runs = sa.Table(
    "pipeline_runs",
    metadata,
    sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
    sa.Column("snapshot_id", sa.Date(), sa.ForeignKey("haido.snapshots.snapshot_id"), nullable=False),
    sa.Column("source", sa.Text(), nullable=False),
    sa.Column("mode", sa.Text(), nullable=False),
    sa.Column("success", sa.Boolean(), nullable=False),
    sa.Column("seen_count", sa.Integer(), nullable=False),
    sa.Column("error", sa.Text()),
)

job_postings = sa.Table(
    "job_postings",
    metadata,
    sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
    sa.Column("source", sa.Text(), nullable=False),
    sa.Column("source_url", sa.Text(), nullable=False),
)

job_posting_facts = sa.Table(
    "job_posting_facts",
    metadata,
    sa.Column("posting_id", sa.BigInteger(), sa.ForeignKey("haido.job_postings.id"), primary_key=True),
    sa.Column("snapshot_id", sa.Date(), sa.ForeignKey("haido.snapshots.snapshot_id"), primary_key=True),
    sa.Column("title", sa.Text()),
    sa.Column("company", sa.Text()),
    sa.Column("location_text", sa.Text()),
    sa.Column("experience_level", sa.Text()),
    sa.Column("job_level", sa.Text()),
    sa.Column("years_min", sa.Float(precision=53)),
    # #283: nhãn của bộ phân loại, gán ở bước ingest. Không có văn bản JD.
    sa.Column("role", sa.Text()),
    sa.Column("branch", sa.Text()),
    sa.Column("seniority", sa.Text()),
    sa.Column("skills", JSONB()),
    sa.Column("classify_version", sa.Text()),
    sa.Column("city", sa.Text()),  # #285: nơi làm việc của bộ phân loại
    sa.Column("work_model", sa.Text()),  # #164: remote | hybrid | onsite | unstated; NULL ở dữ kiện cũ
    sa.Column("vocab_version", sa.Text()),  # #101: phiên bản từ vựng đã quét `skills`; NULL ở dữ kiện cũ
    # #176: {"english": "plus", "japanese": "required"}; NULL ở dữ kiện cũ và ở tin không có JD. Không chứa chữ nào của JD (AD-11).
    sa.Column("languages", JSONB()),
    # #191 (DEC-10 #136): lương đăng tuyển đã giải, VND một tháng gross; NULL là tin không ghi lương dạng số dùng được, hoặc dữ kiện cũ
    # chưa được giải (khi đó `salary_version` cũng NULL). Chữ lương không được lưu (AD-11).
    sa.Column("salary_vnd_month", sa.Integer()),
    sa.Column("salary_version", sa.Text()),  # phiên bản bộ giải (`rules.salary.version`) đã giải `salary_vnd_month`; NULL ở dữ kiện cũ
)

job_observations = sa.Table(
    "job_observations",
    metadata,
    sa.Column("posting_id", sa.BigInteger(), sa.ForeignKey("haido.job_postings.id"), primary_key=True),
    sa.Column("snapshot_id", sa.Date(), sa.ForeignKey("haido.snapshots.snapshot_id"), primary_key=True),
    sa.Column("pipeline_run_id", sa.BigInteger(), sa.ForeignKey("haido.pipeline_runs.id"), nullable=False),
)

stat_job_lifecycle = sa.Table(
    "stat_job_lifecycle",
    metadata,
    sa.Column("snapshot_id", sa.Date(), sa.ForeignKey("haido.snapshots.snapshot_id"), primary_key=True),
    sa.Column("posting_id", sa.BigInteger(), sa.ForeignKey("haido.job_postings.id"), primary_key=True),
    sa.Column("times_seen", sa.Integer(), nullable=False),
    sa.Column("first_seen", sa.Date(), nullable=False),
    sa.Column("last_seen", sa.Date(), nullable=False),
    sa.Column("repost_count", sa.Integer(), nullable=False),
    sa.Column("absent", sa.Boolean(), nullable=False),
    sa.Column("in_window", sa.Boolean(), nullable=False),
    sa.Column("config_version", sa.Text(), nullable=False),
)

stat_cells = sa.Table(
    "stat_cells",
    metadata,
    sa.Column("snapshot_id", sa.Date(), sa.ForeignKey("haido.snapshots.snapshot_id"), primary_key=True),
    sa.Column("role", sa.Text(), primary_key=True),
    sa.Column("branch", sa.Text(), primary_key=True),
    sa.Column("seniority", sa.Text(), primary_key=True),
    sa.Column("years", sa.Text(), primary_key=True),
    sa.Column("scope", sa.Text(), primary_key=True),
    sa.Column("n", sa.Integer(), nullable=False),
    sa.Column("seniority_mix", JSONB(), nullable=False),
    sa.Column("years_unstated", sa.Integer(), nullable=False),
    sa.Column("config_version", sa.Text(), nullable=False),
    # #164: số cụm theo kiểu làm việc. NULL cả bốn là chưa đo (ô ghi trước 0011 hoặc bởi người ghi cũ); không NULL thì
    # cộng bằng n (CHECK stat_cells_work_model_sum, migration 0011). Tỷ trọng = số đó / n; ô n = 0 không có tỷ trọng.
    sa.Column("remote_n", sa.Integer()),
    sa.Column("hybrid_n", sa.Integer()),
    sa.Column("onsite_n", sa.Integer()),
    sa.Column("unstated_n", sa.Integer()),
)

stat_city_shares = sa.Table(
    "stat_city_shares",
    metadata,
    sa.Column("snapshot_id", sa.Date(), sa.ForeignKey("haido.snapshots.snapshot_id"), primary_key=True),
    sa.Column("role", sa.Text(), primary_key=True),
    sa.Column("seniority", sa.Text(), primary_key=True),
    sa.Column("years", sa.Text(), primary_key=True),
    sa.Column("city", sa.Text(), primary_key=True),
    sa.Column("share", sa.Float(precision=53), nullable=False),
)

stat_sources = sa.Table(
    "stat_sources",
    metadata,
    sa.Column("snapshot_id", sa.Date(), sa.ForeignKey("haido.snapshots.snapshot_id"), primary_key=True),
    sa.Column("source", sa.Text(), primary_key=True),
)

stat_skill_rates = sa.Table(
    "stat_skill_rates",
    metadata,
    sa.Column("snapshot_id", sa.Date(), primary_key=True),
    sa.Column("role", sa.Text(), primary_key=True),
    sa.Column("branch", sa.Text(), primary_key=True),
    sa.Column("seniority", sa.Text(), primary_key=True),
    sa.Column("years", sa.Text(), primary_key=True),
    sa.Column("scope", sa.Text(), primary_key=True),
    sa.Column("skill", sa.Text(), primary_key=True),
    sa.Column("n_with", sa.Integer(), nullable=False),
    sa.Column("n_scanned", sa.Integer(), nullable=False),
    sa.Column("rate", sa.Float(precision=53), nullable=False),
    sa.Column("vocab_version", sa.Text(), nullable=False),
    sa.Index("ix_stat_skill_rates_snapshot_skill", "snapshot_id", "skill"),
    # #101: khóa ô là khóa ngoại tới stat_cells (migration 0009); nhóm core/common/rare không lưu.
)

stat_skill_pairs = sa.Table(
    "stat_skill_pairs",
    metadata,
    sa.Column("snapshot_id", sa.Date(), sa.ForeignKey("haido.snapshots.snapshot_id"), primary_key=True),
    sa.Column("role", sa.Text(), primary_key=True),
    sa.Column("skill_a", sa.Text(), primary_key=True),
    sa.Column("skill_b", sa.Text(), primary_key=True),
    sa.Column("n_both", sa.Integer(), nullable=False),
    sa.Column("n_scanned", sa.Integer(), nullable=False),
    sa.Column("vocab_version", sa.Text(), nullable=False),
    # #185: ô entry toàn quốc, số năm `any`; thưa (n_both >= 1), skill_a < skill_b. Migration 0017.
)

stat_language_shares = sa.Table(
    "stat_language_shares",
    metadata,
    sa.Column("snapshot_id", sa.Date(), sa.ForeignKey("haido.snapshots.snapshot_id"), primary_key=True),
    sa.Column("role", sa.Text(), primary_key=True),
    sa.Column("language", sa.Text(), primary_key=True),
    sa.Column("n_required", sa.Integer(), nullable=False),
    sa.Column("n_plus", sa.Integer(), nullable=False),
    sa.Column("n_scanned", sa.Integer(), nullable=False),
    sa.Column("config_version", sa.Text(), nullable=False),
    # #177: ô entry toàn quốc, số năm `any`. "Không nhắc" = n_scanned - n_required - n_plus, không lưu. Migration 0012.
)

stat_posting_distributions = sa.Table(
    "stat_posting_distributions",
    metadata,
    sa.Column("snapshot_id", sa.Date(), primary_key=True),
    sa.Column("role", sa.Text(), primary_key=True),
    sa.Column("branch", sa.Text(), primary_key=True),
    sa.Column("seniority", sa.Text(), primary_key=True),
    sa.Column("years", sa.Text(), primary_key=True),
    sa.Column("scope", sa.Text(), primary_key=True),
    sa.Column("measure", sa.Text(), primary_key=True),
    sa.Column("value", sa.Float(precision=53), primary_key=True),
    sa.Column("n", sa.Integer(), nullable=False),
    # #125: phân bố (giá trị → số cụm) của ô toàn quốc, số năm `any`; thưa (n >= 1). measure là khóa của n_by_measure:
    # experience_years | skill_count | salary (VND một tháng). Khóa ô là khóa ngoại tới stat_cells (migration 0018).
)
