import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import SkillPairsPage from "@/app/ky-nang-di-cung/page";
import SkillProfilePage from "@/app/ho-so-ky-nang/page";

import backend from "./fixtures/skill-pairs-backend.json";
import analystNone from "./fixtures/skill-pairs-data_analyst.none.json";
import backendSql from "./fixtures/skill-pairs-backend.sql.json";
import gameNot from "./fixtures/skill-pairs-game.not-enough.json";
import { jsonResponse } from "./helpers/fetch";
import { sentencesWithDigits } from "./helpers/dec6";
import { routeSkillProfile } from "./helpers/skill-profile";

// #117 (A8, #186-#187) — màn /ky-nang-di-cung và các liên kết từ hồ sơ kỹ năng.

const FORBIDDEN = ["phần lớn", "đa số", "phổ biến", "hay gặp", "thường gặp", "nhiều tin", "mọi tin", "hầu hết", "thường chạy"];

type Reply = Response | Promise<Response>;

function routePairs(handler?: (params: Record<string, string>) => Reply) {
  const calls: Record<string, string>[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = new URL(String(input), "http://localhost");
    if (url.pathname !== "/api/v1/skill-pairs") throw new Error(`URL lạ: ${String(input)}`);
    const params = Object.fromEntries(url.searchParams.entries());
    calls.push(params);
    if (handler) return handler(params);
    if (params.role === "backend" && params.skill === "sql") return jsonResponse(200, backendSql);
    if (params.role === "data_analyst") return jsonResponse(200, analystNone);
    if (params.role === "backend") return jsonResponse(200, backend);
    if (params.role === "game") return jsonResponse(200, gameNot);
    return jsonResponse(404, { error: { code: "unknown_cell", message: "Không có ô.", snapshot_date: "2026-11-03" } });
  });
  vi.stubGlobal("fetch", fetchMock);
  return { calls };
}

async function open(params: Record<string, string>) {
  return render(await SkillPairsPage({ searchParams: Promise.resolve(params) }));
}

beforeEach(() => window.localStorage.clear());
afterEach(() => vi.unstubAllGlobals());

describe("gh117 AC1 — màn các cặp kỹ năng", () => {
  it("ad17 gh117 ac1: hiện các cặp '<A> + <B>' với phần trăm và count/n, đúng thứ tự API", async () => {
    const { calls } = routePairs();
    await open({ role: "backend" });
    const list = await screen.findByRole("list", { name: "Cặp kỹ năng" });
    const items = within(list).getAllByRole("listitem");
    expect(items).toHaveLength(backend.data.pairs.length);
    expect(items[0].textContent).toContain("Java + Spring Boot");
    expect(items[0].textContent).toContain("50,0% tin có cả hai (26/52)");
    expect(items.map((li) => within(li).getByRole("heading").textContent)).toEqual(
      backend.data.pairs.map((p) => `${p.skills[0].name} + ${p.skills[1].name}`),
    );
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Kỹ năng hay đi cùng nhau");
    expect(screen.getByText("Trong các tin entry-level (Intern, Fresher, Junior) của Backend")).toBeTruthy();
    expect(screen.getByText("Tính trên 52 tin")).toBeTruthy();
    expect(calls).toEqual([{ role: "backend" }]);
    const back = screen.getByRole("link", { name: /Hồ sơ kỹ năng/ });
    expect(back.getAttribute("href")).toBe("/ho-so-ky-nang?role=backend");
  });

  it("ad22 gh117: số trên màn là số của API (sửa share và count trong reply thì màn đổi theo)", async () => {
    const tampered = structuredClone(backend);
    tampered.data.pairs[0].count = 3;
    tampered.data.pairs[0].share.value = 0.25;
    routePairs(() => jsonResponse(200, tampered));
    await open({ role: "backend" });
    const list = await screen.findByRole("list", { name: "Cặp kỹ năng" });
    expect(within(list).getAllByRole("listitem")[0].textContent).toContain("25,0% tin có cả hai (3/52)");
  });

  it("ad17 gh117: ghi nguồn, ngày cập nhật và các chú thích của meta", async () => {
    routePairs();
    await open({ role: "backend" });
    await screen.findByRole("list", { name: "Cặp kỹ năng" });
    expect(screen.getByText("03/11/2026")).toBeTruthy();
    expect(screen.getByText(backend.meta.coverage_notes[0].text)).toBeTruthy();
  });

  it("ad22 gh117: không chữ nào trên màn chứa cụm cấm của hợp đồng", async () => {
    routePairs();
    const { container } = await open({ role: "backend" });
    await screen.findByRole("list", { name: "Cặp kỹ năng" });
    const text = (container.textContent ?? "").toLowerCase();
    for (const phrase of FORBIDDEN) expect(text).not.toContain(phrase);
  });
});

describe("gh117 AC2 — dưới ngưỡng", () => {
  it("ad17 gh117 ac2: 'Chưa đủ dữ liệu (12/30)' và không có cặp, không có phần trăm", async () => {
    routePairs();
    const { container } = await open({ role: "game" });
    const note = await screen.findByTestId("pairs-not-enough");
    expect(note.textContent).toBe("Chưa đủ dữ liệu (12/30)");
    expect(screen.queryByRole("list", { name: "Cặp kỹ năng" })).toBeNull();
    expect(container.textContent ?? "").not.toMatch(/\d,\d%/);
  });
});

