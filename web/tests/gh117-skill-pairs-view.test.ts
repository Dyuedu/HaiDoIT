import { describe, expect, it, vi, afterEach } from "vitest";

import { fetchSkillPairs, skillPairsHref, skillPairsUrl } from "@/lib/skill-pairs";
import { buildSkillPairsView } from "@/lib/skill-pairs-view";

import backend from "./fixtures/skill-pairs-backend.json";
import analystNone from "./fixtures/skill-pairs-data_analyst.none.json";
import backendSql from "./fixtures/skill-pairs-backend.sql.json";
import gameNot from "./fixtures/skill-pairs-game.not-enough.json";
import { jsonResponse } from "./helpers/fetch";

// #117 (A8, #184-#187) — view dựng chữ từ envelope `skill-pairs`; không tính số (AD-22).

const FORBIDDEN = ["phần lớn", "đa số", "phổ biến", "hay gặp", "thường gặp", "nhiều tin", "mọi tin", "hầu hết", "thường chạy"];

function allText(view: ReturnType<typeof buildSkillPairsView>): string {
  return JSON.stringify(view).toLowerCase();
}

afterEach(() => vi.unstubAllGlobals());

describe("gh117 AC1 — đủ mẫu: các cặp theo thứ tự API", () => {
  it("ad17 gh117 ac1: mỗi dòng là '<A> + <B>' kèm '<phần trăm> tin có cả hai (<count>/<n>)', đúng thứ tự và số dòng của API", () => {
    const view = buildSkillPairsView(backend as never);
    expect(view.notEnoughText).toBeNull();
    expect(view.emptyText).toBeNull();
    expect(view.rows).toHaveLength(backend.data.pairs.length);
    expect(view.rows.length).toBeLessThanOrEqual(10);
    expect(view.rows.map((r) => r.title)).toEqual(
      backend.data.pairs.map((p) => `${p.skills[0].name} + ${p.skills[1].name}`),
    );
    expect(view.rows[0].title).toBe("Java + Spring Boot");
    expect(view.rows[0].detailText).toBe("50,0% tin có cả hai (26/52)");
    expect(view.rows[1].detailText).toBe("40,4% tin có cả hai (21/52)");
    expect(view.heading).toBe("Kỹ năng hay đi cùng nhau");
    expect(view.subText).toBe("Trong các tin entry-level (Intern, Fresher, Junior) của Backend");
    expect(view.nText).toBe("Tính trên 52 tin");
  });

  it("ad22 gh117: web in nguyên share và count của API, không chia lại, không tự sắp xếp", () => {
    const tampered = structuredClone(backend);
    tampered.data.pairs[0].count = 3;
    tampered.data.pairs[0].share.value = 0.25;
    tampered.data.pairs.reverse();
    const view = buildSkillPairsView(tampered as never);
    const last = view.rows[view.rows.length - 1];
    expect(last.detailText).toBe("25,0% tin có cả hai (3/52)");
    expect(view.rows[0].title).toBe(`${tampered.data.pairs[0].skills[0].name} + ${tampered.data.pairs[0].skills[1].name}`);
  });

  it("ad22 gh117: share null_data in 'Chưa đủ dữ liệu', không in số tự tính", () => {
    const tampered = structuredClone(backend);
    (tampered.data.pairs[0].share as { value: number | null; display: string }).value = null;
    (tampered.data.pairs[0].share as { value: number | null; display: string }).display = "null_data";
    const view = buildSkillPairsView(tampered as never);
    expect(view.rows[0].detailText).toBe("Chưa đủ dữ liệu (26/52)");
  });
});

describe("gh117 AC2 — dưới ngưỡng", () => {
  it("ad17 gh117 ac2: not_enough_data ghi 'Chưa đủ dữ liệu (12/30)' và không có dòng cặp nào", () => {
    const view = buildSkillPairsView(gameNot as never);
    expect(view.notEnoughText).toBe("Chưa đủ dữ liệu (12/30)");
    expect(view.rows).toEqual([]);
    expect(view.emptyText).toBeNull();
  });
});

