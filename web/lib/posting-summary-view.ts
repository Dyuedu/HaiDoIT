/**
 * Hàm thuần của khối "Tóm tắt" đầu kết quả Soi tin (#389; story #124).
 *
 * Không tự so, không tự tính (AD-22): cốt lõi có/tổng, mức đòi hỏi, vị trí lương và số dấu hiệu là `data.summary` của máy chủ
 * (`haido_api/posting_summary.py`). Ở đây chỉ đặt câu theo mã. Chữ số chỉ nằm trong ô dữ liệu (`value` của cốt lõi và số dấu hiệu);
 * nhãn và câu không có chữ số (DEC-6). Không câu nào nói có nên nộp hay không.
 */

import { formatCount } from "./city-shares-view";
import type { PostingCheckEnvelope, PostingSummary } from "./posting";

export type SummaryKey = "skills" | "demand" | "pay" | "signs";

export interface SummaryRow {
  key: SummaryKey;
  label: string;
  /** Ô dữ liệu: "2/4", "Tương đương tin tương tự", "Chưa đủ dữ liệu để so". */
  value: string;
  /** `attention`: có dấu hiệu cần tự kiểm; `muted`: chưa có dữ liệu; còn lại trung tính. */
  tone: "neutral" | "attention" | "muted";
}

export interface SummaryView {
  title: string;
  rows: SummaryRow[];
}

export const SUMMARY_TITLE = "Tóm tắt";
const NOT_ENOUGH = "Chưa đủ dữ liệu để so";
const NOT_READY = "Chưa có số để so";

const DEMAND: Readonly<Record<PostingSummary["demand"], string>> = {
  higher: "Cao hơn tin tương tự",
  similar: "Tương đương tin tương tự",
  lower: "Thấp hơn tin tương tự",
  not_enough_data: NOT_ENOUGH,
  not_ready: NOT_READY,
};

const PAY: Readonly<Record<PostingSummary["pay"], string>> = {
  below: "Thấp hơn khoảng giữa của tin tương tự",
  within: "Trong khoảng giữa của tin tương tự",
  above: "Cao hơn khoảng giữa của tin tương tự",
  not_enough_data: NOT_ENOUGH,
  not_stated: "Tin không ghi lương",
  not_numeric: "Tin có nói về lương nhưng không ghi số",
  not_ready: NOT_READY,
};

const SKILLS: Readonly<Record<Exclude<PostingSummary["skills"], "compared">, string>> = {
  no_profile: "Chưa có hồ sơ kỹ năng",
  not_enough_data: NOT_ENOUGH,
  no_skills: "Tin không nêu kỹ năng đã biết",
};

function skillsRow(s: PostingSummary): SummaryRow {
  const base = { key: "skills" as const, label: "Kỹ năng cốt lõi bạn có" };
  if (s.skills === "compared" && s.core_had !== null && s.core_total !== null) {
    return { ...base, value: `${formatCount(s.core_had)}/${formatCount(s.core_total)}`, tone: "neutral" };
  }
  return { ...base, value: SKILLS[s.skills as keyof typeof SKILLS] ?? NOT_ENOUGH, tone: "muted" };
}

/** Mức đòi hỏi và lương là so sánh trung tính (#125: không phải cảnh báo); chỉ phần chưa có dữ liệu được làm mờ. */
function toneOf(code: string): SummaryRow["tone"] {
  return code === "not_enough_data" || code === "not_ready" ? "muted" : "neutral";
}

function signsRow(s: PostingSummary): SummaryRow {
  const base = { key: "signs" as const, label: "Dấu hiệu cần tự kiểm" };
  if (s.signs !== "ready" || s.signs_triggered === null) return { ...base, value: "Chưa có số", tone: "muted" };
  if (s.signs_triggered === 0) return { ...base, value: "Không có", tone: "neutral" };
  return { ...base, value: formatCount(s.signs_triggered), tone: "attention" };
}

/** Bản nhìn của khối tóm tắt; `null` khi response không có `summary`. */
export function buildSummaryView(envelope: PostingCheckEnvelope): SummaryView | null {
  const s = envelope.data.summary;
  if (!s) return null;
  return {
    title: SUMMARY_TITLE,
    rows: [
      skillsRow(s),
      { key: "demand", label: "Mức đòi hỏi", value: DEMAND[s.demand], tone: toneOf(s.demand) },
      { key: "pay", label: "Lương", value: PAY[s.pay], tone: toneOf(s.pay) },
      signsRow(s),
    ],
  };
}
