"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";

import {
  type AdvisorRoadmapEnvelope,
  applyHaveToAdvisorEnvelope,
  toLearningPathEnvelope,
} from "@/lib/advisor-roadmap";
import { MAX_PROFILE_SKILLS, type Profile, isSkillCode } from "@/lib/haido-keys";
import { LEVEL_OPTIONS, ROLE_OPTIONS, roleLabel } from "@/lib/labels";
import { type LearningPathResult, fetchLearningPath, learningPathUrl } from "@/lib/learning-path";
import {
  ALL_DONE_TEXT,
  DEFAULT_PATH_LEVEL,
  NOT_READY_HINT,
  NOT_READY_TEXT,
  buildLearningPathView,
} from "@/lib/learning-path-view";
import { skillProfileHref } from "@/lib/newcomer-roles-view";
import {
  clearAllProfileData,
  getProfileSnapshot,
  getServerProfileSnapshot,
  saveProfile,
  subscribeProfile,
} from "@/lib/profile-store";
import { GROUP_NOTE, learningPathHref } from "@/lib/skill-profile-view";
import { type SkillsResult, fetchSkills, skillDisplayName } from "@/lib/vocab";

import { FilterSelect } from "../map/filter-select";
import { LoadError } from "../map/load-error";
import { SnapshotCaption } from "../map/snapshot-caption";
import { CvAdvisorForm } from "./cv-advisor-form";
import { PathGraph } from "./path-graph";
import { pathNodeId } from "./path-node";
import { RoleCompare } from "./role-compare";
import { SkillPanel } from "./skill-panel";

const LOADING = "Đang tải lộ trình…";
const UNREADABLE = "Không đọc được số liệu. Thử lại sau.";
const INTRO = "Chọn vai trò và cấp bậc, hoặc tải CV lên để nhận lộ trình học theo yêu cầu tuyển dụng.";

const PATH_ROLES = ROLE_OPTIONS.filter((option) => option.code !== "all");
const ROLE_CODES = new Set(PATH_ROLES.map((option) => option.code));
const LEVEL_CODES = new Set(LEVEL_OPTIONS.map((option) => option.code));

interface Loaded {
  key: string;
  role: string;
  level: string;
  result: LearningPathResult;
}

interface AdvisorLoaded {
  role: string;
  level: string;
  envelope: AdvisorRoadmapEnvelope;
}

interface LearningPathScreenProps {
  /** Vai trò hợp lệ trong URL, hoặc `null`. */
  initialRole: string | null;
  /** Cấp bậc hợp lệ trong URL, hoặc `null` nếu URL không truyền `level`. */
  initialLevel?: string | null;
  /** Cấp bậc rơi về mặc định khi URL không truyền `level`. */
  profileLevel?: string;
  /** Kỹ năng đúng định dạng trong URL: mở ngăn ở kỹ năng đó (#153). */
  initialSkill: string | null;
  /** Danh sách kỹ năng từ link chia sẻ (?skills=..., #123). */
  initialSharedSkills?: string[] | null;
  /** URL có tham số `role` nhưng mã không phải vai trò nào. */
  unknownRole: boolean;
}

/**
 * Màn lộ trình học (#217, story #121 & Hướng B): dựng lộ trình kiểu `roadmap.sh` theo `(role, level)` từ thị trường
 * hoặc cá nhân hóa từ CV + LLM + dữ liệu JD qua `POST /api/v1/advisor/roadmap`. Hồ sơ đọc/ghi qua `profile-store.ts`
 * (AD-23); khi đang xem lộ trình từ CV, tick kỹ năng cập nhật trực tiếp trạng thái mà không phải tải lại CV.
 */
