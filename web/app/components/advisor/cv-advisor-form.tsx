"use client";

import Link from "next/link";
import { useEffect, useId, useRef, useState, useSyncExternalStore } from "react";

import {
  type AdvisorRoadmapData,
  type AdvisorRoadmapEnvelope,
  type AdvisorStage,
  CV_ACCEPT_ATTR,
  postAdvisorRoadmap,
  validateCvFile,
} from "@/lib/advisor-roadmap";
import type { Meta } from "@/lib/city-shares";
import { formatDate, formatPercent, NOT_ENOUGH_DATA } from "@/lib/city-shares-view";
import { buildCvPlanText, cvPlanFileName } from "@/lib/cv-plan-export";
import { sourcesText } from "@/lib/source-labels";
import { copyText } from "@/lib/clipboard";
import type { GapDecision } from "@/lib/haido-keys";
import { levelLabel, roleLabel } from "@/lib/labels";
import type { LearningPathEnvelope } from "@/lib/learning-path";
import { skillProfileHref } from "@/lib/newcomer-roles-view";
import { getGapSnapshot, getServerGapSnapshot, saveGapDecisions, subscribeProfile } from "@/lib/profile-store";

import { useEvaluation } from "./evaluation-trial";

const CV_STAGE_TEXT: Record<AdvisorStage | "uploading", string> = {
  uploading: "Đang gửi tệp để phân tích CV…",
  reading: "Đang đọc tệp CV…",
  extracting: "Đang nhận diện kỹ năng trong CV…",
  comparing: "Đang đối chiếu với tin tuyển dụng…",
};

const GAP_OPTIONS: readonly { id: GapDecision; label: string }[] = [
  { id: "know", label: "Đã biết, CV chưa ghi" },
  { id: "learn", label: "Chưa biết" },
  { id: "skip", label: "Không liên quan" },
];

interface CvAdvisorFormProps {
  role: string | null;
  level: string;
  haveSkills: readonly string[];
  skillName: (code: string) => string;
  advisorData: AdvisorRoadmapData | null;
  advisorMeta?: Meta;
  ownedSkills: ReadonlySet<string>;
  onSuccess: (envelope: AdvisorRoadmapEnvelope) => void;
  onSetSkillOwned?: (code: string, have: boolean) => void;
  onResetAdvisor?: () => void;
  /** Lộ trình đang hiện, để tải kèm danh sách bổ sung CV (#201). */
  pathEnvelope?: LearningPathEnvelope | null;
}

