import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import AdvisoryPage from "@/app/co-van/page";
import { readProfile } from "@/lib/haido-keys";
import { saveProfile } from "@/lib/profile-store";

import { jsonResponse } from "./helpers/fetch";
import { PATHS, pathWithHave } from "./helpers/learning-path";

function routeCompareApis() {
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = new URL(String(input), "http://localhost");
    if (url.pathname === "/api/v1/skills") {
      return jsonResponse(200, {
        data: {
          skills: [
            { code: "sql", name_en: "SQL", name_vi: "SQL", aliases: [] },
            { code: "git", name_en: "Git", name_vi: "Git", aliases: [] },
            { code: "python", name_en: "Python", name_vi: "Python", aliases: [] },
            { code: "docker", name_en: "Docker", name_vi: "Docker", aliases: [] },
            { code: "java", name_en: "Java", name_vi: "Java", aliases: [] },
          ],
        },
        meta: PATHS.backend.meta,
      });
    }
    if (url.pathname === "/api/v1/learning-path") {
      const role = url.searchParams.get("role") ?? "backend";
      const level = url.searchParams.get("level") ?? "entry";
      const have = (url.searchParams.get("have") ?? "").split(",").filter(Boolean);
      const env = pathWithHave(role === "data_engineer" ? "data_engineer" : "backend", have);
      env.data.role = role;
      env.data.level = level;
      return jsonResponse(200, env);
    }
    throw new Error(`Unexpected URL: ${url.pathname}`);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

beforeEach(() => {
  window.localStorage.clear();
  saveProfile({ v: 1, role: null, level: "entry", skills: [] });
  window.history.replaceState(null, "", "/co-van");
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("US-C2 #122 (#220-#224) — So sánh 2 hướng đi theo kỹ năng đã có", () => {
  it("nhắc đánh dấu kỹ năng trước khi so sánh nếu chưa có kỹ năng nào (#223)", async () => {
    routeCompareApis();
    render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });

    expect(screen.getByText(/Đánh dấu các kỹ năng bạn đã có/i)).toBeTruthy();
  });

  it("so sánh 2 vai trò với số kỹ năng trùng, cỡ mẫu tin, không từ cấm, và chuyển hướng được (#220-#224)", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["sql", "git"] });
    routeCompareApis();
    render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });

    const compareSelect = screen.getByRole("combobox", { name: "Chọn vai trò muốn so sánh" });
    await user.selectOptions(compareSelect, "data_engineer");

    await waitFor(() => {
      const matches = screen.getAllByText(/kỹ năng trên lộ trình này bạn đã có/i);
      expect(matches.length).toBeGreaterThanOrEqual(2);
    });
    expect(screen.getByRole("region", { name: "So sánh với hướng khác" }).textContent).not.toMatch(/dễ|khó|tỷ lệ thành công/i);

    await user.click(screen.getByRole("button", { name: /Chuyển sang hướng Kỹ sư dữ liệu/i }));
    await waitFor(() => expect(window.location.search).toContain("role=data_engineer"));
  });
});