describe("gh117 AC3 — lọc theo một kỹ năng", () => {
  it("ad17 gh117 ac3: tiêu đề 'Kỹ năng hay đi cùng SQL', dòng chỉ ghi kỹ năng còn lại, có liên kết xem mọi cặp của vai trò", () => {
    const view = buildSkillPairsView(backendSql as never);
    expect(view.heading).toBe("Kỹ năng hay đi cùng SQL");
    expect(view.rows.map((r) => r.title)).toEqual(["Java", "Spring Boot", "PostgreSQL", "Git", "MySQL"]);
    expect(view.rows[0].detailText).toBe("40,4% tin có cả hai (21/52)");
    expect(view.allPairsHref).toBe("/ky-nang-di-cung?role=backend");
    expect(view.allPairsText).toBe("Xem mọi cặp của vai trò");
    expect(view.backHref).toBe("/ho-so-ky-nang?role=backend");
  });

  it("ad17 gh117 ac3: lọc thì dòng ghi kỹ năng khác với kỹ năng lọc, không tin vị trí skills[1]", () => {
    const swapped = structuredClone(backendSql);
    for (const pair of swapped.data.pairs) pair.skills.reverse(); // lọc nằm ở skills[1]: web vẫn phải hiện kỹ năng kia
    const view = buildSkillPairsView(swapped as never);
    expect(view.rows.map((r) => r.title)).toEqual(["Java", "Spring Boot", "PostgreSQL", "Git", "MySQL"]);
    expect(view.rows.map((r) => r.key)).toEqual(swapped.data.pairs.map((p) => `${p.skills[0].code}+${p.skills[1].code}`));
  });

  it("ad17 gh117: không lọc thì không có liên kết 'Xem mọi cặp'", () => {
    const view = buildSkillPairsView(backend as never);
    expect(view.allPairsHref).toBeNull();
    expect(view.backHref).toBe("/ho-so-ky-nang?role=backend");
  });

  it("ad17 gh117: đủ mẫu mà không có cặp nào thì có câu 'Chưa thấy cặp nào trong dữ liệu hiện có.'", () => {
    const view = buildSkillPairsView(analystNone as never);
    expect(view.rows).toEqual([]);
    expect(view.emptyText).toBe("Chưa thấy cặp nào trong dữ liệu hiện có.");
    expect(view.notEnoughText).toBeNull();
  });
});

describe("gh117 — chữ cấm và đường dẫn", () => {
  it("ad22 gh117: không chữ nào trong view chứa cụm cấm của hợp đồng", () => {
    for (const env of [backend, backendSql, analystNone, gameNot]) {
      const text = allText(buildSkillPairsView(env as never));
      for (const phrase of FORBIDDEN) expect(text).not.toContain(phrase);
    }
  });

  it("ad17 gh117: skillPairsUrl và skillPairsHref", () => {
    expect(skillPairsUrl("backend")).toBe("/api/v1/skill-pairs?role=backend");
    expect(skillPairsUrl("backend", "react")).toBe("/api/v1/skill-pairs?role=backend&skill=react");
    expect(skillPairsHref("backend")).toBe("/ky-nang-di-cung?role=backend");
    expect(skillPairsHref("backend", "spring_boot")).toBe("/ky-nang-di-cung?role=backend&skill=spring_boot");
  });
});

describe("gh117 — fetchSkillPairs", () => {
  it("ad17 gh117: envelope đúng hợp đồng là 'ok'; sai cỡ mẫu so với meta là 'unreadable'", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => jsonResponse(200, backend)));
    expect((await fetchSkillPairs({ role: "backend" })).kind).toBe("ok");
    const bad = structuredClone(backend);
    bad.meta.cells["vn.backend.entry"].n_by_measure.skill_count = 12;
    vi.stubGlobal("fetch", vi.fn(async () => jsonResponse(200, bad)));
    expect((await fetchSkillPairs({ role: "backend" })).kind).toBe("unreadable");
  });

  it("ad17 gh117: dưới ngưỡng mà vẫn có cặp là 'unreadable'; lọc mà skills[0] không phải kỹ năng lọc cũng vậy", async () => {
    const bad = structuredClone(gameNot);
    (bad.data as { pairs: unknown[] }).pairs = structuredClone(backend.data.pairs.slice(0, 1));
    vi.stubGlobal("fetch", vi.fn(async () => jsonResponse(200, bad)));
    expect((await fetchSkillPairs({ role: "game" })).kind).toBe("unreadable");
    vi.stubGlobal("fetch", vi.fn(async () => jsonResponse(200, backendSql)));
    expect((await fetchSkillPairs({ role: "backend", skill: "java" })).kind).toBe("unreadable");
    expect((await fetchSkillPairs({ role: "backend", skill: "sql" })).kind).toBe("ok");
  });

  it("ad17 gh117: lỗi chuẩn của API; unknown_cell không thử lại được", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => jsonResponse(404, { error: { code: "unknown_cell", message: "Không có ô.", snapshot_date: "2026-11-03" } })));
    const result = await fetchSkillPairs({ role: "backend" });
    expect(result).toMatchObject({ kind: "error", code: "unknown_cell", retryable: false });
  });
});
