/**
 * Hàm thuần của mục "Dấu hiệu cần kiểm" (#126; #244, #245, #246; FR-31, FR-32): `warnings` của bước hai cộng trích dẫn và tin khớp
 * của bước một → những gì màn hiện.
 *
 * Không tự so, không tự tính (AD-22): có hay không, kích hoạt hay không, khớp hay không là của máy chủ
 * (`haido_api/posting_warnings.py`). Ở đây chỉ đặt câu theo mã và chia nhóm theo cờ đó (#388: kích hoạt, gộp phần còn lại, gộp chi tiết có). Câu không có chữ số (DEC-6); số chỉ nằm trong ô dữ liệu (`cells`).
 * Trích dẫn nguyên văn (`fee_mentions`, `contact_quotes`) và site, ngày, link của tin khớp chỉ đến từ response bước một và không bao giờ
 * đi lên bước hai. Không câu nào kết luận về tin; không dùng các cụm FR-31 cấm (test và cổng FR-25/31/47 giữ).
 */

import { formatCount, formatDate } from "./city-shares-view";
import { levelLabel } from "./labels";
import type {
  ContactChannel,
  PostingCheckData,
  PostingChecklistItem,
  PostingReadData,
  PostingSign,
  PostingSignCode,
  PostingSignFact,
} from "./posting";
import type { Stat } from "./city-shares";
import { sourceLabel } from "./source-labels";

export const CHECK_YOURSELF = "Tự kiểm lại.";
export const NO_MATCH_TEXT = "Chưa thấy tin này trong dữ liệu đã thu thập — điều này không nói gì về tin.";
export const MATCH_TEXT = "Tin này đã có trong dữ liệu đã thu thập. Mở tin gốc để tự kiểm lại.";
/** Câu cố định của FR-31, luôn đứng ngay dưới các dấu hiệu (`disclaimer = signs_are_hints`). */
export const SIGNS_DISCLAIMER = "Dấu hiệu là gợi ý để bạn tự kiểm tra. Đa số tin bị gắn dấu hiệu vẫn là tin thật.";
/** Dòng trung tính của FR-31 khi tin không ghi lương (`salary_note = salary_not_stated`); không phải dấu hiệu. */
export const SALARY_NOTE_TEXT =
  "Tin không công bố khoảng lương. Bạn có thể tham khảo phân vị lương của vai trò này (nếu đủ mẫu) khi đàm phán.";
export const NO_SIGNS_TEXT = "Trong các dấu hiệu đánh giá được, chưa có dấu hiệu nào cần tự kiểm.";

export interface FactCell {
  label: string;
  value: string;
}

export interface ChecklistLine {
  code: PostingChecklistItem["code"];
  present: boolean | null;
  markText: "Có" | "Không có" | "Chưa rõ";
  /** Sự kiện, một câu không có chữ số. */
  fact: string;
  check: string;
}

export interface SignLine {
  code: PostingSignCode;
  /** "D1" đến "D7". */
  label: string;
  title: string;
  /** Dữ kiện đã kích hoạt, ô dữ liệu (được có số). */
  cells: FactCell[];
  /** Trích nguyên văn từ bước một (D5, D6). */
  quotes: string[];
  /** Gợi ý hành động, kết bằng "Tự kiểm lại." */
  action: string;
}

/** Một dấu hiệu không kích hoạt hoặc chưa đánh giá được, nằm trong dòng gộp mở ra được (#388). */
export interface OtherSignLine {
  code: PostingSignCode;
  label: string;
  title: string;
  status: "not_triggered" | "not_evaluable";
  /** Một câu không có chữ số. */
  text: string;
}

/** Một dòng gộp mở ra được: `text` là dòng tóm tắt (không có chữ số), `items` là các mục bên trong. */
export interface FoldedLines<T> {
  text: string;
  items: T[];
}

export type CollectedView =
  | { kind: "match"; text: string; cells: FactCell[]; url: string | null }
  | { kind: "none"; text: string };

export interface WarningView {
  checklist: ChecklistLine[];
  signs: SignLine[];
  /** Câu khi không có dấu hiệu nào kích hoạt; `null` khi có. */
  noSignsText: string | null;
  /** Dấu hiệu không kích hoạt hoặc chưa đánh giá được, gộp một dòng (#388 AC3); `null` khi cả bảy đều kích hoạt. */
  others: FoldedLines<OtherSignLine> | null;
  /** Chi tiết thường có mà tin không có hoặc chưa rõ: vẫn liệt kê từng mục (#388 AC2). */
  missing: ChecklistLine[];
  /** Chi tiết tin có, gộp một dòng mở ra được (#388 AC2); `null` khi không mục nào có. */
  present: FoldedLines<ChecklistLine> | null;
  collected: CollectedView;
  salaryNote: string | null;
  disclaimer: string;
}

