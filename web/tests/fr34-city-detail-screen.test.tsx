import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { MapScreen } from "@/app/components/map/map-screen";

import { fakeEnvelope } from "./fixtures/envelopes";
import { deferred, jsonResponse } from "./helpers/fetch";
import { detailBody, routeMapAndDetail } from "./helpers/city-detail";
import { pick, roleSelect } from "./helpers/filters";

// #182, #183 — màn chi tiết thành phố của story #116 (FR-34). Chạy MapScreen thật với response của API giả: `city-shares-*.json`
// và `city-detail-*.json` cùng snapshot 2026-11-03. Bảng AC → test ở specs/183-test-chi-tiet-thanh-pho/spec.md.

const control = vi.hoisted(() => ({ css3d: false }));

vi.mock("@/lib/css3d", () => ({
  subscribeCss3d: () => () => {},
  getCss3dSnapshot: () => control.css3d,
  getServerCss3dSnapshot: () => false,
}));

beforeEach(() => {
  control.css3d = false;
});

afterEach(() => {
  vi.unstubAllGlobals();
});

async function openScreen() {
  const user = userEvent.setup();
  render(<MapScreen />);
  await screen.findByRole("button", { name: /^Hà Nội:/ });
  return user;
}

async function openCity(user: ReturnType<typeof userEvent.setup>, label = "Hà Nội") {
  await user.click(screen.getByRole("button", { name: `Xem chi tiết ${label}` }));
  return screen.findByRole("region", { name: `Chi tiết ${label}` });
}

/** Chờ panel có dữ liệu: tiêu đề nhóm vai trò xuất hiện. */
async function loaded(panel: HTMLElement) {
  await within(panel).findByRole("list", { name: "Vai trò trong thành phố" });
  return panel;
}

function roleRow(panel: HTMLElement, label: string): HTMLElement {
  const row = within(within(panel).getByRole("list", { name: "Vai trò trong thành phố" }))
    .getAllByRole("listitem")
    .find((item) => within(item).queryByText(label, { exact: true }));
  if (!row) throw new Error(`Không có dòng ${label}`);
  return row;
}

/** Bọc `fetch` hiện tại: `city-shares` của vai trò `backend` trả `reply`, còn lại đi tiếp. */
function overrideBackendShares(reply: Promise<Response> | Response) {
  const inner = globalThis.fetch;
  vi.stubGlobal("fetch", (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input), "http://localhost");
    if (url.pathname === "/api/v1/city-shares" && url.searchParams.get("role") === "backend") return Promise.resolve(reply);
    return inner(input, init);
  });
}

