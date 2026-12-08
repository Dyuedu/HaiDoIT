/**
 * Hàm thuần của màn "Soi tin" (#233, #236, #237; story #124): kết quả bước một và envelope bước hai → những gì màn hiện.
 *
 * Không tự tính số nào (AD-22). Phần trăm mức khớp, số có/tổng của nhóm và tỷ lệ nhắc đều là giá trị của API; ở đây chỉ định dạng
 * (`formatPercent`, `formatCount` của `city-shares-view`). Chữ dán không đi qua đây: bước một trả mã và số, màn không giữ chữ.
 */

import { formatCount, formatDate, formatPercent } from "./city-shares-view";
import { sourcesText } from "./source-labels";
import type {
  PostingCheckEnvelope,
  PostingError,
  PostingGroup,
  PostingMatchedSkill,
  PostingReadData,
  PostingReason,
} from "./posting";

/** Trần `text` của `POST /api/v1/posting-reads` (`haido_api/schemas/posting.py`, `maxLength` trong `docs/api/openapi.json`). */
export const MAX_TEXT_CHARS = 20000;

export const NOT_STORED_NOTE = "Nội dung bạn dán không được lưu.";
export const DISCLAIMER = "Đây là so sánh với thị trường, không phải lời khuyên nộp hay không nộp.";

const GROUP_LABELS: Readonly<Record<PostingGroup, string>> = {
  core: "Cốt lõi",
  common: "Phổ biến",
  specific: "Riêng công ty",
};

export interface TextCounter {
  /** "1.240 / 20.000 ký tự". */
  text: string;
  over: boolean;
  /** Câu nêu giới hạn khi vượt trần; ngược lại `null`. */
  limitNote: string | null;
}

export function textCounter(length: number): TextCounter {
  const over = length > MAX_TEXT_CHARS;
  return {
    text: `${formatCount(length)} / ${formatCount(MAX_TEXT_CHARS)} ký tự`,
    over,
    limitNote: over ? `Nội dung vượt giới hạn ${formatCount(MAX_TEXT_CHARS)} ký tự. Hãy rút gọn rồi soi lại.` : null,
  };
}

export interface ReadRefusal {
  title: string;
  text: string;
}

const REFUSALS: Readonly<Record<PostingReason, string>> = {
  not_posting: "Nội dung bạn dán không giống một tin tuyển dụng, nên không có gì để so với thị trường.",
  too_short: "Nội dung bạn dán quá ngắn để nhận ra là tin tuyển dụng. Hãy dán cả tin, gồm yêu cầu và kỹ năng.",
  not_it: "Tin này có vẻ không thuộc lĩnh vực IT, nên Hải Đồ IT chưa có số thị trường để so.",
};

/** Lời từ chối khi bước một không nhận ra tin (#236); `null` khi là tin. Không có kỹ năng nào được đánh dấu. */
export function buildReadRefusal(read: PostingReadData): ReadRefusal | null {
  if (read.is_posting) return null;
  const reason = read.reason ?? "not_posting";
  return { title: "Không tìm thấy tin tuyển dụng", text: REFUSALS[reason] };
}

export interface SkillLine {
  code: string;
  name: string;
  /** "65,6% tin nhắc", hoặc "chưa đủ dữ liệu". */
  rateText: string;
  /** "✓ Có" hoặc "✗ Thiếu"; `null` khi không có hồ sơ. */
  mark: string | null;
}

export interface SkillSection {
  group: PostingGroup | null;
  label: string;
  skills: SkillLine[];
}

export interface GroupLine {
  group: PostingGroup;
  label: string;
  /** "3/4" khi có hồ sơ, "4 kỹ năng" khi không. */
  countText: string;
}

export interface PendingSection {
  title: string;
  text: string;
}

export interface CheckFooter {
  /** Số tin của ô đã dùng, kiểu Việt Nam. */
  nText: string;
  snapshotDate: string;
  sources: string;
  notes: { code: string; text: string }[];
  disclaimer: string;
}

export interface NextStepLine {
  code: string;
  name: string;
  /** "Cốt lõi", "Phổ biến", "Riêng công ty"; `null` khi ô chưa đủ mẫu để chia nhóm. */
  groupLabel: string | null;
  /** "50% tin nhắc", hoặc "chưa đủ dữ liệu". */
  rateText: string;
  /** Lộ trình học của vai trò và cấp của tin, mở ở kỹ năng này: `/co-van?role=&level=&skill=` (#217, #153). */
  href: string;
}

export interface CheckView {
  hasProfile: boolean;
  /** Nhãn quay về ô rộng hơn (`meta.cells[cell_id].fallback_label`), hoặc `null`. */
  fallbackLabel: string | null;
  /** Câu cho `not_enough_data` và `no_skills`; ngược lại `null`. */
  notice: string | null;
  /** Mức khớp "75%"; `null` khi không có hồ sơ hoặc không `ready`. */
  level: string | null;
  groups: GroupLine[];
  sections: SkillSection[];
  /** Tên các kỹ năng nên đặt đầu CV. */
  cvFirst: string[];
  /** Kỹ năng hồ sơ thiếu, đúng thứ tự `data.next_steps` của máy chủ (#387); rỗng khi không có hồ sơ. */
  nextSteps: NextStepLine[];
  pending: PendingSection[];
  footer: CheckFooter;
}

