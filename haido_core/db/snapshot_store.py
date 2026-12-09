"""Truy cập schema `haido` cho các bước `ingest` và `lifecycle` (Story 1.4).

Mọi hàm nhận một `Connection` đang trong transaction của bước gọi nó, nên các hàng của một
lần chạy cùng thành công hoặc cùng không có. Quan sát và dữ kiện tin chỉ `INSERT`; DB chặn
`UPDATE`/`DELETE` bằng trigger.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

import sqlalchemy as sa
from sqlalchemy import Connection
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.dialects.postgresql import insert as pg_insert

from haido_core.db.tables import (
    job_observations,
    job_posting_facts,
    job_postings,
    pipeline_runs,
    snapshots,
    stat_cells,
    stat_city_shares,
    stat_job_lifecycle,
    stat_language_shares,
    stat_posting_distributions,
    stat_skill_pairs,
    stat_skill_rates,
    stat_sources,
)
from haido_core.domain.aggregate import CellRow, ShareRow
from haido_core.domain.language_shares import LanguageShareRow
from haido_core.domain.posting_distributions import SKILL_COUNT, PostingDistributionRow
from haido_core.domain.skill_pairs import SkillPairRow
from haido_core.domain.skill_rates import SkillRateRow


@dataclass(frozen=True, slots=True)
class FactVersion:
    """Dữ kiện của tin ở một phiên bản. Không có mô tả JD hay liên hệ người đăng."""

    title: str | None
    company: str | None
    location_text: str | None
    experience_level: str | None
    job_level: str | None
    years_min: float | None = None
    """Số năm kinh nghiệm tối thiểu tin yêu cầu (#280; từ #283 là số đã giải); `None` là tin không ghi."""
    role: str | None = None
    """Nhãn vai trò của bộ phân loại (#283). `None` ở dữ kiện cũ."""
    branch: str | None = None
    seniority: str | None = None
    skills: tuple[tuple[str, int], ...] | None = None
    """Mã kỹ năng → số lượt nhắc, xếp theo mã. Chỉ mã, không có chuỗi nguyên văn."""
    classify_version: str | None = None
    city: str | None = None
    """Nhãn nơi làm việc của bộ phân loại (#285). `None` ở dữ kiện cũ."""
    vocab_version: str | None = None
    """Phiên bản từ vựng đã quét `skills` lúc ingest (#101). `None` ở dữ kiện cũ; `None` luôn được coi là khác."""
    work_model: str | None = None
    """Kiểu làm việc của bộ phân loại (#164): remote, hybrid, onsite, unstated. `None` ở dữ kiện cũ."""
    languages: tuple[tuple[str, str], ...] | None = None
    """Ngoại ngữ của tin (#176): `(mã ngôn ngữ, required|plus|absent)` xếp theo mã. `None` ở dữ kiện cũ và ở tin không có JD."""
    salary_vnd_month: int | None = None
    """Lương đăng tuyển đã giải, VND một tháng gross (#191). `None` là tin không ghi lương dạng số dùng được, hoặc dữ kiện cũ."""
    salary_version: str | None = None
    """Phiên bản bộ giải lương đã giải `salary_vnd_month` (#191). `None` ở dữ kiện cũ; `None` luôn được coi là khác (cần giải lại)."""


@dataclass(frozen=True, slots=True)
class RunValues:
    source: str
    mode: str
    success: bool
    seen_count: int
    error: str | None


@dataclass(frozen=True, slots=True)
class LifecycleValues:
    posting_id: int
    times_seen: int
    first_seen: date
    last_seen: date
    repost_count: int
    absent: bool
    in_window: bool


# ----------------------------------------------------------------------------- snapshot


def insert_open(conn: Connection, day: date) -> None:
    """Tạo snapshot `open` nếu chưa có. Đây là đường duy nhất tạo hàng `snapshots`."""
    conn.execute(pg_insert(snapshots).values(snapshot_id=day, status="open").on_conflict_do_nothing())


def lock_status(conn: Connection, day: date) -> str | None:
    """Trạng thái của snapshot, khóa hàng tới hết transaction để hai lần chạy không đè nhau."""
    stmt = sa.select(snapshots.c.status).where(snapshots.c.snapshot_id == day).with_for_update()
    return conn.execute(stmt).scalar_one_or_none()


# ----------------------------------------------------------------------------- ingest


def upsert_runs(conn: Connection, day: date, runs: Iterable[RunValues]) -> dict[str, int]:
    """Lượt chạy của S. Chạy lại cho S đang `open` thì cập nhật theo scraper mới nhất."""
    ids: dict[str, int] = {}
    for run in runs:
        stmt = pg_insert(pipeline_runs).values(
            snapshot_id=day,
            source=run.source,
            mode=run.mode,
            success=run.success,
            seen_count=run.seen_count,
            error=run.error,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=[pipeline_runs.c.snapshot_id, pipeline_runs.c.source],
            set_={
                "mode": stmt.excluded.mode,
                "success": stmt.excluded.success,
                "seen_count": stmt.excluded.seen_count,
                "error": stmt.excluded.error,
            },
        ).returning(pipeline_runs.c.id)
        ids[run.source] = conn.execute(stmt).scalar_one()
    return ids


def ensure_postings(conn: Connection, pairs: Sequence[tuple[str, str]]) -> dict[tuple[str, str], int]:
    """Id của từng tin `(source, source_url)`; tạo tin mới nếu chưa có."""
    if not pairs:
        return {}
    conn.execute(
        pg_insert(job_postings).on_conflict_do_nothing(),
        [{"source": s, "source_url": u} for s, u in pairs],
    )
    wanted = set(pairs)
    sources = sorted({s for s, _ in pairs})
    rows = conn.execute(
        sa.select(job_postings.c.id, job_postings.c.source, job_postings.c.source_url).where(
            job_postings.c.source.in_(sources)
        )
    )
    return {(r.source, r.source_url): r.id for r in rows if (r.source, r.source_url) in wanted}


def facts_at(conn: Connection, day: date) -> dict[int, FactVersion]:
    """Dữ kiện của tin tại S: phiên bản mới nhất có `snapshot_id <= S`."""
    t = job_posting_facts
    stmt = (
        sa.select(
            t.c.posting_id, t.c.title, t.c.company, t.c.location_text, t.c.experience_level, t.c.job_level,
            t.c.years_min, t.c.role, t.c.branch, t.c.seniority, t.c.skills, t.c.classify_version, t.c.city,
            t.c.vocab_version, t.c.work_model, t.c.languages, t.c.salary_vnd_month, t.c.salary_version,
        )
        .where(t.c.snapshot_id <= day)
        .ext(distinct_on(t.c.posting_id))
        .order_by(t.c.posting_id, t.c.snapshot_id.desc())
    )
    return {r.posting_id: FactVersion(r.title, r.company, r.location_text, r.experience_level, r.job_level,
                                      r.years_min, r.role, r.branch, r.seniority, _skills_tuple(r.skills),
                                      r.classify_version, r.city, r.vocab_version, r.work_model, _languages_tuple(r.languages),
                                      r.salary_vnd_month, r.salary_version)
            for r in conn.execute(stmt)}  # fmt: skip


def _skills_tuple(raw: object) -> tuple[tuple[str, int], ...] | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise TypeError(f"job_posting_facts.skills phải là object, nhận {type(raw).__name__}.")
    return tuple(sorted((str(k), int(v)) for k, v in raw.items()))


def _languages_tuple(raw: object) -> tuple[tuple[str, str], ...] | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise TypeError(f"job_posting_facts.languages phải là object, nhận {type(raw).__name__}.")
    return tuple(sorted((str(k), str(v)) for k, v in raw.items()))


def stale_in_window(
    conn: Connection, day: date, window_days: int, classify_version: str, vocab_version: str, salary_version: str | None = None
) -> list[tuple[int, str, str]]:
    """`(posting_id, source, source_url)` của tin có quan sát trong cửa sổ kết thúc ở S mà dữ kiện mới nhất tới S
    không mang nhãn của `classify_version` (#283), không mang `vocab_version` của từ vựng hiện hành (#101) hoặc (khi
    `salary_version` được đưa) không mang phiên bản bộ giải lương hiện hành (#191); `NULL` là khác. Tin đã quan sát sau S không nằm ở đây."""
    t = job_posting_facts
    latest = (
        sa.select(t.c.posting_id, t.c.classify_version, t.c.vocab_version, t.c.salary_version)
        .where(t.c.snapshot_id <= day)
        .ext(distinct_on(t.c.posting_id))
        .order_by(t.c.posting_id, t.c.snapshot_id.desc())
        .subquery()
    )
    seen = (
        sa.select(job_observations.c.posting_id)
        .where(job_observations.c.snapshot_id <= day, job_observations.c.snapshot_id > day - timedelta(days=window_days))
        .distinct()
        .subquery()
    )
    later = sa.select(job_observations.c.posting_id).where(job_observations.c.snapshot_id > day)
    stale = [
        latest.c.classify_version.is_(None),
        latest.c.classify_version != classify_version,
        latest.c.vocab_version.is_(None),
        latest.c.vocab_version != vocab_version,
    ]
    if salary_version is not None:
        stale += [latest.c.salary_version.is_(None), latest.c.salary_version != salary_version]
    stmt = (
        sa.select(job_postings.c.id, job_postings.c.source, job_postings.c.source_url)
        .join(seen, seen.c.posting_id == job_postings.c.id)
        .join(latest, latest.c.posting_id == job_postings.c.id)
        .where(sa.or_(*stale))
        .where(job_postings.c.id.not_in(later))
        .order_by(job_postings.c.id)
    )
    return [(r[0], r[1], r[2]) for r in conn.execute(stmt)]


def observed_after(conn: Connection, day: date, posting_ids: Sequence[int]) -> set[int]:
    """Các tin đã có quan sát ở snapshot sau S."""
    if not posting_ids:
        return set()
    stmt = (
        sa.select(job_observations.c.posting_id)
        .where(job_observations.c.snapshot_id > day, job_observations.c.posting_id.in_(list(posting_ids)))
        .distinct()
    )
    return set(conn.execute(stmt).scalars())


def insert_facts(conn: Connection, day: date, rows: Sequence[tuple[int, FactVersion]]) -> int:
    """Thêm phiên bản dữ kiện tại S; trả về số hàng thật sự được thêm (trùng khóa thì bỏ qua)."""
    if not rows:
        return 0
    inserted = conn.execute(
        pg_insert(job_posting_facts).on_conflict_do_nothing().returning(job_posting_facts.c.posting_id),
        [
            {
                "posting_id": posting_id,
                "snapshot_id": day,
                "title": f.title,
                "company": f.company,
                "location_text": f.location_text,
                "experience_level": f.experience_level,
                "job_level": f.job_level,
                "years_min": f.years_min,
                "role": f.role,
                "branch": f.branch,
                "seniority": f.seniority,
                "skills": None if f.skills is None else dict(f.skills),
                "classify_version": f.classify_version,
                "city": f.city,
                "vocab_version": f.vocab_version,
                "work_model": f.work_model,
                "languages": None if f.languages is None else dict(f.languages),
                "salary_vnd_month": f.salary_vnd_month,
                "salary_version": f.salary_version,
            }
            for posting_id, f in rows
        ],
    )
    return len(inserted.all())


def insert_observations(conn: Connection, day: date, rows: Sequence[tuple[int, int]]) -> None:
    """Quan sát `(posting_id, pipeline_run_id)` của S. Trùng thì bỏ qua."""
    if not rows:
        return
    conn.execute(
        pg_insert(job_observations).on_conflict_do_nothing(),
        [{"posting_id": p, "snapshot_id": day, "pipeline_run_id": r} for p, r in rows],
    )


# ----------------------------------------------------------------------------- lifecycle


def runs_up_to(conn: Connection, day: date) -> list[tuple[str, date, bool]]:
    stmt = (
        sa.select(pipeline_runs.c.source, pipeline_runs.c.snapshot_id, pipeline_runs.c.success)
        .where(pipeline_runs.c.snapshot_id <= day)
        .order_by(pipeline_runs.c.snapshot_id, pipeline_runs.c.source)
    )
    return [(r.source, r.snapshot_id, r.success) for r in conn.execute(stmt)]


def observations_up_to(conn: Connection, day: date) -> list[tuple[int, str, date]]:
    """`(posting_id, source của lượt chạy, snapshot)` cho mọi quan sát tới S."""
    stmt = (
        sa.select(job_observations.c.posting_id, pipeline_runs.c.source, job_observations.c.snapshot_id)
        .join(pipeline_runs, pipeline_runs.c.id == job_observations.c.pipeline_run_id)
        .where(job_observations.c.snapshot_id <= day)
        .order_by(job_observations.c.snapshot_id, job_observations.c.posting_id)
    )
    return [(r.posting_id, r.source, r.snapshot_id) for r in conn.execute(stmt)]


def replace_lifecycle(conn: Connection, day: date, config_version: str, rows: Sequence[LifecycleValues]) -> None:
    """Ghi lại `stat_job_lifecycle` của S (bảng dẫn xuất, chỉ ghi khi S còn `open`)."""
    conn.execute(sa.delete(stat_job_lifecycle).where(stat_job_lifecycle.c.snapshot_id == day))
    if not rows:
        return
    conn.execute(
        sa.insert(stat_job_lifecycle),
        [
            {
                "snapshot_id": day,
                "posting_id": r.posting_id,
                "times_seen": r.times_seen,
                "first_seen": r.first_seen,
                "last_seen": r.last_seen,
                "repost_count": r.repost_count,
                "absent": r.absent,
                "in_window": r.in_window,
                "config_version": config_version,
            }
            for r in rows
        ],
    )


# ----------------------------------------------------------------------------- aggregate

ALL = "all"
"""Giá trị của `branch` và `seniority` trong `stat_cells` cho tới khi có nhánh và cấp bậc riêng."""


def lifecycle_postings(conn: Connection, day: date) -> list[tuple[int, str, date]]:
    """`(posting_id, source, last_seen)` của mọi tin có dòng vòng đời tại S, theo `posting_id`.

    Tin không có dòng vòng đời (chỉ thấy ở lượt chạy lỗi, AD-4) không nằm ở đây, nên không được đếm.
    """
    stmt = (
        sa.select(stat_job_lifecycle.c.posting_id, job_postings.c.source, stat_job_lifecycle.c.last_seen)
        .join(job_postings, job_postings.c.id == stat_job_lifecycle.c.posting_id)
        .where(stat_job_lifecycle.c.snapshot_id == day)
        .order_by(stat_job_lifecycle.c.posting_id)
    )
    return [(r.posting_id, r.source, r.last_seen) for r in conn.execute(stmt)]


def posting_urls(conn: Connection, posting_ids: Sequence[int]) -> dict[int, str]:
    """`source_url` của các tin. Tin không có thì vắng trong kết quả."""
    if not posting_ids:
        return {}
    stmt = sa.select(job_postings.c.id, job_postings.c.source_url).where(job_postings.c.id.in_(list(posting_ids)))
    return {row.id: row.source_url for row in conn.execute(stmt)}


def unaccounted_postings(conn: Connection, day: date) -> int:
    """Số tin thấy tại S ở lượt chạy thành công nhưng chưa có dòng vòng đời tại S với `last_seen = S`."""
    life = sa.exists().where(
        stat_job_lifecycle.c.snapshot_id == day,
        stat_job_lifecycle.c.posting_id == job_observations.c.posting_id,
        stat_job_lifecycle.c.last_seen == day,
    )
    stmt = (
        sa.select(sa.func.count())
        .select_from(job_observations)
        .join(pipeline_runs, pipeline_runs.c.id == job_observations.c.pipeline_run_id)
        .where(job_observations.c.snapshot_id == day, pipeline_runs.c.success.is_(True), ~life)
    )
    return conn.execute(stmt).scalar_one()


def has_city_shares(conn: Connection, day: date) -> bool:
    stmt = sa.select(sa.literal(1)).where(stat_city_shares.c.snapshot_id == day).limit(1)
    return conn.execute(stmt).first() is not None


def replace_stats(
    conn: Connection,
    day: date,
    config_version: str,
    cells: Sequence[CellRow],
    shares: Sequence[ShareRow],
    sources: Sequence[str],
    skill_rates: Sequence[SkillRateRow],
    *,
    theta_version: str,
    language_shares: Sequence[LanguageShareRow] = (),
    skill_pairs: Sequence[SkillPairRow] = (),
    posting_distributions: Sequence[PostingDistributionRow] = (),
) -> None:
    """Ghi lại `stat_cells`, `stat_city_shares`, `stat_sources`, `stat_skill_rates`, `stat_language_shares`, `stat_skill_pairs` và `stat_posting_distributions` của S (bảng dẫn
    xuất, chỉ ghi khi S còn `open`). `stat_skill_rates` có khóa ngoại tới `stat_cells`: xóa trước, ghi sau.
    `stat_language_shares` (#177) thuộc cùng transaction; hàng có `n_scanned` vượt `n` của ô entry cùng vai trò bị từ chối.
    `stat_skill_pairs` (#185) cũng cùng transaction, cùng kiểm `n_scanned` so với `n` của ô entry.
    `stat_posting_distributions` (#125) có khóa ngoại tới `stat_cells` như `stat_skill_rates`; tổng mỗi thước của một ô không được
    vượt `n` của ô, và tổng `skill_count` phải bằng `n_scanned` của tỷ lệ kỹ năng cùng ô (API kiểm lại khi đọc).

    `theta_version` (#102) là phiên bản θ của lần tính này, ghi vào `snapshots.theta_version`: API nhóm kỹ năng của S
    bằng θ đó, không bằng θ hiện hành.

    Raises:
        ValueError: một hàng tỷ lệ có `n_scanned` lớn hơn `n` của ô (hoặc không có ô); mẫu không thể lớn hơn dân số.
            Hoặc S không tồn tại hay không còn `open` (câu UPDATE `theta_version` không khớp đúng một hàng).
    """
    cell_n = {(c.role, c.seniority, c.years, c.scope): c.n for c in cells}
    for r in skill_rates:
        n = cell_n.get((r.role, r.seniority, r.years, r.scope))
        if n is None or r.n_scanned > n:
            raise ValueError(
                f"Tỷ lệ kỹ năng của ô ({r.role}, {r.seniority}): n_scanned {r.n_scanned} vượt n của ô ({n})."
            )
    entry_n = {c.role: c.n for c in cells if c.scope == "vn" and c.years == "any" and c.seniority == "entry"}
    for row in language_shares:
        n = entry_n.get(row.role)
        if n is None or row.n_scanned > n:
            raise ValueError(
                f"Tỷ trọng ngoại ngữ của vai trò {row.role}: n_scanned {row.n_scanned} vượt n của ô entry ({n})."
            )
    for pair in skill_pairs:
        n = entry_n.get(pair.role)
        if n is None or pair.n_scanned > n:
            raise ValueError(f"Cặp kỹ năng của vai trò {pair.role}: n_scanned {pair.n_scanned} vượt n của ô entry ({n}).")
    totals: dict[tuple[str, str, str, str, str], int] = {}
    for d in posting_distributions:
        key = (d.role, d.seniority, d.years, d.scope, d.measure)
        totals[key] = totals.get(key, 0) + d.n
    scanned = {(r.role, r.seniority, r.years, r.scope): r.n_scanned for r in skill_rates}
    for (role, seniority, years, scope, measure), total in totals.items():
        n = cell_n.get((role, seniority, years, scope))
        if n is None or total > n:
            raise ValueError(f"Phân bố {measure} của ô ({role}, {seniority}): {total} cụm vượt n của ô ({n}).")
        if measure == SKILL_COUNT and total != scanned.get((role, seniority, years, scope), total):
            raise ValueError(
                f"Phân bố số kỹ năng của ô ({role}, {seniority}) có {total} cụm, nhưng tỷ lệ kỹ năng ghi n_scanned "
                f"{scanned[(role, seniority, years, scope)]}."
            )
    updated = conn.execute(
        sa.update(snapshots)
        .where(snapshots.c.snapshot_id == day, snapshots.c.status == "open")
        .values(theta_version=theta_version)
    )
    if updated.rowcount != 1:
        raise ValueError(f"Snapshot {day.isoformat()} không có hoặc không còn open; không ghi bảng dẫn xuất và phiên bản θ.")
    conn.execute(sa.delete(stat_skill_rates).where(stat_skill_rates.c.snapshot_id == day))
    conn.execute(sa.delete(stat_posting_distributions).where(stat_posting_distributions.c.snapshot_id == day))
    conn.execute(sa.delete(stat_language_shares).where(stat_language_shares.c.snapshot_id == day))
    conn.execute(sa.delete(stat_skill_pairs).where(stat_skill_pairs.c.snapshot_id == day))
    conn.execute(sa.delete(stat_cells).where(stat_cells.c.snapshot_id == day))
    conn.execute(sa.delete(stat_city_shares).where(stat_city_shares.c.snapshot_id == day))
    conn.execute(sa.delete(stat_sources).where(stat_sources.c.snapshot_id == day))
    if sources:
        conn.execute(sa.insert(stat_sources), [{"snapshot_id": day, "source": source} for source in sources])
    if cells:
        conn.execute(
            sa.insert(stat_cells),
            [
                {
                    "snapshot_id": day,
                    "role": c.role,
                    "branch": ALL,
                    "seniority": c.seniority,
                    "years": c.years,
                    "scope": c.scope,
                    "n": c.n,
                    "seniority_mix": c.seniority_mix,
                    "years_unstated": c.years_unstated,
                    "config_version": config_version,
                    "remote_n": c.remote_n,
                    "hybrid_n": c.hybrid_n,
                    "onsite_n": c.onsite_n,
                    "unstated_n": c.unstated_n,
                }
                for c in cells
            ],
        )
    if language_shares:
        conn.execute(
            sa.insert(stat_language_shares),
            [
                {
                    "snapshot_id": day,
                    "role": r.role,
                    "language": r.language,
                    "n_required": r.n_required,
                    "n_plus": r.n_plus,
                    "n_scanned": r.n_scanned,
                    "config_version": config_version,
                }
                for r in language_shares
            ],
        )
    if skill_pairs:
        conn.execute(
            sa.insert(stat_skill_pairs),
            [
                {
                    "snapshot_id": day,
                    "role": r.role,
                    "skill_a": r.skill_a,
                    "skill_b": r.skill_b,
                    "n_both": r.n_both,
                    "n_scanned": r.n_scanned,
                    "vocab_version": r.vocab_version,
                }
                for r in skill_pairs
            ],
        )
    if skill_rates:
        conn.execute(
            sa.insert(stat_skill_rates),
            [
                {
                    "snapshot_id": day,
                    "role": r.role,
                    "branch": ALL,
                    "seniority": r.seniority,
                    "years": r.years,
                    "scope": r.scope,
                    "skill": r.skill,
                    "n_with": r.n_with,
                    "n_scanned": r.n_scanned,
                    "rate": r.rate,
                    "vocab_version": r.vocab_version,
                }
                for r in skill_rates
            ],
        )
    if posting_distributions:
        conn.execute(
            sa.insert(stat_posting_distributions),
            [
                {
                    "snapshot_id": day,
                    "role": d.role,
                    "branch": ALL,
                    "seniority": d.seniority,
                    "years": d.years,
                    "scope": d.scope,
                    "measure": d.measure,
                    "value": d.value,
                    "n": d.n,
                }
                for d in posting_distributions
            ],
        )
    if shares:
        conn.execute(
            sa.insert(stat_city_shares),
            [
                {
                    "snapshot_id": day,
                    "role": r.role,
                    "seniority": r.seniority,
                    "years": r.years,
                    "city": r.city,
                    "share": r.share,
                }
                for r in shares
            ],
        )


# ----------------------------------------------------------------------------- publish


def runs_at(conn: Connection, day: date) -> dict[str, bool]:
    """`{source: success}` của các lượt chạy ghi cho đúng S."""
    stmt = sa.select(pipeline_runs.c.source, pipeline_runs.c.success).where(pipeline_runs.c.snapshot_id == day)
    return {r.source: r.success for r in conn.execute(stmt)}


def close_snapshot(conn: Connection, day: date, status: str, sources_failed: Sequence[str]) -> None:
    """Chốt S thành `published` hoặc `partial`, kèm các nguồn lỗi. Chỉ gọi khi S đang `open` và đã khóa."""
    conn.execute(
        sa.update(snapshots)
        .where(snapshots.c.snapshot_id == day)
        .values(status=status, sources_failed=list(sources_failed), closed_at=sa.func.now())
    )
