"use client";

import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";

import { type CityDetailResult, fetchCityDetail } from "@/lib/city-detail";
import { buildCityDetailView, type CityDetailView } from "@/lib/city-detail-view";
import type { SnapshotCaption as Caption } from "@/lib/city-shares-view";
import { cityLabel } from "@/lib/labels";

import { LoadError } from "./load-error";
import styles from "./share-line.module.css";
import { SnapshotCaption } from "./snapshot-caption";

const LOADING = "Đang tải…";
const UNREADABLE = "Không đọc được số liệu. Thử lại sau.";

interface CityDetailPanelProps {
  city: string;
  /** Bộ lọc của bản đồ: cùng bộ lọc thì cùng snapshot (AC1 của #116). */
  role: string;
  level: string;
  years: string;
  onClose: () => void;
  /** `true` khi người dùng vừa bấm mở: panel chuyển focus vào tiêu đề rồi gọi `onFocused`. */
  focusOnOpen: boolean;
  onFocused: () => void;
  /** Chú thích của bản đồ, hiện khi chi tiết chưa có số (đang tải hoặc lỗi); `null` khi bản đồ cũng đang tải lại. */
  mapCaption: Caption | null;
}

interface Loaded {
  key: string;
  result: CityDetailResult;
}

function CloseIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
      <path d="M6 6l12 12M18 6L6 18" />
    </svg>
  );
}

/**
 * Chi tiết một thành phố (#182, story #116): vùng có tên (không phải hộp thoại) nằm ở panel bên phải của màn Bản đồ.
 * Gọi `city-detail` với đúng vai trò, cấp bậc, số năm của bản đồ, nên cùng snapshot. Lượt gọi cũ bị hủy khi bộ lọc đổi,
 * response về muộn bị bỏ. Focus vào tiêu đề khi mở; Esc (bất kỳ đâu trên màn, trừ ô nhập/chọn) hoặc nút đóng gọi `onClose`.
 */
export function CityDetailPanel({ city, role, level, years, onClose, focusOnOpen, onFocused, mapCaption }: CityDetailPanelProps) {
  const headingId = useId();
  const headingRef = useRef<HTMLHeadingElement>(null);
  const [attempt, setAttempt] = useState(0);
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const key = `${attempt}|${city}|${role}|${level}|${years}`;
  const label = cityLabel(city);

  useEffect(() => {
    if (focusOnOpen) {
      headingRef.current?.focus();
      onFocused();
    }
  }, [focusOnOpen, onFocused]);

  useEffect(() => {
    const controller = new AbortController();
    fetchCityDetail({
      city,
      level,
      years,
      role: role === "all" ? undefined : role,
      signal: controller.signal,
    }).then((result) => {
      if (!controller.signal.aborted) setLoaded({ key, result });
    });
    return () => controller.abort();
  }, [city, role, level, years, key]);

  // Esc đóng từ bất kỳ đâu trên màn khi panel đang dựng, trừ khi focus ở ô nhập hoặc ô chọn (Esc của chúng là việc của chúng).
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      const target = event.target;
      if (target instanceof HTMLElement && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName))) return;
      onClose();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  const current = loaded?.key === key ? loaded.result : null;
  const retry = () => setAttempt((n) => n + 1);

  let body: React.ReactNode;
  let caption: Caption | null = mapCaption;
  if (current === null) {
    body = (
      <p role="status" className="m-0 text-body-md text-text-muted">
        {LOADING}
      </p>
    );
  } else if (current.kind === "ok") {
    const view = buildCityDetailView(current.envelope);
    caption = view.caption;
    body = <DetailBody view={view} />;
  } else if (current.kind === "error") {
    body = (
      <LoadError
        message={current.code === "unknown_cell" ? `Chưa có tin nào ở ${label} với bộ lọc này` : current.message}
        snapshotDate={current.snapshotDate}
        onRetry={current.retryable ? retry : undefined}
      />
    );
  } else {
    body = <LoadError message={UNREADABLE} onRetry={retry} />;
  }

  return (
    <div className="flex flex-col gap-4">
      <section
        aria-labelledby={headingId}
        className="flex flex-col gap-4 rounded-xl border border-border bg-panel p-panel"
      >
        <div className="flex items-start justify-between gap-3">
          <h2
            id={headingId}
            ref={headingRef}
            tabIndex={-1}
            className="m-0 font-mono text-kicker uppercase text-text-muted"
          >
            Chi tiết {label}
          </h2>
          <button
            type="button"
            aria-label={`Đóng chi tiết ${label}`}
            onClick={onClose}
            className="inline-flex size-11 shrink-0 items-center justify-center rounded-lg border border-border-strong bg-inset p-0 text-text-secondary transition-colors hover:border-selected hover:text-text"
          >
            <CloseIcon />
          </button>
        </div>
        {body}
      </section>
      {caption && <SnapshotCaption caption={caption} />}
    </div>
  );
}

