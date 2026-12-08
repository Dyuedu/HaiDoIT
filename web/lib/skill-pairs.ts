/**
 * Hình của `GET /api/v1/skill-pairs?role=[&skill=]` (#117, #184), theo hợp đồng của A8 (`Envelope[SkillPairsData]`).
 * Màn "Kỹ năng hay đi cùng nhau" (#186) đọc qua proxy `/api/*`.
 *
 * - Ô cố định là `vn.<vai trò>.entry`; `data.n` là số cụm đã quét, mẫu số của mọi tỷ trọng, bằng `meta.cells[cell_id].n_by_measure.skill_count`.
 * - Các cặp đã theo thứ tự, đã cắt tối đa 10 ở máy chủ. Web không sắp xếp, không chia, không làm tròn lại (AD-22).
 * - Có `skill`: mọi cặp chứa kỹ năng đó và kỹ năng đó luôn là `skills[0]`.
 * - `status = not_enough_data`: `pairs` rỗng; màn ghi "Chưa đủ dữ liệu (n/min_sample)", `min_sample` ở `meta.thresholds`.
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

export const PAIR_LIMIT = 10;
export const SKILL_PAIRS_PATH = "/ky-nang-di-cung";

export interface PairShareStat extends Stat {
  kind: "pair_share";
}

export interface PairSkill {
  code: string;
  name: string;
}

export interface SkillPair {
  skills: [PairSkill, PairSkill];
  /** Số cụm entry-level có cả hai kỹ năng. */
  count: number;
  share: PairShareStat;
}

export interface SkillPairsData {
  role: string;
  /** Luôn `entry`. */
  level: string;
  cell_id: string;
  status: "ok" | "not_enough_data";
  /** Số cụm đã quét, mẫu số của mọi tỷ trọng. */
  n: number;
  /** Số tin entry-level của vai trò. */
  n_entry: number;
  /** Kỹ năng lọc, hoặc `null`. */
  skill: PairSkill | null;
  pairs: SkillPair[];
}

export interface SkillPairsEnvelope {
  data: SkillPairsData;
  meta: Meta;
}

export type SkillPairsResult =
  | { kind: "ok"; envelope: SkillPairsEnvelope }
  | {
      kind: "error";
      code: string;
      message: string;
      snapshotDate: string | null;
      /** `unknown_cell`, `unknown_skill` và `invalid_query` không có nút "Thử lại". */
      retryable: boolean;
    }
  | { kind: "unreadable" };

const NOT_RETRYABLE: ReadonlySet<string> = new Set(["unknown_cell", "unknown_skill", "invalid_query"]);

/** URL của request, cũng dùng làm khóa so request hiện tại. */
export function skillPairsUrl(role: string, skill: string | null = null): string {
  const params = new URLSearchParams({ role });
  if (skill !== null) params.set("skill", skill);
  return `/api/v1/skill-pairs?${params.toString()}`;
}

/** Đường dẫn của màn (#186); có `skill` thì chỉ các cặp chứa kỹ năng đó. Nơi duy nhất dựng liên kết này. */
export function skillPairsHref(role: string, skill: string | null = null): string {
  const params = new URLSearchParams({ role });
  if (skill !== null) params.set("skill", skill);
  return `${SKILL_PAIRS_PATH}?${params.toString()}`;
}

/** Gọi `GET /api/v1/skill-pairs`. Không ném lỗi, cùng cách với `fetchLanguageShares`. */
export async function fetchSkillPairs(options: {
  role: string;
  skill?: string | null;
  signal?: AbortSignal;
}): Promise<SkillPairsResult> {
  const skill = options.skill ?? null;
  let response: Response;
  let body: unknown;
  try {
    response = await fetch(skillPairsUrl(options.role, skill), {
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
  return isSkillPairsEnvelope(body, options.role, skill) ? { kind: "ok", envelope: body } : { kind: "unreadable" };
}

function isPairSkill(value: unknown): value is PairSkill {
  return isRecord(value) && isNonEmptyString(value.code) && isNonEmptyString(value.name);
}

function isPair(pair: unknown, cellId: string, skill: string | null): pair is SkillPair {
  if (!isRecord(pair) || !isCount(pair.count) || !Array.isArray(pair.skills) || pair.skills.length !== 2) return false;
  if (!pair.skills.every(isPairSkill)) return false;
  if (skill !== null && pair.skills[0].code !== skill) return false;
  const share = pair.share;
  if (!isRecord(share) || share.kind !== "pair_share" || share.cell_id !== cellId) return false;
  if (share.display === "null_data") return share.value === null;
  return (
    (share.display === "shown" || share.display === "low_sample_shown") &&
    typeof share.value === "number" &&
    share.value >= 0 &&
    share.value <= 1
  );
}

/** Kiểm phần hợp đồng mà màn đọc. Sai một chỗ là cả envelope không dùng: màn không đoán, không vá số. */
function isSkillPairsEnvelope(body: unknown, role: string, skill: string | null): body is SkillPairsEnvelope {
  if (!isRecord(body) || !isRecord(body.data) || !isMeta(body.meta)) return false;
  const { data, meta } = body;
  if (data.role !== role || data.level !== "entry" || !isNonEmptyString(data.cell_id) || !isCount(data.n)) return false;
  const cell = Object.hasOwn(meta.cells, data.cell_id) ? meta.cells[data.cell_id] : undefined;
  if (!isRecord(cell) || !isCount(cell.n) || !isRecord(cell.n_by_measure)) return false;
  if (cell.n_by_measure.skill_count !== data.n) return false;
  if (!isCount(data.n_entry) || data.n_entry !== cell.n) return false;
  if (skill === null ? data.skill !== null : !isPairSkill(data.skill) || data.skill.code !== skill) return false;
  if (!Array.isArray(data.pairs) || data.pairs.length > PAIR_LIMIT) return false;
  if (data.status === "not_enough_data") return data.pairs.length === 0 && data.n < meta.thresholds.min_sample;
  if (data.status !== "ok" || data.n < meta.thresholds.min_sample) return false;
  return data.pairs.every((pair) => isPair(pair, data.cell_id as string, skill));
}
