"use client";

import { useRef, useState, useSyncExternalStore } from "react";

import { LoadError } from "@/app/components/map/load-error";
import {
  type PostingCheckEnvelope,
  type PostingCheckResult,
  type PostingError,
  type PostingReadData,
  fetchPostingCheck,
  fetchPostingRead,
} from "@/lib/posting";
import { type CheckView, type ReadRefusal, buildCheckView, buildReadRefusal, errorView } from "@/lib/posting-view";
import { getProfileSnapshot, getServerProfileSnapshot, subscribeProfile } from "@/lib/profile-store";

import { MarketComparison } from "./market-comparison";
import { MatchResult } from "./match-result";
import { PasteForm } from "./paste-form";
import { ResultSummary } from "./result-summary";
import { RoleLevelBar } from "./role-level-bar";
import { WarningChecklist } from "./warning-checklist";

type Failure = PostingError | { kind: "unreadable" };

type ReadState =
  | { phase: "idle" }
  | { phase: "reading" }
  | { phase: "error"; error: Failure }
  | { phase: "refused"; refusal: ReadRefusal }
  | { phase: "result"; read: PostingReadData };

type CheckState = { status: "loading" } | { status: "ok"; view: CheckView; envelope: PostingCheckEnvelope } | { status: "error"; error: Failure };

/**
 * Màn "Soi tin" (#233, #236, #237; story #124). Hai bước (#230): đọc tin một lần, rồi gọi `posting-check` bằng kết quả đã đọc.
 * Đổi vai trò hoặc cấp chỉ gọi lại bước hai. Chữ dán chỉ nằm trong state của màn: không ghi đâu cả (AD-11).
 */
export function SoiTinScreen() {
  const profile = useSyncExternalStore(subscribeProfile, getProfileSnapshot, getServerProfileSnapshot);
  const [text, setText] = useState("");
  const [state, setState] = useState<ReadState>({ phase: "idle" });
  const [check, setCheck] = useState<CheckState>({ status: "loading" });
  const [role, setRole] = useState("");
  const [level, setLevel] = useState("");
  const [dismissedPanel, setDismissedPanel] = useState(false);
  const run = useRef(0);
  const controller = useRef<AbortController | null>(null);

  function begin(): { id: number; signal: AbortSignal } {
    controller.current?.abort();
    controller.current = new AbortController();
    run.current += 1;
    return { id: run.current, signal: controller.current.signal };
  }

  async function runCheck(read: PostingReadData, nextRole: string, nextLevel: string) {
    const { id, signal } = begin();
    setCheck({ status: "loading" });
    const result: PostingCheckResult = await fetchPostingCheck({
      read,
      have: profile.skills,
      role: nextRole,
      level: nextLevel,
      signal,
    });
    if (id !== run.current) return;
    setCheck(result.kind === "ok" ? { status: "ok", view: buildCheckView(result.envelope), envelope: result.envelope } : { status: "error", error: result });
  }

  async function runRead() {
    const { id, signal } = begin();
    setState({ phase: "reading" });
    const result = await fetchPostingRead({ text, signal });
    if (id !== run.current) return;
    if (result.kind !== "ok") {
      setState({ phase: "error", error: result });
      return;
    }
    const read = result.response.data;
    const refusal = buildReadRefusal(read);
    if (refusal) {
      setState({ phase: "refused", refusal });
      return;
    }
    const nextRole = read.role ?? "other";
    const nextLevel = read.level ?? "unknown";
    setRole(nextRole);
    setLevel(nextLevel);
    setDismissedPanel(false);
    setState({ phase: "result", read });
    void runCheck(read, nextRole, nextLevel);
  }

  const reading = state.phase === "reading";
  // Một câu ngắn khi kết quả sẵn sàng; cả khối kết quả không nằm trong vùng aria-live.
  const announcement =
    state.phase === "refused"
      ? `${state.refusal.title}.`
      : state.phase === "result" && check.status === "ok"
        ? "Đã có kết quả soi tin."
        : "";

  return (
    <div className="flex flex-col gap-6">
      <PasteForm text={text} onTextChange={setText} onSubmit={() => void runRead()} reading={reading} />

      <div role="status" className="sr-only">
        {announcement}
      </div>

      <div aria-live="polite" className="empty:hidden">
        {reading && <p className="m-0 text-body-md text-text-secondary">Đang đọc tin…</p>}
      </div>

      {state.phase === "error" && <FailureNotice error={state.error} onRetry={() => void runRead()} />}

      {state.phase === "refused" && (
        <div className="flex flex-col gap-1 rounded-xl border border-border-chip bg-panel p-panel">
          <h2 className="m-0 text-ui text-text">{state.refusal.title}</h2>
          <p className="m-0 text-body-md text-text-secondary">{state.refusal.text}</p>
        </div>
      )}

      {state.phase === "result" && (
        <section aria-label="Kết quả soi tin" className="flex flex-col gap-4">
          <RoleLevelBar
            role={role}
            level={level}
            fallbackLabel={check.status === "ok" ? check.view.fallbackLabel : null}
            onRoleChange={(next) => {
              setRole(next);
              void runCheck(state.read, next, level);
            }}
            onLevelChange={(next) => {
              setLevel(next);
              void runCheck(state.read, role, next);
            }}
          />
          <div aria-live="polite">
            {check.status === "loading" && <p className="m-0 text-body-md text-text-secondary">Đang cập nhật so sánh…</p>}
          </div>
          {check.status === "error" && (
            <FailureNotice error={check.error} onRetry={() => void runCheck(state.read, role, level)} />
          )}
          {check.status === "ok" && (
            <MatchResult
              view={check.view}
              dismissedPanel={dismissedPanel}
              onDismissPanel={() => setDismissedPanel(true)}
              summary={<ResultSummary envelope={check.envelope} />}
              extra={
                <>
                  <MarketComparison envelope={check.envelope} />
                  <WarningChecklist check={check.envelope.data} read={state.read} />
                </>
              }
            />
          )}
        </section>
      )}
    </div>
  );
}

function FailureNotice({ error, onRetry }: { error: Failure; onRetry: () => void }) {
  const view = errorView(error);
  const snapshotDate = error.kind === "error" ? error.snapshotDate : null;
  return <LoadError message={view.text} snapshotDate={snapshotDate} onRetry={view.retry ? onRetry : undefined} />;
}