const CHANNEL_LABELS: Readonly<Record<ContactChannel, string>> = {
  company_email: "email công ty",
  company_site: "website công ty",
  phone: "điện thoại",
  zalo: "Zalo",
  telegram: "Telegram",
  personal_email: "email cá nhân",
};

const SIGN_TITLES: Readonly<Record<PostingSignCode, string>> = {
  d1_wide_skills: "Yêu cầu kỹ năng dàn trải",
  d2_specific_heavy: "Nhiều kỹ năng riêng của công ty",
  d3_high_req_low_pay: "Yêu cầu cao, lương thấp",
  d4_reposted: "Tin đăng lại nhiều lần",
  d5_unusual_contact: "Liên hệ chỉ qua ứng dụng chat hoặc email cá nhân",
  d6_fee_first: "Tin nhắc tới phí hoặc đặt cọc",
  d7_no_company: "Tin không nêu tên công ty",
};

const ACTIONS: Readonly<Record<string, string>> = {
  ask_daily_stack: "Hỏi rõ hai, ba công nghệ nhóm thực sự dùng hằng ngày.",
  check_company_stack: "Tìm hiểu công nghệ riêng mà công ty dùng trước khi học thêm cho tin này.",
  compare_pay_before_applying: "So khoảng lương với thị trường trước khi ứng tuyển.",
  check_original_posting: "Mở tin gốc, xem tin còn tuyển không và hỏi vì sao tin được đăng lại.",
  verify_company_channel: "Tìm kênh chính thức của công ty (website, email theo tên miền công ty) trước khi gửi thông tin cá nhân.",
  no_payment_before_verifying: "Không chuyển khoản nào trước khi xác minh được công ty và vị trí.",
  look_up_company: "Hỏi tên công ty và tra cứu công ty trước khi gửi CV.",
};

const UNRATED_TEXT: Readonly<Record<string, string>> = {
  not_enough_data: "Chưa đánh giá được: dữ liệu của vai trò và cấp bậc này chưa đủ mẫu.",
  no_numeric_salary: "Chưa đánh giá được: tin không ghi lương bằng số.",
  not_in_data: "Chưa đánh giá được: tin chưa có trong dữ liệu đã thu thập.",
};
const NOT_TRIGGERED_TEXT = "Không kích hoạt.";
export const OTHERS_TEXT = "Các dấu hiệu còn lại không kích hoạt hoặc chưa đánh giá được";

/** Tên ngắn của từng chi tiết thường có, cho dòng gộp "Tin có: ...". */
const PRESENT_NAMES: Readonly<Record<PostingChecklistItem["code"], string>> = {
  company_named: "tên công ty",
  salary_stated: "lương bằng số",
  duties_described: "mô tả công việc",
  title_matches_level: "chức danh khớp cấp bậc",
};

const MARK: Readonly<Record<"true" | "false" | "null", ChecklistLine["markText"]>> = {
  true: "Có",
  false: "Không có",
  null: "Chưa rõ",
};

function checklistFact(item: PostingChecklistItem, check: PostingCheckData, read: PostingReadData): string {
  const p = item.present;
  switch (item.code) {
    case "company_named":
      return p === null ? "Chưa rõ tin có nêu tên công ty không." : p ? "Tin có nêu tên công ty." : "Tin không nêu tên công ty.";
    case "salary_stated":
      if (p === true) return "Tin có ghi lương bằng số.";
      if (p === false && read.salary_non_numeric) return "Tin có nói về lương nhưng không ghi số, ví dụ ghi là thỏa thuận.";
      return p === false ? "Tin không ghi lương." : "Chưa rõ tin có ghi lương không.";
    case "duties_described":
      return p === null
        ? "Chưa rõ tin có mô tả công việc không."
        : p
          ? "Tin có mô tả công việc sẽ làm."
          : "Tin không mô tả công việc sẽ làm.";
    case "title_matches_level": {
      if (p === null || read.title_level === null) return "Chức danh không cho biết cấp bậc, nên chưa so được.";
      const title = levelLabel(read.title_level);
      return p
        ? `Chức danh ghi cấp ${title}, khớp cấp bậc ${levelLabel(check.level)} đang xem.`
        : `Chức danh ghi cấp ${title}, khác cấp bậc ${levelLabel(check.level)} đang xem.`;
    }
  }
}

const PERCENTILE = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });

function statText(stat: Stat): string {
  return stat.value === null ? "chưa đủ dữ liệu" : PERCENTILE.format(stat.value);
}

function vndMonth(n: number): string {
  return `${formatCount(n)} VND/tháng`;
}

