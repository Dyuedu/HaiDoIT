import { MAX_PROFILE_SKILLS, isSkillCode } from "@/lib/haido-keys";
import { DEFAULT_LEVEL, LEVEL_OPTIONS, ROLE_OPTIONS } from "@/lib/labels";

import { EvaluationTrial } from "../components/advisor/evaluation-trial";
import { LearningPathScreen } from "../components/advisor/learning-path-screen";

type SearchParams = Promise<{ [key: string]: string | string[] | undefined }>;

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function parseSharedSkills(raw: string | undefined): string[] | null {
  if (raw === undefined) return null;
  const out: string[] = [];
  const seen = new Set<string>();
  for (const part of raw.split(",")) {
    const code = part.trim();
    if (!code || seen.has(code) || !isSkillCode(code)) continue;
    seen.add(code);
    out.push(code);
    if (out.length === MAX_PROFILE_SKILLS) break;
  }
  return out;
}

/**
 * Trang `/co-van?role=&level=&skill=&skills=` (#121, #123, #217): lộ trình học theo chặng của một vai trò, mở ở một kỹ năng khi có
 * `skill` (#153), hoặc mở từ link chia sẻ khi có `skills` (#123). Server chỉ đọc tham số; số và hồ sơ trình duyệt nằm ở `LearningPathScreen`. Mã vai trò hay kỹ năng lạ
 * không được in như một tên.
 */
export default async function AdvisoryPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const roleCode = first(params.role);
  const levelCode = first(params.level);
  const skillCode = first(params.skill);
  const sharedSkills = parseSharedSkills(first(params.skills));
  const knownRole = ROLE_OPTIONS.some((option) => option.code === roleCode && option.code !== "all");
  const knownLevel = LEVEL_OPTIONS.some((option) => option.code === levelCode);

  const screen = (
    <section className="py-2">
      <LearningPathScreen
        initialRole={knownRole ? (roleCode as string) : null}
        initialLevel={knownLevel ? (levelCode as string) : null}
        profileLevel={knownLevel ? (levelCode as string) : DEFAULT_LEVEL}
        initialSkill={skillCode !== undefined && isSkillCode(skillCode) ? skillCode : null}
        initialSharedSkills={sharedSkills}
        unknownRole={roleCode !== undefined && !knownRole}
      />
    </section>
  );
  return first(params.mode) === "eval"
    ? <EvaluationTrial initialRole={knownRole ? roleCode ?? "" : ""}>{screen}</EvaluationTrial>
    : screen;
}
