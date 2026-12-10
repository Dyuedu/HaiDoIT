"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { SKILL_PROFILE_PATH } from "@/lib/newcomer-roles-view";
import { type SkillPairsResult, fetchSkillPairs, skillPairsUrl } from "@/lib/skill-pairs";
import { buildSkillPairsView } from "@/lib/skill-pairs-view";

import { LoadError } from "../map/load-error";
import { SnapshotCaption } from "../map/snapshot-caption";

const LOADING = "Đang tải số liệu…";
const UNREADABLE = "Không đọc được số liệu. Thử lại sau.";
const LINK = "inline-flex min-h-target items-center rounded-md text-body-md text-selected underline underline-offset-4";

interface Loaded {
  key: string;
  result: SkillPairsResult;
}

/**
 * Màn "Kỹ năng hay đi cùng nhau" (#117, #186): danh sách cặp kỹ năng với tỷ lệ tin có cả hai và số tin, theo thứ tự API. Mọi con số
 * đến từ API (AD-22). Dưới ngưỡng mẫu chỉ có dòng "Chưa đủ dữ liệu (n/30)". Một cột, chữ tự xuống dòng nên không cuộn ngang ở 360 px.
 */
export function SkillPairsScreen({ role, skill }: { role: string | null; skill: string | null }) {
  const [retry, setRetry] = useState(0);
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const statusRef = useRef<HTMLParagraphElement>(null);
  const key = role ? `${skillPairsUrl(role, skill)}#${retry}` : null;

  useEffect(() => {
    if (!role || key === null) return;
    const controller = new AbortController();
    fetchSkillPairs({ role, skill, signal: controller.signal }).then((result) => {
      if (!controller.signal.aborted) setLoaded({ key, result });
    });
    return () => controller.abort();
    // `key` gộp role, skill và lần thử lại.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  if (!role) {
    return (
      <div className="flex flex-col items-start gap-4">
        <h1 className="m-0 text-title text-text">Kỹ năng hay đi cùng nhau</h1>
        <p className="m-0 max-w-[68ch] text-body-md text-text-quiet">
          Không có vai trò này. Chọn một vai trò ở hồ sơ kỹ năng để xem các cặp kỹ năng.
        </p>
        <Link href={SKILL_PROFILE_PATH} className={LINK}>
          Hồ sơ kỹ năng
        </Link>
      </div>
    );
  }

  const result = loaded?.key === key ? loaded.result : null;
  const view = result?.kind === "ok" ? buildSkillPairsView(result.envelope) : null;
  const backHref = `${SKILL_PROFILE_PATH}?role=${encodeURIComponent(role)}`;

  return (
    <div className="flex flex-col gap-6">
      <Link href={view?.backHref ?? backHref} className={LINK}>
        Hồ sơ kỹ năng
      </Link>
      <h1 className="m-0 text-title text-text">{view?.heading ?? "Kỹ năng hay đi cùng nhau"}</h1>
      <p ref={statusRef} role="status" tabIndex={-1} className={result === null ? "m-0 text-body-md text-text-muted" : "sr-only"}>
        {result === null ? LOADING : ""}
      </p>
      {result?.kind === "error" && (
        <LoadError
          message={result.message}
          snapshotDate={result.snapshotDate}
          onRetry={
            result.retryable
              ? () => {
                  setRetry((n) => n + 1);
                  statusRef.current?.focus();
                }
              : undefined
          }
        />
      )}
      {result?.kind === "unreadable" && (
        <LoadError
          message={UNREADABLE}
          onRetry={() => {
            setRetry((n) => n + 1);
            statusRef.current?.focus();
          }}
        />
      )}
      {view && (
        <>
          {view.notEnoughText ? (
            <p role="status" data-testid="pairs-not-enough" className="m-0 min-h-target text-body-md text-amber">
              {view.notEnoughText}
            </p>
          ) : (
            <>
              <p className="m-0 max-w-[68ch] text-body-md text-text-secondary">{view.subText}</p>
              <p data-number-cell className="m-0 font-mono text-footer text-text-secondary">{view.nText}</p>
              {view.emptyText ? (
                <p data-testid="pairs-empty" className="m-0 text-body-md text-text-secondary">
                  {view.emptyText}
                </p>
              ) : (
                <ol aria-label="Cặp kỹ năng" className="m-0 flex list-none flex-col gap-2 p-0">
                  {view.rows.map((row) => (
                    <li key={row.key} className="flex min-w-0 flex-col gap-1 rounded-xl border border-border bg-panel px-4 py-3">
                      <h2 className="m-0 break-words text-body-md font-semibold text-text">{row.title}</h2>
                      <p data-number-cell className="m-0 break-words font-mono text-caption text-text-secondary">{row.detailText}</p>
                    </li>
                  ))}
                </ol>
              )}
            </>
          )}
          {view.allPairsHref && (
            <Link href={view.allPairsHref} className={LINK}>
              {view.allPairsText}
            </Link>
          )}
          <SnapshotCaption caption={view.caption} />
        </>
      )}
    </div>
  );
}