function factCells(fact: PostingSignFact): FactCell[] {
  switch (fact.kind) {
    case "d1_wide_skills":
      return [
        { label: "Số kỹ năng tin yêu cầu", value: formatCount(fact.skill_count) },
        { label: "P90 số kỹ năng của vai trò", value: statText(fact.p90) },
      ];
    case "d2_specific_heavy":
      return [
        { label: "Kỹ năng đã nhận diện", value: formatCount(fact.recognised_count) },
        { label: "Trong đó riêng của công ty", value: formatCount(fact.specific_count) },
      ];
    case "d3_high_req_low_pay":
      return [
        { label: "Số kỹ năng tin yêu cầu", value: formatCount(fact.skill_count) },
        { label: "P75 số kỹ năng của vai trò", value: statText(fact.p75_skill_count) },
        { label: "Lương cao nhất tin ghi", value: vndMonth(fact.salary_ceiling_vnd_month) },
        { label: "Mức lương dùng để so", value: vndMonth(fact.compared_vnd_month) },
        { label: "P25 lương của vai trò", value: fact.p25_salary.value === null ? "chưa đủ dữ liệu" : vndMonth(fact.p25_salary.value) },
      ];
    case "d4_reposted":
      return [
        { label: "Số lần đăng lại", value: formatCount(fact.reposts) },
        { label: "Số snapshot có tin", value: formatCount(fact.snapshots_seen) },
      ];
    case "d5_unusual_contact":
      return [{ label: "Kênh tìm thấy", value: fact.channels.map((c) => CHANNEL_LABELS[c] ?? c).join(", ") }];
    default:
      return [];
  }
}

function quotesOf(fact: PostingSignFact, read: PostingReadData): string[] {
  if (fact.kind === "d5_unusual_contact") {
    return read.contact_quotes.filter((q) => fact.channels.includes(q.channel)).map((q) => q.quote);
  }
  if (fact.kind === "d6_fee_first") return read.fee_mentions.slice(0, fact.quote_count);
  return [];
}

function signLabel(code: PostingSignCode): string {
  return code.slice(0, 2).toUpperCase();
}

function signLine(sign: PostingSign, read: PostingReadData): SignLine | null {
  if (sign.status !== "triggered" || sign.fact === null) return null;
  const action = sign.action !== null ? (ACTIONS[sign.action] ?? "") : "";
  return {
    code: sign.code,
    label: signLabel(sign.code),
    title: SIGN_TITLES[sign.code],
    cells: factCells(sign.fact),
    quotes: quotesOf(sign.fact, read),
    action: action === "" ? CHECK_YOURSELF : `${action} ${CHECK_YOURSELF}`,
  };
}

function collectedView(check: PostingCheckData, read: PostingReadData): CollectedView {
  const counts = check.warnings.collected_match;
  if (counts === null) return { kind: "none", text: NO_MATCH_TEXT };
  const found = read.collected;
  const cells: FactCell[] = [];
  if (found !== null) {
    cells.push({ label: "Trang đăng", value: sourceLabel(found.site) }, { label: "Thấy lần đầu", value: formatDate(found.first_seen) });
  }
  cells.push(
    { label: "Số lần đăng lại", value: formatCount(counts.repost_count) },
    { label: "Số snapshot có tin", value: formatCount(counts.snapshots_seen) },
  );
  return { kind: "match", text: MATCH_TEXT, cells, url: found?.url ?? null };
}

/** Bản nhìn của mục dấu hiệu; `null` khi `warnings` còn `not_ready` (màn giữ mục "đang hoàn thiện"). */
export function buildWarningView(check: PostingCheckData, read: PostingReadData): WarningView | null {
  const warnings = check.warnings;
  if (warnings.status !== "ready") return null;
  const signs = warnings.signs.map((s) => signLine(s, read)).filter((s): s is SignLine => s !== null);
  const others: OtherSignLine[] = warnings.signs
    .filter((s) => s.status !== "triggered")
    .map((s) => ({
      code: s.code,
      label: signLabel(s.code),
      title: SIGN_TITLES[s.code],
      status: s.status as OtherSignLine["status"],
      text: s.status === "not_triggered" ? NOT_TRIGGERED_TEXT : (UNRATED_TEXT[s.reason ?? ""] ?? "Chưa đánh giá được."),
    }));
  const checklist: ChecklistLine[] = warnings.checklist.map((item) => ({
    code: item.code,
    present: item.present,
    markText: MARK[String(item.present) as "true" | "false" | "null"],
    fact: checklistFact(item, check, read),
    check: CHECK_YOURSELF,
  }));
  const present = checklist.filter((c) => c.present === true);
  return {
    checklist,
    signs,
    noSignsText: signs.length === 0 ? NO_SIGNS_TEXT : null,
    others: others.length > 0 ? { text: OTHERS_TEXT, items: others } : null,
    missing: checklist.filter((c) => c.present !== true),
    present: present.length > 0 ? { text: `Tin có: ${present.map((c) => PRESENT_NAMES[c.code]).join(", ")}`, items: present } : null,
    collected: collectedView(check, read),
    salaryNote: warnings.salary_note === "salary_not_stated" ? SALARY_NOTE_TEXT : null,
    disclaimer: SIGNS_DISCLAIMER,
  };
}
