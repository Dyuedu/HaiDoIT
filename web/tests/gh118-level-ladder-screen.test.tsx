import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import LevelLadderPage from "@/app/bac-thang-cap-bac/page";
import SkillProfilePage from "@/app/ho-so-ky-nang/page";

import backend from "./fixtures/level-ladder-backend.json";
import notEnough from "./fixtures/level-ladder-data_engineer.not-enough.json";
import { jsonResponse } from "./helpers/fetch";
import { sentencesWithDigits } from "./helpers/dec6";
import { routeSkillProfile } from "./helpers/skill-profile";

// #118 (A9, #192-#193) — màn /bac-thang-cap-bac và liên kết từ hồ sơ kỹ năng.

const FORBIDDEN = [
  "năm", "tháng", "mất bao lâu", "thời gian", "khả năng", "cơ hội", "xác suất", "dự kiến", "sẽ lên", "thăng tiến nhanh",
  "phần lớn", "đa số", "phổ biến", "hay gặp", "thường gặp", "nhiều tin", "mọi tin", "hầu hết", "thường chạy",
];

type Reply = Response | Promise<Response>;

function routeLadder(handler?: (params: Record<string, string>) => Reply) {
  const calls: Record<string, string>[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = new URL(String(input), "http://localhost");
    if (url.pathname !== "/api/v1/level-ladder") throw new Error(`URL lạ: ${String(input)}`);
    const params = Object.fromEntries(url.searchParams.entries());
    calls.push(params);
    if (handler) return handler(params);
    if (params.role === "backend") return jsonResponse(200, backend);
    if (params.role === "data_engineer") return jsonResponse(200, notEnough);
    return jsonResponse(404, { error: { code: "unknown_cell", message: "Không có ô.", snapshot_date: "2026-11-03" } });
  });
  vi.stubGlobal("fetch", fetchMock);
  return { calls };
}

async function open(params: Record<string, string>) {
  return render(await LevelLadderPage({ searchParams: Promise.resolve(params) }));
}

beforeEach(() => window.localStorage.clear());
afterEach(() => vi.unstubAllGlobals());

describe("gh118 AC1 — bảng sáu cấp", () => {
  it("ad17 gh118 ac1: bảng có caption, th, sáu hàng Intern..Lead với '<count> tin'; tiêu đề và câu dẫn đúng", async () => {
    const { calls } = routeLadder();
    await open({ role: "backend" });
    const table = await screen.findByRole("table", { name: "Số tin theo cấp bậc" });
    const rows = within(table).getAllByRole("row").slice(1);
    expect(rows).toHaveLength(6);
    expect(rows.map((r) => within(r).getByRole("rowheader").textContent)).toEqual(["Intern", "Fresher", "Junior", "Mid", "Senior", "Lead"]);
    expect(rows.map((r) => within(r).getAllByRole("cell")[0].textContent)).toEqual(["13 tin", "7 tin", "32 tin", "65 tin", "40 tin", "0 tin"]);
    expect(within(table).getAllByRole("columnheader").map((h) => h.textContent)).toEqual(["Cấp bậc", "Số tin", "Lương đăng tuyển"]);
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Từ Intern lên Lead: Backend");
    expect(screen.getByText("Số tin theo cấp bậc của vai trò, toàn quốc")).toBeTruthy();
    expect(screen.getByText("Tính trên 157 tin")).toBeTruthy();
    expect(screen.getByRole("link", { name: /Hồ sơ kỹ năng/ }).getAttribute("href")).toBe("/ho-so-ky-nang?role=backend");
    expect(calls).toEqual([{ role: "backend" }]);
  });

  it("ad22 gh118: số trên màn là số của API (sửa count trong reply thì màn đổi theo)", async () => {
    const tampered = structuredClone(backend);
    tampered.data.levels[0].count = 77;
    routeLadder(() => jsonResponse(200, tampered));
    await open({ role: "backend" });
    const table = await screen.findByRole("table", { name: "Số tin theo cấp bậc" });
    expect(within(table).getAllByRole("row")[1].textContent).toContain("77 tin");
  });

  it("ad17 gh118: ghi nguồn, ngày cập nhật và các chú thích của meta", async () => {
    routeLadder();
    await open({ role: "backend" });
    await screen.findByRole("table", { name: "Số tin theo cấp bậc" });
    expect(screen.getByText("03/11/2026")).toBeTruthy();
    expect(screen.getByText(backend.meta.coverage_notes[0].text)).toBeTruthy();
  });
});

