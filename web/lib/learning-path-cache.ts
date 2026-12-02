/**
 * Bản lộ trình đã tải trong lần mở trang này (#222): khung so sánh tải trước lộ trình của vai trò muốn đổi sang,
 * nên bấm đổi vai trò hiện ngay, không gọi lại API. Chỉ giữ kết quả `ok`, trong RAM, khóa theo URL của API.
 */

import { type LearningPathResult, fetchLearningPath, learningPathUrl } from "./learning-path";

const MAX_ENTRIES = 24;
const cache = new Map<string, Extract<LearningPathResult, { kind: "ok" }>>();

export function peekLearningPath(role: string, level: string, have: readonly string[]): LearningPathResult | null {
  return cache.get(learningPathUrl(role, level, have)) ?? null;
}

export async function fetchLearningPathCached(
  role: string,
  level: string,
  have: readonly string[],
  options: { signal?: AbortSignal } = {},
): Promise<LearningPathResult> {
  const key = learningPathUrl(role, level, have);
  const hit = cache.get(key);
  if (hit) return hit;
  const result = await fetchLearningPath(role, level, have, options);
  if (result.kind === "ok") {
    cache.set(key, result);
    if (cache.size > MAX_ENTRIES) cache.delete(cache.keys().next().value as string);
  }
  return result;
}

export function clearLearningPathCache(): void {
  cache.clear();
}
