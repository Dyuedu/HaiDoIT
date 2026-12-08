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
import { type LevelLadderEnvelope } from "./level-ladder";

export const LADDER_TITLE = "Từ Intern lên Lead";
export const LADDER_NOTE = "Đây là mô tả tin tuyển dụng hiện có, không phải dự đoán.";
export const LADDER_STEP_EMPTY = "Không có kỹ năng nào tăng tỷ lệ ở bước này.";
export const LADDER_NOT_ENOUGH = "Chưa đủ dữ liệu";

export interface LadderLevelRow {
  key: string;
  /** "Intern". */
  label: string;
  /** "13 tin". */
  countText: string;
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
  /** "Số tin theo cấp bậc, toàn quốc, trong 157 tin của vai trò". */
  subText: string;
  levels: LadderLevelRow[];
  steps: LadderStepView[];
  note: string;
  backHref: string;
  caption: SnapshotCaption;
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
    subText: `Số tin theo cấp bậc, toàn quốc, trong ${formatCount(data.n_total)} tin của vai trò`,
    levels: data.levels.map((l) => ({ key: l.level, label: levelLabel(l.level), countText: `${formatCount(l.count)} tin` })),
    steps,
    note: LADDER_NOTE,
    backHref: `${SKILL_PROFILE_PATH}?role=${encodeURIComponent(data.role)}`,
    caption: snapshotCaption(meta, filtersText([roleLabel(data.role), "Toàn quốc"])),
  };
}
