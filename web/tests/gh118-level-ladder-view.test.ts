import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchLevelLadder, levelLadderHref, levelLadderUrl } from "@/lib/level-ladder";
import { buildLevelLadderView } from "@/lib/level-ladder-view";

import backend from "./fixtures/level-ladder-backend.json";
import notEnough from "./fixtures/level-ladder-data_engineer.not-enough.json";
import { jsonResponse } from "./helpers/fetch";

// #118 (A9, #188-#193) — view dựng chữ từ envelope `level-ladder`; không tính số (AD-22).

afterEach(() => vi.unstubAllGlobals());

describe("gh118 AC1 — sáu cấp với số tin", () => {
  it("ad17 gh118 ac1: sáu dòng Intern..Lead theo thứ tự, '<count> tin' lấy nguyên từ API", () => {
    const view = buildLevelLadderView(backend as never);
    expect(view.levels.map((l) => l.label)).toEqual(["Intern", "Fresher", "Junior", "Mid", "Senior", "Lead"]);
    expect(view.levels.map((l) => l.countText)).toEqual(["13 tin", "7 tin", "32 tin", "65 tin", "40 tin", "0 tin"]);
    expect(view.heading).toBe("Từ Intern lên Lead: Backend");
    expect(view.subText).toBe("Số tin theo cấp bậc của vai trò, toàn quốc");
    expect(view.nText).toBe("Tính trên 157 tin");
    expect(view.steps.map((s) => s.title)).toEqual([
      "Intern → Fresher",
      "Fresher → Junior",
      "Junior → Mid",
      "Mid → Senior",
      "Senior → Lead",
    ]);
  });

  it("ad22 gh118: web in nguyên count và n_total của API (đổi số trong reply thì chữ đổi theo)", () => {
    const tampered = structuredClone(backend);
    tampered.data.levels[3].count = 999;
    tampered.data.n_total = 1234;
    const view = buildLevelLadderView(tampered as never);
    expect(view.levels[3].countText).toBe("999 tin");
    expect(view.nText).toBe("Tính trên 1.234 tin");
  });
});

describe("gh118 AC2 — bước đủ mẫu", () => {
  it("ad17 gh118 ac2: dòng '<kỹ năng>: <tỷ lệ cấp dưới> → <tỷ lệ cấp trên>', tối đa 5, đúng thứ tự API", () => {
    const view = buildLevelLadderView(backend as never);
    const step = view.steps[2];
    expect(step.notEnoughText).toBeNull();
    expect(step.emptyText).toBeNull();
    expect(step.skills.length).toBeLessThanOrEqual(5);
    expect(step.skills).toHaveLength(backend.data.steps[2].skills.length);
    expect(step.skills.map((s) => s.key)).toEqual(backend.data.steps[2].skills.map((s) => s.skill.code));
    expect(step.skills[0].text).toBe("Kiến trúc microservices: 15,6% → 45,0%");
    expect(step.skills[1].text).toBe("Docker: 21,9% → 50,0%");
  });

  it("ad22 gh118: tỷ lệ là value của API; không có số chênh lệch nào được in", () => {
    const tampered = structuredClone(backend);
    tampered.data.steps[2].skills[0].lower.value = 0.1;
    tampered.data.steps[2].skills[0].upper.value = 0.2;
    const view = buildLevelLadderView(tampered as never);
    expect(view.steps[2].skills[0].text).toBe("Kiến trúc microservices: 10,0% → 20,0%");
    expect(JSON.stringify(view)).not.toMatch(/\+\d|điểm/);
  });

  it("ad17 gh118 ac2: ok mà không có kỹ năng nào tăng thì ghi 'Không có kỹ năng nào tăng tỷ lệ ở bước này.'", () => {
    const empty = structuredClone(backend);
    empty.data.steps[3].skills = [];
    const step = buildLevelLadderView(empty as never).steps[3];
    expect(step.skills).toEqual([]);
    expect(step.emptyText).toBe("Không có kỹ năng nào tăng tỷ lệ ở bước này.");
    expect(step.notEnoughText).toBeNull();
  });
});

describe("gh118 AC3 — bước chưa đủ mẫu", () => {
  it("ad17 gh118 ac3: 'Chưa đủ dữ liệu' kèm '(<Cấp> <X>/30)' cho từng cấp dưới ngưỡng", () => {
    const view = buildLevelLadderView(backend as never);
    expect(view.steps[0].notEnoughText).toBe("Chưa đủ dữ liệu (Intern 13/30) (Fresher 7/30)");
    // Fresher 7 và Junior 32: chỉ Fresher dưới ngưỡng.
    expect(view.steps[1].notEnoughText).toBe("Chưa đủ dữ liệu (Fresher 7/30)");
    // Senior 38 và Lead 0: chỉ Lead dưới ngưỡng.
    expect(view.steps[4].notEnoughText).toBe("Chưa đủ dữ liệu (Lead 0/30)");
    expect(view.steps[0].skills).toEqual([]);
    expect(view.steps[0].emptyText).toBeNull();
  });

  it("ad17 gh118 ac3: vai trò chưa có cấp nào đủ mẫu: cả năm bước đều chưa đủ dữ liệu", () => {
    const view = buildLevelLadderView(notEnough as never);
    expect(view.steps).toHaveLength(5);
    for (const step of view.steps) {
      expect(step.notEnoughText).toMatch(/^Chưa đủ dữ liệu \(.+ \d+\/30\)/);
      expect(step.skills).toEqual([]);
    }
  });
});

