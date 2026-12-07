"""CLI `haido` (Story 1.4, #93): `haido ingest|lifecycle|aggregate|publish --snapshot YYYY-MM-DD`.

Mỗi lệnh là một bước ở `haido_core/steps/`, chạy tay hoặc từ lịch; không phụ thuộc Dagster.
Thứ tự: `ingest → lifecycle → aggregate → publish`. Nếu `ingest` chạy lại cho S thì chạy lại
`lifecycle` trước `aggregate`.
Mã thoát 0 là thành công, 1 là lỗi đã biết (thông báo tiếng Việt ở stderr, không in URL hay
mật khẩu), 2 là cú pháp lệnh sai.

    HAIDO_SCRAPER_DATABASE_URL   nguồn: bảng của scraper, đọc chỉ-đọc
    HAIDO_DATABASE_URL           đích: schema haido (host ngoài localhost cần HAIDO_ALLOW_REMOTE_WRITE=1)
"""

import argparse
import sys
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from haido_core.config import ConfigError, load_rules
from haido_core.db.engine import (
    DatabaseConfigError,
    make_source_engine,
    make_write_engine,
)
from haido_core.db.scraper_source import ScraperPostgresReader
from haido_core.domain.lifecycle import snapshot_id_at
from haido_core.steps.aggregate import aggregate_snapshot
from haido_core.steps.common import StepError, parse_snapshot_id
from haido_core.steps.ingest import ingest_snapshot
from haido_core.steps.lifecycle import lifecycle_snapshot
from haido_core.steps.publish import publish_snapshot
from haido_core.steps.removal import mark_responded, record_removal
from haido_core.steps.seed_backfill import import_seed_backfill


def _now() -> datetime:
    return datetime.now(UTC)


def _run_ingest(snapshot_id: str) -> str:
    rules = load_rules()
    target = source = None
    try:
        target = make_write_engine()
        source = make_source_engine()
        result = ingest_snapshot(snapshot_id, reader=ScraperPostgresReader(source), engine=target, rules=rules)
    finally:
        if source is not None:
            source.dispose()
        if target is not None:
            target.dispose()
    return (
        f"Đã ingest snapshot {result.snapshot_id.isoformat()} (open): {result.runs} lượt chạy, "
        f"{result.postings} tin, {result.observations} quan sát, {result.facts_added} dữ kiện mới."
    )


def _run_lifecycle(snapshot_id: str) -> str:
    rules = load_rules()
    target = make_write_engine()
    try:
        result = lifecycle_snapshot(snapshot_id, engine=target, rules=rules)
    finally:
        target.dispose()
    return (
        f"Đã tính vòng đời snapshot {result.snapshot_id.isoformat()}: {result.rows} tin "
        f"(config_version {result.config_version})."
    )


def _run_aggregate(snapshot_id: str) -> str:
    rules = load_rules()
    target = make_write_engine()
    try:
        result = aggregate_snapshot(snapshot_id, engine=target, rules=rules)
    finally:
        target.dispose()
    return (
        f"Đã tổng hợp snapshot {result.snapshot_id.isoformat()}: {result.cells} ô, {result.shares} tỷ trọng "
        f"thành phố, {result.skill_rates} tỷ lệ kỹ năng (config_version {result.config_version})."
    )


def _run_publish(snapshot_id: str) -> str:
    rules = load_rules()
    target = make_write_engine()
    try:
        result = publish_snapshot(snapshot_id, engine=target, rules=rules)
    finally:
        target.dispose()
    failed = f"; nguồn lỗi: {', '.join(result.sources_failed)}" if result.sources_failed else ""
    return f"Đã chốt snapshot {result.snapshot_id.isoformat()} ({result.status}){failed}."


