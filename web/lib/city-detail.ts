/**
 * Hình của `GET /api/v1/city-detail?city=&level=&years=&role=` (#180, #181), theo `docs/api/openapi.json`
 * (`Envelope[CityDetailData]`). Màn chi tiết thành phố (#182) đọc qua proxy `/api/*`; ở đây chỉ có kiểu, bộ kiểm hợp đồng
 * và hàm gọi, không có màn.
 *
 * - `data.roles`: mỗi vai trò có tin ở thành phố một dòng, đã theo thứ tự của máy chủ (n giảm dần rồi mã). Web không sắp xếp
 *   lại, không tự tính. Dòng `low_sample_shown` mờ như trên bản đồ; cỡ mẫu là `meta.cells[row.cell_id].n`.
 * - `data.entry_share`: tỷ lệ tin entry-level của thành phố, tính trên ô mọi cấp bất kể bộ lọc cấp.
 * - `data.work_model`: `not_measured` là snapshot chưa đo (bốn tỷ trọng `null`). `measured`: `unstated` luôn có giá trị, tin không
 *   ghi không phải onsite. `remote`, `hybrid`, `onsite` là `null_data` khi số tin có ghi kiểu làm việc dưới ngưỡng; X của câu
 *   "chưa đủ dữ liệu (X/30 tin có ghi kiểu làm việc)" là `workModelStated(envelope)`, đọc ở `meta.cells[...].n_by_measure`, không
 *   phải một số đứng riêng trong `data` (AD-17). `note = unstated_not_onsite` luôn có khi `measured` (lưu ý cố định, màn đổi thành câu);
 *   `mostly_unstated` là `true` khi hơn nửa số tin không ghi, màn có thể nhấn mạnh lưu ý. Bốn tỷ trọng cộng bằng 1 khi cùng hiện.
 * - Mở hồ sơ kỹ năng của một dòng vai trò (#111) bằng `roleProfileHref`.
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
import { skillProfileHref } from "./newcomer-roles-view";

export interface CityDetailRoleRow {
  role: string;
  cell_id: string;
  /** `composition_share` = n của ô vai trò / n của `total_cell_id`; có giá trị cả khi `low_sample_shown`. */
  share: Stat & { value: number; kind: "composition_share"; display: "shown" | "low_sample_shown" };
}

export interface CityEntryShare {
  /** `level_share`, `cell_id = all_cell_id`; `null_data` khi ô mọi cấp dưới ngưỡng mẫu. */
  share: Stat & { kind: "level_share" };
  entry_cell_id: string;
  all_cell_id: string;
}

export type WorkModelStatus = "measured" | "not_measured";
export const UNSTATED_NOTE = "unstated_not_onsite";

export interface CityWorkModel {
  status: WorkModelStatus;
  cell_id: string;
  /** `work_model_share`; `null_data` khi số tin có ghi kiểu làm việc dưới ngưỡng. `null` khi `not_measured`. */
  remote: Stat | null;
  hybrid: Stat | null;
  onsite: Stat | null;
  /** `composition_share`, luôn có giá trị khi `measured`. */
  unstated: Stat | null;
  /** `unstated_not_onsite` khi `measured`; `null` khi `not_measured`. */
  note: typeof UNSTATED_NOTE | null;
  /** `unstated * 2 > n`; `null` khi `not_measured`. */
  mostly_unstated: boolean | null;
}

export interface CityDetailData {
  city: string;
  level: string;
  years: string;
  /** Vai trò của `work_model`, `null` là mọi vai trò. Không đổi `roles`. */
  role: string | null;
  total_cell_id: string;
  roles: CityDetailRoleRow[];
  entry_share: CityEntryShare;
  work_model: CityWorkModel;
}

export interface CityDetailEnvelope {
  data: CityDetailData;
  meta: Meta;
}

export interface CityDetailQuery {
  city: string;
  level?: string;
  years?: string;
  role?: string;
  signal?: AbortSignal;
}

export type CityDetailResult =
  | { kind: "ok"; envelope: CityDetailEnvelope }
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
const SHARE_DISPLAYS = ["shown", "low_sample_shown"];

/** URL của request, cũng dùng làm khóa so request hiện tại. Bỏ trống `level`, `years`, `role` thì API dùng mặc định. */
export function cityDetailUrl(query: CityDetailQuery): string {
  const params = new URLSearchParams({ city: query.city });
  if (query.level !== undefined) params.set("level", query.level);
  if (query.years !== undefined) params.set("years", query.years);
  if (query.role !== undefined) params.set("role", query.role);
  return `/api/v1/city-detail?${params.toString()}`;
}

/** Đường dẫn hồ sơ kỹ năng của một dòng vai trò (#111), ở cấp bậc đang lọc (mặc định `entry`). */
export function roleProfileHref(role: string, level = "entry"): string {
  return skillProfileHref(role, level);
}

/**
 * Số tin có ghi kiểu làm việc (X của "chưa đủ dữ liệu (X/30 ...)"): `n_by_measure.work_model_stated` của ô `work_model.cell_id`.
 * `null` khi `not_measured`. Thiếu ô hoặc thiếu khóa khi `measured` là lỗi hợp đồng nên ném lỗi.
 */
