/**
 * Hợp đồng biên trình duyệt (AD-23, #205): danh sách khóa `localStorage` đóng và hồ sơ kỹ năng.
 *
 * Đây là file duy nhất của web được gọi `localStorage` (cổng AD-23 trong `tools/gates` chặn
 * mọi chỗ khác). Thêm khóa mới thì thêm vào `HAIDO_KEYS` ở đây, với tiền tố `haido:`.
 * "Xóa hồ sơ" xóa theo tiền tố, nên nó đúng cả với khóa thêm về sau.
 *
 * Mã kỹ năng cùng định dạng với `haido_core/vocab/skills.py`. Danh sách kỹ năng lấy từ
 * `GET /api/v1/skills`. Web không cộng, chia hay đếm trên mã kỹ năng (AD-22).
 */

export const HAIDO_PREFIX = "haido:";

/** Danh sách khóa đóng. */
export const HAIDO_KEYS = {
  /** Hồ sơ: vai trò, cấp bậc, mã kỹ năng đã tick (FR-13, FR-14, FR-15). */
  profile: "haido:profile",
  /** Mã phiên ẩn danh (FR-17). Xóa hồ sơ cũng xóa khóa này. */
  session: "haido:session",
  /** `"1"` khi vào bằng link thử nghiệm (FR-41, FR-45). */
  eval: "haido:eval",
  /** Chế độ giao diện `"dark"` hoặc `"light"`. */
  theme: "haido:theme",
  /** Câu trả lời cho từng kỹ năng CV còn thiếu (#200): mã kỹ năng sang `know`, `learn` hoặc `skip`. Không chứa gì của CV. */
  cvGaps: "haido:cv-gaps",
} as const;

export type HaidoKey = (typeof HAIDO_KEYS)[keyof typeof HAIDO_KEYS];

export type ThemeMode = "dark" | "light";
export const DEFAULT_THEME: ThemeMode = "dark";
export const THEME_COOKIE_NAME = "haido_theme";

export const PROFILE_VERSION = 1;
export const MAX_SKILL_CODE_LEN = 40;
/** Trần số mã trong hồ sơ, cùng trần với `have=` của AD-22. */
export const MAX_PROFILE_SKILLS = 200;

const SKILL_CODE_RE = /^[a-z0-9]+(_[a-z0-9]+)*$/;
const CODE_RE = /^[a-z0-9_]{1,64}$/;

export interface Profile {
  v: typeof PROFILE_VERSION;
  /** Mã vai trò trong `config/rules.toml`, hoặc `null` khi chưa chọn. */
  role: string | null;
  /** Mã cấp bậc (`intern`, `fresher`, `junior`, ...), hoặc `null` khi chưa chọn. */
  level: string | null;
  /** Mã kỹ năng đã tick, không trùng, giữ thứ tự tick, tối đa `MAX_PROFILE_SKILLS`. */
  skills: string[];
}

export const EMPTY_PROFILE: Readonly<Profile> = Object.freeze({
  v: PROFILE_VERSION,
  role: null,
  level: null,
  skills: Object.freeze([]) as unknown as string[],
});

export function isSkillCode(value: string): boolean {
  return value.length <= MAX_SKILL_CODE_LEN && SKILL_CODE_RE.test(value);
}

function emptyProfile(): Profile {
  return { v: PROFILE_VERSION, role: null, level: null, skills: [] };
}

function code(value: unknown): string | null {
  return typeof value === "string" && CODE_RE.test(value) ? value : null;
}

/** Chuẩn hóa một hồ sơ: bỏ trường lạ, mã sai định dạng, mã trùng; cắt ở trần. */
function sanitize(value: unknown): Profile {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    return emptyProfile();
  }
  const raw = value as Record<string, unknown>;
  if (raw.v !== PROFILE_VERSION) {
    return emptyProfile();
  }
  const seen = new Set<string>();
  const skills: string[] = [];
  if (Array.isArray(raw.skills)) {
    for (const item of raw.skills) {
      if (typeof item === "string" && isSkillCode(item) && !seen.has(item)) {
        seen.add(item);
        skills.push(item);
        if (skills.length === MAX_PROFILE_SKILLS) break;
      }
    }
  }
  return { v: PROFILE_VERSION, role: code(raw.role), level: code(raw.level), skills };
}

// Mọi lời gọi tới bộ nhớ đi qua ba hàm này. Trình duyệt chặn bộ nhớ (Safari tắt cookie,
// chế độ riêng tư) thì `localStorage` ném lỗi ngay khi truy cập; module không ném ra ngoài.
// Giữ tick cho phiên hiện tại khi bộ nhớ bị chặn là việc của #210.
function storage(): Storage | null {
  try {
    return typeof window === "undefined" ? null : window.localStorage;
  } catch {
    return null;
  }
}

function getItem(key: HaidoKey): string | null {
  try {
    return storage()?.getItem(key) ?? null;
  } catch {
    return null;
  }
}

function setItem(key: HaidoKey, value: string): boolean {
  try {
    const store = storage();
    if (!store) return false;
    store.setItem(key, value);
    return true;
  } catch {
    return false;
  }
}

