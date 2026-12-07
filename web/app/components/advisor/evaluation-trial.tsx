"use client";

import { createContext, type FormEvent, type ReactNode, useContext, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";

import { type GapDecision, readEvaluationSession, writeEvaluationSession } from "@/lib/haido-keys";
import { ROLE_OPTIONS } from "@/lib/labels";
import { fetchSkills, type SkillsResult, skillDisplayName } from "@/lib/vocab";
import { SkillSearch } from "../skill-profile/skill-search";

const CLARITY = "Ở thời điểm hiện tại, mức độ rõ ràng của bạn về những kỹ năng cần ưu tiên học tiếp theo cho vị trí mục tiêu là bao nhiêu?";
const INTENT = "Sau phiên này, bạn có dự định sửa CV hoặc đổi thứ tự học trong 4 tuần tới không?";
const ERROR = "Chưa ghi được câu trả lời. Hãy thử lại.";
const FIELD = "min-h-target rounded-md border border-border-chip bg-inset px-3 text-body-md text-text";
const ACTION = "min-h-target rounded-md border border-border-chip bg-panel px-4 text-ui text-text hover:border-selected";
const PRIMARY = "min-h-target rounded-md bg-primary px-4 text-ui font-medium text-primary-ink disabled:opacity-50";

interface Trial {
  session_id: string;
  scenario: string;
  options: string[][];
}

interface StoredTrial {
  trial: Trial;
  role: string;
  completed: boolean;
}

function readStoredTrial(raw: string | null): StoredTrial | null {
  try {
    const value = raw ? JSON.parse(raw) as Partial<StoredTrial> : null;
    const data = value?.trial;
    if (!value || !data || !/^[0-9a-f-]{36}$/i.test(data.session_id)
      || typeof data.scenario !== "string" || !Array.isArray(data.options) || data.options.length !== 2
      || !data.options.every((lines) => Array.isArray(lines) && lines.every((line) => typeof line === "string"))
      || typeof value.role !== "string" || typeof value.completed !== "boolean") return null;
    return { trial: data, role: value.role, completed: value.completed };
  } catch {
    return null;
  }
}

const subscribeSession = () => () => {};
const serverSession = () => null;

export function trialHref(href: string, active: boolean): string {
  if (!active) return href;
  return href + (href.includes("?") ? "&mode=eval" : "?mode=eval");
}

interface TrialActions {
  role: string;
  requestCompletion: () => boolean;
  recordDecision: (skill: string, decision: GapDecision) => void;
}

const Context = createContext<TrialActions | null>(null);
const PATH = "/api/v1/eval/sessions";

export function useEvaluation() {
  return useContext(Context);
}

function post(path: string, payload: object) {
  return fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(10000),
  });
}

function Score({ label, value, onChange, clarity = false }: {
  label: string; value: string; onChange: (value: string) => void; clarity?: boolean;
}) {
  return (
    <label className="flex flex-col gap-2">
      <span>{label}</span>
      <select className={FIELD} required value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">Chọn điểm</option>
        <option value="1">{clarity ? "1 · Hoàn toàn chưa rõ" : "1 · Không hữu ích"}</option>
        <option value="2">2</option>
        <option value="3">3</option>
        <option value="4">4</option>
        <option value="5">{clarity ? "5 · Rất rõ" : "5 · Rất hữu ích"}</option>
      </select>
    </label>
  );
}

