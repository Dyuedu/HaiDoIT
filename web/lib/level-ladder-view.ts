/**
 * Màn "Từ Intern lên Lead" (#118, #192): dựng chữ hiển thị từ envelope của `GET /api/v1/level-ladder`.
 *
 * Không tính số mới, không sắp xếp lại (AD-22): số tin là `count` của API, phần trăm là `value` của API qua `formatPercent`,
 * "X/30" là `n_scanned` và `min_sample` của API. Không có chữ nào về thời gian hay khả năng lên cấp (AC5).
 */

import {
  type SnapshotCaption,
  filtersText,
  formatCount,
  formatPercent,
  snapshotCaption,
} from "./city-shares-view";
import { levelLabel, roleLabel } from "./labels";
import { SKILL_PROFILE_PATH } from "./newcomer-roles-view";
import { type LadderPay, type LevelLadderEnvelope } from "./level-ladder";

export const LADDER_TITLE = "Từ Intern lên Lead";
export const LADDER_NOTE = "Đây là mô tả tin tuyển dụng hiện có, không phải dự đoán.";
export const LADDER_STEP_EMPTY = "Không có kỹ năng nào tăng tỷ lệ ở bước này.";
export const LADDER_NOT_ENOUGH = "Chưa đủ dữ liệu";
/** Ghi chú dưới bảng (#191, DEC-10): lương đăng tuyển, không phải lương thực nhận. */
export const LADDER_PAY_NOTE =
  "Lương đăng tuyển (VND mỗi tháng) từ các nguồn có công bố, không phải lương thực nhận. Chưa gồm tin ghi lương bằng USD.";
export const LADDER_PAY_HEADER = "Lương đăng tuyển";

const MILLIONS = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 2 });

/** VND → "17,25" (đơn vị triệu). Chỉ đổi đơn vị để in; không làm tròn thêm ngoài hai chữ số thập phân. */
function formatMillions(vnd: number): string {
  return MILLIONS.format(vnd / 1_000_000);
}

export interface LadderLevelRow {
  key: string;
  /** "Intern". */
  label: string;
  /** "13 tin". */
  countText: string;
  /** "Lương đăng tuyển: 12–17,25 triệu, trung vị 15 triệu (30/32 tin ghi lương)" hoặc "Lương: chưa đủ dữ liệu (13/30 tin ghi lương)". */
  payText: string;
}

export interface LadderSkillLine {
  key: string;
  /** Tên kỹ năng của từ vựng: "Docker". Không thuộc chữ AC5 (vd. "Quản lý thời gian"), nên màn đánh dấu riêng. */
  name: string;
  /** Phần sau tên: ": 21,9% → 50,0%". */
  suffix: string;
  /** "Docker: 21,9% → 50,0%" = `name` + `suffix`. */
  text: string;
}

export interface LadderStepView {
  key: string;
  /** "Junior → Mid". */
  title: string;
  /** "Chưa đủ dữ liệu (Intern 13/30) (Fresher 7/30)" khi chưa đủ mẫu; `null` khi `ok`. */
  notEnoughText: string | null;
  /** `LADDER_STEP_EMPTY` khi `ok` mà không có kỹ năng nào; `null` ở các ca khác. */
  emptyText: string | null;
  skills: LadderSkillLine[];
}

export interface LevelLadderView {
  heading: string;
  /** "Số tin theo cấp bậc của vai trò, toàn quốc". Không có chữ số (DEC-6, #132). */
  subText: string;
  /** Ô số riêng của câu trên: "Tính trên 157 tin". */
  nText: string;
  levels: LadderLevelRow[];
  steps: LadderStepView[];
  note: string;
  payNote: string;
  backHref: string;
  caption: SnapshotCaption;
}

function payText(pay: LadderPay, count: number, minSample: number): string {
  if (pay.status !== "ok") return `Lương: chưa đủ dữ liệu (${formatCount(pay.n_stated)}/${formatCount(minSample)} tin ghi lương)`;
  const [low, mid, high] = [pay.p25, pay.p50, pay.p75].map((s) => formatMillions(s.value as number));
  const range = low === high ? low : `${low}–${high}`; // P25 = P75 (hoặc cùng làm tròn): một giá trị, không "20–20"
  return `Lương đăng tuyển: ${range} triệu, trung vị ${mid} triệu (${formatCount(pay.n_stated)}/${formatCount(count)} tin ghi lương)`;
}

export function buildLevelLadderView(envelope: LevelLadderEnvelope): LevelLadderView {
  const { data, meta } = envelope;
  const minSample = meta.thresholds.min_sample;
  const byLevel = new Map(data.levels.map((l) => [l.level, l]));
  const steps = data.steps.map((step): LadderStepView => {
    const under = [step.lower, step.upper].flatMap((code) => {
      const l = byLevel.get(code);
      return l && l.n_scanned < minSample
        ? [`(${levelLabel(l.level)} ${formatCount(l.n_scanned)}/${formatCount(minSample)})`]
        : [];
    });
    const notEnough = step.status === "not_enough_data";
    return {
      key: `${step.lower}-${step.upper}`,
      title: `${levelLabel(step.lower)} → ${levelLabel(step.upper)}`,
      notEnoughText: notEnough ? `${LADDER_NOT_ENOUGH} ${under.join(" ")}`.trim() : null,
      emptyText: !notEnough && step.skills.length === 0 ? LADDER_STEP_EMPTY : null,
      skills: step.skills.map((s) => {
        const suffix = `: ${formatPercent(s.lower.value as number)} → ${formatPercent(s.upper.value as number)}`;
        return { key: s.skill.code, name: s.skill.name, suffix, text: `${s.skill.name}${suffix}` };
      }),
    };
  });
  return {
    heading: `${LADDER_TITLE}: ${roleLabel(data.role)}`,
    subText: "Số tin theo cấp bậc của vai trò, toàn quốc",
    nText: `Tính trên ${formatCount(data.n_total)} tin`,
    levels: data.levels.map((l) => ({
      key: l.level,
      label: levelLabel(l.level),
      countText: `${formatCount(l.count)} tin`,
      payText: payText(l.pay, l.count, minSample),
    })),
    steps,
    note: LADDER_NOTE,
    payNote: LADDER_PAY_NOTE,
    backHref: `${SKILL_PROFILE_PATH}?role=${encodeURIComponent(data.role)}`,
    caption: snapshotCaption(meta, filtersText([roleLabel(data.role), "Toàn quốc"])),
  };
}