describe("US-C3 #123 (#225-#229) & #209 — Chia sẻ link lộ trình & xóa dữ liệu trình duyệt", () => {
  it("sao chép link lộ trình chỉ chứa role, level và skills (#225)", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["sql", "git"] });
    routeCompareApis();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });

    render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });

    await user.click(screen.getByRole("button", { name: "Sao chép link lộ trình" }));
    expect(writeText).toHaveBeenCalledTimes(1);
    const copiedUrl = String(writeText.mock.calls[0][0]);
    expect(copiedUrl).toContain("/co-van?role=backend&level=entry&skills=sql%2Cgit");
    expect(screen.getByRole("button", { name: "Đã sao chép link" })).toBeTruthy();
  });

  it("không chép được thì không báo đã chép, hiện link để tự chép (#225)", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["sql", "git"] });
    routeCompareApis();
    Object.defineProperty(navigator, "clipboard", { value: undefined, configurable: true });
    Object.defineProperty(document, "execCommand", { value: () => false, configurable: true, writable: true });

    render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });

    await user.click(screen.getByRole("button", { name: "Sao chép link lộ trình" }));
    expect(screen.queryByRole("button", { name: "Đã sao chép link" })).toBeNull();
    const box = screen.getByRole("textbox", { name: "Link lộ trình" }) as HTMLInputElement;
    expect(box.value).toContain("/co-van?role=backend&level=entry&skills=sql%2Cgit");
    expect(box.readOnly).toBe(true);
    expect(screen.getByText(/Trình duyệt không cho sao chép tự động/)).toBeTruthy();
    Object.defineProperty(document, "execCommand", { value: undefined, configurable: true, writable: true });
  });

  it("đổi cấp bậc sau khi chép thì nút trở lại trạng thái chưa chép (#225)", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["sql"] });
    routeCompareApis();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });

    render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });
    await user.click(screen.getByRole("button", { name: "Sao chép link lộ trình" }));
    expect(screen.getByRole("button", { name: "Đã sao chép link" })).toBeTruthy();

    await user.selectOptions(screen.getByLabelText("Cấp bậc"), "junior");
    await waitFor(() => expect(screen.getByRole("button", { name: "Sao chép link lộ trình" })).toBeTruthy());
  });

  it("mở link chia sẻ có mã lạ sẽ bỏ qua mã lạ và hỏi trước khi ghi đè kỹ năng đã lưu (#226-#228)", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["java"] });
    routeCompareApis();

    render(
      await AdvisoryPage({
        searchParams: Promise.resolve({ role: "backend", level: "entry", skills: "sql,unknown_xyz" }),
      }),
    );
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });

    expect(screen.getByText(/không có trong từ vựng hiện tại nên đã được bỏ qua/i)).toBeTruthy();
    const banner = screen.getByRole("region", { name: "Xác nhận lộ trình được chia sẻ" });
    expect(banner).toBeTruthy();
    // Chưa đồng ý thì chưa ghi đè hồ sơ đã lưu
    expect(readProfile().skills).toEqual(["java"]);

    await user.click(screen.getByRole("button", { name: "Dùng kỹ năng từ link" }));
    expect(readProfile().skills).toEqual(["sql"]);
  });

  it("FR-14 AD-23: xóa toàn bộ dữ liệu đã lưu trên trình duyệt (#209)", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["sql", "git"] });
    routeCompareApis();

    render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });

    await user.click(screen.getByRole("button", { name: "Xóa dữ liệu đã lưu" }));
    await user.click(screen.getByRole("button", { name: "Xác nhận xóa" }));

    expect(window.localStorage.length).toBe(0);
    expect(readProfile().skills).toEqual([]);
    expect(screen.getByText(/Đã xóa toàn bộ dữ liệu đã lưu trên trình duyệt/i)).toBeTruthy();
  });
});

describe("Nghiệm thu 2026-12-02 — #122 (#220-#224)", () => {
  it("đếm dạng N/M theo số của API và tô các kỹ năng mang sang được (#220)", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["sql", "git"] });
    routeCompareApis();
    render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });

    await user.selectOptions(screen.getByRole("combobox", { name: "Chọn vai trò muốn so sánh" }), "data_engineer");
    const region = screen.getByRole("region", { name: "So sánh với hướng khác" });
    const right = await within(region).findByTestId("compare-target");
    // data_engineer có 13 kỹ năng trên lộ trình (path_size), hồ sơ có sql và git đều nằm trên đó.
    await waitFor(() => expect(right.textContent).toContain("2/13 kỹ năng trên lộ trình này bạn đã có"));
    const carried = within(right).getByRole("list", { name: "Kỹ năng mang sang được" });
    const items = within(carried).getAllByRole("listitem").map((li) => li.textContent);
    expect(items).toEqual(expect.arrayContaining(["✓ SQL", "✓ Git"]));
  });

  it("số tin là số tin entry-level của từng vai trò, không phải ô quay về (#221)", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["sql"] });
    routeCompareApis();
    render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });

    await user.selectOptions(screen.getByRole("combobox", { name: "Chọn vai trò muốn so sánh" }), "data_engineer");
    const right = await screen.findByTestId("compare-target");
    // Fixture data_engineer: ô quay về `vn.data_engineer` n=22, ô entry `vn.data_engineer.entry` n=4.
    await waitFor(() => expect(right.textContent).toContain("4 tin entry-level"));
    expect(right.textContent).not.toContain("22 tin");
    expect(screen.getByTestId("compare-current").textContent).toContain("52 tin entry-level");
  });

  it("chuyển sang vai trò đã đối chiếu hiện lộ trình mới dưới 1 giây, không gọi lại API (#222)", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["sql", "git"] });
    const fetchMock = routeCompareApis();
    render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });

    await user.selectOptions(screen.getByRole("combobox", { name: "Chọn vai trò muốn so sánh" }), "data_engineer");
    await waitFor(() => expect(screen.getByTestId("compare-target").textContent).toContain("trên lộ trình này"));
    const deCalls = () =>
      fetchMock.mock.calls.filter(([input]) => String(input).includes("role=data_engineer")).length;
    expect(deCalls()).toBe(1);

    const started = performance.now();
    await user.click(screen.getByRole("button", { name: /Chuyển sang hướng Kỹ sư dữ liệu/i }));
    await screen.findByRole("heading", { name: "Lộ trình học: Kỹ sư dữ liệu" });
    // Lộ trình hiện ngay từ bản đã tải khi đối chiếu, không qua trạng thái đang tải.
    expect(screen.queryByText("Đang tải lộ trình…")).toBeNull();
    expect(screen.getByTestId("path-count").textContent).toContain("2/13");
    expect(performance.now() - started).toBeLessThan(1000);
    expect(deCalls()).toBe(1);
  });

  it("chưa có kỹ năng thì mời chọn kỹ năng ở hồ sơ kỹ năng và không hiện phần trùng (#223)", async () => {
    const user = userEvent.setup();
    routeCompareApis();
    render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });

    const region = screen.getByRole("region", { name: "So sánh với hướng khác" });
    const link = within(region).getByRole("link", { name: "Chọn kỹ năng đã có" });
    expect(link.getAttribute("href")).toBe("/ho-so-ky-nang?role=backend&level=entry");
    await user.selectOptions(within(region).getByRole("combobox", { name: "Chọn vai trò muốn so sánh" }), "data_engineer");
    expect(within(region).queryByTestId("compare-target")).toBeNull();
    expect(region.textContent).not.toMatch(/trên lộ trình này bạn đã có/);
  });

  it("không có chữ dễ/khó, tỷ lệ thành công hay phần trăm trong phần so sánh (#224)", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["sql", "git", "docker"] });
    routeCompareApis();
    render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });
    await user.selectOptions(screen.getByRole("combobox", { name: "Chọn vai trò muốn so sánh" }), "data_engineer");
    await waitFor(() => expect(screen.getByTestId("compare-target").textContent).toContain("trên lộ trình này"));
    const text = screen.getByRole("region", { name: "So sánh với hướng khác" }).textContent ?? "";
    expect(text).not.toMatch(/\bdễ\b|\bkhó\b|dễ dàng|khó khăn|thành công|cơ hội|\d+\s?%/i);
  });
});