describe("fr34 #116 — mở chi tiết từ bản đồ", () => {
  it("AC1 FR-34: chọn Hà Nội ở lối 2D mở chi tiết: vai trò, tỷ lệ entry-level, remote/hybrid, cùng snapshot với bản đồ", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    const panel = await loaded(await openCity(user));

    const roles = within(panel).getByRole("list", { name: "Vai trò trong thành phố" });
    expect(within(roles).getAllByRole("listitem").map((li) => li.textContent)).toEqual([
      expect.stringContaining("Backend"),
      expect.stringContaining("Frontend"),
      expect.stringContaining("AI/ML"),
      expect.stringContaining("Kiểm thử (QA)"),
    ]);
    expect(roleRow(panel, "Backend").textContent).toContain("47,5%");
    expect(roleRow(panel, "Backend").textContent).toContain("140 tin");
    expect(panel.textContent).toContain("56,7% tin là Intern, Fresher, Junior");
    expect(panel.textContent).toContain("520 tin");
    expect(within(panel).getByText("Làm từ xa")).toBeTruthy();
    expect(within(panel).getByText("Kết hợp (hybrid)")).toBeTruthy();
    // Cùng snapshot: ngày của chi tiết là ngày của bản đồ (một chú thích duy nhất, của chi tiết).
    expect(screen.getAllByText("03/11/2026")).toHaveLength(1);
  });

  it("AC1 FR-34: chi tiết gửi đúng bộ lọc của bản đồ, và tải lại khi đổi vai trò hoặc cấp bậc", async () => {
    const { detailUrls } = routeMapAndDetail();
    const user = await openScreen();
    await loaded(await openCity(user));
    expect(detailUrls()).toEqual(["/api/v1/city-detail?city=ha_noi&level=entry&years=any"]);

    await pick(user, roleSelect(), "Backend");
    await waitFor(() =>
      expect(detailUrls().at(-1)).toBe("/api/v1/city-detail?city=ha_noi&level=entry&years=any&role=backend"),
    );
    const panel = await screen.findByRole("region", { name: "Chi tiết Hà Nội" });
    await loaded(panel);
    expect(screen.getAllByText("03/11/2026")).toHaveLength(1);

    await user.selectOptions(screen.getByRole("combobox", { name: "Cấp bậc" }), "Mọi cấp bậc");
    await waitFor(() =>
      expect(detailUrls().at(-1)).toBe("/api/v1/city-detail?city=ha_noi&level=all&years=any&role=backend"),
    );
    await loaded(await screen.findByRole("region", { name: "Chi tiết Hà Nội" }));
    expect(detailUrls()).toHaveLength(3);
  });

  it("AC1 FR-34: mở được từ lối bảng, ở dòng TP.HCM", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    await user.click(within(screen.getByRole("group", { name: "Lối xem" })).getByRole("button", { name: "Bảng" }));
    const panel = await loaded(await openCity(user, "TP.HCM"));
    expect(panel.textContent).toContain("Chi tiết TP.HCM");
  });

  it("AC1 FR-34: mở được từ lối 3D: chọn cột rồi 'Xem chi tiết Đà Nẵng'", async () => {
    control.css3d = true;
    routeMapAndDetail();
    const user = userEvent.setup();
    render(<MapScreen />);
    const viewport = await screen.findByRole("group", { name: /^Bản đồ 3D/ });
    expect(screen.queryByRole("button", { name: /^Xem chi tiết/ })).toBeNull();
    await user.click(within(viewport).getByRole("button", { name: /^Đà Nẵng:/ }));
    const panel = await loaded(await openCity(user, "Đà Nẵng"));
    expect(panel.textContent).toContain("Chi tiết Đà Nẵng");
  });

  it("AC1 FR-34: mở chi tiết thì thay panel tóm tắt, đóng thì tóm tắt trở lại và focus về nút đã mở", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    expect(screen.getByRole("heading", { name: /nằm ở đâu/ })).toBeTruthy();
    const opener = screen.getByRole("button", { name: "Xem chi tiết Hà Nội" });
    const panel = await loaded(await openCity(user));
    expect(screen.queryByRole("heading", { name: /nằm ở đâu/ })).toBeNull();
    await user.click(within(panel).getByRole("button", { name: "Đóng chi tiết Hà Nội" }));
    expect(screen.queryByRole("region", { name: "Chi tiết Hà Nội" })).toBeNull();
    expect(screen.getByRole("heading", { name: /nằm ở đâu/ })).toBeTruthy();
    expect(document.activeElement).toBe(opener);
  });

  it("AC1 FR-34: focus chuyển vào tiêu đề khi mở; Esc đóng và trả focus về nút", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    const opener = screen.getByRole("button", { name: "Xem chi tiết Hà Nội" });
    const panel = await openCity(user);
    expect(document.activeElement).toBe(within(panel).getByRole("heading", { name: "Chi tiết Hà Nội" }));
    await loaded(panel);
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("region", { name: "Chi tiết Hà Nội" })).toBeNull();
    expect(document.activeElement).toBe(opener);
  });

  it("AC1 FR-34: bấm một nơi khác khi chi tiết đang mở thì đổi sang nơi đó, bỏ response về muộn của nơi cũ", async () => {
    const late = deferred<Response>();
    routeMapAndDetail({
      detail: (url) => (url.searchParams.get("city") === "ha_noi" ? late.promise : undefined),
    });
    const user = await openScreen();
    await openCity(user, "Hà Nội");
    const hcm = await openCity(user, "TP.HCM");
    await loaded(hcm);
    late.resolve(jsonResponse(200, detailBody("ha_noi", null, "entry", "any")));
    await new Promise((r) => setTimeout(r, 20));
    expect(screen.queryByRole("region", { name: "Chi tiết Hà Nội" })).toBeNull();
    expect(screen.getByRole("region", { name: "Chi tiết TP.HCM" })).toBeTruthy();
  });
});