COMMANDS: dict[str, Callable[[str], str]] = {
    "ingest": _run_ingest,
    "lifecycle": _run_lifecycle,
    "aggregate": _run_aggregate,
    "publish": _run_publish,
}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="haido", description="Các bước chạy tay của Hải Đồ IT.")
    sub = parser.add_subparsers(dest="command", required=True)
    helps = {
        "ingest": "Mở snapshot S rồi chép lượt chạy, quan sát, dữ kiện tin của S từ bảng scraper (chỉ thêm).",
        "lifecycle": "Tính vòng đời tin tới S và ghi stat_job_lifecycle.",
        "aggregate": "Tính ô thống kê và tỷ trọng thành phố của S, ghi stat_cells và stat_city_shares.",
        "publish": "Chốt S thành published (mọi nguồn tự động chạy thành công) hoặc partial.",
    }
    for name, text in helps.items():
        cmd = sub.add_parser(name, help=text, description=text)
        cmd.add_argument(
            "--snapshot",
            metavar="YYYY-MM-DD",
            help="Ngày snapshot theo Asia/Ho_Chi_Minh (mặc định: hôm nay).",
        )
    received = sub.add_parser("record-removal", help="Ghi URL tin được yêu cầu gỡ.")
    received.add_argument("--source", required=True)
    received.add_argument("--url", required=True)
    received.add_argument("--received-at", required=True, help="ISO 8601 kèm múi giờ")
    replied = sub.add_parser("reply-removal", help="Ghi lúc nhóm đã phản hồi email.")
    replied.add_argument("--id", type=int, required=True)
    replied.add_argument("--responded-at", required=True, help="ISO 8601 kèm múi giờ")
    seed = sub.add_parser("import-seed", help="Nạp một corpus lịch sử tách riêng.")
    seed.add_argument("--input", required=True, type=Path)
    seed.add_argument("--snapshot", required=True, type=date.fromisoformat)
    seed.add_argument("--default-provenance", choices=("raw", "rewritten_en"), required=True)
    return parser


def _import_seed(args: argparse.Namespace) -> str:
    target = make_write_engine()
    try:
        result = import_seed_backfill(target, args.input, args.snapshot, args.default_provenance)
    except OSError as exc:
        raise StepError("Không đọc được tệp corpus seed.") from exc
    except ValueError as exc:
        raise StepError(str(exc)) from exc
    finally:
        target.dispose()
    action = "Đã nạp" if result.created else "Đã có"
    return f"{action} {result.rows} tin seed; sha256={result.sha256}."


def _log_removal(args: argparse.Namespace) -> str:
    target = make_write_engine()
    try:
        with target.begin() as conn:
            if args.command == "record-removal":
                request_id = record_removal(conn, args.source, args.url, datetime.fromisoformat(args.received_at))
                return f"Đã ghi yêu cầu gỡ {request_id}."
            result = mark_responded(conn, args.id, datetime.fromisoformat(args.responded_at))
            return "Đã ghi phản hồi trong 48 giờ." if result.on_time else "Đã ghi phản hồi sau 48 giờ."
    finally:
        target.dispose()


def _utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass


def main(argv: Sequence[str] | None = None) -> int:
    _utf8_output()
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "import-seed":
            print(_import_seed(args))
            return 0
        if args.command in {"record-removal", "reply-removal"}:
            try:
                print(_log_removal(args))
            except ValueError as exc:
                raise StepError("Không ghi được yêu cầu. Kiểm tra mã nguồn, URL, mã yêu cầu và thời điểm có múi giờ.") from exc
            return 0
        snapshot_id = args.snapshot if args.snapshot is not None else snapshot_id_at(_now())
        parse_snapshot_id(snapshot_id)
        print(COMMANDS[args.command](snapshot_id))
    except (StepError, DatabaseConfigError, ConfigError) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    except SQLAlchemyError as exc:
        # Không in nội dung lỗi của driver: có thể chứa host hoặc tham số kết nối.
        print(
            f"Lỗi cơ sở dữ liệu ({type(exc).__name__}): không hoàn tất, các hàng của lần chạy này đã được hoàn tác.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
