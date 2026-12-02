/**
 * Tệp "Nên bổ sung vào CV" kèm lộ trình học (#201). Chỉ gồm tên kỹ năng và chặng, không có gì của CV.
 */

export interface CvPlanStage {
  stage: number;
  title: string;
  skills: { name: string; have: boolean }[];
}

export interface CvPlanInput {
  roleLabel: string;
  levelLabel: string;
  addToCv: string[];
  stages: CvPlanStage[];
}

export function buildCvPlanText({ roleLabel, levelLabel, addToCv, stages }: CvPlanInput): string {
  const lines = [`# Lộ trình học: ${roleLabel} (${levelLabel})`, "", "## Nên bổ sung vào CV", ""];
  for (const name of addToCv) lines.push(`- ${name}`);
  lines.push("");
  if (stages.length > 0) {
    lines.push("## Lộ trình học", "");
    for (const stage of stages) {
      lines.push(`### Chặng ${stage.stage}: ${stage.title}`, "");
      for (const skill of stage.skills) lines.push(`- [${skill.have ? "x" : " "}] ${skill.name}`);
      lines.push("");
    }
  }
  return lines.join("\n");
}

export function cvPlanFileName(role: string, level: string): string {
  return `hai-do-lo-trinh-${role}-${level}.md`;
}
