/**
 * Hình của `GET /api/v1/level-ladder?role=` (#118, #188), theo hợp đồng của A9 (`Envelope[LevelLadderData]`).
 * Màn "Từ Intern lên Lead" (#192) đọc qua proxy `/api/*`.
 *
 * - Sáu cấp theo thứ tự Intern, Fresher, Junior, Mid, Senior, Lead; năm bước liền kề. `levels[].count` là số tin (số nguyên, không bị che).
 * - Bước `ok`: tối đa 5 kỹ năng đã sắp xếp ở máy chủ, mỗi kỹ năng kèm tỷ lệ ở hai cấp. Web không sắp xếp, không trừ, không làm tròn lại (AD-22).
 * - Bước `not_enough_data`: `skills` rỗng; màn ghi "Chưa đủ dữ liệu" kèm `n_scanned/min_sample` của từng cấp dưới ngưỡng.
 */

import {
  type ErrorEnvelope,
  type Meta,
  type Stat,
  isCount,
  isMeta,
  isNonEmptyString,
  isRecord,
  readErrorBody,
} from "./city-shares";

export const RISE_LIMIT = 5;
export const LEVEL_LADDER_PATH = "/bac-thang-cap-bac";
/**
 * Sáu cấp của thang, theo thứ tự. Chép tay từ `[labels.level]` của `config/rules.toml` trừ `unknown` (`ladder_levels` ở `haido_api/level_ladder.py`);
 * `tests/api/test_gh118_level_ladder.py::test_ad17_gh118_ladder_levels_cua_web_bang_config` đọc dòng này và so với config, nên đổi cấu hình thì phải sửa ở đây.
 */
export const LADDER_LEVELS: readonly string[] = ["intern", "fresher", "junior", "mid", "senior", "lead"];

export interface RateStat extends Stat {
  kind: "skill_rate";
}

export interface LadderLevel {
  level: string;
  /** Số tin ở cấp này; số nguyên, không bị che. */
  count: number;
  cell_id: string;
  /** Số cụm đã quét ở ô của cấp này, so với `min_sample`. */
  n_scanned: number;
  /** Lương đăng tuyển của cấp (#191, DEC-10): VND một tháng, hoặc chưa đủ dữ liệu. */
  pay: LadderPay;
}

export interface PayStat extends Stat {
  kind: "percentile";
}

export interface LadderPay {
  status: "ok" | "not_enough_data";
  /** Số tin của cấp ghi lương dạng số; hiện ở cả hai trạng thái. */
  n_stated: number;
  p25: PayStat;
  p50: PayStat;
  p75: PayStat;
}

export interface RisingSkill {
  skill: { code: string; name: string };
  lower: RateStat;
  upper: RateStat;
}

export interface LadderStep {
  lower: string;
  upper: string;
  status: "ok" | "not_enough_data";
  skills: RisingSkill[];
}

export interface LevelLadderData {
  role: string;
  cell_id: string;
  n_total: number;
  levels: LadderLevel[];
  steps: LadderStep[];
}

export interface LevelLadderEnvelope {
  data: LevelLadderData;
  meta: Meta;
}

export type LevelLadderResult =
  | { kind: "ok"; envelope: LevelLadderEnvelope }
  | {
      kind: "error";
      code: string;
      message: string;
      snapshotDate: string | null;
      /** `unknown_cell` và `invalid_query` không có nút "Thử lại". */
      retryable: boolean;
    }
  | { kind: "unreadable" };

const NOT_RETRYABLE: ReadonlySet<string> = new Set(["unknown_cell", "invalid_query"]);

/** URL của request, cũng dùng làm khóa so request hiện tại. */
export function levelLadderUrl(role: string): string {
  return `/api/v1/level-ladder?${new URLSearchParams({ role }).toString()}`;
}

/** Đường dẫn của màn (#192). Nơi duy nhất dựng liên kết này. */
export function levelLadderHref(role: string): string {
  return `${LEVEL_LADDER_PATH}?${new URLSearchParams({ role }).toString()}`;
}

/** Gọi `GET /api/v1/level-ladder`. Không ném lỗi, cùng cách với `fetchSkillPairs`. */
export async function fetchLevelLadder(options: { role: string; signal?: AbortSignal }): Promise<LevelLadderResult> {
  let response: Response;
  let body: unknown;
  try {
    response = await fetch(levelLadderUrl(options.role), {
      headers: { accept: "application/json" },
      cache: "no-store",
      signal: options.signal,
    });
    body = await response.json();
  } catch {
    return { kind: "unreadable" };
  }
  if (!response.ok) {
    const error = readErrorBody(body as ErrorEnvelope);
    if (!error) return { kind: "unreadable" };
    return {
      kind: "error",
      code: error.code,
      message: error.message,
      snapshotDate: error.snapshot_date,
      retryable: !NOT_RETRYABLE.has(error.code),
    };
  }
  return isLevelLadderEnvelope(body, options.role) ? { kind: "ok", envelope: body } : { kind: "unreadable" };
}

