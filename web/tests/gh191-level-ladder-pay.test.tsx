import { render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import LevelLadderPage from "@/app/bac-thang-cap-bac/page";
import { fetchLevelLadder } from "@/lib/level-ladder";
import { buildLevelLadderView } from "@/lib/level-ladder-view";

import backend from "./fixtures/level-ladder-backend.json";
import notEnough from "./fixtures/level-ladder-data_engineer.not-enough.json";
import { jsonResponse } from "./helpers/fetch";

// #191 (A9, DEC-10 #136) — lương đăng tuyển theo cấp. Web chỉ in số của API (AD-22), không xếp theo lương.

const FORBIDDEN = [
  "năm", "tháng", "mất bao lâu", "thời gian", "khả năng", "cơ hội", "xác suất", "dự kiến", "sẽ lên", "thăng tiến nhanh",
  "phần lớn", "đa số", "phổ biến", "hay gặp", "thường gặp", "nhiều tin", "mọi tin", "hầu hết", "thường chạy",
];
const NOTE =
  "Lương đăng tuyển (VND mỗi tháng) từ các nguồn có công bố, không phải lương thực nhận. Chưa gồm tin ghi lương bằng USD.";

function route(body: unknown) {
  vi.stubGlobal("fetch", vi.fn(async () => jsonResponse(200, body)));
}
async function open(role: string) {
  return render(await LevelLadderPage({ searchParams: Promise.resolve({ role }) }));
}
async function ladder(body: unknown) {
  route(body);
  return fetchLevelLadder({ role: "backend" });
}

beforeEach(() => window.localStorage.clear());
afterEach(() => vi.unstubAllGlobals());

describe("gh191 — dòng lương của từng cấp", () => {
  it("ad22 gh191: cấp ok in khoảng P25–P75, trung vị và n_stated/count (triệu, không tính số mới)", () => {
    const view = buildLevelLadderView(backend as never);
    const junior = view.levels[2];
    expect(junior.payText).toBe("Lương đăng tuyển: 12–17,25 triệu, trung vị 15 triệu (30/32 tin ghi lương)");
    expect(view.levels[3].payText).toMatch(/^Lương đăng tuyển: [\d,]+–[\d,]+ triệu, trung vị [\d,]+ triệu \(\d+\/65 tin ghi lương\)$/);
  });

  it("ad22 gh191: số in là số của API (sửa p50 và n_stated trong reply thì chữ đổi theo)", () => {
    const copy = structuredClone(backend);
    copy.data.levels[2].pay.p50.value = 15500000;
    copy.data.levels[2].pay.n_stated = 31;
    copy.meta.cells["vn.backend.junior"].n_by_measure.salary = 31;
    expect(buildLevelLadderView(copy as never).levels[2].payText).toBe(
      "Lương đăng tuyển: 12–17,25 triệu, trung vị 15,5 triệu (31/32 tin ghi lương)",
    );
  });

  it("ad22 gh191: cấp chưa đủ in 'chưa đủ dữ liệu (n/30 tin ghi lương)' và không có số tiền", () => {
    const view = buildLevelLadderView(backend as never);
    for (const i of [0, 1, 4, 5]) {
      const text = view.levels[i].payText;
      expect(text).toMatch(/^Lương: chưa đủ dữ liệu \(\d+\/30 tin ghi lương\)$/);
      expect(text).not.toContain("triệu");
    }
    expect(view.levels[5].payText).toBe("Lương: chưa đủ dữ liệu (0/30 tin ghi lương)");
    const de = buildLevelLadderView(notEnough as never);
    expect(de.levels.every((l) => l.payText === "Lương: chưa đủ dữ liệu (0/30 tin ghi lương)")).toBe(true);
  });

  it("ad22 gh191: p25 = p75 (hoặc hai đầu cùng làm tròn) in một giá trị, không in 'a–a'", () => {
    const copy = structuredClone(backend);
    const pay = copy.data.levels[2].pay;
    pay.p25.value = 20000000;
    pay.p50.value = 20000000;
    pay.p75.value = 20000000;
    expect(buildLevelLadderView(copy as never).levels[2].payText).toBe(
      "Lương đăng tuyển: 20 triệu, trung vị 20 triệu (30/32 tin ghi lương)",
    );
    pay.p25.value = 29166667;
    pay.p50.value = 29170000;
    pay.p75.value = 29174000; // cùng làm tròn thành 29,17
    expect(buildLevelLadderView(copy as never).levels[2].payText).toBe(
      "Lương đăng tuyển: 29,17 triệu, trung vị 29,17 triệu (30/32 tin ghi lương)",
    );
  });

  it("ad22 gh191: ghi chú nói đơn vị (VND mỗi tháng) và loại USD", () => {
    const note = buildLevelLadderView(backend as never).payNote;
    expect(note).toContain("VND mỗi tháng");
    expect(note).toContain("Chưa gồm tin ghi lương bằng USD");
    expect(note).toContain("không phải lương thực nhận");
  });

  it("ad22 gh191: 30 trong 'n/30' là min_sample của meta", () => {
    const copy = structuredClone(backend);
    copy.meta.thresholds.min_sample = 40;
    // Chỉ để đọc chữ: view không kiểm lại hợp đồng.
    expect(buildLevelLadderView(copy as never).levels[0].payText).toMatch(/\/40 tin ghi lương\)$/);
  });

  it("ad22 gh191: có ghi chú dưới bảng, và thứ tự cấp vẫn là thang (không xếp theo lương)", () => {
    const view = buildLevelLadderView(backend as never);
    expect(view.payNote).toBe(NOTE);
    expect(view.levels.map((l) => l.label)).toEqual(["Intern", "Fresher", "Junior", "Mid", "Senior", "Lead"]);
  });
});

