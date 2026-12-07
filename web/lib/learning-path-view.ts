/**
 * Màn lộ trình học (#217): dựng chữ hiển thị từ envelope của `GET /api/v1/learning-path`.
 *
 * Không tính số mới, không sắp xếp lại, không đếm (AD-7, AD-22): thứ tự kỹ năng, chặng đang học, "N/M" và tỷ lệ đều của
 * API. Mỗi chặng là một chủ đề; việc duy nhất ở đây là đặt cụm kỹ năng của chặng so le phải trái để vẽ. Câu trên màn không
 * chứa số; số đứng ở ô riêng (DEC-6).
 */

import {
  ANY_YEARS_TEXT,
  NOT_ENOUGH_DATA,
  type SnapshotCaption,
  filtersText,
  formatCount,
  formatPercent,
  snapshotCaption,
} from "./city-shares-view";
import { levelLabel, roleLabel } from "./labels";
import type { LearningPathEnvelope, PathResource, PathSkill, ResourceKind } from "./learning-path";
import { GROUP_LABELS } from "./skill-profile-view";

/** Cấp bậc mặc định khi URL và hồ sơ chưa chọn cấp bậc (#217, Hướng B). */
export const DEFAULT_PATH_LEVEL = "entry";

/** Bí danh tương thích ngược của `DEFAULT_PATH_LEVEL`. */
export const PATH_LEVEL = DEFAULT_PATH_LEVEL;

export const NOT_READY_TEXT = "Chưa có đồ thị kỹ năng theo số liệu tuyển dụng cho lựa chọn này.";
export const NOT_READY_HINT = "Mở hồ sơ kỹ năng để xem yêu cầu tuyển dụng của vai trò này.";
export const ALL_DONE_TEXT = "Bạn đã đi hết các chặng của lộ trình này.";

/** Tiêu đề nhóm tài liệu theo loại (#121). */
export const RESOURCE_HEADINGS: Record<ResourceKind, string> = {
  overview: "Tìm hiểu",
  learn: "Học",
  practice: "Thực hành",
};
export const FREE_TEXT = "Miễn phí";
export const PAID_TEXT = "Trả phí";

export interface ResourceItemView {
  title: string;
  url: string;
  /** "Miễn phí" hoặc "Trả phí": chữ, không chỉ màu. */
  costText: string;
}

export interface ResourceGroupView {
  kind: ResourceKind;
  heading: string;
  items: ResourceItemView[];
}

export interface SkillLink {
  skill: string;
  name: string;
}

/** Loại ô để tô màu; `unknown` khi API ẩn nhóm. */
export type NodeKind = "core" | "common" | "foundation" | "unknown";

export interface PathNode {
  skill: string;
  /** Tên đầy đủ, song ngữ khi hai tên khác nhau. */
  name: string;
  /** Tên ngắn ghi trên ô. */
  shortName: string;
  kind: NodeKind;
  /** "65,4%", hoặc "chưa đủ dữ liệu" khi `null_data`. */
  shareText: string;
  shareShown: boolean;
  /** "Kỹ năng nền tảng (cần cho X, Y)" (FR-20), "Cốt lõi", "Thường gặp"; `null` khi `null_data`. */
  groupText: string | null;
  /** Kỹ năng trên lộ trình phải học trước kỹ năng này (cạnh trực tiếp), theo thứ tự lộ trình. */
  needs: SkillLink[];
  /** Kỹ năng trên lộ trình cần kỹ năng này (cạnh trực tiếp). */
  unlocks: SkillLink[];
  /** Các lựa chọn khác của cùng chặng chọn một; rỗng ở chặng thường. */
  alternatives: SkillLink[];
  blurb: string;
  /** Tài liệu gom theo loại, giữ nguyên thứ tự API (nhóm theo lần gặp đầu); không có nhóm rỗng. */
  resources: ResourceGroupView[];
}

export type PathSide = "left" | "right";

export type StageState = "done" | "current" | "later";

export interface PathStageView {
  stage: number;
  title: string;
  chooseOne: boolean;
  state: StageState;
  side: PathSide;
  nodes: PathNode[];
}

export interface LearningPathView {
  ready: boolean;
  stages: PathStageView[];
  /** Mọi kỹ năng theo thứ tự lộ trình. */
  nodes: PathNode[];
  /** Chặng đang học (gồm cả kỹ năng đã có); `null` khi đã đi hết. */
  current: PathStageView | null;
  allDone: boolean;
  /** "3/14" do API đếm. */
  countText: string;
  /** Câu quay về của API, nguyên văn; `null` khi chọn thẳng ô. */
  fallbackText: string | null;
  /** "Tính trên 157 tin"; `null` khi API ẩn mọi tỷ lệ. */
  nText: string | null;
  caption: SnapshotCaption;
  /** "Các kỹ năng phổ biến ở cấp này chưa có trong lộ trình: A, B."; `null` khi API không ghi kỹ năng nào. Không có số. */
  notOnPathText: string | null;
}