describe("gh118 AC2-AC3 — các bước", () => {
  it("ad17 gh118 ac2: bước ok liệt kê '<kỹ năng>: <dưới> → <trên>' tối đa 5, đúng thứ tự API", async () => {
    routeLadder();
    await open({ role: "backend" });
    const list = await screen.findByRole("list", { name: "Kỹ năng tăng Junior → Mid" });
    const items = within(list).getAllByRole("listitem");
    expect(items.length).toBeLessThanOrEqual(5);
    expect(items).toHaveLength(backend.data.steps[2].skills.length);
    expect(items[0].textContent).toBe("Kiến trúc microservices: 15,6% → 45,0%");
    expect(items.map((li) => li.textContent?.split(":")[0])).toEqual(backend.data.steps[2].skills.map((s) => s.skill.name));
  });

  it("ad17 gh118 ac3: bước chưa đủ mẫu ghi 'Chưa đủ dữ liệu' kèm cấp dưới ngưỡng và không có kỹ năng", async () => {
    routeLadder();
    await open({ role: "backend" });
    await screen.findByRole("table", { name: "Số tin theo cấp bậc" });
    const notes = screen.getAllByTestId("ladder-not-enough").map((n) => n.textContent);
    expect(notes).toEqual([
      "Chưa đủ dữ liệu (Intern 13/30) (Fresher 7/30)",
      "Chưa đủ dữ liệu (Fresher 7/30)",
      "Chưa đủ dữ liệu (Lead 0/30)",
    ]);
    expect(screen.queryByRole("list", { name: "Kỹ năng tăng Intern → Fresher" })).toBeNull();
  });

  it("ad17 gh118 ac3: vai trò không cấp nào đủ mẫu: năm bước đều 'Chưa đủ dữ liệu', không kỹ năng, vẫn có sáu cấp", async () => {
    routeLadder();
    await open({ role: "data_engineer" });
    await screen.findByRole("table", { name: "Số tin theo cấp bậc" });
    expect(screen.getAllByTestId("ladder-not-enough")).toHaveLength(5);
    expect(screen.queryByRole("list", { name: /Kỹ năng tăng/ })).toBeNull();
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Từ Intern lên Lead: Kỹ sư dữ liệu");
  });

  it("ad17 gh118 ac2: bước ok mà không có kỹ năng tăng ghi 'Không có kỹ năng nào tăng tỷ lệ ở bước này.'", async () => {
    const empty = structuredClone(backend);
    empty.data.steps[3].skills = [];
    routeLadder(() => jsonResponse(200, empty));
    const { container } = await open({ role: "backend" });
    expect((await screen.findByTestId("ladder-empty")).textContent).toBe("Không có kỹ năng nào tăng tỷ lệ ở bước này.");
    expect(sentencesWithDigits(container)).toEqual([]); // DEC-6 (#132): câu trong danh sách bước cũng được kiểm
  });
});

/** Chữ của trang, bỏ các phần tử đánh dấu `data-skill-name`: tên kỹ năng là từ vựng (vd. "Quản lý thời gian"), AC5 chỉ cấm lời dự đoán. */
function copyText(container: HTMLElement): string {
  const clone = container.cloneNode(true) as HTMLElement;
  clone.querySelectorAll("[data-skill-name], [data-pay-note]").forEach((el) => el.remove());
  return (clone.textContent ?? "").toLowerCase();
}