describe("Nghiệm thu 2026-12-02 — #123 (#226-#227)", () => {
  it("tick trên lộ trình chia sẻ khi chưa trả lời không ghi đè kỹ năng đã lưu", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["git"] });
    routeCompareApis();
    render(
      await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry", skills: "sql" }) }),
    );
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });
    expect(screen.getByRole("region", { name: "Xác nhận lộ trình được chia sẻ" })).toBeTruthy();

    await user.click(screen.getByRole("checkbox", { name: "Đã có Java" }));
    expect(readProfile().skills).toEqual(["git"]);
    await waitFor(() => expect((screen.getByRole("checkbox", { name: "Đã có Java" }) as HTMLInputElement).checked).toBe(true));

    await user.click(screen.getByRole("button", { name: "Giữ kỹ năng của tôi" }));
    expect(readProfile().skills).toEqual(["git"]);
  });

  it("đồng ý dùng link thì lưu cả các tick đã làm trên lộ trình chia sẻ", async () => {
    const user = userEvent.setup();
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["git"] });
    routeCompareApis();
    render(
      await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry", skills: "sql" }) }),
    );
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });
    await user.click(screen.getByRole("checkbox", { name: "Đã có Java" }));
    await user.click(screen.getByRole("button", { name: "Dùng kỹ năng từ link" }));
    expect(readProfile().skills).toEqual(["sql", "java"]);
  });

  it("người nhận chưa lưu kỹ năng nào thì mở link là có ngay vai trò, cấp và kỹ năng, không hỏi", async () => {
    routeCompareApis();
    render(
      await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "junior", skills: "sql,git" }) }),
    );
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });
    await waitFor(() => expect(readProfile().skills).toEqual(["sql", "git"]));
    expect(readProfile().role).toBe("backend");
    expect(readProfile().level).toBe("junior");
    expect(screen.queryByRole("region", { name: "Xác nhận lộ trình được chia sẻ" })).toBeNull();
  });

  it("cùng tập kỹ năng chỉ khác thứ tự thì không hỏi", async () => {
    saveProfile({ v: 1, role: "backend", level: "entry", skills: ["git", "sql"] });
    routeCompareApis();
    render(
      await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry", skills: "sql,git" }) }),
    );
    await screen.findByRole("list", { name: "Các chặng của lộ trình học" });
    expect(screen.queryByRole("region", { name: "Xác nhận lộ trình được chia sẻ" })).toBeNull();
  });
});
