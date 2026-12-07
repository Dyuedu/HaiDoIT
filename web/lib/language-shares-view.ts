/**
 * Mục "Ngoại ngữ" của hồ sơ kỹ năng (#178): dựng chữ hiển thị từ envelope của `GET /api/v1/language-shares`.
 *
 * Không tính số mới (AD-22): phần trăm là `share.value` đã chia ở máy chủ (ba phần cộng đúng 1,0) qua `formatPercent`; số tin là
 * `count` của API; độ rộng từng phần của thanh là chính `share.value` (flex-grow), không phép tính nào. Câu trên màn không chứa số
 * (DEC-6) ngoài dòng "Chưa đủ dữ liệu (n/min_sample)" và ô số riêng của từng phần.
 */

import { NOT_ENOUGH_DATA, formatCount, formatDate, formatPercent } from "./city-shares-view";
import {
  LEVEL_KEYS,
  type LanguageCode,
  type LanguageSharesEnvelope,
  type LevelKey,
} from "./language-shares";
import { sourcesText } from "./source-labels";

export const LANGUAGE_NAMES: Readonly<Record<LanguageCode, string>> = {
  english: "Tiếng Anh",
  japanese: "Tiếng Nhật",
};

export const LEVEL_LABELS: Readonly<Record<LevelKey, string>> = {
  required: "Bắt buộc",
  plus: "Điểm cộng",
  absent: "Không nhắc",
};

/** Chú thích mục. Không câu nào khuyên bỏ một ngoại ngữ. */
export const LANGUAGE_NOTE =
  "Tin nêu ngoại ngữ là lợi thế hay ưu tiên được tính ở mức điểm cộng, không phải bắt buộc. Chỉ tính tin mới vào nghề (Intern, Fresher, Junior).";

export interface LanguagePart {
  key: LevelKey;
  label: string;
  /** "40,0%". */
  percentText: string;
  /** "21": số tin theo API. */
  countText: string;
  /** Tỷ lệ của API, dùng làm `flex-grow` của đoạn thanh. */
  grow: number;
}

export interface LanguageLine {
  language: LanguageCode;
  name: string;
  parts: LanguagePart[];
  /** Mô tả thanh cho trình đọc màn hình: "Tiếng Anh: Bắt buộc 40,0%, Điểm cộng 25,0%, Không nhắc 35,0%". */
  summary: string;
}

export interface LanguageSharesView {
  /** `null` khi đủ mẫu; "Chưa đủ dữ liệu (X/30)" khi dưới ngưỡng. */
  notEnoughText: string | null;
  lines: LanguageLine[];
  /** "Đọc được 20/140 tin entry" khi chỉ đọc được một phần số tin entry của vai trò; `null` khi đọc đủ. Hiện cạnh cả tỷ trọng lẫn câu "Chưa đủ dữ liệu". */
  readText: string | null;
  /** "Tính trên 52 tin". */
  nText: string;
  /** "03/11/2026". */
  dateText: string;
  sourcesText: string;
}

/** "chưa đủ dữ liệu" của cả repo, viết hoa chữ đầu cho đầu câu: "Chưa đủ dữ liệu (20/30)". */
export function notEnoughLanguageText(n: number, minSample: number): string {
  return `${NOT_ENOUGH_DATA.charAt(0).toLocaleUpperCase("vi")}${NOT_ENOUGH_DATA.slice(1)} (${n}/${minSample})`;
}

export function buildLanguageSharesView(envelope: LanguageSharesEnvelope): LanguageSharesView {
  const { data, meta } = envelope;
  const lines = data.languages.map((lang): LanguageLine => {
    const parts = LEVEL_KEYS.map((key): LanguagePart => {
      const bucket = lang[key];
      return {
        key,
        label: LEVEL_LABELS[key],
        percentText: formatPercent(bucket.share.value as number),
        countText: formatCount(bucket.count),
        grow: bucket.share.value as number,
      };
    });
    const name = LANGUAGE_NAMES[lang.language];
    return { language: lang.language, name, parts, summary: `${name}: ${parts.map((p) => `${p.label} ${p.percentText}`).join(", ")}` };
  });
  return {
    notEnoughText: data.status === "not_enough_data" ? notEnoughLanguageText(data.n, meta.thresholds.min_sample) : null,
    lines,
    readText: data.n < data.n_entry ? `Đọc được ${formatCount(data.n)}/${formatCount(data.n_entry)} tin entry` : null,
    nText: `Tính trên ${formatCount(data.n)} tin`,
    dateText: formatDate(meta.snapshot_date),
    sourcesText: sourcesText(meta.sources),
  };
}