describe("gh191 — màn hình", () => {
  it("ad17 gh191: bảng có cột 'Lương đăng tuyển' với ô của từng cấp; ghi chú nằm sau bảng", async () => {
    route(backend);
    const { container } = await open("backend");
    const table = await screen.findByRole("table", { name: "Số tin theo cấp bậc" });
    expect(within(table).getAllByRole("columnheader").map((h) => h.textContent)).toEqual(["Cấp bậc", "Số tin", "Lương đăng tuyển"]);
    const rows = within(table).getAllByRole("row").slice(1);
    const cells = rows.map((r) => within(r).getAllByRole("cell")[1].textContent);
    expect(cells[2]).toBe("Lương đăng tuyển: 12–17,25 triệu, trung vị 15 triệu (30/32 tin ghi lương)");
    expect(cells[0]).toBe("Lương: chưa đủ dữ liệu (13/30 tin ghi lương)".replace("13", String(backend.data.levels[0].pay.n_stated)));
    const note = screen.getByText(NOTE);
    expect(note.compareDocumentPosition(table) & Node.DOCUMENT_POSITION_PRECEDING).toBeTruthy();
    expect(container.querySelectorAll("tr")).toHaveLength(7);
  });

  it("ad22 gh191 ac5: trang có lương vẫn qua AC5 (không từ cấm, kể cả ở dòng lương và ghi chú)", async () => {
    for (const role of ["backend", "data_engineer"]) {
      route(role === "backend" ? backend : notEnough);
      const { container, unmount } = await open(role);
      await screen.findByRole("table", { name: "Số tin theo cấp bậc" });
      const clone = container.cloneNode(true) as HTMLElement;
      clone.querySelectorAll("[data-skill-name], [data-pay-note]").forEach((el) => el.remove());
      const text = (clone.textContent ?? "").toLowerCase();
      expect(text).toContain("lương");
      expect(text).toContain("không phải dự đoán");
      for (const word of FORBIDDEN) expect(text, `${role}: ${word}`).not.toContain(word);
      unmount();
    }
  });
});

describe("gh191 — envelope sai hợp đồng thì unreadable", () => {
  function mutate(name: string, edit: (c: typeof backend) => void) {
    it(`ad17 gh191: ${name}`, async () => {
      const copy = structuredClone(backend);
      edit(copy);
      expect(await ladder(copy)).toEqual({ kind: "unreadable" });
    });
  }
  it("ad17 gh191: envelope sinh ra từ API thật đọc được", async () => {
    expect((await ladder(structuredClone(backend))).kind).toBe("ok");
  });
  mutate("thiếu pay", (c) => { delete (c.data.levels[2] as { pay?: unknown }).pay; });
  mutate("status ok mà n_stated < min_sample", (c) => { c.data.levels[2].pay.n_stated = 29; c.meta.cells["vn.backend.junior"].n_by_measure.salary = 29; });
  mutate("status not_enough_data mà n_stated >= min_sample", (c) => { c.data.levels[4].pay.n_stated = 30; c.meta.cells["vn.backend.senior"].n_by_measure.salary = 30; });
  mutate("n_stated lệch meta n_by_measure.salary", (c) => { c.data.levels[2].pay.n_stated = 31; });
  mutate("n_stated lớn hơn count", (c) => { c.data.levels[2].pay.n_stated = 33; c.meta.cells["vn.backend.junior"].n_by_measure.salary = 33; });
  mutate("ok mà p25 > p50", (c) => { c.data.levels[2].pay.p25.value = 16000000; });
  mutate("ok mà p75 < p50", (c) => { c.data.levels[2].pay.p75.value = 14000000; });
  mutate("ok mà một mốc là null_data", (c) => { Object.assign(c.data.levels[2].pay.p50, { value: null, display: "null_data" }); });
  mutate("ok mà mốc không phải percentile", (c) => { c.data.levels[2].pay.p50.kind = "skill_rate"; });
  mutate("ok mà mốc thuộc ô khác", (c) => { c.data.levels[2].pay.p50.cell_id = "vn.backend.mid"; });
  mutate("not_enough_data mà vẫn có số", (c) => { Object.assign(c.data.levels[4].pay.p50, { value: 20000000, display: "shown" }); });
  mutate("status lạ", (c) => { (c.data.levels[2].pay as { status: string }).status = "maybe"; });
});
