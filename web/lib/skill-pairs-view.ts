/**
 * Màn "Kỹ năng hay đi cùng nhau" (#117, #186): dựng chữ hiển thị từ envelope của `GET /api/v1/skill-pairs`.
 *
 * Không tính số mới, không sắp xếp lại (AD-22): phần trăm là `share.value` của API qua `formatPercent`; số tin là `count` và `n` của API.
 * Câu không chứa số (DEC-6, #132); số chỉ nằm trong ô số riêng: dòng của từng cặp, `nText` và dòng "Chưa đủ dữ liệu (n/min_sample)".
 */

import {
  ANY_YEARS_TEXT,
  NOT_ENOUGH_DATA,
  type SnapshotCaption,
  filtersText,
  formatCount,
  formatPercent,
  snapshotCaption,
} from "./city-shares-view";
import { levelLabel, roleLabel } from "./labels";
import { SKILL_PROFILE_PATH } from "./newcomer-roles-view";
import { type SkillPairsEnvelope, skillPairsHref } from "./skill-pairs";

export const PAIRS_HEADING = "Kỹ năng hay đi cùng nhau";
export const PAIRS_EMPTY = "Chưa thấy cặp nào trong dữ liệu hiện có.";
export const ALL_PAIRS_TEXT = "Xem mọi cặp của vai trò";

export interface SkillPairLine {
  key: string;
  /** "Java + Spring Boot"; khi lọc chỉ ghi kỹ năng còn lại ("Spring Boot"). */
  title: string;
  /** "46,1% tin có cả hai (41/89)". */
  detailText: string;
}

export interface SkillPairsView {
  heading: string;
  /** "Trong các tin entry-level (Intern, Fresher, Junior) của Backend". Không có chữ số (DEC-6, #132). */
  subText: string;
  /** Ô số riêng của câu trên: "Tính trên 89 tin". */
  nText: string;
  /** "Chưa đủ dữ liệu (20/30)" khi dưới ngưỡng; `null` khi đủ mẫu. */
  notEnoughText: string | null;
  /** Câu thay danh sách khi đủ mẫu mà không có cặp nào; `null` khi có dòng hoặc dưới ngưỡng. */
  emptyText: string | null;
  rows: SkillPairLine[];
  /** Về hồ sơ kỹ năng của vai trò. */
  backHref: string;
  /** Khi lọc: liên kết bỏ `skill`; `null` khi không lọc. */
  allPairsHref: string | null;
  allPairsText: string;
  caption: SnapshotCaption;
}

const NOT_ENOUGH_CAP = `${NOT_ENOUGH_DATA.charAt(0).toLocaleUpperCase("vi")}${NOT_ENOUGH_DATA.slice(1)}`;

/** "Chưa đủ dữ liệu (20/30)". */
export function notEnoughPairsText(n: number, minSample: number): string {
  return `${NOT_ENOUGH_CAP} (${formatCount(n)}/${formatCount(minSample)})`;
}

export function buildSkillPairsView(envelope: SkillPairsEnvelope): SkillPairsView {
  const { data, meta } = envelope;
  const filtered = data.skill !== null;
  const notEnough = data.status === "not_enough_data";
  const rows = data.pairs.map((pair): SkillPairLine => {
    const [a, b] = pair.skills;
    const countText = `${formatCount(pair.count)}/${formatCount(data.n)}`;
    const detailText =
      pair.share.display === "null_data" || pair.share.value === null
        ? `${NOT_ENOUGH_CAP} (${countText})`
        : `${formatPercent(pair.share.value)} tin có cả hai (${countText})`;
    // Khi lọc, hiện kỹ năng khác với kỹ năng lọc (không tin vị trí trong `skills`); không tìm được thì lùi về `skills[1]`.
    const other = data.skill ? (pair.skills.find((s) => s.code !== data.skill?.code) ?? b) : b;
    return { key: `${a.code}+${b.code}`, title: filtered ? other.name : `${a.name} + ${b.name}`, detailText };
  });
  return {
    heading: data.skill ? `Kỹ năng hay đi cùng ${data.skill.name}` : PAIRS_HEADING,
    subText: `Trong các tin entry-level (Intern, Fresher, Junior) của ${roleLabel(data.role)}`,
    nText: `Tính trên ${formatCount(data.n)} tin`,
    notEnoughText: notEnough ? notEnoughPairsText(data.n, meta.thresholds.min_sample) : null,
    emptyText: !notEnough && rows.length === 0 ? PAIRS_EMPTY : null,
    rows,
    backHref: `${SKILL_PROFILE_PATH}?role=${encodeURIComponent(data.role)}`,
    allPairsHref: filtered ? skillPairsHref(data.role) : null,
    allPairsText: ALL_PAIRS_TEXT,
    caption: snapshotCaption(meta, filtersText([roleLabel(data.role), levelLabel("entry"), ANY_YEARS_TEXT])),
  };
}