describe("fr34 #116 — kiểu làm việc", () => {
  it("AC2 FR-34: đủ mẫu: bốn dòng, 'Không ghi' là dòng riêng, kèm lưu ý tin không ghi không phải onsite", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    const panel = await loaded(await openCity(user));
    const group = within(panel).getByRole("list", { name: "Kiểu làm việc" });
    const rows = within(group).getAllByRole("listitem").map((li) => li.textContent);
    expect(rows).toEqual([
      expect.stringMatching(/^Làm từ xa.*13,6%/),
      expect.stringMatching(/^Kết hợp \(hybrid\).*27,1%/),
      expect.stringMatching(/^Tại văn phòng.*37,3%/),
      expect.stringMatching(/^Không ghi.*22,0%/),
    ]);
    expect(within(panel).getByText(/không tính là làm tại văn phòng/)).toBeTruthy();
    expect(within(panel).queryByText(/Phần lớn tin ở đây không ghi/)).toBeNull();
  });

  it("AC2 FR-34: dưới ngưỡng: ghi chưa đủ dữ liệu (18/30 ...), 'Không ghi' vẫn hiện và nhấn mạnh phần lớn tin không ghi", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    const panel = await loaded(await openCity(user, "Đà Nẵng"));
    const group = within(panel).getByRole("list", { name: "Kiểu làm việc" });
    const items = within(group).getAllByRole("listitem");
    expect(items.map((li) => li.textContent)).toEqual([
      expect.stringContaining("chưa đủ dữ liệu (18/30 tin có ghi kiểu làm việc)"),
      expect.stringContaining("chưa đủ dữ liệu (18/30 tin có ghi kiểu làm việc)"),
      expect.stringContaining("chưa đủ dữ liệu (18/30 tin có ghi kiểu làm việc)"),
      expect.stringContaining("77,5%"),
    ]);
    expect(items[3].textContent).toContain("Không ghi");
    expect(within(panel).getByText("Phần lớn tin ở đây không ghi kiểu làm việc.")).toBeTruthy();
    expect(within(panel).getByText(/không tính là làm tại văn phòng/)).toBeTruthy();
  });

  it("AC2 FR-34: snapshot chưa đo kiểu làm việc ghi 'Chưa đo kiểu làm việc cho snapshot này', không dòng số", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    const panel = await loaded(await openCity(user));
    await user.click(within(panel).getByRole("button", { name: "Đóng chi tiết Hà Nội" }));
    await user.click(
      within(screen.getByRole("group", { name: "Lối xem" })).getByRole("button", { name: "Bảng" }),
    );
    const hp = await loaded(await openCity(user, "Hải Phòng"));
    expect(within(hp).getByText("Chưa đo kiểu làm việc cho snapshot này")).toBeTruthy();
    expect(within(hp).queryByRole("list", { name: "Kiểu làm việc" })).toBeNull();
  });
});

describe("fr34 #116 — mẫu nhỏ và hồ sơ kỹ năng", () => {
  it("AC3 FR-33: vai trò dưới 30 tin mờ như trên bản đồ: cờ mẫu nhỏ và cùng câu 'chưa đủ 30', dòng đủ mẫu không mờ", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    const panel = await loaded(await openCity(user));
    const qa = roleRow(panel, "Kiểm thử (QA)");
    expect(qa.getAttribute("data-low-sample")).toBe("true");
    expect(qa.textContent).toContain("Mới có 20 tin, chưa đủ 30 để so sánh chắc chắn");
    expect(qa.textContent).toContain("6,8%");
    const backend = roleRow(panel, "Backend");
    expect(backend.getAttribute("data-low-sample")).toBe("false");
    expect(backend.textContent).not.toContain("chưa đủ 30");
  });

  it("AC4 FR-18: bấm một vai trò mở hồ sơ kỹ năng của vai trò đó (#111) ở cấp bậc đang lọc", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    const panel = await loaded(await openCity(user));
    expect(within(roleRow(panel, "Backend")).getByRole("link").getAttribute("href")).toBe(
      "/ho-so-ky-nang?role=backend&level=entry",
    );
    expect(within(roleRow(panel, "AI/ML")).getByRole("link").getAttribute("href")).toBe(
      "/ho-so-ky-nang?role=ai_ml&level=entry",
    );
    await user.selectOptions(screen.getByRole("combobox", { name: "Cấp bậc" }), "Mọi cấp bậc");
    const again = await loaded(await screen.findByRole("region", { name: "Chi tiết Hà Nội" }));
    expect(within(roleRow(again, "Backend")).getByRole("link").getAttribute("href")).toBe(
      "/ho-so-ky-nang?role=backend&level=all",
    );
  });
});

