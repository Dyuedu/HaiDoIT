"""Bước `aggregate`: tỷ trọng thành phố của snapshot S, ghi `stat_cells`, `stat_city_shares` và `stat_sources` (#93).

Thứ tự các bước là `ingest → lifecycle → aggregate → publish`. Bước này đọc dữ kiện tại S
(`facts_at`) và dòng vòng đời tại S, phân loại từng tin bằng `RuleClassifier`, đổi nhãn tiếng
Việt sang mã snake_case theo bảng ở `config/rules.toml`, rồi giao cho `aggregate_city_shares`
đếm. Hai tin cùng công ty và chức danh đã chuẩn hóa là một cụm (#100): nhãn lấy từ tin đại diện,
`last_seen` là ngày thấy gần nhất của các thành viên. Nhãn chưa có trong bảng thì dừng, không đoán mã.

Tin của nguồn trong `sources.excluded` (linkedin, #263) bị bỏ ngay từ đầu: không phân loại, không vào ô nào,
không làm nguồn nào được liệt kê. `stat_job_lifecycle` vẫn có dòng của các tin này (không phải số công khai,
API không đọc).

Mỗi vai trò có thêm ô và tỷ trọng thành phố cho từng cấp bậc lọc được của bản đồ (#163): `all`, nhóm `entry` và từng
cấp, theo `level_options` và `level_groups` trong `config/rules.toml`. Cột `seniority` của hai bảng là mã cấp lọc.

Ngoài ra mỗi (vai trò, cấp lọc) có bộ ô và tỷ trọng cho từng mốc số năm kinh nghiệm (#280): `any` và từng mốc của
`years_options`; số năm của cụm lấy từ tin đại diện như nhãn. Cột `years` của hai bảng là mã số năm, và
`stat_cells.years_unstated` là số cụm không ghi số năm.

Từ #283 vai trò và cấp lấy từ nhãn đã lưu ở `job_posting_facts` khi `classify_version` khớp luật hiện tại (gán ở
bước `ingest`, lúc văn bản JD còn trong bộ nhớ). Dữ kiện không có nhãn của luật hiện tại thì phân loại ngay từ trường
đóng (chức danh, chữ cấp, địa điểm), không đọc JD. Thành phố vẫn phân loại từ chữ địa điểm. Nhãn mới chưa có mã
hiển thị được báo cáo như nhãn cũ theo `report_as` của `config/classify.toml` (#284 bỏ bảng này).

`stat_sources` là các nguồn có ít nhất một tin được đếm trong cửa sổ của S (#259, DEC-12), không phải
các nguồn có lượt chạy ở S. API đọc danh sách này theo khóa.

Tin không có dòng vòng đời tại S (chỉ thấy ở lượt chạy lỗi, AD-4) không được đếm. Nếu `ingest`
chạy lại cho S thì phải chạy lại `lifecycle` trước khi `aggregate`.

Tỷ lệ kỹ năng (#101): mỗi ô toàn quốc, số năm `any` của `stat_cells` có một hàng cho mọi mã trong từ vựng ở
`stat_skill_rates`, đếm trên đúng các cụm đã được đếm vào `n`. Kỹ năng của cụm là HỢP kỹ năng của mọi thành viên thấy trong cửa sổ (nhãn vẫn
của tin đại diện); mẫu số `n_scanned` chỉ gồm cụm có ít nhất một thành viên đã quét (`skills` khác NULL). Mọi dữ kiện
đã quét của các cụm được đếm phải cùng một `vocab_version` và trùng từ vựng hiện hành, nếu không bước dừng và yêu cầu
chạy lại `ingest` (khác nhãn luật: nhãn cũ thì phân loại lại ngay, còn kỹ năng cần văn bản JD nên không làm lại ở đây).
Hàng được đóng dấu bằng phiên bản đó. Nhóm theo θ không lưu.

Tỷ trọng ngoại ngữ (#177, US-A6 #115): mỗi vai trò có một hàng cho mỗi ngôn ngữ ở `stat_language_shares`, cho ô entry toàn quốc, số năm `any`,
đếm trên đúng các cụm đã được đếm vào `n` của ô đó. Mẫu số `n_scanned` chỉ gồm cụm có ít nhất một thành viên (thấy trong cửa sổ) có
`languages` khác NULL và cùng `classify_version` với luật hiện hành; xem `domain/language_shares.py`.

Cặp kỹ năng (#185, US-A8 #117): mỗi vai trò đủ mẫu có các hàng thưa (`n_both >= 1`) ở `stat_skill_pairs`, cùng ô entry toàn quốc, cùng quy tắc hợp và mẫu số
`n_scanned` với `stat_skill_rates`; vai trò có `n_scanned` dưới `min_sample` không có hàng; xem `domain/skill_pairs.py`.

Phân bố cho so sánh của tin dán (#125, #240, #241): mỗi ô toàn quốc, số năm `any` có các hàng thưa (giá trị → số cụm) ở
`stat_posting_distributions` cho số năm và số kỹ năng, cùng dân số, cùng quy tắc hợp và cùng mẫu số `n_scanned` với `stat_skill_rates`;
xem `domain/posting_distributions.py`. Lương chưa có hàng: `job_posting_facts` chưa lưu lương của tin.

Mọi hàng của S ghi trong một transaction. Chạy lại cho S đang `open` ra cùng hàng; S đã
`published` hoặc `partial` thì từ chối và không ghi gì.
"""

