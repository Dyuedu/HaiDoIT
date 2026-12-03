import { describe, expect, it } from "vitest";

import { buildCvPlanText, cvPlanFileName } from "@/lib/cv-plan-export";

describe("#201 — tệp danh sách bổ sung CV kèm lộ trình", () => {
  it("ghi vai trò, cấp, danh sách bổ sung CV rồi từng chặng với dấu đã có", () => {
    const text = buildCvPlanText({
      roleLabel: "Backend",
      levelLabel: "Mới vào nghề",
      addToCv: ["Java", "Docker"],
      stages: [
        { stage: 1, title: "Công cụ làm việc", skills: [{ name: "Git", have: true }, { name: "Linux", have: false }] },
        { stage: 2, title: "Ngôn ngữ lập trình", skills: [{ name: "Java", have: true }] },
      ],
    });
    expect(text).toBe(
      [
        "# Lộ trình học: Backend (Mới vào nghề)",
        "",
        "## Nên bổ sung vào CV",
        "",
        "- Java",
        "- Docker",
        "",
        "## Lộ trình học",
        "",
        "### Chặng 1: Công cụ làm việc",
        "",
        "- [x] Git",
        "- [ ] Linux",
        "",
        "### Chặng 2: Ngôn ngữ lập trình",
        "",
        "- [x] Java",
        "",
      ].join("\n"),
    );
  });

  it("không có lộ trình thì chỉ ghi danh sách bổ sung CV", () => {
    const text = buildCvPlanText({ roleLabel: "Backend", levelLabel: "Junior", addToCv: ["Java"], stages: [] });
    expect(text).toContain("- Java");
    expect(text).not.toContain("## Lộ trình học");
  });

  it("tên tệp chỉ gồm vai trò và cấp", () => {
    expect(cvPlanFileName("backend", "entry")).toBe("hai-do-lo-trinh-backend-entry.md");
  });
});