describe("gh118 AC5 — không dự đoán", () => {
  it("ad22 gh118 ac5: cả hai trang có câu 'không phải dự đoán' và (trừ tên kỹ năng) không chứa từ cấm", async () => {
    for (const role of ["backend", "data_engineer"]) {
      routeLadder();
      const { container, unmount } = await open({ role });
      await screen.findByRole("table", { name: "Số tin theo cấp bậc" });
      const text = copyText(container);
      expect(text).toContain("không phải dự đoán");
      for (const word of FORBIDDEN) expect(text, `${role}: ${word}`).not.toContain(word);
      unmount();
    }
  });

  it("ad22 gh118 ac5: kỹ năng 'Quản lý thời gian' hiện đúng tên và trang vẫn qua AC5", async () => {
    const copy = structuredClone(backend);
    copy.data.steps[2].skills[0].skill = { code: "time_management", name: "Quản lý thời gian" };
    routeLadder(() => jsonResponse(200, copy));
    const { container } = await open({ role: "backend" });
    const list = await screen.findByRole("list", { name: "Kỹ năng tăng Junior → Mid" });
    expect(within(list).getAllByRole("listitem")[0].textContent).toMatch(/^Quản lý thời gian: [\d,]+% → [\d,]+%$/);
    expect(container.querySelectorAll("[data-skill-name]").length).toBeGreaterThan(0);
    expect((container.textContent ?? "").toLowerCase()).toContain("thời gian"); // tên có hiện
    const text = copyText(container);
    expect(text).not.toContain("thời gian");
    for (const word of FORBIDDEN) expect(text, word).not.toContain(word);
  });
});

describe("gh118 — vai trò lạ và lỗi", () => {
  it("ad17 gh118: vai trò lạ có câu báo và liên kết quay lại, không gọi API và không in mã lạ", async () => {
    const { calls } = routeLadder();
    const { container } = await open({ role: "<b>zzz</b>" });
    expect(screen.getByText(/Không có vai trò này/)).toBeTruthy();
    expect(screen.getByRole("link", { name: /Hồ sơ kỹ năng/ }).getAttribute("href")).toBe("/ho-so-ky-nang");
    expect(container.textContent ?? "").not.toContain("zzz");
    expect(calls).toEqual([]);
  });

  it("ad17 gh118: thiếu vai trò và role=all đều là vai trò lạ, không gọi API", async () => {
    const { calls } = routeLadder();
    const first = await open({});
    expect(screen.getByText(/Không có vai trò này/)).toBeTruthy();
    first.unmount();
    await open({ role: "all" });
    expect(screen.getByText(/Không có vai trò này/)).toBeTruthy();
    expect(calls).toEqual([]);
  });

  it("ad17 gh118: lỗi mạng hiện 'Thử lại' và bấm thì tải lại", async () => {
    let n = 0;
    const { calls } = routeLadder(() => {
      n += 1;
      return n === 1 ? new Response("oops", { status: 500 }) : jsonResponse(200, backend);
    });
    await open({ role: "backend" });
    await userEvent.click(await screen.findByRole("button", { name: "Thử lại" }));
    await screen.findByRole("table", { name: "Số tin theo cấp bậc" });
    expect(calls).toHaveLength(2);
  });

  it("ad17 gh118: unknown_cell hiện thông báo của API, không có nút 'Thử lại'", async () => {
    routeLadder(() => jsonResponse(404, { error: { code: "unknown_cell", message: "Chưa có số liệu cho vai trò này.", snapshot_date: "2026-11-03" } }));
    await open({ role: "backend" });
    expect(await screen.findByText("Chưa có số liệu cho vai trò này.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Thử lại" })).toBeNull();
  });
});

describe("gh118 — liên kết từ hồ sơ kỹ năng", () => {
  it("ad17 gh118: có liên kết 'Xem từ Intern lên Lead' tới /bac-thang-cap-bac?role=", async () => {
    routeSkillProfile();
    render(await SkillProfilePage({ searchParams: Promise.resolve({ role: "backend" }) }));
    await screen.findByRole("list", { name: "Kỹ năng theo tỷ lệ tin yêu cầu" });
    const link = screen.getByRole("link", { name: "Xem từ Intern lên Lead" });
    expect(link.getAttribute("href")).toBe("/bac-thang-cap-bac?role=backend");
    await waitFor(() => expect(link).toBeTruthy());
  });
});

describe("gh118 DEC-6 (#132) — câu không có chữ số", () => {
  it("dec6 gh118: đủ mẫu và chưa đủ mẫu, mọi câu (h1, h2, p ngoài bảng và ô số) không có chữ số", async () => {
    routeLadder();
    const enough = await open({ role: "backend" });
    await screen.findByRole("table", { name: "Số tin theo cấp bậc" });
    expect(sentencesWithDigits(enough.container)).toEqual([]);
    enough.unmount();
    const few = await open({ role: "data_engineer" });
    await screen.findByRole("table", { name: "Số tin theo cấp bậc" });
    expect(sentencesWithDigits(few.container)).toEqual([]);
  });
});
