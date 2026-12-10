/**
 * Hàm thuần của mục "So với tin tương tự" của màn Soi tin (#125, US-D2; #240, #241, #242).
 *
 * Không tự tính số nào (AD-22): phân vị, khoảng tin cậy, P25 và P75 của lương, lương đã quy đổi, trạng thái từng so sánh đều do API đưa;
 * X của "chưa đủ dữ liệu (X/30)" là `meta.cells[market.cell_id].n_by_measure` của thước đó, 30 là `meta.thresholds.min_sample`.
 * Ở đây chỉ định dạng. Chữ số chỉ nằm trong ô dữ liệu; câu giải thích và câu "không phải kết luận" không có chữ số (DEC-6).
 */

import { formatCount } from "./city-shares-view";
import type { PostingCheckEnvelope, PostingPercentile, PostingSalaryComparison, PostingSalaryConversion } from "./posting";

export const VERDICT_NOTE = "Đây là so sánh để bạn tự kiểm, không phải kết luận về tin.";
export const EXPLAIN =
  "Phân vị cho biết tin này đứng ở đâu so với các tin cùng vai trò và cấp bậc: càng cao thì tin càng đòi nhiều hơn các tin tương tự.";
/** Ghi chú lương của Soi tin (DEC-10 #136, #191): lương đăng tuyển, không phải lương thực nhận; khoảng giữa chưa gồm tin USD. Phần tử in
 * nó mang `data-pay-note` (miễn kiểm từ cấm vì có "tháng"). */
export const PAY_NOTE =
  "Lương đăng tuyển (VND mỗi tháng) từ các nguồn có công bố, không phải lương thực nhận. Khoảng giữa chưa gồm tin ghi lương bằng USD.";
export const PENDING_TEXT = "Phần so sánh số năm kinh nghiệm, số kỹ năng và lương với thị trường đang hoàn thiện, chưa có số để hiện.";

export type ComparisonKey = "years" | "skill_count" | "salary";

export interface ComparisonRow {
  key: ComparisonKey;
  label: string;
  /** Ô chính: "Phân vị 72", "chưa đủ dữ liệu (24/30)", "Tin này không ghi lương". */
  value: string;
  /** Ô phụ: khoảng tin cậy, lương của tin, vị trí so với khoảng giữa; `null` khi không có. */
  detail: string | null;
  /** Mọi dòng là sự thật trung tính (#125 AC4: tin không ghi lương không phải cảnh báo). */
  tone: "neutral";
}

export interface MarketComparisonView {
  ready: boolean;
  title: string;
  rows: ComparisonRow[];
  /** Câu giải thích phân vị khi có so sánh; `null` khi chưa sẵn sàng. */
  explain: string | null;
  /** Câu "không phải kết luận" (#242): luôn có khi có so sánh, `null` khi chưa sẵn sàng. */
  verdictNote: string | null;
  /** Ghi chú "lương đăng tuyển, không phải lương thực nhận" (DEC-10): luôn có khi có so sánh; `null` khi chưa sẵn sàng. */
  payNote: string | null;
  /** Câu "đang hoàn thiện" khi API chưa có mục này (`not_ready`). */
  pendingText: string | null;
}

const TITLE = "So với tin tương tự";
const LABELS: Readonly<Record<ComparisonKey, string>> = {
  years: "Số năm kinh nghiệm yêu cầu",
  skill_count: "Số kỹ năng tin nêu",
  salary: "Lương tin ghi",
};
const POSITION: Readonly<Record<"below" | "within" | "above", string>> = {
  below: "thấp hơn khoảng giữa",
  within: "nằm trong khoảng giữa",
  above: "cao hơn khoảng giữa",
};

function notEnough(n: number | undefined, minSample: number, suffix = ""): string {
  return `chưa đủ dữ liệu (${formatCount(n ?? 0)}/${formatCount(minSample)}${suffix})`;
}