describe("fr34 #116 — trạng thái lỗi", () => {
  it("AC1 FR-34: đang tải ghi 'Đang tải…'", async () => {
    const pending = deferred<Response>();
    routeMapAndDetail({ detail: () => pending.promise });
    const user = await openScreen();
    const panel = await openCity(user);
    expect(within(panel).getByText("Đang tải…")).toBeTruthy();
  });

  it("AC1 FR-34: thành phố chưa có tin (404 unknown_cell) ghi 'Chưa có tin nào ở ... với bộ lọc này', không nút Thử lại", async () => {
    routeMapAndDetail({
      detail: () =>
        jsonResponse(404, { error: { code: "unknown_cell", message: "x", snapshot_date: "2026-11-03" } }),
    });
    const user = await openScreen();
    const panel = await openCity(user);
    expect(await within(panel).findByText("Chưa có tin nào ở Hà Nội với bộ lọc này")).toBeTruthy();
    expect(within(panel).queryByRole("button", { name: "Thử lại" })).toBeNull();
  });

  it("AC1 FR-34: lỗi có thể thử lại hiện thông báo của API và nút 'Thử lại' tải lại chi tiết", async () => {
    let calls = 0;
    routeMapAndDetail({
      detail: () => {
        calls += 1;
        return calls === 1
          ? jsonResponse(503, { error: { code: "unavailable", message: "Máy chủ đang bận." } })
          : undefined;
      },
    });
    const user = await openScreen();
    const panel = await openCity(user);
    expect(await within(panel).findByText("Máy chủ đang bận.")).toBeTruthy();
    await user.click(within(panel).getByRole("button", { name: "Thử lại" }));
    await loaded(panel);
    expect(calls).toBe(2);
  });

  it("AC1 FR-34: response không đọc được ghi 'Không đọc được số liệu' và cho thử lại", async () => {
    routeMapAndDetail({ detail: () => jsonResponse(200, { data: {}, meta: {} }) });
    const user = await openScreen();
    const panel = await openCity(user);
    expect(await within(panel).findByText("Không đọc được số liệu. Thử lại sau.")).toBeTruthy();
    expect(within(panel).getByRole("button", { name: "Thử lại" })).toBeTruthy();
  });
});