/** Gom theo loại, giữ thứ tự API: web không sắp xếp lại (AD-22). */
function groupResources(resources: PathResource[]): ResourceGroupView[] {
  const groups = new Map<ResourceKind, ResourceGroupView>();
  for (const { title, url, kind, cost } of resources) {
    const group = groups.get(kind) ?? { kind, heading: RESOURCE_HEADINGS[kind], items: [] };
    group.items.push({ title, url, costText: cost === "free" ? FREE_TEXT : PAID_TEXT });
    groups.set(kind, group);
  }
  return [...groups.values()];
}

function groupText(skill: PathSkill, names: (code: string) => string): string | null {
  if (skill.group === null) return null;
  if (skill.foundation_for.length > 0) return `Kỹ năng nền tảng (cần cho ${skill.foundation_for.map(names).join(", ")})`;
  return GROUP_LABELS[skill.group];
}

function kindOf(skill: PathSkill): NodeKind {
  if (skill.group === null) return "unknown";
  if (skill.foundation_for.length > 0) return "foundation";
  return skill.group === "core" ? "core" : "common";
}

export function buildLearningPathView(
  envelope: LearningPathEnvelope,
  names: (code: string) => string,
  shortNames: (code: string) => string = names,
): LearningPathView {
  const { data, meta } = envelope;
  const link = (code: string): SkillLink => ({ skill: code, name: names(code) });
  const all = data.stages.flatMap((stage) => stage.skills);

  const toNode = (skill: PathSkill, choices: PathSkill[]): PathNode => {
    const shareShown = skill.rate.display === "shown" && skill.rate.value !== null;
    return {
      skill: skill.skill,
      name: names(skill.skill),
      shortName: shortNames(skill.skill),
      kind: kindOf(skill),
      shareText: shareShown ? formatPercent(skill.rate.value as number) : NOT_ENOUGH_DATA,
      shareShown,
      groupText: groupText(skill, names),
      needs: all.filter((other) => other.prerequisite_for.includes(skill.skill)).map((other) => link(other.skill)),
      unlocks: skill.prerequisite_for.map(link),
      alternatives: choices.filter((other) => other.skill !== skill.skill).map((other) => link(other.skill)),
      blurb: skill.blurb,
      resources: groupResources(skill.resources),
    };
  };

  const state = (stage: number): StageState => {
    if (data.current_stage === null || stage < data.current_stage) return "done";
    return stage === data.current_stage ? "current" : "later";
  };

  const stages = data.stages.map(
    ({ stage, title, choose_one: chooseOne, skills }, index): PathStageView => ({
      stage,
      title,
      chooseOne,
      state: state(stage),
      side: index % 2 === 0 ? "right" : "left",
      nodes: skills.map((skill) => toNode(skill, chooseOne ? skills : [])),
    }),
  );
  const nodes = stages.flatMap((stage) => stage.nodes);
  const cell = data.cell_id === null ? null : meta.cells[data.cell_id];

  return {
    ready: data.status === "ready",
    stages,
    nodes,
    current: stages.find((stage) => stage.state === "current") ?? null,
    allDone: data.status === "ready" && data.current_stage === null,
    countText: `${data.have_on_path}/${data.path_size}`,
    fallbackText: cell?.fallback_label ?? null,
    nText: cell && nodes.some((node) => node.shareShown) ? `Tính trên ${formatCount(cell.n)} tin` : null,
    caption: snapshotCaption(meta, filtersText([roleLabel(data.role), levelLabel(data.level), ANY_YEARS_TEXT])),
    notOnPathText:
      data.not_on_path.length === 0
        ? null
        : `Các kỹ năng phổ biến ở cấp này chưa có trong lộ trình: ${data.not_on_path.map(names).join(", ")}.`,
  };
}

/**
 * Đường cong nối giữa cạnh ô chặng với giữa hàng thứ `index` trong `count` hàng cao bằng nhau, trong hệ 100×100 được kéo
 * giãn theo khung. Không cần đo DOM: các hàng của một bên luôn cao bằng nhau (`auto-rows-fr`).
 */
export function connectorPath(side: PathSide, index: number, count: number): string {
  const y = ((index + 0.5) / count) * 100;
  const [from, to] = side === "right" ? [0, 100] : [100, 0];
  return `M ${from} 50 C 50 50, 50 ${y}, ${to} ${y}`;
}