export function CvAdvisorForm({
  role,
  level,
  haveSkills,
  skillName,
  advisorData,
  advisorMeta,
  ownedSkills,
  onSuccess,
  onSetSkillOwned,
  onResetAdvisor,
  pathEnvelope = null,
}: CvAdvisorFormProps) {
  const trial = useEvaluation();
  const fileId = useId();
  const consentId = useId();
  const [file, setFile] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [stage, setStage] = useState<AdvisorStage | "uploading" | null>(null);
  const submitting = stage !== null;
  const [error, setError] = useState<string | null>(null);
  // CV scan/không đọc được (#196): mời chọn tệp khác hoặc tự chọn kỹ năng ở hồ sơ kỹ năng (#120).
  const [unreadable, setUnreadable] = useState(false);
  // Câu trả lời nằm trong hồ sơ trình duyệt (#200, #202), đọc qua store như hồ sơ kỹ năng.
  const decisions = useSyncExternalStore(subscribeProfile, getGapSnapshot, getServerGapSnapshot);
  const [cvCopy, setCvCopy] = useState<{ text: string; ok: boolean } | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => abortRef.current?.abort();
  }, []);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const picked = event.target.files?.[0] ?? null;
    setUnreadable(false);
    if (!picked) {
      setFile(null);
      setError(null);
      return;
    }
    const validationError = validateCvFile(picked);
    if (validationError) {
      setFile(null);
      setError(validationError);
      return;
    }
    setFile(picked);
    setError(null);
  };

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!role) {
      setError("Vui lòng chọn vai trò mục tiêu ở trên trước khi tải CV.");
      return;
    }
    if (!file) {
      setError("Vui lòng chọn tệp CV định dạng PDF hoặc DOCX (tối đa 5 MB).");
      return;
    }
    const validationError = validateCvFile(file);
    if (validationError) {
      setError(validationError);
      return;
    }
    if (!consent) {
      setError("Vui lòng đánh dấu đồng ý gửi nội dung CV để phân tích trước khi tạo lộ trình.");
      return;
    }

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setError(null);
    setUnreadable(false);
    setStage("uploading");
    try {
      const result = await postAdvisorRoadmap({
        file,
        role,
        level,
        consent: true,
        have: haveSkills,
        signal: controller.signal,
        onStage: (next) => { if (!controller.signal.aborted) setStage(next); },
      });
      if (controller.signal.aborted) return;

      if (result.kind === "ok") {
        setCvCopy(null);
        onSuccess(result.envelope);
      } else if (result.kind === "error") {
        setError(result.message);
        setUnreadable(result.code === "cv_unreadable");
      } else {
        setError("Không nhận được lộ trình phản hồi hợp lệ từ máy chủ. Vui lòng thử lại sau.");
      }
    } finally {
      if (!controller.signal.aborted) setStage(null);
    }
  };

  const remainingCore = advisorData
    ? advisorData.missing_core_skills.filter((code) => !ownedSkills.has(code))
    : [];
  const remainingCommon = advisorData
    ? advisorData.missing_common_skills.filter((code) => !ownedSkills.has(code))
    : [];
  // Mọi kỹ năng còn thiếu của ô JD đều trả lời được (#200), không cắt bớt.
  const gaps = advisorData?.cv_gaps;
  const gapCell = gaps?.[0]?.rate.cell_id;
  const gapSample = gapCell ? advisorMeta?.cells[gapCell]?.n_by_measure.skill_count : undefined;
  const allMissingForTriage = gaps?.length
    ? gaps.filter((row) => row.status === "missing").map((row) => ({ code: row.skill, group: "" }))
    : advisorData
    ? [
        ...advisorData.missing_core_skills.map((code) => ({ code, group: "Cốt lõi JD" as const })),
        ...advisorData.missing_common_skills
          .filter((code) => !advisorData.missing_core_skills.includes(code))
          .map((code) => ({ code, group: "Thường gặp JD" as const })),
      ]
    : [];
  // Danh sách bổ sung CV lấy từ câu trả lời đã lưu, nên vẫn còn ở lần mở sau khi CV đã không còn (#201, #202).
  const addToCvSkills = Object.entries(decisions)
    .filter(([, decision]) => decision === "know")
    .map(([code]) => code);

  const chooseDecision = (code: string, next: GapDecision) => {
    const prev = decisions[code];
    saveGapDecisions({ ...decisions, [code]: next });
    trial?.recordDecision(code, next);
    setCvCopy(null);
    if (next === "know") {
      onSetSkillOwned?.(code, true);
    } else if (prev === "know") {
      onSetSkillOwned?.(code, false);
    }
  };

  const copyAddToCv = async () => {
    if (addToCvSkills.length === 0) return;
    const text = addToCvSkills.map((code) => skillName(code)).join(", ");
    setCvCopy({ text, ok: await copyText(text) });
  };

  const downloadAddToCv = () => {
    if (trial?.requestCompletion()) return;
    if (addToCvSkills.length === 0) return;
    const planRole = pathEnvelope?.data.role ?? role ?? "";
    const planLevel = pathEnvelope?.data.level ?? level;
    const text = buildCvPlanText({
      roleLabel: roleLabel(planRole),
      levelLabel: levelLabel(planLevel),
      addToCv: addToCvSkills.map((code) => skillName(code)),
      stages:
        pathEnvelope?.data.stages.map((stage) => ({
          stage: stage.stage,
          title: stage.title,
          skills: stage.skills.map((node) => ({ name: skillName(node.skill), have: ownedSkills.has(node.skill) })),
        })) ?? [],
    });
    const url = URL.createObjectURL(new Blob([text], { type: "text/markdown;charset=utf-8" }));
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = cvPlanFileName(planRole || "vai-tro", planLevel);
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 0);
  };

  return (
    <section
      aria-labelledby="cv-advisor-heading"
      className="flex flex-col gap-4 rounded-xl border border-border bg-panel p-panel"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h2 id="cv-advisor-heading" className="m-0 text-section text-text">
          Cá nhân hóa lộ trình từ CV của bạn
        </h2>
        <span className="text-caption text-text-muted">PDF hoặc DOCX · Tối đa 5 MB · Không lưu tệp CV</span>
      </div>

      {!role && (
        <p className="m-0 text-caption text-text-muted">
          Chọn <strong className="text-text">Vai trò</strong> mục tiêu ở trên để mở khóa tạo lộ trình từ CV.
        </p>
      )}

      <form onSubmit={handleSubmit} className="flex flex-col gap-3" noValidate>
        <div className="flex flex-col gap-1.5">
          <span className="text-ui font-medium text-text-secondary">
            Tệp CV (PDF hoặc DOCX, tối đa 5 MB)
          </span>
          <div className="flex min-h-target flex-wrap items-center gap-3 rounded-lg border border-border-chip bg-inset px-3 py-2">
            <label
              htmlFor={fileId}
              className="inline-flex min-h-9 cursor-pointer items-center justify-center rounded-md border border-border-chip bg-panel px-3 py-1.5 text-ui font-medium text-text transition-colors hover:border-selected"
            >
              Chọn tệp CV
            </label>
            <input
              id={fileId}
              type="file"
              accept={CV_ACCEPT_ATTR}
              onChange={handleFileChange}
              aria-label="Tệp CV (PDF hoặc DOCX, tối đa 5 MB)"
              className="sr-only"
            />
            <span className="text-body-md text-text-secondary">
              {file ? (
                <>
                  Đã chọn: <span className="font-mono text-text">{file.name}</span>
                </>
              ) : (
                "Chưa chọn tệp nào"
              )}
            </span>
          </div>
        </div>

        <label
          htmlFor={consentId}
          className="flex min-h-target cursor-pointer items-start gap-3 rounded-lg border border-border-chip bg-inset px-3 py-2.5 text-caption text-text-secondary transition-colors hover:border-selected"
        >
          <input
            id={consentId}
            type="checkbox"
            checked={consent}
            onChange={(event) => {
              setConsent(event.target.checked);
              if (event.target.checked && error) setError(null);
            }}
            className="mt-0.5 size-4 shrink-0 cursor-pointer accent-selected"
          />
          <span>
            Tôi đồng ý gửi nội dung CV để phân tích lộ trình học. Máy chủ đọc CV trên RAM, xóa họ tên, email, số điện
            thoại, địa chỉ, ngày sinh, số giấy tờ và đường link, rồi gửi phần còn lại tới Anthropic (Mỹ) để phân tích.
            Không lưu CV.
          </span>
        </label>

        <Link href="/chinh-sach-du-lieu" className="w-fit text-caption text-text-secondary underline underline-offset-4">
          Chính sách dữ liệu
        </Link>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={submitting || !role}
            className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-primary bg-primary px-4 text-ui font-medium text-primary-ink transition-opacity hover:opacity-90 active:translate-y-px disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting ? "Đang tạo lộ trình…" : "Tạo lộ trình từ CV"}
          </button>
          {advisorData && onResetAdvisor && (
            <button
              type="button"
              onClick={onResetAdvisor}
              className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-border-chip px-4 text-ui text-text-secondary transition-colors hover:border-selected hover:text-text"
            >
              Quay lại lộ trình mặc định
            </button>
          )}
        </div>
      </form>

      {stage !== null && role && (
        <div
          role="status"
          aria-label="Tiến trình phân tích CV"
          className="flex flex-col gap-1 rounded-lg border border-border-chip bg-inset p-3 text-caption text-text-secondary"
        >
          <p className="m-0 text-text">{CV_STAGE_TEXT[stage]}</p>
        </div>
      )}

      {error && (
        <div role="alert" className="rounded-xl border border-amber-deep bg-notice p-3 text-body-md text-text">
          {error}
        </div>
      )}

      {error && unreadable && role && (
        <section
          aria-label="Cách tiếp tục khi không đọc được CV"
          className="flex flex-col gap-1 text-body-md text-text-secondary"
        >
          <p className="m-0">Chọn tệp CV khác ở trên (PDF xuất từ Word, Canva, Overleaf hoặc tệp DOCX), hoặc:</p>
          <Link
            href={skillProfileHref(role, level)}
            className="w-fit text-ui text-text underline underline-offset-4"
          >
            Tự chọn kỹ năng trong hồ sơ kỹ năng
          </Link>
        </section>
      )}

      {advisorData && (
        <section
          aria-labelledby="cv-gap-summary-heading"
          className="flex flex-col gap-3 rounded-lg border border-border-chip bg-inset p-4"
        >
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            {trial && <button type="button" className="min-h-target text-ui text-text underline" onClick={trial.requestCompletion}>Lưu kết quả</button>}
            <h3 id="cv-gap-summary-heading" className="m-0 text-ui font-medium text-text">
              Phân tích CV theo yêu cầu tuyển dụng
            </h3>
            <span className="rounded-md border border-border-chip bg-panel px-2.5 py-0.5 text-caption text-text-secondary">
              {advisorData.generation_mode === "llm"
                ? "Phân tích bằng AI + dữ liệu JD"
                : "Tổng hợp từ dữ liệu JD thị trường"}
            </span>
          </div>

          <p className="m-0 max-w-[75ch] text-body-md text-text-secondary">{advisorData.advisor_summary}</p>

          <div className="grid gap-3 sm:grid-cols-3">
            <div className="flex flex-col gap-1.5">
              <span className="text-ui font-medium text-text-secondary">Kỹ năng thấy trong CV</span>
              {advisorData.cv_skills.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {advisorData.cv_skills.map((code) => (
                    <span
                      key={code}
                      className="rounded-md border border-border-chip bg-panel px-2 py-0.5 text-caption text-text"
                    >
                      {skillName(code)}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-caption text-text-muted">Chưa nhận diện được kỹ năng trùng khớp từ khóa.</span>
              )}
            </div>

            <div className="flex flex-col gap-1.5">
              <span className="text-ui font-medium text-amber-soft">Cốt lõi JD cần bổ sung</span>
              {remainingCore.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {remainingCore.map((code) => (
                    <span
                      key={code}
                      className="rounded-md border border-amber-deep bg-notice px-2 py-0.5 text-caption text-text"
                    >
                      {skillName(code)}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-caption text-text-secondary">Đã phủ nhóm kỹ năng cốt lõi đang theo dõi.</span>
              )}
            </div>

            <div className="flex flex-col gap-1.5">
              <span className="text-ui font-medium text-text-secondary">Thường gặp JD cần bổ sung</span>
              {remainingCommon.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {remainingCommon.map((code) => (
                    <span
                      key={code}
                      className="rounded-md border border-border-chip bg-panel px-2 py-0.5 text-caption text-text-secondary"
                    >
                      {skillName(code)}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-caption text-text-secondary">Đã phủ nhóm kỹ năng thường gặp hiện tại.</span>
              )}
            </div>
          </div>

          {gaps && (
            <section aria-label="Đối chiếu CV ở cấp mới vào nghề" className="border-t border-border-row pt-3">
              <h4 className="m-0 text-ui font-medium text-text">Đối chiếu CV ở cấp mới vào nghề</h4>
              {gaps.length > 0 ? (
                <>
                  {advisorMeta && (
                    <p className="mb-2 mt-1 text-caption text-text-muted">
                      {gapSample !== undefined && <>Cỡ mẫu {gapSample} tin · </>}
                      {formatDate(advisorMeta.snapshot_date)} · {sourcesText(advisorMeta.sources)}
                    </p>
                  )}
                  <table className="w-full table-fixed border-collapse text-caption text-text-secondary">
                    <thead className="text-text-muted">
                      <tr className="border-b border-border-row">
                        <th scope="col" className="py-2 text-left">Kỹ năng</th>
                        <th scope="col" className="py-2 text-left">CV</th>
                        <th scope="col" className="py-2 text-right">Tỷ trọng tin</th>
                      </tr>
                    </thead>
                    <tbody>
                      {gaps.map((row) => (
                        <tr key={row.skill} className="border-b border-border-row">
                          <th scope="row" className="break-words py-2 pr-2 text-left font-medium">{skillName(row.skill)}</th>
                          <td className="py-2">{row.status === "in_cv" ? "Trong CV" : "Còn thiếu"}</td>
                          <td className="py-2 text-right">{row.rate.value === null ? NOT_ENOUGH_DATA : formatPercent(row.rate.value)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </>
              ) : <p className="mt-2 text-caption text-text-muted">{NOT_ENOUGH_DATA}</p>}
            </section>
          )}

          {allMissingForTriage.length > 0 && (
            <div className="flex flex-col gap-3 border-t border-border-row pt-3">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <h4 className="m-0 text-ui font-medium text-text">Xác nhận kỹ năng chưa thấy trong CV</h4>
                <span className="text-caption text-text-muted">
                  Trả lời cho từng kỹ năng; đổi lại được bất cứ lúc nào
                </span>
              </div>
              <ul className="m-0 flex list-none flex-col divide-y divide-border-row rounded-lg border border-border-chip bg-panel p-0">
                {allMissingForTriage.map((item) => {
                  const decision = decisions[item.code] ?? null;
                  return (
                    <li
                      key={item.code}
                      className="flex flex-wrap items-center justify-between gap-2 px-3 py-2"
                    >
                      <div className="flex items-baseline gap-2">
                        <span className="text-ui font-medium text-text">{skillName(item.code)}</span>
                        {item.group && <span className="text-caption text-text-muted">{item.group}</span>}
                      </div>
                      <div role="group" aria-label={`Trạng thái ${skillName(item.code)}`} className="flex flex-wrap gap-1.5">
                        {GAP_OPTIONS.map((opt) => {
                          const active = decision === opt.id;
                          return (
                            <button
                              key={opt.id}
                              type="button"
                              aria-pressed={active}
                              onClick={() => chooseDecision(item.code, opt.id)}
                              className={`min-h-target cursor-pointer rounded-md border px-2.5 text-caption transition-colors ${
                                active
                                  ? "border-selected bg-selected/15 font-medium text-text"
                                  : "border-border-chip bg-inset text-text-secondary hover:border-selected hover:text-text"
                              }`}
                            >
                              {opt.label}
                            </button>
                          );
                        })}
                      </div>
                    </li>
                  );
                })}
              </ul>
            </div>
          )}

        </section>
      )}

      {addToCvSkills.length > 0 && (
        <section
          aria-labelledby="add-to-cv-heading"
          className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-selected bg-panel p-3"
        >
          <div className="flex flex-col gap-1">
            <h3 id="add-to-cv-heading" className="m-0 text-ui font-semibold text-text">
              Nên bổ sung ngay vào CV ({addToCvSkills.length})
            </h3>
            <p className="m-0 text-body-md text-text-secondary">
              {addToCvSkills.map((code) => skillName(code)).join(", ")}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={copyAddToCv}
              className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-primary bg-primary px-3 text-ui font-medium text-primary-ink transition-opacity hover:opacity-90 active:translate-y-px"
            >
              {cvCopy?.ok ? "Đã sao chép" : "Sao chép danh sách"}
            </button>
            <button
              type="button"
              onClick={downloadAddToCv}
              className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-border-chip bg-inset px-3 text-ui text-text transition-colors hover:border-selected"
            >
              Tải danh sách kèm lộ trình
            </button>
          </div>
          {cvCopy && !cvCopy.ok && (
            <div className="flex flex-col gap-1">
              <p role="status" className="m-0 text-caption text-amber">
                Trình duyệt không cho sao chép tự động. Chọn danh sách bên dưới rồi tự sao chép.
              </p>
              <input
                type="text"
                readOnly
                aria-label="Danh sách bổ sung CV"
                value={cvCopy.text}
                onFocus={(event) => event.currentTarget.select()}
                className="min-h-target w-full rounded-md border border-border bg-panel px-3 text-caption text-text"
              />
            </div>
          )}
        </section>
      )}
    </section>
  );
}