from dataclasses import dataclass, replace
from datetime import date

from sqlalchemy import Engine

from haido_core.config import RulesConfig, load_classify_config
from haido_core.db import snapshot_store
from haido_core.domain.aggregate import aggregate_city_shares, sources_in_window
from haido_core.domain.classify import (
    ClassifyConfig,
    RuleClassifier,
    counts_in_aggregate,
)
from haido_core.domain.cluster import ClusterMember, collapse_clusters
from haido_core.domain.language_shares import aggregate_language_shares
from haido_core.domain.languages import ABSENT, LANGUAGES, PLUS, REQUIRED
from haido_core.domain.population import CountedPosting, window_start
from haido_core.domain.posting_distributions import aggregate_posting_distributions
from haido_core.domain.registry import UNSTATED_WORK, Classification, PostingFacts
from haido_core.domain.skill_pairs import aggregate_skill_pairs
from haido_core.domain.skill_rates import aggregate_skill_rates
from haido_core.steps.common import SnapshotClosedError, StepError, parse_snapshot_id
from haido_core.steps.removal import applicable_removals, lock_removals, note_applied
from haido_core.vocab.skills import load_seed_skills, seed_version


@dataclass(frozen=True, slots=True)
class AggregateResult:
    snapshot_id: date
    cells: int
    shares: int
    skill_rates: int
    sources: tuple[str, ...]
    config_version: str
    language_shares: int = 0
    skill_pairs: int = 0
    posting_distributions: int = 0


def _code(table: dict[str, str], kind: str, name: str, label: str) -> str:
    code = table.get(label)
    if code is None:
        raise StepError(
            f"Nhãn {kind} {label!r} chưa có trong bảng labels.{name} của config/rules.toml; "
            "thêm vào bảng rồi chạy lại, bước này không đoán mã."
        )
    return code


def _stored_or_fresh(
    fact: snapshot_store.FactVersion, fresh: Classification, cfg: ClassifyConfig
) -> Classification:
    """Nhãn đã lưu ở ingest nếu cùng phiên bản luật; không thì nhãn vừa phân loại từ trường đóng. Thành phố luôn mới.

    Kiểu làm việc (#164) luôn là `work_model` đã lưu, bất kể phiên bản; NULL là `unstated`. Kho không có văn bản JD
    nên bước này không bao giờ tính lại kiểu làm việc (tính lại từ chức danh và địa điểm sẽ làm mất kết quả đã đọc từ JD).
    """
    work_model = fact.work_model or UNSTATED_WORK
    if fact.classify_version != cfg.version or fact.role is None or fact.seniority is None:
        return replace(fresh, work_model=work_model)
    return Classification(
        role=fact.role, branch=fact.branch, seniority=fact.seniority, city=fact.city or fresh.city,
        work_model=work_model,
    )


def _merge_languages(members: list[dict[str, str]]) -> tuple[tuple[str, str], ...] | None:
    """Ngoại ngữ của cụm (#176): `None` khi không thành viên nào đã quét; không thì mỗi ngôn ngữ lấy mức cao nhất của các thành
    viên đã quét, vì `required` thắng `plus` thắng `absent`. Bước đếm vẫn gộp lại theo ô, nên đây chỉ là bản tóm tắt của cụm."""
    if not members:
        return None
    rank = {ABSENT: 0, PLUS: 1, REQUIRED: 2}
    return tuple(
        (code, max((m.get(code, ABSENT) for m in members), key=rank.__getitem__)) for code in LANGUAGES
    )


