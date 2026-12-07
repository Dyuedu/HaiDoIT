"""Dump PostgreSQL vào bucket S3 ngoài VPS, giữ 14 bản đã ghi theo ngày."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

KEEP = 14
_PREFIX = "haidoit/"
_TZ = ZoneInfo("Asia/Ho_Chi_Minh")


class BackupError(RuntimeError):
    """Lỗi vận hành đã lọc thông tin kết nối."""


def _command(args: list[str], *, env: dict[str, str] | None = None, missing: bool = False) -> str | None:
    result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=600, check=False)
    if result.returncode:
        if missing and ("(404)" in result.stderr or "Not Found" in result.stderr):
            return None
        raise BackupError(f"{args[0]} thất bại (mã thoát {result.returncode}).")
    return result.stdout


class S3Backup:
    def __init__(self, bucket: str) -> None:
        self.bucket = bucket

    def _s3(self, operation: str, *args: str, missing: bool = False) -> str | None:
        return _command(
            ["aws", "s3api", operation, "--bucket", self.bucket, "--no-cli-pager", *args],
            missing=missing,
        )

    def list_keys(self, prefix: str) -> list[str]:
        result = json.loads(self._s3("list-objects-v2", "--prefix", prefix, "--output", "json") or "{}")
        return [item["Key"] for item in result.get("Contents", [])]

    def head(self, key: str) -> dict | None:
        result = self._s3("head-object", "--key", key, "--output", "json", missing=True)
        return json.loads(result) if result else None

    def upload(self, key: str, path: Path, checksum: str) -> None:
        self._s3(
            "put-object", "--key", key, "--body", str(path), "--server-side-encryption", "AES256",
            "--metadata", f"sha256={checksum}",
        )

    def download(self, key: str, path: Path) -> None:
        self._s3("get-object", "--key", key, str(path))

    def delete(self, key: str) -> None:
        self._s3("delete-object", "--key", key)


def _db_env() -> dict[str, str]:
    dsn = os.environ.get("HAIDO_BACKUP_DATABASE_URL", "")
    if not dsn.startswith(("postgresql://", "postgresql+psycopg://", "postgres://")):
        raise BackupError("Cần HAIDO_BACKUP_DATABASE_URL kiểu URL PostgreSQL.")
    return {**os.environ, "PGDATABASE": dsn.replace("postgresql+psycopg://", "postgresql://", 1)}


def _dump(path: Path, category: str) -> None:
    args = ["pg_dump", "--format=custom", "--file", str(path)]
    if category == "warehouse":
        args.extend(["--schema=haido", "--exclude-table=haido.eval_*"])
    else:
        args.append("--table=haido.eval_*")
    _command(args, env=_db_env())
    _command(["pg_restore", "--list", str(path)])


def _digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _verified_head(head: dict | None) -> bool:
    return bool(head and head.get("ContentLength", 0) > 0 and head.get("Metadata", {}).get("sha256"))


def _snapshot_keys(keys: list[str], prefix: str) -> list[str]:
    matching = []
    for key in keys:
        if not key.startswith(prefix):
            continue
        name = key.removeprefix(prefix)
        try:
            day = date.fromisoformat(name.removesuffix(".dump"))
        except ValueError:
            continue
        if name == day.isoformat() + ".dump":
            matching.append(key)
    return sorted(matching, reverse=True)


def _eval_used(day: date) -> bool:
    query = (
        "SELECT EXISTS (SELECT 1 FROM haido.eval_sessions "
        "WHERE (started_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::date = DATE '"
        + day.isoformat()
        + "' OR (completed_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::date = DATE '"
        + day.isoformat()
        + "' UNION ALL SELECT 1 FROM haido.eval_events "
        "WHERE (created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::date = DATE '"
        + day.isoformat()
        + "')"
    )
    result = _command(["psql", "-XAt", "-v", "ON_ERROR_STOP=1", "-c", query], env=_db_env())
    return (result or "").strip() == "t"


def run_backup(ops: S3Backup, category: str, day: date, *, temp_dir: Path | None = None) -> str | None:
    if category == "eval" and not _eval_used(day):
        return None
    prefix = f"{_PREFIX}{category}/"
    key = f"{prefix}{day.isoformat()}.dump"
    with TemporaryDirectory(prefix="haido-pg-", dir=temp_dir) as scratch:
        target = Path(scratch) / "database.dump"
        _dump(target, category)
        checksum = _digest(target)
        ops.upload(key, target, checksum)
        head = ops.head(key)
        if (not _verified_head(head) or head is None or head["Metadata"]["sha256"] != checksum
                or head["ContentLength"] != target.stat().st_size):
            raise BackupError("Không xác minh được checksum và kích thước dump trên S3.")
    ordered = _snapshot_keys(ops.list_keys(prefix), prefix)
    verified = [item for item in ordered if _verified_head(ops.head(item))]
    for stale in verified[KEEP:]:
        ops.delete(stale)
    return key


def verify_backup(ops: S3Backup, category: str, day: date) -> None:
    key = f"{_PREFIX}{category}/{day.isoformat()}.dump"
    head = ops.head(key)
    if head is None or not _verified_head(head):
        raise BackupError("Không tìm thấy dump đã xác minh trên S3.")
    with TemporaryDirectory(prefix="haido-pg-verify-") as scratch:
        target = Path(scratch) / "database.dump"
        ops.download(key, target)
        if target.stat().st_size != head["ContentLength"] or _digest(target) != head["Metadata"]["sha256"]:
            raise BackupError("Checksum dump tải về không khớp.")
        _command(["pg_restore", "--list", str(target)])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "verify"))
    parser.add_argument("--category", choices=("warehouse", "eval"), default="warehouse")
    parser.add_argument("--day", type=date.fromisoformat)
    args = parser.parse_args()
    now = datetime.now(_TZ).date()
    day = args.day or (now - timedelta(days=1) if args.category == "eval" else now)
    bucket = os.environ.get("HAIDO_BACKUP_BUCKET", "").strip()
    if not bucket or bucket == "haido-lake":
        print("Cần cấu hình HAIDO_BACKUP_BUCKET riêng ngoài VPS.", file=sys.stderr)
        return 1
    try:
        ops = S3Backup(bucket)
        if args.action == "verify":
            verify_backup(ops, args.category, day)
            print(f"Đã kiểm checksum và danh mục dump {args.category} ngày {day.isoformat()}.")
        else:
            key = run_backup(ops, args.category, day)
            print(f"Đã xác minh dump {key}." if key else f"Ngày {day.isoformat()} không có phiên thử nghiệm.")
    except (BackupError, OSError, subprocess.TimeoutExpired, ValueError) as exc:
        detail = str(exc) if isinstance(exc, BackupError) else type(exc).__name__
        print(f"Backup lỗi: {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
