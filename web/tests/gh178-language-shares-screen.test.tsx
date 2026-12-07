import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import SkillProfilePage from "@/app/ho-so-ky-nang/page";

import { jsonResponse } from "./helpers/fetch";
import { LANGUAGE_SHARES, routeSkillProfile } from "./helpers/skill-profile";

// #178 — mục "Ngoại ngữ" của hồ sơ kỹ năng: thanh ba phần, bảng cùng số, n và ngày snapshot; dưới 30 chỉ "Chưa đủ dữ liệu (X/30)".

async function openProfile(params: Record<string, string>) {
  return render(await SkillProfilePage({ searchParams: Promise.resolve(params) }));
}

function section() {
  return screen.findByRole("region", { name: "Ngoại ngữ" });
}

beforeEach(() => {
  window.localStorage.clear();
  window.history.replaceState(null, "", "/ho-so-ky-nang");
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("ad22 gh178 — mục Ngoại ngữ", () => {
  it("ad22 gh178: đủ mẫu hiện tiếng Anh và tiếng Nhật, mỗi ngôn ngữ một thanh có tên và một bảng ba mức", async () => {
    routeSkillProfile();
    await openProfile({ role: "backend", level: "entry" });
    const region = await section();
    await within(region).findByTestId("language-english");
    for (const [code, name] of [["english", "Tiếng Anh"], ["japanese", "Tiếng Nhật"]] as const) {
      const block = within(region).getByTestId(`language-${code}`);
      expect(within(block).getByRole("heading", { name })).toBeTruthy();
      expect(within(block).getByRole("img", { name: new RegExp(`^${name}: Bắt buộc .*%, Điểm cộng .*%, Không nhắc .*%$`) })).toBeTruthy();
      const table = within(block).getByRole("table", { name: new RegExp(name) });
      const body = within(table).getAllByRole("row").slice(1);
      expect(body.map((row) => within(row).getAllByRole("rowheader")[0].textContent?.trim())).toEqual(["Bắt buộc", "Điểm cộng", "Không nhắc"]);
    }
  });

  it("ad22 gh178: phần trăm và số tin trên màn là số của API, theo thứ tự bắt buộc, điểm cộng, không nhắc", async () => {
    routeSkillProfile();
    await openProfile({ role: "backend" });
    const english = await screen.findByTestId("language-english");
    const raw = LANGUAGE_SHARES.backend.data.languages[0];
    const cells = within(english).getAllByRole("cell").map((c) => c.textContent);
    expect(cells).toEqual([
      String(raw.required.count), "40,0%",
      String(raw.plus.count), "25,0%",
      String(raw.absent.count), "35,0%",
    ]);
  });

  it("ad22 gh178: tin điểm cộng nằm ở hàng Điểm cộng, không cộng vào hàng Bắt buộc", async () => {
    routeSkillProfile();
    await openProfile({ role: "backend" });
    const japanese = await screen.findByTestId("language-japanese");
    const rows = within(japanese).getAllByRole("row").slice(1);
    const plus = within(rows[1]).getAllByRole("cell")[0].textContent;
    const required = within(rows[0]).getAllByRole("cell")[0].textContent;
    expect([required, plus]).toEqual([
      String(LANGUAGE_SHARES.backend.data.languages[1].required.count),
      String(LANGUAGE_SHARES.backend.data.languages[1].plus.count),
    ]);
    expect(Number(plus)).toBeGreaterThan(Number(required));
  });

  it("fr36: ghi n và ngày snapshot", async () => {
    routeSkillProfile();
    await openProfile({ role: "backend" });
    const sample = await screen.findByTestId("language-sample");
    expect(sample.textContent).toContain("Tính trên 52 tin");
    expect(sample.textContent).toContain("Cập nhật 03/11/2026");
  });

  it("ad22 gh178: dưới 30 chỉ có 'Chưa đủ dữ liệu (20/30)', không thanh, không bảng, không phần trăm", async () => {
    routeSkillProfile();
    await openProfile({ role: "frontend" });
    const note = await screen.findByTestId("language-not-enough");
    expect(note.textContent).toBe("Chưa đủ dữ liệu (20/30)");
    const region = await section();
    expect(within(region).queryAllByRole("table")).toHaveLength(0);
    expect(within(region).queryAllByRole("img")).toHaveLength(0);
    expect(region.textContent ?? "").not.toMatch(/\d,\d%/);
  });

  it("ad22 gh178: chưa đủ mẫu vì chỉ đọc 20 trong 140 tin entry thì ghi cả hai số cạnh dòng 'Chưa đủ dữ liệu'", async () => {
    routeSkillProfile();
    await openProfile({ role: "frontend" });
    const read = await screen.findByTestId("language-read");
    expect(read.textContent).toBe("Đọc được 20/140 tin entry");
    expect((await screen.findByTestId("language-not-enough")).textContent).toBe("Chưa đủ dữ liệu (20/30)");
  });

  it("ad22 gh178: đủ mẫu mà chỉ đọc 52 trong 80 tin entry thì vẫn ghi 'Đọc được 52/80 tin entry'; đọc đủ thì không có dòng đó", async () => {
    const partial = structuredClone(LANGUAGE_SHARES.backend);
    partial.data.n_entry = 80;
    partial.meta.cells["vn.backend.entry"].n = 80;
    routeSkillProfile({ languageShares: () => jsonResponse(200, partial) });
    await openProfile({ role: "backend" });
    expect((await screen.findByTestId("language-read")).textContent).toBe("Đọc được 52/80 tin entry");
    expect(screen.queryByTestId("language-not-enough")).toBeNull();
  });

  it("ad22 gh178: đọc đủ tin entry thì không có dòng 'Đọc được'", async () => {
    routeSkillProfile();
    await openProfile({ role: "backend" });
    await screen.findByTestId("language-english");
    expect(screen.queryByTestId("language-read")).toBeNull();
  });

  it("ad22 gh178: ngày trên mục Ngoại ngữ là ngày snapshot của chính response ngoại ngữ, không lấy của skill-rates", async () => {
    const older = structuredClone(LANGUAGE_SHARES.backend);
    older.meta.snapshot_date = "2026-10-20";
    routeSkillProfile({ languageShares: () => jsonResponse(200, older) });
    await openProfile({ role: "backend" });
    const sample = await screen.findByTestId("language-sample");
    expect(sample.textContent).toContain("Cập nhật 20/10/2026");
    expect(sample.textContent).not.toContain("03/11/2026");
  });

  it("ad22 gh178: đúng 30 tin thì đủ mẫu", async () => {
    routeSkillProfile();
    await openProfile({ role: "mobile" });
    await screen.findByTestId("language-english");
    expect(screen.queryByTestId("language-not-enough")).toBeNull();
  });

  it("ad22: gọi API đúng vai trò đang chọn, một lần, và gọi lại khi đổi vai trò", async () => {
    const user = userEvent.setup();
    const api = routeSkillProfile();
    await openProfile({ role: "backend" });
    await screen.findByTestId("language-english");
    expect(api.calls("/api/v1/language-shares").map((c) => c.params)).toEqual([{ role: "backend" }]);
    await user.selectOptions(screen.getByRole("combobox", { name: "Vai trò" }), "frontend");
    await screen.findByTestId("language-not-enough");
    expect(api.calls("/api/v1/language-shares").at(-1)?.params).toEqual({ role: "frontend" });
  });

  it("ad22: tick kỹ năng không gọi lại API ngoại ngữ", async () => {
    const user = userEvent.setup();
    const api = routeSkillProfile();
    await openProfile({ role: "backend" });
    await screen.findByTestId("language-english");
    await user.click(await screen.findByRole("checkbox", { name: /^Đã có Java$/ }));
    await waitFor(() => expect(api.calls("/api/v1/skill-rates").length).toBeGreaterThan(1));
    expect(api.calls("/api/v1/language-shares")).toHaveLength(1);
  });

  it("ad17: vai trò chưa có số ngoại ngữ thì mục báo lỗi chuẩn, phần còn lại của trang vẫn dùng được", async () => {
    routeSkillProfile();
    await openProfile({ role: "qa" });
    const region = await section();
    await within(region).findByRole("alert");
    expect(within(region).queryByRole("button", { name: "Thử lại" })).toBeNull(); // unknown_cell không thử lại
    expect(screen.getByRole("heading", { name: "Kỹ năng tin tuyển dụng yêu cầu · Mới vào nghề" })).toBeTruthy();
  });

  it("ad17: lỗi mạng thì có nút Thử lại và bấm thì gọi lại", async () => {
    const user = userEvent.setup();
    let calls = 0;
    const api = routeSkillProfile({
      languageShares: () => {
        calls += 1;
        return calls === 1 ? jsonResponse(500, { error: { code: "internal", message: "Lỗi máy chủ.", snapshot_date: null } }) : jsonResponse(200, LANGUAGE_SHARES.backend);
      },
    });
    await openProfile({ role: "backend" });
    const region = await section();
    await user.click(await within(region).findByRole("button", { name: "Thử lại" }));
    await screen.findByTestId("language-english");
    expect(api.calls("/api/v1/language-shares")).toHaveLength(2);
  });

  it("ad17: bấm Thử lại ở mục Ngoại ngữ thì tiêu điểm chuyển sang dòng trạng thái của mục, như Thử lại của kỹ năng", async () => {
    const user = userEvent.setup();
    let calls = 0;
    routeSkillProfile({
      languageShares: () => {
        calls += 1;
        return calls === 1 ? jsonResponse(500, { error: { code: "internal", message: "Lỗi máy chủ.", snapshot_date: null } }) : jsonResponse(200, LANGUAGE_SHARES.backend);
      },
    });
    await openProfile({ role: "backend" });
    const region = await section();
    const retry = await within(region).findByRole("button", { name: "Thử lại" });
    await user.click(retry);
    const status = within(region).getByRole("status");
    expect(document.activeElement).toBe(status);
    await screen.findByTestId("language-english");
    expect(document.activeElement).toBe(within(await section()).getByRole("status"));
  });

  it("nfr: mục dùng min-h-target, có tên truy cập, và không có chiều rộng cố định gây cuộn ngang ở 360 px", async () => {
    routeSkillProfile();
    const { container } = await openProfile({ role: "backend" });
    await screen.findByTestId("language-english");
    const region = await section();
    expect(within(region).getByRole("list", { name: "Ngoại ngữ theo mức yêu cầu" })).toBeTruthy();
    expect(region.innerHTML).toContain("min-h-target");
    for (const table of within(region).getAllByRole("table")) {
      expect(table.className).toContain("w-full");
      expect(table.className).toContain("table-fixed");
    }
    expect(region.innerHTML).not.toMatch(/overflow-x-(auto|scroll)|\bw-\[\d+px\]|\bmin-w-\[\d+px\]/);
    expect(container).toBeTruthy();
  });

  it("fr36: chưa chọn vai trò thì không có mục Ngoại ngữ và không gọi API ngoại ngữ", async () => {
    const api = routeSkillProfile();
    await openProfile({});
    await screen.findByText(/Gõ chức danh hoặc chọn một vai trò/);
    expect(screen.queryByRole("region", { name: "Ngoại ngữ" })).toBeNull();
    expect(api.calls("/api/v1/language-shares")).toHaveLength(0);
  });
});
