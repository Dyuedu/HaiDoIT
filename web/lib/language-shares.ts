/**
 * Hình của `GET /api/v1/language-shares?role=` (#175), theo `docs/api/openapi.json` (`Envelope[LanguageSharesData]`).
 * Mục "Ngoại ngữ" của hồ sơ kỹ năng (#178) đọc qua proxy `/api/*`.
 *
 * - Mỗi ngôn ngữ có ba mức: bắt buộc, điểm cộng, không nhắc. Mỗi mức có số tin và `Stat` tỷ trọng; ba tỷ trọng đã cộng đúng 1,0 ở
 *   máy chủ. Web không cộng, không chia, không làm tròn lại (AD-22): chỉ in và dùng giá trị làm tỷ lệ chiều rộng.
 * - `status = not_enough_data`: `languages` rỗng, màn ghi "Chưa đủ dữ liệu (n/min_sample)"; `min_sample` ở `meta.thresholds`.
 * - Ô cố định là `vn.<vai trò>.entry`; cỡ mẫu `data.n` bằng `meta.cells[cell_id].n_by_measure.language_scanned`.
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

export const LANGUAGE_CODES = ["english", "japanese"] as const;
export type LanguageCode = (typeof LANGUAGE_CODES)[number];
export const LEVEL_KEYS = ["required", "plus", "absent"] as const;
export type LevelKey = (typeof LEVEL_KEYS)[number];

export interface LanguageShareStat extends Stat {
  kind: "language_share";
}

export interface LanguageBucket {
  /** Số cụm entry-level ở mức này. */
  count: number;
  share: LanguageShareStat;
}

export interface LanguageShare {
  language: LanguageCode;
  required: LanguageBucket;
  plus: LanguageBucket;
  absent: LanguageBucket;
}

export interface LanguageSharesData {
  role: string;
  /** Luôn `entry`. */
  level: string;
  cell_id: string;
  status: "ok" | "not_enough_data";
  /** Số cụm đã quét ngoại ngữ, mẫu số của mọi tỷ trọng. */
  n: number;
  /** Số tin entry-level của vai trò (bằng `n` của ô trong `meta`), kể cả tin chưa đọc được ngoại ngữ. `n <= n_entry`. */
  n_entry: number;
  languages: LanguageShare[];
}

export interface LanguageSharesEnvelope {
  data: LanguageSharesData;
  meta: Meta;
}

export type LanguageSharesResult =
  | { kind: "ok"; envelope: LanguageSharesEnvelope }
  | {
      kind: "error";
      code: string;
      message: string;
      /** Chỉ có giá trị ở `unknown_cell`. */
      snapshotDate: string | null;
      /** `unknown_cell` và `invalid_query` không có nút "Thử lại": thử lại vẫn ra cùng kết quả. */
      retryable: boolean;
    }
  | { kind: "unreadable" };

const NOT_RETRYABLE: ReadonlySet<string> = new Set(["unknown_cell", "invalid_query"]);

/** URL của request, cũng dùng làm khóa so request hiện tại. */
export function languageSharesUrl(role: string): string {
  return `/api/v1/language-shares?${new URLSearchParams({ role }).toString()}`;
}

/**
 * Gọi `GET /api/v1/language-shares` (#178). Không ném lỗi: trả dữ liệu, lỗi chuẩn của API, hoặc "không đọc được" khi mạng hỏng hay
 * body sai hợp đồng, cùng cách với `fetchSkillRoles`.
 */
export async function fetchLanguageShares(options: {
  role: string;
  signal?: AbortSignal;
}): Promise<LanguageSharesResult> {
  let response: Response;
  let body: unknown;
  try {
    response = await fetch(languageSharesUrl(options.role), {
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
  return isLanguageSharesEnvelope(body, options.role) ? { kind: "ok", envelope: body } : { kind: "unreadable" };
}

function isBucket(bucket: unknown, cellId: string): bucket is LanguageBucket {
  if (!isRecord(bucket) || !isCount(bucket.count)) return false;
  const share = bucket.share;
  return (
    isRecord(share) &&
    share.kind === "language_share" &&
    share.cell_id === cellId &&
    share.display === "shown" &&
    typeof share.value === "number" &&
    share.value >= 0 &&
    share.value <= 1
  );
}

/** Kiểm phần hợp đồng mà mục đọc. Sai một chỗ là cả envelope không dùng: mục không đoán, không vá số. */
function isLanguageSharesEnvelope(body: unknown, role: string): body is LanguageSharesEnvelope {
  if (!isRecord(body) || !isRecord(body.data) || !isMeta(body.meta)) return false;
  const { data, meta } = body;
  if (data.role !== role || data.level !== "entry" || !isNonEmptyString(data.cell_id) || !isCount(data.n)) return false;
  const cell = Object.hasOwn(meta.cells, data.cell_id) ? meta.cells[data.cell_id] : undefined;
  if (!isRecord(cell) || !isCount(cell.n) || !isRecord(cell.n_by_measure)) return false;
  if (cell.n_by_measure.language_scanned !== data.n) return false;
  if (!isCount(data.n_entry) || data.n_entry !== cell.n || data.n > data.n_entry) return false;
  if (!Array.isArray(data.languages)) return false;
  if (data.status === "not_enough_data") return data.languages.length === 0 && data.n < meta.thresholds.min_sample;
  if (data.status !== "ok" || data.n < meta.thresholds.min_sample) return false;
  if (data.languages.length !== LANGUAGE_CODES.length) return false;
  return data.languages.every(
    (lang, i) =>
      isRecord(lang) &&
      lang.language === LANGUAGE_CODES[i] &&
      LEVEL_KEYS.every((key) => isBucket(lang[key], data.cell_id as string)),
  );
}