function percentileRow(key: "years" | "skill_count", part: PostingPercentile, n: number | undefined, minSample: number): ComparisonRow {
  const base = { key, label: LABELS[key], tone: "neutral" as const };
  if (part.state === "compared" && part.percentile?.value != null) {
    const low = part.ci_low?.value;
    const high = part.ci_high?.value;
    const detail = low != null && high != null ? `khoảng tin cậy ${formatCount(low)}–${formatCount(high)}` : null;
    return { ...base, value: `Phân vị ${formatCount(part.percentile.value)}`, detail };
  }
  if (part.state === "not_enough_data") return { ...base, value: notEnough(n, minSample), detail: null };
  return { ...base, value: "Tin không ghi số năm kinh nghiệm", detail: null };
}

function money(low: number | null, high: number | null): string {
  if (low === 0 && high !== null && high !== 0) return `đến ${formatCount(high)} đ/tháng`; // "0–X" là "Tới X"
  if (low !== null && high !== null) return low === high ? `${formatCount(low)} đ/tháng` : `${formatCount(low)}–${formatCount(high)} đ/tháng`;
  if (low !== null) return `từ ${formatCount(low)} đ/tháng`;
  return `đến ${formatCount(high ?? 0)} đ/tháng`;
}

function convertedText(c: PostingSalaryConversion): string {
  return money(c.min_vnd_month, c.max_vnd_month);
}

function salaryRow(part: PostingSalaryComparison, n: number | undefined, minSample: number): ComparisonRow {
  const base = { key: "salary" as const, label: LABELS.salary, tone: "neutral" as const };
  const fx = part.converted?.fx ? `quy đổi theo ${formatCount(part.converted.fx.rate)} đ/USD` : null;
  if (part.state === "compared" && part.converted && part.position && part.low?.value != null && part.high?.value != null) {
    const where = `${POSITION[part.position]} ${money(part.low.value, part.high.value)}`;
    const parts: string[] = [];
    // Giá trị so sánh do máy chủ đưa (DEC-10); chỉ in khi khác mức tin ghi ("Từ A" và một số duy nhất thì trùng, khỏi lặp).
    const stated = [part.converted.min_vnd_month, part.converted.max_vnd_month];
    if (part.compared_vnd_month !== null && !stated.includes(part.compared_vnd_month)) {
      parts.push(`so ở mức ${money(part.compared_vnd_month, part.compared_vnd_month)}`);
    }
    parts.push(where);
    if (part.median?.value != null) parts.push(`trung vị ${money(part.median.value, part.median.value)}`);
    if (n !== undefined) parts.push(`${formatCount(n)} tin ghi lương`);
    if (fx) parts.push(fx);
    return { ...base, value: convertedText(part.converted), detail: parts.join("; ") };
  }
  if (part.state === "not_enough_data") {
    const amount = part.converted ? convertedText(part.converted) : null;
    return { ...base, value: notEnough(n, minSample, " tin ghi lương"), detail: amount && fx ? `${amount}; ${fx}` : amount };
  }
  if (part.state === "not_numeric") return { ...base, value: "Tin có nói về lương nhưng không ghi số", detail: null };
  return { ...base, value: "Tin này không ghi lương", detail: null };
}

export function buildMarketComparison(envelope: PostingCheckEnvelope): MarketComparisonView {
  const { market } = envelope.data;
  if (market.status !== "ready") {
    return { ready: false, title: TITLE, rows: [], explain: null, verdictNote: null, payNote: null, pendingText: PENDING_TEXT };
  }
  const by = envelope.meta.cells[market.cell_id]?.n_by_measure ?? {};
  const minSample = envelope.meta.thresholds.min_sample;
  return {
    ready: true,
    title: TITLE,
    rows: [
      percentileRow("years", market.years, by.experience_years, minSample),
      percentileRow("skill_count", market.skill_count, by.skill_count, minSample),
      salaryRow(market.salary, by.salary, minSample),
    ],
    explain: EXPLAIN,
    verdictNote: VERDICT_NOTE,
    payNote: PAY_NOTE,
    pendingText: null,
  };
}
