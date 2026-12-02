import { render, screen, waitFor } from "@testing-library/react";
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

    expect(screen.getByText(/Hãy đánh dấu các kỹ năng bạn đã có/i)).toBeTruthy();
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
      const matches = screen.getAllByText(/trên .* kỹ năng đã có nằm trên lộ trình/i);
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

  it("xóa toàn bộ dữ liệu đã lưu trên trình duyệt (#209)", async () => {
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
