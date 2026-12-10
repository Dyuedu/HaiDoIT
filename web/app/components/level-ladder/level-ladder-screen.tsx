"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { type LevelLadderResult, fetchLevelLadder, levelLadderUrl } from "@/lib/level-ladder";
import { LADDER_PAY_HEADER, LADDER_TITLE, buildLevelLadderView } from "@/lib/level-ladder-view";
import { SKILL_PROFILE_PATH } from "@/lib/newcomer-roles-view";

import { LoadError } from "../map/load-error";
import { SnapshotCaption } from "../map/snapshot-caption";

const LOADING = "Đang tải số liệu…";
const UNREADABLE = "Không đọc được số liệu. Thử lại sau.";
const LINK = "inline-flex min-h-target items-center rounded-md text-body-md text-selected underline underline-offset-4";

interface Loaded {
  key: string;
  result: LevelLadderResult;
}

/**
 * Màn "Từ Intern lên Lead" (#118, #192): bảng số tin theo sáu cấp, rồi năm bước với kỹ năng tăng tỷ lệ (hoặc "Chưa đủ dữ liệu").
 * Mọi con số đến từ API (AD-22). Bảng ba cột (cấp, số tin, lương đăng tuyển), chữ tự xuống dòng nên không cuộn ngang ở 360 px.
 */
export function LevelLadderScreen({ role }: { role: string | null }) {
  const [retry, setRetry] = useState(0);
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const statusRef = useRef<HTMLParagraphElement>(null);
  const key = role ? `${levelLadderUrl(role)}#${retry}` : null;

  useEffect(() => {
    if (!role || key === null) return;
    const controller = new AbortController();
    fetchLevelLadder({ role, signal: controller.signal }).then((result) => {
      if (!controller.signal.aborted) setLoaded({ key, result });
    });
    return () => controller.abort();
    // `key` gộp role và lần thử lại.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  if (!role) {
    return (
      <div className="flex flex-col items-start gap-4">
        <h1 className="m-0 text-title text-text">{LADDER_TITLE}</h1>
        <p className="m-0 max-w-[68ch] text-body-md text-text-quiet">
          Không có vai trò này. Chọn một vai trò ở hồ sơ kỹ năng để xem các cấp bậc.
        </p>
        <Link href={SKILL_PROFILE_PATH} className={LINK}>
          Hồ sơ kỹ năng
        </Link>
      </div>
    );
  }

  const result = loaded?.key === key ? loaded.result : null;
  const view = result?.kind === "ok" ? buildLevelLadderView(result.envelope) : null;
  const backHref = `${SKILL_PROFILE_PATH}?role=${encodeURIComponent(role)}`;
  const retryNow = () => {
    setRetry((n) => n + 1);
    statusRef.current?.focus();
  };

  return (
    <div className="flex flex-col gap-6">
      <Link href={view?.backHref ?? backHref} className={LINK}>
        Hồ sơ kỹ năng
      </Link>
      <h1 className="m-0 text-title text-text">{view?.heading ?? LADDER_TITLE}</h1>
      <p ref={statusRef} role="status" tabIndex={-1} className={result === null ? "m-0 text-body-md text-text-muted" : "sr-only"}>
        {result === null ? LOADING : ""}
      </p>
      {result?.kind === "error" && (
        <LoadError
          message={result.message}
          snapshotDate={result.snapshotDate}
          onRetry={result.retryable ? retryNow : undefined}
        />
      )}
      {result?.kind === "unreadable" && <LoadError message={UNREADABLE} onRetry={retryNow} />}
      {view && (
        <>
          <p className="m-0 max-w-[68ch] text-body-md text-text-secondary">{view.subText}</p>
          <p data-number-cell className="m-0 font-mono text-footer text-text-secondary">{view.nText}</p>
          <table className="w-full max-w-[68ch] border-collapse text-body-md">
            <caption className="pb-2 text-left text-section text-text">Số tin theo cấp bậc</caption>
            <thead>
              <tr className="border-b border-border text-left text-caption text-text-secondary">
                <th scope="col" className="py-2 pr-4 font-semibold">
                  Cấp bậc
                </th>
                <th scope="col" className="py-2 pr-4 font-semibold">
                  Số tin
                </th>
                <th scope="col" className="py-2 font-semibold">
                  {LADDER_PAY_HEADER}
                </th>
              </tr>
            </thead>
            <tbody>
              {view.levels.map((row) => (
                <tr key={row.key} className="border-b border-border">
                  <th scope="row" className="min-h-target break-words py-3 pr-4 text-left font-semibold text-text">
                    {row.label}
                  </th>
                  <td className="break-words py-3 pr-4 font-mono text-text-secondary">{row.countText}</td>
                  <td data-testid="ladder-pay" className="break-words py-3 text-text-secondary">
                    {row.payText}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p data-testid="ladder-pay-note" data-pay-note className="m-0 max-w-[68ch] text-body-md text-text-quiet">
            {view.payNote}
          </p>
          <ol aria-label="Các bước giữa cấp bậc" className="m-0 flex list-none flex-col gap-3 p-0">
            {view.steps.map((step) => (
              <li key={step.key} className="flex min-w-0 flex-col gap-2 rounded-xl border border-border bg-panel px-4 py-3">
                <h2 className="m-0 break-words text-body-md font-semibold text-text">{step.title}</h2>
                {step.notEnoughText && (
                  <p data-testid="ladder-not-enough" className="m-0 break-words text-body-md text-amber">
                    {step.notEnoughText}
                  </p>
                )}
                {step.emptyText && (
                  <p data-testid="ladder-empty" className="m-0 text-body-md text-text-secondary">
                    {step.emptyText}
                  </p>
                )}
                {step.skills.length > 0 && (
                  <ul aria-label={`Kỹ năng tăng ${step.title}`} className="m-0 flex list-none flex-col gap-1 p-0">
                    {step.skills.map((skill) => (
                      <li key={skill.key} className="break-words font-mono text-caption text-text-secondary">
                        <span data-skill-name>{skill.name}</span>
                        {skill.suffix}
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            ))}
          </ol>
          <p className="m-0 max-w-[68ch] text-body-md text-text-quiet">{view.note}</p>
          <SnapshotCaption caption={view.caption} />
        </>
      )}
    </div>
  );
}