function rateText(skill: PostingMatchedSkill): string {
  return skill.rate.value === null ? "chưa đủ dữ liệu" : `${formatPercent(skill.rate.value)} tin nhắc`;
}

function toLine(skill: PostingMatchedSkill): SkillLine {
  return {
    code: skill.skill.code,
    name: skill.skill.name_vi,
    rateText: rateText(skill),
    mark: skill.have === null ? null : skill.have ? "✓ Có" : "✗ Thiếu",
  };
}

const NOT_ENOUGH_NOTICE = "Hiện chưa đủ tin đăng để chia kỹ năng thành nhóm cho vai trò và cấp bậc này. Các kỹ năng của tin vẫn được liệt kê.";
const NO_SKILLS_NOTICE = "Tin này không nêu kỹ năng nào đã biết, nên chưa có gì để khớp.";
/** Mục `market` (#125) và `warnings` (#126) giờ là component riêng (MarketComparison, WarningChecklist), tự hiện "đang hoàn thiện"
 * khi chưa `ready`; danh sách mục chờ để trống. */
const PENDING: readonly PendingSection[] = [];

/** Link lộ trình học của vai trò và cấp đang xem, mở ở một kỹ năng (trang `/co-van`, #217; tham số `skill` của #153). */
export function learningPathHref(role: string, level: string, skill: string): string {
  return `/co-van?${new URLSearchParams({ role, level, skill }).toString()}`;
}

function nextStepsOf(envelope: PostingCheckEnvelope): NextStepLine[] {
  const { data } = envelope;
  if (!data.has_profile) return [];
  const byCode = new Map(data.match.skills.map((s) => [s.skill.code, s]));
  const lines: NextStepLine[] = [];
  for (const code of data.next_steps ?? []) {
    const skill = byCode.get(code);
    if (!skill) continue;
    lines.push({
      code,
      name: skill.skill.name_vi,
      groupLabel: skill.group === null ? null : GROUP_LABELS[skill.group],
      rateText: rateText(skill),
      href: learningPathHref(data.role, data.level, code),
    });
  }
  return lines;
}

export function buildCheckView(envelope: PostingCheckEnvelope): CheckView {
  const { data, meta } = envelope;
  const { match } = data;
  const cell = meta.cells[data.cell_id];
  const byCode = new Map(match.skills.map((s) => [s.skill.code, s.skill.name_vi]));

  const sections: SkillSection[] = [];
  if (match.status === "ready") {
    for (const group of ["core", "common", "specific"] as const) {
      const skills = match.skills.filter((s) => s.group === group).map(toLine);
      if (skills.length > 0) sections.push({ group, label: GROUP_LABELS[group], skills });
    }
  } else if (match.status === "not_enough_data" && match.skills.length > 0) {
    sections.push({ group: null, label: "Kỹ năng trong tin", skills: match.skills.map(toLine) });
  }

  return {
    hasProfile: data.has_profile,
    fallbackLabel: cell?.fallback_label ?? null,
    notice: match.status === "not_enough_data" ? NOT_ENOUGH_NOTICE : match.status === "no_skills" ? NO_SKILLS_NOTICE : null,
    level: match.level === null ? null : `${formatCount(match.level.percent)}%`,
    groups: match.groups.map((g) => ({
      group: g.group,
      label: GROUP_LABELS[g.group],
      countText: g.had === null ? `${formatCount(g.total)} kỹ năng` : `${formatCount(g.had)}/${formatCount(g.total)}`,
    })),
    sections,
    cvFirst: match.cv_first.map((code) => byCode.get(code) ?? code),
    nextSteps: nextStepsOf(envelope),
    pending: PENDING.map((p) => ({ ...p })),
    footer: {
      nText: cell ? formatCount(cell.n) : "",
      snapshotDate: formatDate(meta.snapshot_date),
      sources: sourcesText(meta.sources),
      notes: meta.coverage_notes.map((n) => ({ code: n.code, text: n.text })),
      disclaimer: DISCLAIMER,
    },
  };
}

export interface ErrorView {
  text: string;
  /** Có nút "Thử lại" hay không. */
  retry: boolean;
}

const TEMPORARY = "Tạm thời chưa soi được tin. Lỗi này tạm thời, hãy thử lại sau ít phút.";
const GENERIC = "Có lỗi khi soi tin. Hãy thử lại.";

/** Lỗi thành câu tiếng Việt (#237). Có Thử lại hay không theo `error.retryable` (`unknown_cell`, `text_too_long`, `invalid_query` thử lại vẫn ra đúng lỗi đó). */
export function errorView(error: PostingError | { kind: "unreadable" }): ErrorView {
  if (error.kind === "unreadable") return { text: GENERIC, retry: true };
  const retry = error.retryable;
  switch (error.code) {
    case "text_too_long":
      return { text: `Nội dung dán vượt giới hạn ${formatCount(MAX_TEXT_CHARS)} ký tự. Hãy rút gọn rồi dán lại.`, retry };
    case "rate_limited":
      return { text: "Bạn gửi hơi nhiều lần trong thời gian ngắn. Hãy đợi một lúc rồi thử lại.", retry };
    case "unknown_cell":
      return { text: "Hiện chưa có số cho vai trò và cấp bậc này. Hãy đổi vai trò hoặc cấp bậc ở phía trên.", retry };
    case "read_unavailable":
    case "check_unavailable":
    case "read_failed":
    case "read_timeout":
      return { text: TEMPORARY, retry };
    default:
      return { text: GENERIC, retry };
  }
}