describe("fr34 #116 — đợt review 2026-12-04", () => {
  it("AC1 FR-34: đổi bộ lọc khi chi tiết đang mở: panel không dựng lại, vẫn thấy tiêu đề và tải lại đúng bộ lọc mới", async () => {
    const mapReply = deferred<Response>();
    const { detailUrls } = routeMapAndDetail();
    const user = await openScreen();
    const panel = await loaded(await openCity(user));
    overrideBackendShares(mapReply.promise);
    await pick(user, roleSelect(), "Backend");
    expect(screen.getByRole("region", { name: "Chi tiết Hà Nội" })).toBe(panel);
    expect(panel.isConnected).toBe(true);
    await waitFor(() => expect(detailUrls().at(-1)).toContain("role=backend"));
    await loaded(panel);
    expect(screen.getByRole("region", { name: "Chi tiết Hà Nội" })).toBe(panel);
    mapReply.resolve(jsonResponse(200, fakeEnvelope("backend", "entry")));
    await screen.findByRole("button", { name: /^Hà Nội:/ });
    expect(screen.getByRole("region", { name: "Chi tiết Hà Nội" })).toBe(panel);
  });

  it("AC1 FR-34: bản đồ lỗi sau khi đổi bộ lọc thì panel đóng, không giữ nơi đã chọn một cách vô hình", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    await loaded(await openCity(user));
    overrideBackendShares(jsonResponse(500, { error: { code: "internal", message: "Máy chủ lỗi", snapshot_date: "2026-11-03" } }));
    await pick(user, roleSelect(), "Backend");
    await screen.findByText("Máy chủ lỗi");
    expect(screen.queryByRole("region", { name: "Chi tiết Hà Nội" })).toBeNull();
    // Bản đồ tải lại được thì không còn panel cũ bật lên.
    overrideBackendShares(jsonResponse(200, fakeEnvelope("backend", "entry")));
    await user.click(screen.getByRole("button", { name: "Thử lại" }));
    await screen.findByRole("button", { name: /^Hà Nội:/ });
    expect(screen.queryByRole("region", { name: "Chi tiết Hà Nội" })).toBeNull();
  });

  it("AC1 FR-34: nơi đang chọn không có cột ở bộ lọc mới: panel ở lại và ghi 'Chưa có tin nào ở ... với bộ lọc này'", async () => {
    routeMapAndDetail({
      detail: (url) =>
        url.searchParams.get("role") === "backend"
          ? jsonResponse(404, { error: { code: "unknown_cell", message: "x", snapshot_date: "2026-11-03" } })
          : undefined,
    });
    const user = await openScreen();
    await loaded(await openCity(user));
    await pick(user, roleSelect(), "Backend");
    const panel = await screen.findByRole("region", { name: "Chi tiết Hà Nội" });
    expect(await within(panel).findByText("Chưa có tin nào ở Hà Nội với bộ lọc này")).toBeTruthy();
    expect(within(panel).queryByRole("button", { name: "Thử lại" })).toBeNull();
  });

  it("AC1 FR-34: Esc đóng chi tiết từ bất kỳ đâu trên màn, trừ khi focus ở ô chọn; focus về nút đã mở", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    const opener = screen.getByRole("button", { name: "Xem chi tiết Hà Nội" });
    await loaded(await openCity(user));
    roleSelect().focus();
    await user.keyboard("{Escape}");
    expect(screen.getByRole("region", { name: "Chi tiết Hà Nội" })).toBeTruthy();
    screen.getByRole("button", { name: "Bảng" }).focus();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("region", { name: "Chi tiết Hà Nội" })).toBeNull();
    expect(document.activeElement).toBe(opener);
  });

  it("AC1 FR-34: Esc khi nút đã mở không còn trên màn thì focus về vùng trạng thái", async () => {
    const mapReply = deferred<Response>();
    routeMapAndDetail();
    const user = await openScreen();
    await loaded(await openCity(user));
    overrideBackendShares(mapReply.promise);
    await pick(user, roleSelect(), "Backend");
    screen.getByRole("button", { name: "Bảng" }).focus();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("region", { name: "Chi tiết Hà Nội" })).toBeNull();
    expect(document.activeElement).toBe(screen.getAllByRole("status")[0]);
  });

  it("AC3 FR-33: thanh mẫu nhỏ trong chi tiết dùng cùng lớp mờ và cờ với thanh trên bản đồ", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    await pick(user, roleSelect(), "AI/ML");
    const mapFill = (await screen.findByRole("button", { name: /^Đà Nẵng:/ })).querySelector('[data-part="fill"]');
    const panel = await loaded(await openCity(user));
    const panelFill = roleRow(panel, "Kiểm thử (QA)").querySelector('[data-part="fill"]');
    expect(mapFill?.getAttribute("data-low-sample")).toBe("true");
    expect(panelFill?.getAttribute("data-low-sample")).toBe("true");
    expect(panelFill?.className).toBe(mapFill?.className);
    expect(panelFill?.className).not.toContain("opacity-40");
  });

  it("FR-005: nút trong bảng thu thành biểu tượng ở màn nhỏ nhưng tên đọc được vẫn là 'Xem chi tiết <nơi>'", async () => {
    routeMapAndDetail();
    const user = await openScreen();
    await user.click(within(screen.getByRole("group", { name: "Lối xem" })).getByRole("button", { name: "Bảng" }));
    const button = await screen.findByRole("button", { name: "Xem chi tiết Hà Nội" });
    const text = within(button).getByText("Xem chi tiết");
    expect(text.className).toContain("sr-only");
    expect(text.className).toContain("sm:not-sr-only");
    expect(button.querySelector("svg")?.getAttribute("aria-hidden")).toBe("true");
    expect(button.className).not.toContain("whitespace-nowrap");
    expect(button.className).toContain("min-h-target");
  });
});