/** Hồ sơ đã lưu. Không có, JSON hỏng hay sai phiên bản thì trả hồ sơ rỗng. */
export function readProfile(): Profile {
  const raw = getItem(HAIDO_KEYS.profile);
  if (raw === null) return emptyProfile();
  try {
    return sanitize(JSON.parse(raw));
  } catch {
    return emptyProfile();
  }
}

/** Lưu hồ sơ đã chuẩn hóa. Trả `false` khi trình duyệt không cho lưu. */
export function writeProfile(profile: Profile): boolean {
  return setItem(HAIDO_KEYS.profile, JSON.stringify(sanitize(profile)));
}

/** Đọc lựa chọn chế độ sáng/tối đã lưu, hoặc `null` nếu người dùng chưa chọn. */
export function readTheme(): ThemeMode | null {
  const raw = getItem(HAIDO_KEYS.theme);
  return raw === "light" || raw === "dark" ? raw : null;
}

/** Ghi lựa chọn chế độ sáng/tối và đồng bộ cookie phục vụ render đầu trang không nháy. */
export function writeTheme(theme: ThemeMode): boolean {
  if (theme !== "light" && theme !== "dark") return false;
  try {
    if (typeof document !== "undefined") {
      document.cookie = `${THEME_COOKIE_NAME}=${theme}; path=/; max-age=31536000; samesite=lax`;
    }
  } catch {
    // Bỏ qua nếu trình duyệt chặn cookie.
  }
  return setItem(HAIDO_KEYS.theme, theme);
}

export type GapDecision = "know" | "learn" | "skip";
export const GAPS_VERSION = 1;
const GAP_DECISIONS: ReadonlySet<string> = new Set(["know", "learn", "skip"]);

/** Chuẩn hóa câu trả lời: chỉ mã kỹ năng đúng định dạng và ba giá trị hợp lệ, giữ thứ tự, cắt ở trần. */
function sanitizeGaps(value: unknown): Record<string, GapDecision> {
  const out: Record<string, GapDecision> = {};
  if (typeof value !== "object" || value === null || Array.isArray(value)) return out;
  const raw = value as Record<string, unknown>;
  if (raw.v !== GAPS_VERSION || typeof raw.decisions !== "object" || raw.decisions === null) return out;
  let count = 0;
  for (const [skill, decision] of Object.entries(raw.decisions as Record<string, unknown>)) {
    if (!isSkillCode(skill) || typeof decision !== "string" || !GAP_DECISIONS.has(decision)) continue;
    out[skill] = decision as GapDecision;
    count += 1;
    if (count === MAX_PROFILE_SKILLS) break;
  }
  return out;
}

/** Câu trả lời đã lưu cho kỹ năng CV còn thiếu (#200). Không có hoặc hỏng thì rỗng. */
export function readGapDecisions(): Record<string, GapDecision> {
  const raw = getItem(HAIDO_KEYS.cvGaps);
  if (raw === null) return {};
  try {
    return sanitizeGaps(JSON.parse(raw));
  } catch {
    return {};
  }
}

/** Lưu câu trả lời đã chuẩn hóa. Trả `false` khi trình duyệt không cho lưu. */
export function writeGapDecisions(decisions: Record<string, GapDecision>): boolean {
  const clean = sanitizeGaps({ v: GAPS_VERSION, decisions });
  return setItem(HAIDO_KEYS.cvGaps, JSON.stringify({ v: GAPS_VERSION, decisions: clean }));
}

/** Phiên thử nghiệm chỉ phục hồi trong cùng tab và khi URL đang ở chế độ eval. */
export function readEvaluationSession(): string | null {
  try {
    return typeof window === "undefined" ? null : window.sessionStorage.getItem(HAIDO_KEYS.session);
  } catch {
    return null;
  }
}

export function writeEvaluationSession(value: string): void {
  try {
    window.sessionStorage.setItem(HAIDO_KEYS.session, value);
  } catch {
    // Phiên vẫn có hiệu lực ở màn đang mở khi tab chặn bộ nhớ.
  }
}

/** Xóa mọi khóa có tiền tố `haido:`, kể cả khóa không còn trong danh sách. Giữ khóa của trang khác. */
export function clearHaidoData(): void {
  try {
    if (typeof window !== "undefined") window.sessionStorage.removeItem(HAIDO_KEYS.session);
  } catch {
    // Một số trình duyệt chặn cả session storage.
  }
  try {
    const store = storage();
    if (!store) return;
    const keys: string[] = [];
    for (let i = 0; i < store.length; i += 1) {
      const key = store.key(i);
      if (key?.startsWith(HAIDO_PREFIX)) keys.push(key);
    }
    for (const key of keys) store.removeItem(key);
  } catch {
    // Bộ nhớ bị chặn thì cũng không có gì để xóa.
  }
  try {
    if (typeof document !== "undefined") {
      document.cookie = `${THEME_COOKIE_NAME}=; path=/; max-age=0; samesite=lax`;
    }
  } catch {
    // Bỏ qua.
  }
}
