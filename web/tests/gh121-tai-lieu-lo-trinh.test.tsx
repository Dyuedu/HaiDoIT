import { render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import AdvisoryPage from "@/app/co-van/page";
import { isAdvisorRoadmapEnvelope } from "@/lib/advisor-roadmap";
import { fetchLearningPath, resourceKey, type LearningPathEnvelope, type PathResource } from "@/lib/learning-path";
import { buildLearningPathView } from "@/lib/learning-path-view";

import { jsonResponse } from "./helpers/fetch";
import { clonePath, routeLearningPath } from "./helpers/learning-path";
import notOnPathJson from "./fixtures/learning-path-backend.not-on-path.json";

// #121 (FR-22, FR-23, AD-22; DEC-14 sửa 2026-12-07) — mỗi kỹ năng có 2 đến 5 tài liệu phân loại; lộ trình ghi các kỹ năng
// phổ biến của cấp mà lộ trình chưa có (`not_on_path`). Web hiện đúng thứ tự API gửi, không sắp xếp lại (AD-22).

const OVERVIEW: PathResource = { title: "Git là gì", url: "https://en.wikipedia.org/wiki/Git", kind: "overview", cost: "free" };
const LEARN: PathResource = { title: "Sách Pro Git", url: "https://git-scm.com/book/en/v2", kind: "learn", cost: "free" };
const LEARN_PAID: PathResource = { title: "Khóa Git", url: "https://www.udemy.com/course/git/", kind: "learn", cost: "paid" };
const PRACTICE: PathResource = { title: "Học nhánh Git", url: "https://learngitbranching.js.org/", kind: "practice", cost: "free" };

async function open(params: Record<string, string>) {
  return render(await AdvisoryPage({ searchParams: Promise.resolve(params) }));
}

function withResources(items: PathResource[]): LearningPathEnvelope {
  const env = clonePath("backend");
  env.data.stages[0].skills[0].resources = items;
  return env;
}

beforeEach(() => {
  window.localStorage.clear();
  window.history.replaceState(null, "", "/co-van");
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("fr22 fr23 gh121 — tài liệu phân loại trong ngăn kỹ năng", () => {
  it("fr23: nhóm theo loại với tiêu đề Tìm hiểu, Học, Thực hành; nhãn chữ Miễn phí hay Trả phí; đúng thứ tự API", async () => {
    const env = withResources([OVERVIEW, LEARN, LEARN_PAID, PRACTICE]);
    const code = env.data.stages[0].skills[0].skill;
    routeLearningPath({ learningPath: () => jsonResponse(200, env) });
    await open({ role: "backend", skill: code });
    const dialog = await screen.findByRole("dialog");
    const headings = within(dialog).getAllByRole("heading", { level: 3 }).map((h) => h.textContent);
    expect(headings.filter((h) => ["Tìm hiểu", "Học", "Thực hành"].includes(h ?? ""))).toEqual(["Tìm hiểu", "Học", "Thực hành"]);
    const links = within(dialog).getAllByRole("link");
    expect(links.map((a) => a.getAttribute("href"))).toEqual([OVERVIEW.url, LEARN.url, LEARN_PAID.url, PRACTICE.url]);
    for (const a of links) {
      expect(a.getAttribute("target")).toBe("_blank");
      expect(a.getAttribute("rel")).toBe("noopener noreferrer");
    }
    const items = links.map((a) => a.closest("li")?.textContent ?? "");
    expect(items.map((t) => (t.includes("Trả phí") ? "paid" : t.includes("Miễn phí") ? "free" : "none"))).toEqual([
      "free", "free", "paid", "free",
    ]);
  });

  it("fr23: nhóm rỗng thì bỏ tiêu đề", async () => {
    const env = withResources([LEARN, LEARN_PAID]);
    const code = env.data.stages[0].skills[0].skill;
    routeLearningPath({ learningPath: () => jsonResponse(200, env) });
    await open({ role: "backend", skill: code });
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).queryByRole("heading", { name: "Tìm hiểu" })).toBeNull();
    expect(within(dialog).queryByRole("heading", { name: "Thực hành" })).toBeNull();
    expect(within(dialog).getByRole("heading", { name: "Học" })).toBeTruthy();
  });

  it("ad22: view giữ thứ tự API, không sắp xếp lại", () => {
    const env = withResources([OVERVIEW, LEARN_PAID, LEARN, PRACTICE]); // sai thứ tự cố ý: API là nguồn thứ tự
    const view = buildLearningPathView(env, (c) => c);
    expect(view.nodes[0].resources.flatMap((g) => g.items.map((i) => i.title))).toEqual([
      OVERVIEW.title, LEARN_PAID.title, LEARN.title, PRACTICE.title,
    ]);
    expect(view.nodes[0].resources.map((g) => g.heading)).toEqual(["Tìm hiểu", "Học", "Thực hành"]);
  });
});

describe("fr22 ad17 gh121 — hợp đồng tài liệu và not_on_path", () => {
  const broken: [string, (env: LearningPathEnvelope) => void][] = [
    ["chỉ một tài liệu", (e) => (e.data.stages[0].skills[0].resources = [LEARN])],
    ["sáu tài liệu", (e) => (e.data.stages[0].skills[0].resources = Array.from({ length: 6 }, (_, i) => ({ ...LEARN, url: `https://git-scm.com/${i}` })))],
    ["kind lạ", (e) => ((e.data.stages[0].skills[0].resources[0] as unknown as { kind: string }).kind = "video")],
    ["cost lạ", (e) => ((e.data.stages[0].skills[0].resources[0] as unknown as { cost: string }).cost = "freemium")],
    ["tài liệu không https", (e) => (e.data.stages[0].skills[0].resources[0].url = "javascript:alert(1)")],
    ["tiêu đề rỗng", (e) => (e.data.stages[0].skills[0].resources[0].title = "")],
    ["khóa cũ resource", (e) => {
      const skill = e.data.stages[0].skills[0] as unknown as Record<string, unknown>;
      skill.resource = { title: "t", url: "https://x.test" };
      delete skill.resources;
    }],
    ["URL có dấu gạch ngược", (e) => (e.data.stages[0].skills[0].resources[0].url = "https://git-scm.com\\evil.com/x")],
    ["URL có @", (e) => (e.data.stages[0].skills[0].resources[0].url = "https://git-scm.com@evil.com/x")],
    ["URL có khoảng trắng", (e) => (e.data.stages[0].skills[0].resources[0].url = "https://git-scm.com/a b")],
    ["loại tài liệu sai thứ tự (practice trước learn)", (e) => (e.data.stages[0].skills[0].resources = [PRACTICE, LEARN])],
    ["learn trước overview", (e) => (e.data.stages[0].skills[0].resources = [LEARN, OVERVIEW])],
    ["not_ready mà not_on_path không rỗng", (e) => {
      e.data.status = "not_ready";
      e.data.stages = [];
      e.data.cell_id = null;
      e.data.current_stage = null;
      e.data.not_on_path = ["docker"];
    }],
    ["thiếu not_on_path", (e) => delete (e.data as unknown as Record<string, unknown>).not_on_path],
    ["not_on_path không phải mảng chuỗi", (e) => ((e.data as unknown as { not_on_path: unknown }).not_on_path = [1])],
  ];
  for (const [name, mutate] of broken) {
    it(`fr22: ${name}`, async () => {
      const env = clonePath("backend");
      mutate(env);
      routeLearningPath({ learningPath: () => jsonResponse(200, env) });
      expect((await fetchLearningPath("backend", "entry", [])).kind).toBe("unreadable");
    });
  }

  it("fr22: not_ready cũng phải có not_on_path rỗng hay danh sách, và đọc được", async () => {
    const env = clonePath("backend");
    env.data.status = "not_ready";
    env.data.stages = [];
    env.data.cell_id = null;
    env.data.current_stage = null;
    env.data.not_on_path = [];
    routeLearningPath({ learningPath: () => jsonResponse(200, env) });
    expect((await fetchLearningPath("backend", "entry", [])).kind).toBe("ok");
  });
});

describe("fr22 fr23 gh121 — câu về kỹ năng chưa có trong lộ trình", () => {
  it("fr22: có not_on_path thì hiện một câu nêu tên, không có chữ số", async () => {
    const env = clonePath("backend");
    env.data.not_on_path = ["docker", "kubernetes"];
    routeLearningPath({ learningPath: () => jsonResponse(200, env) });
    await open({ role: "backend" });
    const note = await screen.findByTestId("not-on-path");
    expect(note.textContent).toMatch(/^Các kỹ năng phổ biến ở cấp này chưa có trong lộ trình: .*Docker.*Kubernetes.*\.$/);
    expect(note.textContent).not.toMatch(/\d/);
  });

  it("fr22: not_on_path rỗng thì không có câu", async () => {
    const env = clonePath("backend");
    env.data.not_on_path = [];
    routeLearningPath({ learningPath: () => jsonResponse(200, env) });
    await open({ role: "backend" });
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });
    expect(screen.queryByTestId("not-on-path")).toBeNull();
  });

  it("ad22: view dựng câu theo thứ tự API", () => {
    const env = clonePath("backend");
    env.data.not_on_path = ["redis", "docker"];
    const view = buildLearningPathView(env, (c) => c.toUpperCase());
    expect(view.notOnPathText).toBe("Các kỹ năng phổ biến ở cấp này chưa có trong lộ trình: REDIS, DOCKER.");
    env.data.not_on_path = [];
    expect(buildLearningPathView(env, (c) => c).notOnPathText).toBeNull();
  });
});

