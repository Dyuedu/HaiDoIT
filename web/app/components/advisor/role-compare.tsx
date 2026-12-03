"use client";

import Link from "next/link";
import { useEffect, useId, useState } from "react";

import { formatCount } from "@/lib/city-shares-view";
import { levelLabel, roleLabel } from "@/lib/labels";
import type { LearningPathEnvelope, LearningPathResult } from "@/lib/learning-path";
import { fetchLearningPathCached } from "@/lib/learning-path-cache";
import { skillProfileHref } from "@/lib/newcomer-roles-view";

interface RoleCompareProps {
  currentRole: string;
  currentLevel: string;
  currentEnvelope: LearningPathEnvelope | null;
  roles: readonly { code: string; label: string }[];
  skills: readonly string[];
  skillName: (code: string) => string;
  onSwitchRole: (nextRole: string) => void;
}

interface Stats {
  /** Số của API (AD-22): web không đếm lại. */
  haveOnPath: number;
  pathSize: number;
  /** Số tin entry-level của vai trò: `meta.cells[entry_cell_id].n` (#221), có cả khi `cell_id` quay về. */
  entryCount: string | null;
  carried: string[];
}

function envelopeStats(env: LearningPathEnvelope, skillName: (code: string) => string): Stats {
  const entryCell = env.meta.cells[env.data.entry_cell_id];
  return {
    haveOnPath: env.data.have_on_path,
    pathSize: env.data.path_size,
    entryCount: entryCell ? formatCount(entryCell.n) : null,
    carried: env.data.stages.flatMap((s) => s.skills).filter((node) => node.have).map((node) => skillName(node.skill)),
  };
}

function RoleCard({
  testId,
  title,
  stats,
  highlighted,
  children,
}: {
  testId: string;
  title: string;
  stats: Stats | null;
  highlighted: boolean;
  children?: React.ReactNode;
}) {
  return (
    <div
      data-testid={testId}
      className={`flex flex-col gap-2 rounded-lg border bg-inset p-4 ${highlighted ? "border-selected" : "border-border-chip"}`}
    >
      <div className="flex items-baseline justify-between gap-2">
        <h3 className="m-0 text-ui font-semibold text-text">{title}</h3>
        {stats?.entryCount && (
          <span className="font-mono text-caption text-text-muted">{stats.entryCount} tin entry-level</span>
        )}
      </div>
      {stats && (
        <>
          <p className="m-0 font-mono text-body-md text-text">
            {stats.haveOnPath}/{stats.pathSize} kỹ năng trên lộ trình này bạn đã có
          </p>
          {stats.carried.length > 0 ? (
            <ul aria-label="Kỹ năng mang sang được" className="m-0 flex list-none flex-wrap gap-1.5 p-0">
              {stats.carried.map((name) => (
                <li
                  key={name}
                  className="rounded-md border border-selected bg-selected/15 px-2 py-0.5 text-caption font-medium text-text"
                >
                  <span aria-hidden="true">✓</span> {name}
                </li>
              ))}
            </ul>
          ) : (
            <p className="m-0 text-caption text-text-secondary">Chưa có kỹ năng nào của bạn nằm trên lộ trình này.</p>
          )}
        </>
      )}
      {children}
    </div>
  );
}

/**
 * So sánh hai hướng theo kỹ năng đã có (#122, #220-#224). Chỉ nêu số kỹ năng của bạn trên mỗi lộ trình và số tin
 * entry-level của mỗi vai trò; không đánh giá việc đổi hướng, không nêu tỷ lệ. Lộ trình của vai trò được chọn tải
 * trước vào `learning-path-cache`, nên bấm đổi vai trò hiện ngay (#222).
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
    fetchLearningPathCached(effectiveTarget, currentLevel, skills, { signal: controller.signal }).then((result) => {
      if (!controller.signal.aborted) setLoaded({ key: requestKey, result });
    });
    return () => controller.abort();
    // `requestKey` gộp vai trò đích, cấp và kỹ năng.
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
          Kỹ năng bạn đã có trên hai lộ trình ({levelLabel(currentLevel)})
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
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border-chip bg-inset p-3">
          <p className="m-0 text-body-md text-text-secondary">
            Đánh dấu các kỹ năng bạn đã có để xem kỹ năng nào nằm trên lộ trình của vai trò khác.
          </p>
          <Link
            href={skillProfileHref(currentRole, currentLevel)}
            className="inline-flex min-h-target items-center justify-center rounded-md border border-primary bg-primary px-3 text-ui font-medium text-primary-ink transition-opacity hover:opacity-90"
          >
            Chọn kỹ năng đã có
          </Link>
        </div>
      ) : (
        effectiveTarget && (
          <div className="grid gap-3 md:grid-cols-2">
            <RoleCard testId="compare-current" title={`${roleLabel(currentRole)} (đang xem)`} stats={leftStats} highlighted={false}>
              {!leftStats && <p className="m-0 text-caption text-text-muted">Chưa có lộ trình cho hướng đang xem.</p>}
            </RoleCard>
            <RoleCard testId="compare-target" title={roleLabel(effectiveTarget)} stats={rightStats} highlighted>
              {activeResult === null ? (
                <p role="status" className="m-0 text-caption text-text-muted">
                  Đang tải lộ trình {roleLabel(effectiveTarget)}…
                </p>
              ) : (
                !rightStats && (
                  <p className="m-0 text-caption text-text-muted">
                    {activeResult.kind === "error" ? activeResult.message : "Không đọc được lộ trình đối chiếu."}
                  </p>
                )
              )}
              <div>
                <button
                  type="button"
                  onClick={() => onSwitchRole(effectiveTarget)}
                  className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-primary bg-primary px-3 text-ui font-medium text-primary-ink transition-opacity hover:opacity-90 active:translate-y-px"
                >
                  Chuyển sang hướng {roleLabel(effectiveTarget)}
                </button>
              </div>
            </RoleCard>
          </div>
        )
      )}
    </section>
  );
}
