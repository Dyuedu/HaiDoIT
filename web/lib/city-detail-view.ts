/**
 * Hàm thuần: envelope `city-detail` → những gì panel chi tiết thành phố hiện (#182).
 *
 * Không tự tính số nào (AD-22). Chỉ đọc `share.value`, `share.display`, `meta.cells[cell_id].n`,
 * `meta.thresholds.min_sample` và `workModelStated`; không cộng, không chia, không so `n` với ngưỡng, không sắp xếp lại.
 * Làm tròn đúng một lần, ở `formatPercent` của `city-shares-view`.
 */

import { type CityDetailEnvelope, type CityDetailRoleRow, roleProfileHref, workModelStated } from "./city-detail";
import type { Stat } from "./city-shares";
import {
  type SnapshotCaption,
  filtersText,
  formatCount,
  formatPercent,
  lowSampleNoteText,
  roleFilterLabel,
  snapshotCaption,
  yearsFilterLabel,
  NOT_ENOUGH_DATA,
} from "./city-shares-view";
import { cityLabel, levelLabel, roleLabel } from "./labels";

/** Lưu ý cố định của `note = unstated_not_onsite`: tin không ghi kiểu làm việc không phải onsite (AC2 của #116). */
export const WORK_MODEL_CAVEAT = "Tin không ghi kiểu làm việc được tính là “không ghi”, không tính là làm tại văn phòng.";
/** Nhấn mạnh khi `mostly_unstated`. */
export const MOSTLY_UNSTATED_TEXT = "Phần lớn tin ở đây không ghi kiểu làm việc.";
export const NOT_MEASURED_TEXT = "Chưa đo kiểu làm việc cho snapshot này";

const WORK_LABELS = {
  remote: "Làm từ xa",
  hybrid: "Kết hợp (hybrid)",
  onsite: "Tại văn phòng",
  unstated: "Không ghi",
} as const;

export interface DetailRoleLine {
  role: string;
  label: string;
  /** Hồ sơ kỹ năng của vai trò (#111), ở cấp bậc của envelope. */
  href: string;
  /** `share.value` nguyên: độ rộng thanh = value × 100%. */
  value: number;
  percent: string;
  nText: string;
  /** `share.display = low_sample_shown`. */
  lowSample: boolean;
  lowSampleNote: string | null;
}

export interface DetailEntry {
  shown: boolean;
  /** "56,7% tin là Intern, Fresher, Junior", hoặc câu chưa đủ dữ liệu. */
  text: string;
  /** Số tin của thành phố (ô mọi cấp), mẫu số của tỷ lệ. */
  nText: string;
  lowSampleNote: string | null;
}

export interface DetailWorkRow {
  key: keyof typeof WORK_LABELS;
  label: string;
  /** `null` khi chưa đủ dữ liệu. */
  value: number | null;
  shown: boolean;
  /** Phần trăm, hoặc "chưa đủ dữ liệu (X/30 tin có ghi kiểu làm việc)". */
  text: string;
  lowSampleNote: string | null;
}

export interface DetailWorkModel {
  measured: boolean;
  rows: DetailWorkRow[];
  /** Lưu ý cố định; `null` khi chưa đo. */
  caveat: string | null;
  /** Câu nhấn mạnh khi `mostly_unstated`; ngược lại `null`. */
  mostlyUnstated: string | null;
  /** Câu "Chưa đo ..." khi `not_measured`; ngược lại `null`. */
  notMeasured: string | null;
}

export interface CityDetailView {
  city: string;
  cityLabel: string;
  heading: string;
  roles: DetailRoleLine[];
  entry: DetailEntry;
  workModel: DetailWorkModel;
  caption: SnapshotCaption;
}

function toRoleLine(row: CityDetailRoleRow, envelope: CityDetailEnvelope): DetailRoleLine {
  const n = envelope.meta.cells[row.cell_id].n;
  const lowSample = row.share.display === "low_sample_shown";
  return {
    role: row.role,
    label: roleLabel(row.role),
    href: roleProfileHref(row.role, envelope.data.level),
    value: row.share.value,
    percent: formatPercent(row.share.value),
    nText: formatCount(n),
    lowSample,
    lowSampleNote: lowSample ? lowSampleNoteText(n, envelope.meta.thresholds.min_sample) : null,
  };
}

function toEntry(envelope: CityDetailEnvelope): DetailEntry {
  const { entry_share: entry } = envelope.data;
  const { meta } = envelope;
  const n = meta.cells[entry.all_cell_id].n;
  const nText = formatCount(n);
  if (entry.share.value === null) {
    return { shown: false, text: "Chưa đủ dữ liệu về tỷ lệ tin Intern, Fresher, Junior", nText, lowSampleNote: null };
  }
  return {
    shown: true,
    text: `${formatPercent(entry.share.value)} tin là Intern, Fresher, Junior`,
    nText,
    lowSampleNote:
      entry.share.display === "low_sample_shown" ? lowSampleNoteText(n, meta.thresholds.min_sample) : null,
  };
}

function toWorkModel(envelope: CityDetailEnvelope): DetailWorkModel {
  const work = envelope.data.work_model;
  const { meta } = envelope;
  if (work.status === "not_measured") {
    return { measured: false, rows: [], caveat: null, mostlyUnstated: null, notMeasured: NOT_MEASURED_TEXT };
  }
  const stated = workModelStated(envelope);
  const n = meta.cells[work.cell_id].n;
  const toRow = (key: keyof typeof WORK_LABELS): DetailWorkRow => {
    const stat = work[key] as Stat;
    const value = stat.value;
    return {
      key,
      label: WORK_LABELS[key],
      value,
      shown: value !== null,
      text:
        value === null
          ? `${NOT_ENOUGH_DATA} (${formatCount(stated as number)}/${formatCount(meta.thresholds.min_sample)} tin có ghi kiểu làm việc)`
          : formatPercent(value),
      lowSampleNote:
        stat.display === "low_sample_shown" ? lowSampleNoteText(n, meta.thresholds.min_sample) : null,
    };
  };
  return {
    measured: true,
    rows: [toRow("remote"), toRow("hybrid"), toRow("onsite"), toRow("unstated")],
    caveat: WORK_MODEL_CAVEAT,
    mostlyUnstated: work.mostly_unstated ? MOSTLY_UNSTATED_TEXT : null,
    notMeasured: null,
  };
}

export function buildCityDetailView(envelope: CityDetailEnvelope): CityDetailView {
  const { data, meta } = envelope;
  const label = cityLabel(data.city);
  const scope = [roleFilterLabel(data.role ?? "all"), levelLabel(data.level), yearsFilterLabel(data.years)];
  return {
    city: data.city,
    cityLabel: label,
    heading: `Chi tiết ${label}`,
    roles: data.roles.map((row) => toRoleLine(row, envelope)),
    entry: toEntry(envelope),
    workModel: toWorkModel(envelope),
    caption: snapshotCaption(meta, filtersText(scope)),
  };
}
