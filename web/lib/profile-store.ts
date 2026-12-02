/**
 * Hồ sơ trình duyệt cho `useSyncExternalStore` (#206). Bọc `readProfile`/`writeProfile` của `haido-keys.ts` (AD-23:
 * file này không gọi `localStorage`).
 *
 * - Server render và lần hydrate đầu dùng `EMPTY_PROFILE`, nên HTML không lệch giữa server và trình duyệt.
 * - Trình duyệt đọc hồ sơ một lần rồi giữ bản đọc được; `saveProfile` ghi xuống và báo các màn đang nghe.
 * - Trình duyệt chặn bộ nhớ thì `writeProfile` trả `false` nhưng bản giữ trong bộ nhớ vẫn đổi, nên tick còn trong phiên.
 * - Khi không còn màn nào nghe (rời trang), bản giữ bị bỏ: mở lại trang thì đọc lại từ bộ nhớ.
 */

import {
  EMPTY_PROFILE,
  type GapDecision,
  MAX_PROFILE_SKILLS,
  type Profile,
  clearHaidoData,
  readGapDecisions,
  readProfile,
  writeGapDecisions,
  writeProfile,
} from "./haido-keys";

export type GapDecisions = Readonly<Record<string, GapDecision>>;

const EMPTY_GAPS: GapDecisions = Object.freeze({});

let cached: Profile | null = null;
let cachedGaps: GapDecisions | null = null;
const listeners = new Set<() => void>();

export function subscribeProfile(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0) {
      cached = null;
      cachedGaps = null;
    }
  };
}

export function getProfileSnapshot(): Profile {
  cached ??= readProfile();
  return cached;
}

export function getServerProfileSnapshot(): Profile {
  return EMPTY_PROFILE;
}

/** Ghi hồ sơ và báo các màn đang nghe. Trả `false` khi trình duyệt không cho lưu (hồ sơ vẫn đổi trong phiên). */
export function saveProfile(next: Profile): boolean {
  cached = { ...next, skills: [...new Set(next.skills)].slice(0, MAX_PROFILE_SKILLS) };
  const stored = writeProfile(cached);
  for (const listener of listeners) listener();
  return stored;
}

/** Câu trả lời cho kỹ năng CV còn thiếu (#200), cùng cơ chế nghe với hồ sơ. Server và lần hydrate đầu: rỗng. */
export function getGapSnapshot(): GapDecisions {
  cachedGaps ??= readGapDecisions();
  return cachedGaps;
}

export function getServerGapSnapshot(): GapDecisions {
  return EMPTY_GAPS;
}

/** Ghi câu trả lời và báo các màn đang nghe. Trả `false` khi trình duyệt không cho lưu. */
export function saveGapDecisions(next: Record<string, GapDecision>): boolean {
  cachedGaps = { ...next };
  const stored = writeGapDecisions(cachedGaps);
  for (const listener of listeners) listener();
  return stored;
}

/** Xóa toàn bộ dữ liệu trang đã lưu trên trình duyệt (#209) và đặt lại trạng thái. */
export function clearAllProfileData(): void {
  clearHaidoData();
  cached = { v: EMPTY_PROFILE.v, role: null, level: null, skills: [] };
  cachedGaps = EMPTY_GAPS;
  for (const listener of listeners) listener();
}