function isRate(stat: unknown, cellId: string): stat is RateStat {
  return (
    isRecord(stat) &&
    stat.kind === "skill_rate" &&
    stat.cell_id === cellId &&
    (stat.display === "shown" || stat.display === "low_sample_shown") &&
    typeof stat.value === "number" &&
    stat.value >= 0 &&
    stat.value <= 1
  );
}

/** Giống `LadderPay._nhat_quan` và các kiểm của `LevelLadderData` ở máy chủ; web không tính số mới. */
function isPay(pay: unknown, level: LadderLevel, cell: Record<string, unknown>, minSample: number): boolean {
  if (!isRecord(pay) || (pay.status !== "ok" && pay.status !== "not_enough_data") || !isCount(pay.n_stated)) return false;
  if (pay.n_stated !== (cell.n_by_measure as Record<string, unknown>).salary || pay.n_stated > level.count) return false;
  if ((pay.n_stated >= minSample) !== (pay.status === "ok")) return false;
  const stats = [pay.p25, pay.p50, pay.p75];
  const ok = pay.status === "ok";
  for (const stat of stats) {
    if (!isRecord(stat) || stat.kind !== "percentile" || stat.cell_id !== level.cell_id) return false;
    if (ok ? stat.display !== "shown" || typeof stat.value !== "number" || !(stat.value >= 0) : stat.display !== "null_data" || stat.value !== null) {
      return false;
    }
  }
  if (ok) {
    const [a, b, c] = stats.map((s) => (s as Stat).value as number);
    if (!(a <= b && b <= c)) return false;
  }
  return true;
}

function isRising(item: unknown, lowerCell: string, upperCell: string): item is RisingSkill {
  return (
    isRecord(item) &&
    isRecord(item.skill) &&
    isNonEmptyString(item.skill.code) &&
    isNonEmptyString(item.skill.name) &&
    isRate(item.lower, lowerCell) &&
    isRate(item.upper, upperCell)
  );
}

/** Kiểm phần hợp đồng mà màn đọc. Sai một chỗ là cả envelope không dùng: màn không đoán, không vá số. */
function isLevelLadderEnvelope(body: unknown, role: string): body is LevelLadderEnvelope {
  if (!isRecord(body) || !isRecord(body.data) || !isMeta(body.meta)) return false;
  const { data, meta } = body;
  if (data.role !== role || !isNonEmptyString(data.cell_id) || !isCount(data.n_total)) return false;
  if (!Array.isArray(data.levels) || data.levels.length !== LADDER_LEVELS.length) return false;
  if (!Array.isArray(data.steps) || data.steps.length !== LADDER_LEVELS.length - 1) return false;
  const minSample = meta.thresholds.min_sample;
  const levels = data.levels as unknown[];
  for (let i = 0; i < levels.length; i += 1) {
    const level = levels[i];
    if (!isRecord(level) || level.level !== LADDER_LEVELS[i]) return false;
    if (!isCount(level.count) || !isCount(level.n_scanned) || !isNonEmptyString(level.cell_id)) return false;
    const cell = Object.hasOwn(meta.cells, level.cell_id) ? meta.cells[level.cell_id] : undefined;
    if (!isRecord(cell) || !isRecord(cell.n_by_measure) || cell.n_by_measure.skill_count !== level.n_scanned) return false;
    if (!isPay(level.pay, level as unknown as LadderLevel, cell, minSample)) return false;
  }
  const steps = data.steps as unknown[];
  for (let i = 0; i < steps.length; i += 1) {
    const step = steps[i];
    const lower = levels[i] as LadderLevel;
    const upper = levels[i + 1] as LadderLevel;
    if (!isRecord(step) || step.lower !== lower.level || step.upper !== upper.level || !Array.isArray(step.skills)) return false;
    const enough = lower.n_scanned >= minSample && upper.n_scanned >= minSample;
    if (step.status === "not_enough_data") {
      if (enough || step.skills.length !== 0) return false;
    } else if (step.status === "ok") {
      if (!enough || step.skills.length > RISE_LIMIT) return false;
      if (!step.skills.every((s) => isRising(s, lower.cell_id, upper.cell_id))) return false;
    } else {
      return false;
    }
  }
  return true;
}