/** Mọi chuỗi chữ của view, trừ tên kỹ năng (`name` và `text` của dòng kỹ năng; phần sau tên là `suffix`) và ghi chú đơn vị lương `payNote` ("VND mỗi tháng", #191; màn đánh dấu `data-pay-note`): đều không phải lời dự đoán. */
function copyStrings(node: unknown, key = ""): string[] {
  if (typeof node === "string") return key === "name" || key === "text" || key === "payNote" ? [] : [node];
  if (Array.isArray(node)) return node.flatMap((v) => copyStrings(v, key));
  if (node && typeof node === "object") return Object.entries(node).flatMap(([k, v]) => copyStrings(v, k));
  return [];
}

/** Bản sao fixture với kỹ năng đầu của bước Junior → Mid đổi thành `time_management` ("Quản lý thời gian": tên có chữ cấm "thời gian"). */
function withTimeManagement() {
  const copy = structuredClone(backend);
  copy.data.steps[2].skills[0].skill = { code: "time_management", name: "Quản lý thời gian" };
  return copy;
}

describe("gh118 AC5 — không dự đoán", () => {
  it("ad22 gh118 ac5: có câu nói đây không phải dự đoán và chữ của view (trừ tên kỹ năng) không chứa từ cấm", () => {
    for (const fixture of [backend, notEnough]) {
      const view = buildLevelLadderView(fixture as never);
      expect(view.note).toBe("Đây là mô tả tin tuyển dụng hiện có, không phải dự đoán.");
      const strings = copyStrings(view);
      expect(strings.length).toBeGreaterThan(20);
      for (const text of strings.map((t) => t.toLowerCase())) for (const word of FORBIDDEN) expect(text).not.toContain(word);
    }
  });

  it("ad22 gh118 ac5: kỹ năng tên 'Quản lý thời gian' vẫn in tên, phần chữ còn lại vẫn qua AC5", () => {
    const view = buildLevelLadderView(withTimeManagement() as never);
    const line = view.steps[2].skills[0];
    expect(line.name).toBe("Quản lý thời gian");
    expect(line.text).toBe(`Quản lý thời gian${line.suffix}`);
    expect(line.suffix).toMatch(/^: [\d,]+% → [\d,]+%$/);
    for (const text of copyStrings(view).map((t) => t.toLowerCase())) for (const word of FORBIDDEN) expect(text).not.toContain(word);
  });
});

const FORBIDDEN = [
  "năm", "tháng", "mất bao lâu", "thời gian", "khả năng", "cơ hội", "xác suất", "dự kiến", "sẽ lên", "thăng tiến nhanh",
  "phần lớn", "đa số", "phổ biến", "hay gặp", "thường gặp", "nhiều tin", "mọi tin", "hầu hết", "thường chạy",
];

describe("gh118 — url, liên kết và fetch", () => {
  it("ad17 gh118: url và href dựng từ role", () => {
    expect(levelLadderUrl("backend")).toBe("/api/v1/level-ladder?role=backend");
    expect(levelLadderHref("data_engineer")).toBe("/bac-thang-cap-bac?role=data_engineer");
  });

  it("ad17 gh118: envelope đúng hợp đồng thì ok, cả hai fixture", async () => {
    for (const [role, fixture] of [["backend", backend], ["data_engineer", notEnough]] as const) {
      const fetchMock = vi.fn(async () => jsonResponse(200, fixture));
      vi.stubGlobal("fetch", fetchMock);
      const result = await fetchLevelLadder({ role });
      expect(result.kind).toBe("ok");
    }
  });

  it("ad17 gh118: envelope sai hợp đồng thì unreadable, không vá số", async () => {
    const bad: Record<string, (d: typeof backend) => void> = {
      "role khác": (d) => { d.data.role = "frontend"; },
      "năm cấp": (d) => { d.data.levels.pop(); },
      "sai thứ tự": (d) => { d.data.levels.reverse(); },
      "bốn bước": (d) => { d.data.steps.pop(); },
      "ok mà dưới ngưỡng": (d) => { d.data.steps[0].status = "ok"; },
      "not_enough mà đủ mẫu": (d) => { d.data.steps[2].status = "not_enough_data"; },
      "nhiều hơn 5 kỹ năng": (d) => { d.data.steps[2].skills = [...d.data.steps[2].skills, ...d.data.steps[2].skills]; },
      "count âm": (d) => { d.data.levels[0].count = -1; },
    };
    for (const [name, mutate] of Object.entries(bad)) {
      const copy = structuredClone(backend);
      mutate(copy);
      vi.stubGlobal("fetch", vi.fn(async () => jsonResponse(200, copy)));
      expect(await fetchLevelLadder({ role: "backend" }), name).toEqual({ kind: "unreadable" });
    }
  });

  it("ad17 gh118: 404 unknown_cell không retry được, 500 retry được", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => jsonResponse(404, { error: { code: "unknown_cell", message: "Không có ô.", snapshot_date: "2026-11-03" } })));
    expect(await fetchLevelLadder({ role: "backend" })).toMatchObject({ kind: "error", code: "unknown_cell", retryable: false });
    vi.stubGlobal("fetch", vi.fn(async () => jsonResponse(503, { error: { code: "internal", message: "Lỗi.", snapshot_date: null } })));
    expect(await fetchLevelLadder({ role: "backend" })).toMatchObject({ kind: "error", retryable: true });
  });
});
