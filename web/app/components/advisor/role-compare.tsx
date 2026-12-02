"use client";

import { useEffect, useId, useState } from "react";

import { formatCount } from "@/lib/city-shares-view";
import { levelLabel, roleLabel } from "@/lib/labels";
import { type LearningPathEnvelope, type LearningPathResult, fetchLearningPath } from "@/lib/learning-path";

interface RoleCompareProps {
  currentRole: string;
  currentLevel: string;
  currentEnvelope: LearningPathEnvelope | null;
  roles: readonly { code: string; label: string }[];
  skills: readonly string[];
  skillName: (code: string) => string;
  onSwitchRole: (nextRole: string) => void;
}

function envelopeStats(env: LearningPathEnvelope, skillName: (code: string) => string) {
  const cell = env.data.cell_id ? env.meta.cells[env.data.cell_id] : undefined;
  const postingCount = cell ? formatCount(cell.n) : null;
  const allSkills = env.data.stages.flatMap((s) => s.skills);
  const overlap = allSkills.filter((node) => node.have).map((node) => skillName(node.skill));
  return {
    haveOnPath: env.data.have_on_path ?? overlap.length,
    totalOnPath: allSkills.length,
    postingCount,
    overlap,
  };
}

/**
 * So sánh 2 hướng đi dựa trên kỹ năng đã có (#122, #220-#224).
 * Không đánh giá dễ/khó hay tỷ lệ thành công; chỉ nêu số kỹ năng trùng và cỡ mẫu tin.
 */
export function RoleCompare({
  currentRole,
  currentLevel,
  currentEnvelope,
  roles,
  skills,
  skillName,
  onSwitchRole,
}: RoleCompareProps) {
  const selectId = useId();
  const otherRoles = roles.filter((r) => r.code !== currentRole);
  const [targetRole, setTargetRole] = useState<string>("");
  const [loaded, setLoaded] = useState<{ key: string; result: LearningPathResult } | null>(null);

  const effectiveTarget = targetRole && targetRole !== currentRole ? targetRole : "";
  const requestKey =
    effectiveTarget && skills.length > 0 ? `${effectiveTarget}|${currentLevel}|${skills.join(",")}` : null;

  useEffect(() => {
    if (!requestKey || !effectiveTarget) return;
    const controller = new AbortController();
    fetchLearningPath(effectiveTarget, currentLevel, skills, { signal: controller.signal }).then((result) => {
      if (!controller.signal.aborted) setLoaded({ key: requestKey, result });
    });
    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [requestKey]);

  const activeResult = loaded && loaded.key === requestKey ? loaded.result : null;
  const leftStats = currentEnvelope ? envelopeStats(currentEnvelope, skillName) : null;
  const rightStats = activeResult?.kind === "ok" ? envelopeStats(activeResult.envelope, skillName) : null;

  return (
    <section
      aria-labelledby="role-compare-heading"
      className="flex flex-col gap-3 rounded-xl border border-border bg-panel p-panel"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="role-compare-heading" className="m-0 text-section text-text">
          So sánh với hướng khác
        </h2>
        <span className="text-caption text-text-muted">
          Đối chiếu số kỹ năng bạn đã có trên hai lộ trình ({levelLabel(currentLevel)})
        </span>
      </div>

      <div className="flex flex-col gap-1.5 sm:max-w-xs">
        <label htmlFor={selectId} className="text-ui font-medium text-text-secondary">
          Chọn vai trò muốn so sánh
        </label>
        <select
          id={selectId}
          value={effectiveTarget}
          onChange={(e) => setTargetRole(e.target.value)}
          className="min-h-target rounded-lg border border-border-chip bg-inset px-3 text-ui text-text focus-visible:outline-2 focus-visible:outline-primary"
        >
          <option value="">Chọn vai trò để đối chiếu</option>
          {otherRoles.map((r) => (
            <option key={r.code} value={r.code}>
              {r.label}
            </option>
          ))}
        </select>
      </div>

      {skills.length === 0 ? (
        <p className="m-0 rounded-lg border border-border-chip bg-inset p-3 text-body-md text-text-secondary">
          Hãy đánh dấu các kỹ năng bạn đã có trên lộ trình hoặc tải CV lên trước để xem mức độ trùng khớp khi đổi hướng.
        </p>
      ) : (
        effectiveTarget && (
          <div className="grid gap-3 md:grid-cols-2">
            <div className="flex flex-col gap-2 rounded-lg border border-border-chip bg-inset p-4">
              <div className="flex items-baseline justify-between gap-2">
                <h3 className="m-0 text-ui font-semibold text-text">{roleLabel(currentRole)} (đang xem)</h3>
                {leftStats?.postingCount && (
                  <span className="font-mono text-caption text-text-muted">{leftStats.postingCount} tin</span>
                )}
              </div>
              {leftStats ? (
                <>
                  <p className="m-0 font-mono text-body-md text-text">
                    {leftStats.haveOnPath} trên {leftStats.totalOnPath} kỹ năng đã có nằm trên lộ trình
                  </p>
                  <p className="m-0 text-caption text-text-secondary">
                    {leftStats.overlap.length > 0
                      ? `Mang sang được: ${leftStats.overlap.join(", ")}`
                      : "Chưa có kỹ năng nào trùng với lộ trình này."}
                  </p>
                </>
              ) : (
                <p className="m-0 text-caption text-text-muted">Chưa có lộ trình soạn sẵn cho hướng đang xem.</p>
              )}
            </div>

            <div className="flex flex-col justify-between gap-3 rounded-lg border border-selected bg-inset p-4">
              <div className="flex flex-col gap-2">
                <div className="flex items-baseline justify-between gap-2">
                  <h3 className="m-0 text-ui font-semibold text-text">{roleLabel(effectiveTarget)}</h3>
                  {rightStats?.postingCount && (
                    <span className="font-mono text-caption text-text-muted">{rightStats.postingCount} tin</span>
                  )}
                </div>
                {activeResult === null ? (
                  <p role="status" className="m-0 text-caption text-text-muted">
                    Đang đối chiếu lộ trình {roleLabel(effectiveTarget)}…
                  </p>
                ) : rightStats ? (
                  <>
                    <p className="m-0 font-mono text-body-md text-text">
                      {rightStats.haveOnPath} trên {rightStats.totalOnPath} kỹ năng đã có nằm trên lộ trình
                    </p>
                    <p className="m-0 text-caption text-text-secondary">
                      {rightStats.overlap.length > 0
                        ? `Mang sang được: ${rightStats.overlap.join(", ")}`
                        : "Chưa có kỹ năng nào trùng với lộ trình này."}
                    </p>
                  </>
                ) : (
                  <p className="m-0 text-caption text-text-muted">
                    {activeResult.kind === "error"
                      ? activeResult.message
                      : "Không đọc được lộ trình đối chiếu."}
                  </p>
                )}
              </div>
              <div>
                <button
                  type="button"
                  onClick={() => onSwitchRole(effectiveTarget)}
                  className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-primary bg-primary px-3 text-ui font-medium text-primary-ink transition-opacity hover:opacity-90 active:translate-y-px"
                >
                  Chuyển sang hướng {roleLabel(effectiveTarget)}
                </button>
              </div>
            </div>
          </div>
        )
      )}
    </section>
  );
}