def aggregate_snapshot(
    snapshot_id: str, *, engine: Engine, rules: RulesConfig, classify: ClassifyConfig | None = None
) -> AggregateResult:
    day = parse_snapshot_id(snapshot_id)
    try:
        rules.theta(rules.theta_version)
    except KeyError:
        raise StepError(
            f"θ hiện hành {rules.theta_version!r} không có trong sổ đăng ký θ (config/theta.toml); "
            "snapshot ghi phiên bản đó sẽ không đọc lại được."
        ) from None
    cfg = classify or load_classify_config()
    classifier = RuleClassifier(cfg)
    with engine.begin() as conn:
        lock_removals(conn)
        status = snapshot_store.lock_status(conn, day)
        if status is None:
            raise StepError(f"Snapshot {day.isoformat()} chưa mở; chạy `haido ingest` trước.")
        if status != "open":
            raise SnapshotClosedError(
                f"Snapshot {day.isoformat()} đã chốt (trạng thái {status}); không ghi thêm. "
                "Tính lại phải sinh snapshot mới."
            )
        missing = snapshot_store.unaccounted_postings(conn, day)
        if missing:
            raise StepError(
                f"Snapshot {day.isoformat()} có {missing} tin thấy ở lượt chạy thành công nhưng chưa có dòng "
                "vòng đời mới; chạy lại `haido lifecycle` trước."
            )
        excluded = set(rules.excluded_sources)
        lives = [row for row in snapshot_store.lifecycle_postings(conn, day) if row[1].strip().lower() not in excluded]
        facts = snapshot_store.facts_at(conn, day)
        urls = snapshot_store.posting_urls(conn, [posting_id for posting_id, _, _ in lives])
        through, removed = applicable_removals(conn, day)
        lives = [row for row in lives if (row[1], urls.get(row[0], "")) not in removed]
        empty = snapshot_store.FactVersion(None, None, None, None, None)
        members: list[ClusterMember] = []
        last_seen: dict[str, date] = {}
        for posting_id, source, seen in lives:
            fact = facts.get(posting_id, empty)
            member_id = str(posting_id)
            members.append(
                ClusterMember(
                    member_id,
                    source,
                    urls.get(posting_id, ""),
                    fact.company,
                    fact.title,
                    fact.location_text,
                    fact.experience_level,
                    fact.job_level,
                )
            )
            last_seen[member_id] = seen
        by_id = {member.posting_id: member for member in members}
        clusters = collapse_clusters(members, source_rank=rules.source_priority)
        rep_inputs = []
        rep_years: list[float | None] = []
        rep_facts = []
        for cluster in clusters:
            rep = by_id[cluster.representative_id]
            fact = facts.get(int(rep.posting_id), empty)
            level_text = " ".join(part for part in (fact.job_level, fact.experience_level) if part)
            rep_inputs.append(PostingFacts(fact.title or "", rep.source, None, level_text or None, fact.location_text,
                                           years_min=fact.years_min))
            rep_years.append(fact.years_min)
            rep_facts.append(fact)
        fresh = classifier.classify(rep_inputs)
        assert isinstance(fresh, tuple)
        results = tuple(_stored_or_fresh(f, r, cfg) for f, r in zip(rep_facts, fresh, strict=True))
        counted = []
        scanned_versions: set[str | None] = set()
        first_day = window_start(day, rules.window_days)
        source_rows: list[tuple[str, date]] = []
        for cluster, result, years_min in zip(clusters, results, rep_years, strict=True):
            if not counts_in_aggregate(result):
                continue
            member_skills = []
            member_languages: list[dict[str, str]] = []
            member_salaries: list[int] = []
            for member_id in cluster.member_ids:
                if last_seen[member_id] < first_day:
                    continue  # chưa thấy trong cửa sổ: ingest không quét lại, nên cũng không góp kỹ năng
                member_fact = facts.get(int(member_id), empty)
                if member_fact.skills is not None:
                    member_skills.append(frozenset(code for code, mentions in member_fact.skills if mentions > 0))
                    scanned_versions.add(member_fact.vocab_version)
                if member_fact.salary_vnd_month is not None:
                    member_salaries.append(member_fact.salary_vnd_month)  # #191: lương đã giải ở ingest; NULL là không ghi hoặc chưa giải
                if member_fact.languages is not None and member_fact.classify_version == cfg.version:
                    # ngoại ngữ của luật khác phiên bản không vào mẫu số (#176): kho không có JD để quét lại ở đây
                    member_languages.append(dict(member_fact.languages))
            counted.append(
                CountedPosting(
                    cluster_id=cluster.cluster_id,
                    last_seen=max(last_seen[member_id] for member_id in cluster.member_ids),
                    role=_code(rules.role_codes, "vai trò", "role", cfg.report_as.get(result.role, result.role)),
                    city=_code(rules.city_codes, "thành phố", "city", result.city),
                    seniority=_code(rules.level_codes, "cấp bậc", "level", result.seniority),
                    years_min=years_min,
                    work_model=result.work_model,
                    skills=frozenset().union(*member_skills) if member_skills else None,
                    languages=_merge_languages(member_languages),
                    salaries=tuple(sorted(member_salaries)),
                )
            )
            for member_id in cluster.member_ids:
                source_rows.append((by_id[member_id].source, last_seen[member_id]))
        try:
            aggregate = aggregate_city_shares(
                day,
                counted,
                roles=rules.roles,
                cities=tuple(rules.city_codes.values()),
                levels=tuple(rules.level_codes.values()),
                window_days=rules.window_days,
                level_options=rules.level_options,
                level_groups=rules.level_groups,
                years_options=rules.years_options,
                always_cities=rules.always_cities,
            )
        except ValueError as exc:
            raise StepError(f"Không tổng hợp được snapshot {day.isoformat()}: {exc}") from exc
        current_vocab = seed_version()
        if scanned_versions - {current_vocab}:
            found = ", ".join(sorted(map(str, scanned_versions)))
            raise StepError(
                f"Dữ kiện đã quét kỹ năng bằng từ vựng khác phiên bản hiện hành {current_vocab} (có: {found}; None là "
                "dữ kiện cũ chưa ghi phiên bản). Chạy lại `haido ingest` để quét lại rồi `haido lifecycle` và `aggregate`."
            )
        try:
            skill_rates = aggregate_skill_rates(
                day,
                counted,
                aggregate.cells,
                skills=tuple(skill.code for skill in load_seed_skills()),
                window_days=rules.window_days,
                level_groups=rules.level_groups,
                vocab_version=current_vocab,
            )
        except ValueError as exc:
            raise StepError(f"Không tính được tỷ lệ kỹ năng của snapshot {day.isoformat()}: {exc}") from exc
        try:
            language_shares = aggregate_language_shares(
                day,
                counted,
                aggregate.cells,
                languages=LANGUAGES,
                window_days=rules.window_days,
                level_groups=rules.level_groups,
            )
        except ValueError as exc:
            raise StepError(f"Không tính được tỷ trọng ngoại ngữ của snapshot {day.isoformat()}: {exc}") from exc
        try:
            skill_pairs = aggregate_skill_pairs(
                day,
                counted,
                aggregate.cells,
                skills=tuple(skill.code for skill in load_seed_skills()),
                window_days=rules.window_days,
                level_groups=rules.level_groups,
                min_sample=rules.min_sample,
                vocab_version=current_vocab,
            )
        except ValueError as exc:
            raise StepError(f"Không tính được cặp kỹ năng của snapshot {day.isoformat()}: {exc}") from exc
        try:
            posting_distributions = aggregate_posting_distributions(
                day,
                counted,
                aggregate.cells,
                skills=tuple(skill.code for skill in load_seed_skills()),
                window_days=rules.window_days,
                level_groups=rules.level_groups,
            )
        except ValueError as exc:
            raise StepError(f"Không tính được phân bố của ô cho snapshot {day.isoformat()}: {exc}") from exc
        sources = sources_in_window(day, source_rows, window_days=rules.window_days)
        snapshot_store.replace_stats(
            conn,
            day,
            rules.config_version,
            aggregate.cells,
            aggregate.shares,
            sources,
            skill_rates,
            theta_version=rules.theta_version,
            language_shares=language_shares,
            skill_pairs=skill_pairs,
            posting_distributions=posting_distributions,
        )
        note_applied(conn, day, through)
    return AggregateResult(
        day, len(aggregate.cells), len(aggregate.shares), len(skill_rates), sources, rules.config_version,
        len(language_shares),
        len(skill_pairs),
        len(posting_distributions),
    )
