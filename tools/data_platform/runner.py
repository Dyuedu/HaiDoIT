"""GitHub Actions step runner: retries one worker action and writes step outputs.

The VPS (2 vCPU / 3.8 GB) only captures and exports; every cloud step runs here so no
scheduler stays resident on the VPS. Re-running a failed job raises GITHUB_RUN_ATTEMPT,
which moves BigQuery/Spark job IDs to a fresh attempt range.
"""

import argparse
import json
import os
import time
from datetime import date, datetime
from zoneinfo import ZoneInfo

from tools.data_platform.contracts import canonical
from tools.data_platform.control import replay_dates

MAX_REPLAY_DAYS = 31
ATTEMPTS_PER_RUN = 100


def today():
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat()


def plan_dates(start, end, *, today):
    """Empty inputs mean the daily run; replay is bounded to keep cloud cost predictable."""
    if not start and not end:
        return [today]
    days = replay_dates(start or end, end or start)
    if len(days) > MAX_REPLAY_DAYS:
        raise ValueError(f"Replay at most {MAX_REPLAY_DAYS} days per run")
    if date.fromisoformat(days[-1]) > date.fromisoformat(today):
        raise ValueError("Cannot replay a future snapshot")
    return days


def run_with_retries(action, payload, *, execute, retries, run_attempt, sleep):
    base = int(run_attempt) * ATTEMPTS_PER_RUN
    for index in range(retries + 1):
        try:
            return execute(action, dict(payload, attempt=base + index))
        except Exception:
            if index == retries:
                raise
            sleep(min(120 * 2**index, 600))
    raise AssertionError("unreachable")


def write_output(name, value):
    line = f"{name}={canonical(value) if not isinstance(value, str) else value}\n"
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line)
    print(line, end="")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action")
    parser.add_argument("--start", default="")
    parser.add_argument("--end", default="")
    parser.add_argument("--snapshot")
    parser.add_argument("--manifest")
    parser.add_argument("--artifact")
    parser.add_argument("--retries", type=int, default=2)
    args = parser.parse_args(argv)
    if args.action == "plan":
        days = plan_dates(args.start, args.end, today=today())
        write_output("dates", days)
        write_output("snapshot", days[-1])
        write_output("replay", "true" if args.start or args.end else "false")
        return 0
    from tools.data_platform.worker import execute

    payload = {
        "snapshot_id": args.snapshot,
        "batch_id": os.environ["HAIDO_BATCH_ID"],
    }
    if args.manifest:
        payload["manifest"] = args.manifest
    if args.artifact:
        payload["artifact"] = args.artifact
    result = run_with_retries(
        args.action,
        payload,
        execute=execute,
        retries=args.retries,
        run_attempt=os.environ.get("GITHUB_RUN_ATTEMPT", "1"),
        sleep=time.sleep,
    )
    print(json.dumps(result, ensure_ascii=False))
    for key, value in result.items():
        write_output(key, value)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