describe("fr22 fr23 gh121 — fixture từ API giả có not_on_path và liên kết dài", () => {
  it("fr22: fixture API giả thiếu hai nút thì màn nêu tên hai kỹ năng, không có số", async () => {
    const env = notOnPathJson as unknown as LearningPathEnvelope;
    expect(env.data.not_on_path.length).toBeGreaterThan(0);
    routeLearningPath({ learningPath: () => jsonResponse(200, env) });
    await open({ role: "backend" });
    const note = await screen.findByTestId("not-on-path");
    expect(note.textContent).toMatch(/MySQL/);
    expect(note.textContent).toMatch(/Redis/);
    expect(note.textContent).not.toMatch(/\d/);
  });

  it("fr23: liên kết tài liệu cho phép xuống dòng trong ngăn hẹp", async () => {
    const env = withResources([
      { ...OVERVIEW, title: "Một-tiêu-đề-rất-dài-không-có-khoảng-trắng-".repeat(6) },
      LEARN,
    ]);
    const code = env.data.stages[0].skills[0].skill;
    routeLearningPath({ learningPath: () => jsonResponse(200, env) });
    await open({ role: "backend", skill: code });
    const dialog = await screen.findByRole("dialog");
    for (const a of within(dialog).getAllByRole("link").filter((l) => l.getAttribute("href")?.startsWith("https://"))) {
      expect(a.className).toContain("break-words");
      expect(a.className).toContain("min-w-0");
    }
  });

  it("ad22: khóa React của tài liệu chuẩn hóa như API (chữ hoa tên miền, dấu / cuối, fragment)", () => {
    const base = resourceKey("https://git-scm.com/book/en/v2");
    expect(resourceKey("https://GIT-SCM.com/book/en/v2/")).toBe(base);
    expect(resourceKey("https://git-scm.com/book/en/v2#chapter-1")).toBe(base);
    expect(resourceKey("https://git-scm.com/book/en/v2?a=1")).not.toBe(base);
    expect(resourceKey("https://git-scm.com/book/en/v2?a=1#x")).toBe(resourceKey("https://git-scm.com/book/en/v2/?a=1"));
  });
});