describe("gh117 AC3 — lọc theo kỹ năng", () => {
  it("ad17 gh117 ac3: ?skill=sql gọi API có skill, tiêu đề 'Kỹ năng hay đi cùng SQL', dòng là kỹ năng còn lại, có liên kết xem mọi cặp", async () => {
    const { calls } = routePairs();
    await open({ role: "backend", skill: "sql" });
    const list = await screen.findByRole("list", { name: "Cặp kỹ năng" });
    expect(calls).toEqual([{ role: "backend", skill: "sql" }]);
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Kỹ năng hay đi cùng SQL");
    const items = within(list).getAllByRole("listitem");
    expect(items.map((li) => within(li).getByRole("heading").textContent)).toEqual(["Java", "Spring Boot", "PostgreSQL", "Git", "MySQL"]);
    expect(items[0].textContent).toContain("40,4% tin có cả hai (21/52)");
    expect(screen.getByRole("link", { name: "Xem mọi cặp của vai trò" }).getAttribute("href")).toBe("/ky-nang-di-cung?role=backend");
  });

  it("ad17 gh117: đủ mẫu mà không có cặp nào thì ghi 'Chưa thấy cặp nào trong dữ liệu hiện có.'", async () => {
    routePairs();
    await open({ role: "data_analyst" });
    expect((await screen.findByTestId("pairs-empty")).textContent).toBe("Chưa thấy cặp nào trong dữ liệu hiện có.");
    expect(screen.queryByRole("list", { name: "Cặp kỹ năng" })).toBeNull();
  });
});

describe("gh117 — vai trò lạ và lỗi", () => {
  it("ad17 gh117: vai trò lạ có câu báo và liên kết quay lại, không gọi API và không in mã lạ", async () => {
    const { calls } = routePairs();
    const { container } = await open({ role: "<b>zzz</b>" });
    expect(screen.getByText(/Không có vai trò này/)).toBeTruthy();
    expect(screen.getByRole("link", { name: /Hồ sơ kỹ năng/ }).getAttribute("href")).toBe("/ho-so-ky-nang");
    expect(container.textContent ?? "").not.toContain("zzz");
    expect(calls).toEqual([]);
  });

  it("ad17 gh117: thiếu vai trò cũng là vai trò lạ; role=all không phải vai trò", async () => {
    const { calls } = routePairs();
    await open({});
    expect(screen.getByText(/Không có vai trò này/)).toBeTruthy();
    expect(calls).toEqual([]);
  });

  it("ad17 gh117: lỗi mạng hiện 'Thử lại' và bấm thì tải lại", async () => {
    let n = 0;
    const { calls } = routePairs((params) => {
      n += 1;
      return n === 1 ? new Response("oops", { status: 500 }) : jsonResponse(200, params.skill ? backendSql : backend);
    });
    await open({ role: "backend" });
    const retry = await screen.findByRole("button", { name: "Thử lại" });
    await userEvent.click(retry);
    await screen.findByRole("list", { name: "Cặp kỹ năng" });
    expect(calls).toHaveLength(2);
  });

  it("ad17 gh117: unknown_cell hiện thông báo của API, không có nút 'Thử lại'", async () => {
    routePairs(() => jsonResponse(404, { error: { code: "unknown_cell", message: "Chưa có dữ liệu cặp kỹ năng.", snapshot_date: "2026-11-03" } }));
    await open({ role: "backend" });
    expect(await screen.findByText("Chưa có dữ liệu cặp kỹ năng.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Thử lại" })).toBeNull();
  });
});

describe("gh117 AC3 — liên kết từ hồ sơ kỹ năng", () => {
  it("ad17 gh117 ac3: mỗi dòng kỹ năng có liên kết 'Hay đi cùng' tới /ky-nang-di-cung?role=&skill=; tick và 'Xem lộ trình học' vẫn còn", async () => {
    routeSkillProfile();
    render(await SkillProfilePage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    const list = await screen.findByRole("list", { name: "Kỹ năng theo tỷ lệ tin yêu cầu" });
    const first = within(list).getAllByRole("listitem")[0];
    const link = within(first).getByRole("link", { name: /Hay đi cùng/ });
    expect(link.getAttribute("href")).toBe("/ky-nang-di-cung?role=backend&skill=java");
    // Tên truy cập chứa chữ nhìn thấy ("Hay đi cùng") và nói rõ kỹ năng nào (không để nhiều liên kết cùng tên).
    expect(within(first).getByRole("link", { name: "Hay đi cùng Java" })).toBe(link);
    expect(within(first).getByRole("checkbox")).toBeTruthy();
    expect(within(first).getByRole("link", { name: /Xem lộ trình học/ })).toBeTruthy();
    expect(within(list).getAllByRole("link", { name: /Hay đi cùng/ }).length).toBe(within(list).getAllByRole("listitem").length);
  });

  it("ad17 gh117 ac3: có liên kết 'Xem kỹ năng hay đi cùng nhau' của vai trò", async () => {
    routeSkillProfile();
    render(await SkillProfilePage({ searchParams: Promise.resolve({ role: "backend" }) }));
    await screen.findByRole("list", { name: "Kỹ năng theo tỷ lệ tin yêu cầu" });
    const link = screen.getByRole("link", { name: "Xem kỹ năng hay đi cùng nhau" });
    expect(link.getAttribute("href")).toBe("/ky-nang-di-cung?role=backend");
    await waitFor(() => expect(link).toBeTruthy());
  });
});

describe("gh117 DEC-6 (#132) — câu không có chữ số", () => {
  it("dec6 gh117: đủ mẫu và chưa đủ mẫu, mọi câu (h1, h2, p ngoài ô số) không có chữ số", async () => {
    routePairs();
    const enough = await open({ role: "backend" });
    await screen.findByRole("list", { name: "Cặp kỹ năng" });
    expect(sentencesWithDigits(enough.container)).toEqual([]);
    enough.unmount();
    const few = await open({ role: "game" });
    await screen.findByTestId("pairs-not-enough");
    expect(sentencesWithDigits(few.container)).toEqual([]);
  });
});