export function EvaluationTrial({ initialRole, children }: { initialRole: string; children: ReactNode }) {
  const [group, setGroup] = useState("");
  const [role, setRole] = useState(initialRole);
  const [skills, setSkills] = useState<string[]>([]);
  const [vocab, setVocab] = useState<SkillsResult | null>(null);
  const [before, setBefore] = useState("");
  const snapshot = useSyncExternalStore(subscribeSession, readEvaluationSession, serverSession);
  const persisted = useMemo(() => readStoredTrial(snapshot), [snapshot]);
  const [current, setCurrent] = useState<StoredTrial | null>(null);
  const study = current ?? persisted;
  const trial = study?.trial ?? null;
  const completed = study?.completed ?? false;
  const [ending, setEnding] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [after, setAfter] = useState("");
  const [willAct, setWillAct] = useState("");
  const [ratings, setRatings] = useState(["", ""]);
  const [preferred, setPreferred] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);
  const eventQueue = useRef(Promise.resolve());
  const failedDecisions = useRef(new Map<string, GapDecision>());
  const opener = useRef<HTMLElement | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    void fetchSkills({ signal: controller.signal }).then((loaded) => {
      if (!controller.signal.aborted) setVocab(loaded);
    });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (trial === null || ending) heading.current?.focus();
  }, [trial, ending]);

  const start = async (event: FormEvent) => {
    event.preventDefault();
    if (submitting || !group || !role || skills.length !== 3 || !before) return;
    setSubmitting(true);
    setError("");
    try {
      const response = await post(PATH, {
        group, role, skills, clarity: Number(before),
        device: window.matchMedia?.("(max-width: 639px)").matches ? "mobile" : "desktop",
      });
      if (!response.ok) throw new Error();
      const session = { trial: await response.json() as Trial, role, completed: false };
      writeEvaluationSession(JSON.stringify(session));
      setCurrent(session);
    } catch {
      setError(ERROR);
    } finally {
      setSubmitting(false);
    }
  };

  const requestCompletion = () => {
    if (completed) return false;
    opener.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    setEnding(true);
    return true;
  };

  const recordDecision = (skill: string, decision: GapDecision) => {
    if (!trial || completed) return;
    eventQueue.current = eventQueue.current.then(async () => {
      try {
        const response = await post(PATH + "/" + trial.session_id + "/events", { skill, decision });
        if (!response.ok) throw new Error();
        failedDecisions.current.delete(skill);
      } catch {
        failedDecisions.current.set(skill, decision);
      }
    });
  };

  const closePanel = () => {
    setEnding(false);
    requestAnimationFrame(() => opener.current?.focus());
  };

  const finish = async (event: FormEvent) => {
    event.preventDefault();
    if (!trial || submitting || completed || !after || !willAct || !preferred || ratings.some((v) => !v)) return;
    setSubmitting(true);
    setError("");
    try {
      await eventQueue.current;
      for (const [skill, decision] of failedDecisions.current) recordDecision(skill, decision);
      await eventQueue.current;
      if (failedDecisions.current.size) throw new Error();
      const response = await post(PATH + "/" + trial.session_id + "/complete", {
        clarity: Number(after), will_act: willAct === "yes", ratings: ratings.map(Number), preferred: Number(preferred),
      });
      if (!response.ok && response.status !== 409) throw new Error();
      if (study) {
        const done = { ...study, completed: true };
        writeEvaluationSession(JSON.stringify(done));
        setCurrent(done);
      }
      closePanel();
    } catch {
      setError(ERROR);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border-row pb-2 text-ui text-text">
        <strong>Chế độ thử nghiệm</strong>
        {trial && !completed && <button type="button" className={ACTION} onClick={requestCompletion}>Hoàn tất thử nghiệm &amp; Đánh giá</button>}
        {completed && <span role="status">Đã ghi nhận đánh giá.</span>}
      </div>
      {!trial ? (
        <section role="dialog" aria-labelledby="eval-opening" className="mx-auto w-full max-w-[65ch] rounded-xl border border-border bg-panel p-panel">
          <h1 id="eval-opening" ref={heading} tabIndex={-1} className="m-0 mb-4 text-title text-text">Trước khi bắt đầu</h1>
          <form onSubmit={start} className="flex flex-col gap-4 text-body-md text-text-secondary">
            <label className="flex flex-col gap-2">
              Bạn thuộc nhóm nào?
              <select className={FIELD} required value={group} onChange={(e) => setGroup(e.target.value)}>
                <option value="">Chọn nhóm</option>
                <option value="in_school">Trong trường</option>
                <option value="outside_school">Ngoài trường</option>
              </select>
            </label>
            <label className="flex flex-col gap-2">
              Vai trò mục tiêu
              <select className={FIELD} required value={role} onChange={(e) => setRole(e.target.value)}>
                <option value="">Chọn vai trò</option>
                {ROLE_OPTIONS.filter((option) => option.code !== "all").map((option) => (
                  <option key={option.code} value={option.code}>{option.label}</option>
                ))}
              </select>
            </label>
            <fieldset className="min-w-0 border-0 p-0">
              <legend className="mb-2">Chọn đúng ba kỹ năng bạn nghĩ mình cần học</legend>
              <SkillSearch vocab={vocab} owned={new Set(skills)} onToggle={(code) => setSkills((current) =>
                current.includes(code) ? current.filter((skill) => skill !== code) : current.length === 3 ? current : [...current, code]
              )} />
              {!!skills.length && <ul className="m-0 flex list-none flex-wrap gap-2 p-0" aria-label="Kỹ năng đã chọn">
                {skills.map((code) => {
                  const skill = vocab?.kind === "ok" ? vocab.skills.find((item) => item.code === code) : undefined;
                  return <li key={code}><button className={ACTION} type="button" onClick={() => setSkills(skills.filter((s) => s !== code))}>Bỏ {skill ? skillDisplayName(skill) : code}</button></li>;
                })}
              </ul>}
            </fieldset>
            <Score label={CLARITY} value={before} onChange={setBefore} clarity />
            {error && <p className="m-0 text-amber" role="alert">{error}</p>}
            <button className={PRIMARY} disabled={submitting || !group || !role || skills.length !== 3 || !before}>Bắt đầu thử nghiệm</button>
          </form>
        </section>
      ) : (
        <Context.Provider value={{ role: study?.role ?? role, requestCompletion, recordDecision }}>
          <div hidden={ending}>{children}</div>
        </Context.Provider>
      )}
      {trial && ending && (
        <section role="dialog" aria-labelledby="eval-ending" className="mx-auto w-full max-w-[72ch] rounded-xl border border-border bg-panel p-panel">
          <h2 id="eval-ending" ref={heading} tabIndex={-1} className="m-0 mb-4 text-title text-text">Đánh giá cuối phiên</h2>
          <form onSubmit={finish} className="flex flex-col gap-4 text-body-md text-text-secondary">
            <Score label={CLARITY} value={after} onChange={setAfter} clarity />
            <label className="flex flex-col gap-2">
              {INTENT}
              <select className={FIELD} required value={willAct} onChange={(e) => setWillAct(e.target.value)}>
                <option value="">Chọn câu trả lời</option>
                <option value="yes">Có</option>
                <option value="no">Không</option>
              </select>
            </label>
            <p className="m-0">{trial.scenario}</p>
            <div className="grid gap-4 sm:grid-cols-2">
              {trial.options.map((lines, index) => (
                <section key={index} className="rounded-lg border border-border-row p-3">
                  <h3 className="m-0 text-ui font-medium text-text">Phương án {index === 0 ? "A" : "B"}</h3>
                  <ul className="my-2 pl-5">{lines.map((line) => <li key={line}>{line}</li>)}</ul>
                  <Score label={index === 0 ? "Điểm phương án A" : "Điểm phương án B"} value={ratings[index]}
                    onChange={(value) => setRatings(ratings.map((rating, i) => i === index ? value : rating))} />
                </section>
              ))}
            </div>
            <label className="flex flex-col gap-2">
              Bạn thấy phương án nào hữu ích hơn?
              <select className={FIELD} required value={preferred} onChange={(e) => setPreferred(e.target.value)}>
                <option value="">Chọn phương án</option>
                <option value="0">Phương án A</option>
                <option value="1">Phương án B</option>
              </select>
            </label>
            {error && <p className="m-0 text-amber" role="alert">{error}</p>}
            <div className="flex flex-wrap gap-2">
              <button type="submit" className={PRIMARY} disabled={submitting || !after || !willAct || !preferred || ratings.some((v) => !v)}>Gửi đánh giá</button>
              <button type="button" className={ACTION} onClick={closePanel} disabled={submitting}>Quay lại Cố vấn</button>
            </div>
          </form>
        </section>
      )}
    </div>
  );
}