describe("fr22 gh121 — luồng CV dùng cùng luật tài liệu và not_on_path", () => {
  function advisor(mutate: (env: LearningPathEnvelope) => void = () => undefined): unknown {
    const env = clonePath("backend");
    mutate(env);
    return {
      data: {
        path: env.data,
        cv_skills: [],
        missing_core_skills: [],
        missing_common_skills: [],
        advisor_summary: "Tóm tắt.",
        generation_mode: "llm",
      },
      meta: env.meta,
    };
  }

  it("nhận envelope hợp lệ", () => {
    expect(isAdvisorRoadmapEnvelope(advisor())).toBe(true);
  });

  it("từ chối tài liệu sai thứ tự loại, URL có @, và not_ready kèm not_on_path", () => {
    expect(isAdvisorRoadmapEnvelope(advisor((e) => (e.data.stages[0].skills[0].resources = [PRACTICE, LEARN])))).toBe(false);
    expect(
      isAdvisorRoadmapEnvelope(advisor((e) => (e.data.stages[0].skills[0].resources[0].url = "https://git-scm.com@evil.com/x"))),
    ).toBe(false);
    const notReady = advisor((e) => {
      e.data.status = "not_ready";
      e.data.stages = [];
      e.data.cell_id = null;
      e.data.current_stage = null;
      e.data.not_on_path = ["docker"];
    });
    expect(isAdvisorRoadmapEnvelope(notReady)).toBe(false);
  });
});