export function workModelStated(envelope: CityDetailEnvelope): number | null {
  const wm = envelope.data.work_model;
  if (wm.status === "not_measured") return null;
  const stated = envelope.meta.cells[wm.cell_id]?.n_by_measure?.work_model_stated;
  if (typeof stated !== "number") throw new Error("Thiếu work_model_stated trong meta.cells.");
  return stated;
}

/** Gọi `GET /api/v1/city-detail`. Không ném lỗi: trả dữ liệu, lỗi chuẩn của API, hoặc "không đọc được". */
export async function fetchCityDetail(query: CityDetailQuery): Promise<CityDetailResult> {
  let response: Response;
  let body: unknown;
  try {
    response = await fetch(cityDetailUrl(query), {
      headers: { accept: "application/json" },
      cache: "no-store",
      signal: query.signal,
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
  return isCityDetailEnvelope(body, query) ? { kind: "ok", envelope: body } : { kind: "unreadable" };
}

function isStat(value: unknown, kind: string, cellId: string): value is Stat {
  if (!isRecord(value) || value.kind !== kind || value.cell_id !== cellId) return false;
  if (value.display === "null_data") return value.value === null;
  if (!["shown", "low_sample_shown"].includes(value.display as string)) return false;
  return typeof value.value === "number" && value.value >= 0 && value.value <= 1;
}

const SUM_TOLERANCE = 1e-9;

function isWorkModel(work: unknown, meta: Meta, hasCell: (id: unknown) => boolean): work is CityWorkModel {
  if (!isRecord(work) || !isNonEmptyString(work.cell_id) || !hasCell(work.cell_id)) return false;
  const stats = [work.remote, work.hybrid, work.onsite, work.unstated];
  if (work.status === "not_measured") {
    return stats.every((s) => s === null) && work.note === null && work.mostly_unstated === null;
  }
  if (work.status !== "measured") return false;
  const id = work.cell_id;
  // X của "chưa đủ dữ liệu (X/30 ...)" nằm ở meta; thiếu là lỗi hợp đồng (AD-17), cùng bộ kiểm với `check_against_meta` ở API.
  const stated = (meta.cells[id] as { n_by_measure?: Record<string, unknown> }).n_by_measure?.work_model_stated;
  if (!isCount(stated) || stated > (meta.cells[id].n as number)) return false;
  if (!isStat(work.remote, "work_model_share", id) || !isStat(work.hybrid, "work_model_share", id)) return false;
  if (!isStat(work.onsite, "work_model_share", id) || !isStat(work.unstated, "composition_share", id)) return false;
  if (work.unstated.value === null) return false;
  const hidden = [work.remote, work.hybrid, work.onsite].map((s) => (s as Stat).value === null);
  if (hidden.some(Boolean) && !hidden.every(Boolean)) return false;
  if (!hidden[0]) {
    const total = stats.reduce((sum: number, s) => sum + ((s as Stat).value as number), 0);
    if (Math.abs(total - 1) > SUM_TOLERANCE) return false;
  }
  return work.note === UNSTATED_NOTE && work.mostly_unstated === ((work.unstated.value as number) > 0.5);
}

/** Kiểm phần hợp đồng mà màn đọc. Sai một chỗ là cả envelope không dùng: màn không đoán, không vá số. */
function isCityDetailEnvelope(body: unknown, query: CityDetailQuery): body is CityDetailEnvelope {
  if (!isRecord(body) || !isRecord(body.data) || !isMeta(body.meta)) return false;
  const { data, meta } = body;
  const hasCell = (cellId: unknown) =>
    isNonEmptyString(cellId) &&
    Object.hasOwn(meta.cells, cellId) &&
    isRecord(meta.cells[cellId]) &&
    isCount(meta.cells[cellId].n);
  if (
    data.city !== query.city ||
    !isNonEmptyString(data.level) ||
    (query.level !== undefined && data.level !== query.level) ||
    !isNonEmptyString(data.years) ||
    (query.years !== undefined && data.years !== query.years) ||
    data.role !== (query.role ?? null) ||
    !hasCell(data.total_cell_id) ||
    !Array.isArray(data.roles) ||
    data.roles.length === 0
  ) {
    return false;
  }
  const seen = new Set<string>();
  let previous: [number, string] | null = null;
  for (const row of data.roles) {
    if (!isRecord(row) || !isNonEmptyString(row.role) || seen.has(row.role) || !hasCell(row.cell_id)) return false;
    seen.add(row.role);
    const share = row.share;
    if (!isStat(share, "composition_share", row.cell_id as string) || share.value === null) return false;
    if (!SHARE_DISPLAYS.includes(share.display)) return false;
    const current: [number, string] = [meta.cells[row.cell_id as string].n, row.role];
    if (previous && (current[0] > previous[0] || (current[0] === previous[0] && current[1] < previous[1]))) return false;
    previous = current;
  }
  const entry = data.entry_share;
  if (
    !isRecord(entry) ||
    !hasCell(entry.entry_cell_id) ||
    !hasCell(entry.all_cell_id) ||
    // thiếu ô entry thì `share` là `null_data` và trỏ ô entry (n = 0 ở meta); ngược lại trỏ ô mọi cấp
    !(
      isStat(entry.share, "level_share", entry.all_cell_id as string) ||
      (isStat(entry.share, "level_share", entry.entry_cell_id as string) && entry.share.display === "null_data")
    )
  ) {
    return false;
  }
  return isWorkModel(data.work_model, meta, hasCell);
}