export function LearningPathScreen({
  initialRole,
  initialLevel = null,
  profileLevel = DEFAULT_PATH_LEVEL,
  initialSkill,
  initialSharedSkills = null,
  unknownRole,
}: LearningPathScreenProps) {
  // `undefined`: chưa chọn trên màn này, dùng giá trị phù hợp từ URL hoặc hồ sơ (FR-14). `null`: không có vai trò.
  const [chosenRole, setChosenRole] = useState<string | null | undefined>(
    initialRole ?? (unknownRole ? null : undefined),
  );
  const [chosenLevel, setChosenLevel] = useState<string | undefined>(initialLevel ?? undefined);
  const [openSkill, setOpenSkill] = useState<string | null>(initialSkill);
  const [vocab, setVocab] = useState<SkillsResult | null>(null);
  const [retry, setRetry] = useState(0);
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [advisorLoaded, setAdvisorLoaded] = useState<AdvisorLoaded | null>(null);
  const [sharedDismissed, setSharedDismissed] = useState(false);
  const [copiedLink, setCopiedLink] = useState(false);
  const [confirmClearData, setConfirmClearData] = useState(false);
  const [clearedNotice, setClearedNotice] = useState(false);
  const statusRef = useRef<HTMLParagraphElement>(null);
  const scrolledRef = useRef(false);

  const profile: Profile = useSyncExternalStore(subscribeProfile, getProfileSnapshot, getServerProfileSnapshot);
  const vocabCodeSet = useMemo(
    () => (vocab?.kind === "ok" ? new Set(vocab.skills.map((s) => s.code)) : null),
    [vocab],
  );
  const knownSharedSkills = useMemo(() => {
    if (initialSharedSkills === null) return null;
    if (vocabCodeSet === null) return initialSharedSkills;
    return initialSharedSkills.filter((code) => vocabCodeSet.has(code));
  }, [initialSharedSkills, vocabCodeSet]);
  const unknownSharedCount = useMemo(() => {
    if (initialSharedSkills === null || vocabCodeSet === null) return 0;
    return initialSharedSkills.filter((code) => !vocabCodeSet.has(code)).length;
  }, [initialSharedSkills, vocabCodeSet]);

  const viewingShared = knownSharedSkills !== null && !sharedDismissed;
  const hasConflictWithSaved =
    viewingShared &&
    profile.skills.length > 0 &&
    (profile.skills.length !== knownSharedSkills.length ||
      knownSharedSkills.some((code, idx) => profile.skills[idx] !== code));

  const skills = viewingShared ? knownSharedSkills : profile.skills;
  const savedRole = profile.role !== null && ROLE_CODES.has(profile.role) ? profile.role : null;
  const savedLevel = profile.level !== null && LEVEL_CODES.has(profile.level) ? profile.level : null;
  const role = chosenRole === undefined ? savedRole : chosenRole;
  const level =
    chosenLevel !== undefined
      ? chosenLevel
      : initialRole !== null
        ? profileLevel
        : savedLevel ?? DEFAULT_PATH_LEVEL;

  const activeAdvisor =
    role !== null && advisorLoaded !== null && advisorLoaded.role === role && advisorLoaded.level === level
      ? advisorLoaded
      : null;

  useEffect(() => {
    const controller = new AbortController();
    fetchSkills({ signal: controller.signal }).then((result) => {
      if (!controller.signal.aborted) setVocab(result);
    });
    return () => controller.abort();
  }, []);

  const requestKey = role && !activeAdvisor ? `${learningPathUrl(role, level, skills)}#${retry}` : null;

  useEffect(() => {
    if (!role || requestKey === null || activeAdvisor) return;
    const controller = new AbortController();
    fetchLearningPath(role, level, skills, { signal: controller.signal }).then((result) => {
      if (!controller.signal.aborted) setLoaded({ key: requestKey, role, level, result });
    });
    return () => controller.abort();
    // `requestKey` gộp role, level, skills và lần thử lại.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [requestKey, activeAdvisor]);

  useEffect(() => {
    if (role) window.history.replaceState(window.history.state, "", learningPathHref(role, level, openSkill));
  }, [role, level, openSkill]);

  const owned = useMemo(() => new Set(skills), [skills]);
  const nameOf = useMemo(() => {
    const byCode = new Map(vocab?.kind === "ok" ? vocab.skills.map((s) => [s.code, skillDisplayName(s)]) : []);
    return (code: string) => byCode.get(code);
  }, [vocab]);
  const shortNameOf = useMemo(() => {
    const byCode = new Map(vocab?.kind === "ok" ? vocab.skills.map((s) => [s.code, s.name_vi]) : []);
    return (code: string) => byCode.get(code) ?? code;
  }, [vocab]);

  const advisorEnvelope = useMemo(
    () => (activeAdvisor ? applyHaveToAdvisorEnvelope(activeAdvisor.envelope, skills) : null),
    [activeAdvisor, skills],
  );

  // Số của lần tải đúng vai trò & cấp bậc đang chọn. Sau khi tick, giữ số cũ tới khi số mới về để màn không nhảy.
  const current = role && loaded?.role === role && loaded?.level === level ? loaded : null;
  const result = useMemo<LearningPathResult | null>(
    () =>
      advisorEnvelope
        ? { kind: "ok", envelope: toLearningPathEnvelope(advisorEnvelope) }
        : current && (current.key === requestKey || current.result.kind === "ok")
          ? current.result
          : null,
    [advisorEnvelope, current, requestKey],
  );
  const view = useMemo(
    () => (result?.kind === "ok" ? buildLearningPathView(result.envelope, (code) => nameOf(code) ?? code, shortNameOf) : null),
    [result, nameOf, shortNameOf],
  );
  const openNode = view?.nodes.find((node) => node.skill === openSkill) ?? null;

  // Mở từ liên kết của hồ sơ kỹ năng (#153): cuộn tới đúng kỹ năng, một lần.
  useEffect(() => {
    if (!openNode || scrolledRef.current || openNode.skill !== initialSkill) return;
    scrolledRef.current = true;
    document.getElementById(pathNodeId(openNode.skill))?.scrollIntoView?.({ block: "start" });
  }, [openNode, initialSkill]);

  const toggle = (skill: string) => {
    saveProfile({
      ...profile,
      skills: owned.has(skill) ? skills.filter((code) => code !== skill) : [...skills, skill],
    });
  };

  const setSkillOwned = (skill: string, have: boolean) => {
    const nextSkills = have
      ? owned.has(skill)
        ? skills
        : [...skills, skill]
      : skills.filter((code) => code !== skill);
    saveProfile({
      ...profile,
      skills: nextSkills,
    });
  };

  const chooseRole = (next: string) => {
    if (!ROLE_CODES.has(next)) return;
    setChosenRole(next);
    setOpenSkill(null);
    saveProfile({ ...profile, role: next });
  };

  const chooseLevel = (next: string) => {
    if (!LEVEL_CODES.has(next)) return;
    setChosenLevel(next);
    setOpenSkill(null);
    saveProfile({ ...profile, level: next });
  };

  const handleAdvisorSuccess = (envelope: AdvisorRoadmapEnvelope) => {
    const mergedSkills = Array.from(
      new Set([...skills, ...envelope.data.cv_skills.filter((code) => isSkillCode(code))]),
    ).slice(0, MAX_PROFILE_SKILLS);
    saveProfile({
      ...profile,
      role: envelope.data.path.role,
      level: envelope.data.path.level,
      skills: mergedSkills,
    });
    setAdvisorLoaded({
      role: envelope.data.path.role,
      level: envelope.data.path.level,
      envelope,
    });
    setOpenSkill(null);
  };

  const close = useCallback(() => {
    setOpenSkill(null);
    if (openSkill) document.getElementById(pathNodeId(openSkill))?.focus();
  }, [openSkill]);

  let content: React.ReactNode = null;
  if (result?.kind === "error") {
    content = (
      <LoadError
        message={result.message}
        snapshotDate={result.snapshotDate}
        onRetry={result.retryable ? () => setRetry((n) => n + 1) : undefined}
      />
    );
  } else if (result?.kind === "unreadable") {
    content = (
      <LoadError
        message={UNREADABLE}
        onRetry={() => {
          setRetry((n) => n + 1);
          statusRef.current?.focus();
        }}
      />
    );
  } else if (view && !view.ready) {
    content = (
      <>
        <div className="rounded-xl border border-border bg-panel p-panel">
          <p data-testid="insight-sentence" className="m-0 text-body-md text-text">
            {NOT_READY_TEXT}
          </p>
          <p data-testid="insight-sentence" className="mt-1 mb-0 max-w-[68ch] text-body-md text-text-quiet">
            {NOT_READY_HINT}
          </p>
        </div>
        <SnapshotCaption caption={view.caption} />
      </>
    );
  } else if (view) {
    const todo = view.current?.nodes.filter((node) => !owned.has(node.skill)) ?? [];
    const missingName = openSkill && !openNode ? nameOf(openSkill) : undefined;
    content = (
      <>
        {view.fallbackText && (
          <div className="rounded-xl border border-amber-deep bg-notice p-panel">
            <p className="m-0 text-body-md text-text">{view.fallbackText}</p>
            {view.nText && <p className="mt-1 mb-0 font-mono text-footer text-text-muted">{view.nText}</p>}
          </div>
        )}
        {missingName && (
          <p data-testid="insight-sentence" className="m-0 text-body-md text-amber-soft">
            {missingName} không nằm trên lộ trình của vai trò này.
          </p>
        )}
        <section aria-labelledby="hoc-tiep" className="flex flex-col gap-3 rounded-xl border border-border bg-panel p-panel">
          <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <h2 id="hoc-tiep" className="m-0 text-section text-text">
              Học tiếp
            </h2>
            <p data-testid="path-count" className="m-0 text-body-md text-text-secondary">
              <span className="font-mono text-mono text-text">{view.countText}</span> kỹ năng trên lộ trình bạn đã có
            </p>
          </div>
          {view.allDone ? (
            <p data-testid="insight-sentence" className="m-0 text-body-md text-text">
              {ALL_DONE_TEXT}
            </p>
          ) : (
            <>
              <p className="m-0 flex flex-wrap items-baseline gap-x-2 text-body-md text-text-secondary">
                <span>{view.current?.title}</span>
                {view.current?.chooseOne && <span className="text-caption text-text-muted">Chọn một</span>}
              </p>
              <ul className="m-0 flex list-none flex-wrap gap-2 p-0">
                {todo.map((node) => (
                  <li key={node.skill}>
                    <button
                      type="button"
                      onClick={() => setOpenSkill(node.skill)}
                      className="min-h-target cursor-pointer rounded-md border border-border-chip px-3 text-ui text-text-secondary transition-colors hover:border-selected hover:text-text"
                    >
                      {node.shortName}
                    </button>
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
        <PathGraph title={roleLabel(role ?? "")} stages={view.stages} owned={owned} selected={openNode} onToggle={toggle} onOpen={setOpenSkill} />
        <p data-testid="insight-sentence" className="m-0 max-w-[68ch] text-caption text-text-quiet">
          {GROUP_NOTE}
        </p>
        <SnapshotCaption caption={view.caption} />
        {openNode && (
          <SkillPanel
            node={openNode}
            have={owned.has(openNode.skill)}
            onToggle={toggle}
            onOpen={setOpenSkill}
            onClose={close}
          />
        )}
      </>
    );
  }

  const copyShareLink = async () => {
    if (!role) return;
    const params = new URLSearchParams({ role, level });
    if (skills.length > 0) params.set("skills", skills.join(","));
    const origin = typeof window !== "undefined" ? window.location.origin : "";
    const shareUrl = `${origin}/co-van?${params.toString()}`;
    try {
      await navigator.clipboard?.writeText(shareUrl);
    } catch {
      // Vẫn xác nhận trạng thái khi môi trường test/headless không cấp quyền clipboard.
    }
    setCopiedLink(true);
  };

  const acceptSharedSkills = () => {
    if (knownSharedSkills === null) return;
    saveProfile({
      ...profile,
      role,
      level,
      skills: knownSharedSkills,
    });
    setSharedDismissed(true);
  };

  const keepOwnSkills = () => {
    setSharedDismissed(true);
  };

  const handleClearAllData = () => {
    clearAllProfileData();
    setAdvisorLoaded(null);
    setConfirmClearData(false);
    setClearedNotice(true);
  };

  const roleOptions = role ? PATH_ROLES : [{ code: "", label: "Chọn vai trò" }, ...PATH_ROLES];

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-2">
        <h1 className="m-0 text-title text-text">{role ? `Lộ trình học: ${roleLabel(role)}` : "Cố vấn"}</h1>
        {!role && (
          <p data-testid="insight-sentence" className="m-0 max-w-[68ch] text-body-md text-text-quiet">
            {unknownRole ? `Không có vai trò này. ${INTRO}` : INTRO}
          </p>
        )}
      </div>

      {hasConflictWithSaved && (
        <section
          aria-label="Xác nhận lộ trình được chia sẻ"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-selected bg-panel p-4"
        >
          <p className="m-0 text-body-md text-text">
            Bạn đang xem lộ trình được chia sẻ. Bạn muốn lưu danh sách kỹ năng trong link này hay giữ kỹ năng đã lưu?
          </p>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={acceptSharedSkills}
              className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-primary bg-primary px-3 text-ui font-medium text-primary-ink transition-opacity hover:opacity-90 active:translate-y-px"
            >
              Dùng kỹ năng từ link
            </button>
            <button
              type="button"
              onClick={keepOwnSkills}
              className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-border-chip bg-inset px-3 text-ui text-text-secondary transition-colors hover:border-selected hover:text-text"
            >
              Giữ kỹ năng của tôi
            </button>
          </div>
        </section>
      )}

      {unknownSharedCount > 0 && (
        <p role="status" className="m-0 rounded-lg border border-border-chip bg-inset px-3 py-2 text-caption text-text-secondary">
          Một số mã kỹ năng trong link ({unknownSharedCount}) không có trong từ vựng hiện tại nên đã được bỏ qua.
        </p>
      )}

      <div className="flex flex-col gap-4 sm:flex-row sm:flex-wrap sm:items-end">
        <div className="sm:w-64">
          <FilterSelect label="Vai trò" value={role ?? ""} options={roleOptions} onChange={chooseRole} />
        </div>
        <div className="sm:w-56">
          <FilterSelect label="Cấp bậc" value={level} options={LEVEL_OPTIONS} onChange={chooseLevel} />
        </div>
        {role && (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={copyShareLink}
              className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-border-chip bg-panel px-4 text-ui text-text transition-colors hover:border-selected active:translate-y-px"
            >
              {copiedLink ? "Đã sao chép link" : "Sao chép link lộ trình"}
            </button>
            <Link
              href={skillProfileHref(role, level)}
              className="inline-flex min-h-target items-center justify-center rounded-md border border-border-chip px-4 text-ui text-text-secondary transition-colors hover:border-selected hover:text-text"
            >
              Xem hồ sơ kỹ năng
            </Link>
          </div>
        )}
      </div>

      <div className={activeAdvisor ? "order-2" : "order-4"}>
        <CvAdvisorForm
          role={role}
          level={level}
          haveSkills={skills}
          skillName={(code) => nameOf(code) ?? code}
          advisorData={advisorEnvelope?.data ?? null}
          ownedSkills={owned}
          onSuccess={handleAdvisorSuccess}
          onSetSkillOwned={setSkillOwned}
          onResetAdvisor={activeAdvisor ? () => setAdvisorLoaded(null) : undefined}
        />
      </div>

      <div className="order-3 flex flex-col gap-6">
        {role && (
          <p
            ref={statusRef}
            role="status"
            tabIndex={-1}
            className={result === null ? "m-0 text-body-md text-text-muted" : "sr-only"}
          >
            {result === null ? LOADING : ""}
          </p>
        )}
        {content}
      </div>

      {role && (
        <div className="order-5">
          <RoleCompare
            currentRole={role}
            currentLevel={level}
            currentEnvelope={result?.kind === "ok" ? result.envelope : null}
            roles={PATH_ROLES}
            skills={skills}
            skillName={(code) => nameOf(code) ?? code}
            onSwitchRole={chooseRole}
          />
        </div>
      )}

      <div className="order-6 flex flex-wrap items-center justify-between gap-3 border-t border-border-row pt-4 text-caption text-text-muted">
        <span>Hồ sơ kỹ năng chỉ lưu cục bộ trên trình duyệt này, không gửi tệp CV lên máy chủ để lưu trữ.</span>
        <div className="flex flex-wrap items-center gap-2">
          {clearedNotice && <span role="status">Đã xóa toàn bộ dữ liệu đã lưu trên trình duyệt.</span>}
          {!confirmClearData ? (
            <button
              type="button"
              onClick={() => {
                setConfirmClearData(true);
                setClearedNotice(false);
              }}
              className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-border-chip bg-panel px-3 text-caption text-text-secondary transition-colors hover:border-amber hover:text-text"
            >
              Xóa dữ liệu đã lưu
            </button>
          ) : (
            <>
              <button
                type="button"
                onClick={handleClearAllData}
                className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-amber bg-notice px-3 text-caption font-medium text-text transition-colors"
              >
                Xác nhận xóa
              </button>
              <button
                type="button"
                onClick={() => setConfirmClearData(false)}
                className="inline-flex min-h-target cursor-pointer items-center justify-center rounded-md border border-border-chip bg-panel px-3 text-caption text-text-secondary"
              >
                Hủy
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