const SUB = "m-0 font-mono text-kicker uppercase text-text-muted";

function DetailBody({ view }: { view: CityDetailView }) {
  return (
    <>
      <div className="flex flex-col gap-2">
        <h3 className={SUB}>Vai trò trong thành phố</h3>
        <ul aria-label="Vai trò trong thành phố" className="m-0 flex list-none flex-col gap-1 p-0">
          {view.roles.map((line) => (
            <li key={line.role} data-low-sample={line.lowSample}>
              <Link
                href={line.href}
                className="flex min-h-target flex-col justify-center gap-1 rounded-md border border-transparent px-2 py-1.5 text-text hover:border-border-chip"
              >
                <span className="flex items-baseline justify-between gap-3">
                  <span className="min-w-0 break-words text-[15px] font-semibold">{line.label}</span>
                  <span className="whitespace-nowrap font-mono text-ui">
                    {line.percent} · {line.nText} tin
                  </span>
                </span>
                <span aria-hidden="true" className={styles.track}>
                  <span
                    data-part="fill"
                    data-low-sample={line.lowSample}
                    className={styles.fill}
                    style={{ width: `${line.value * 100}%` }}
                  />
                </span>
                {line.lowSampleNote && <span className="text-caption leading-snug text-amber">{line.lowSampleNote}</span>}
              </Link>
            </li>
          ))}
        </ul>
      </div>

      <div className="flex flex-col gap-1">
        <h3 className={SUB}>Tin mới vào nghề</h3>
        <p className="m-0 text-body-md text-text">{view.entry.text}</p>
        <p className="m-0 font-mono text-caption text-text-muted">{view.entry.nText} tin</p>
        {view.entry.lowSampleNote && <p className="m-0 text-caption text-amber">{view.entry.lowSampleNote}</p>}
      </div>

      <div className="flex flex-col gap-2">
        <h3 className={SUB}>Kiểu làm việc</h3>
        {view.workModel.measured ? (
          <>
            <ul aria-label="Kiểu làm việc" className="m-0 flex list-none flex-col gap-2 p-0">
              {view.workModel.rows.map((row) => (
                <li key={row.key} data-work-model={row.key} className="flex flex-col gap-1">
                  <span className="flex items-baseline justify-between gap-3">
                    <span className="text-[15px] font-semibold text-text">{row.label}</span>
                    <span className={`text-right font-mono text-ui ${row.shown ? "text-text" : "text-amber"}`}>
                      {row.text}
                    </span>
                  </span>
                  {row.shown && row.value !== null && (
                    <span aria-hidden="true" className="block h-2 rounded-full bg-inset">
                      <span className="block h-2 rounded-full bg-selected" style={{ width: `${row.value * 100}%` }} />
                    </span>
                  )}
                  {row.lowSampleNote && <span className="text-caption text-amber">{row.lowSampleNote}</span>}
                </li>
              ))}
            </ul>
            {view.workModel.mostlyUnstated && (
              <p className="m-0 text-body-md font-semibold text-amber">{view.workModel.mostlyUnstated}</p>
            )}
            <p className="m-0 text-caption text-text-secondary">{view.workModel.caveat}</p>
          </>
        ) : (
          <p className="m-0 text-body-md text-text-muted">{view.workModel.notMeasured}</p>
        )}
      </div>
    </>
  );
}
