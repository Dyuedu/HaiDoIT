import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import AdvisoryPage from "@/app/co-van/page";
import { ADVISOR_ROADMAP_URL, type AdvisorRoadmapEnvelope } from "@/lib/advisor-roadmap";
import { readProfile, writeProfile } from "@/lib/haido-keys";

import { jsonResponse } from "./helpers/fetch";
import { PATHS, pathWithHave } from "./helpers/learning-path";

const CV_TEXT = "%PDF-1.4\nCV bi mat cua ung vien Nguyen Van A, SQL, Git";
const CV_NAME = "ho-so-rieng-tu.pdf";
const MISSING_CORE = ["java", "spring_boot", "kotlin", "rest_api", "unit_testing", "postgresql", "mysql"];
const MISSING_COMMON = ["docker", "redis", "ci_cd"];

function envelope(level: string): AdvisorRoadmapEnvelope {
  const base = pathWithHave("backend", ["sql", "git"]);
  base.data.level = level;
  return {
    data: {
      path: base.data,
      cv_skills: ["sql", "git"],
      missing_core_skills: MISSING_CORE,
      missing_common_skills: MISSING_COMMON,
      advisor_summary: "CV đã thể hiện SQL và Git.",
      generation_mode: "market_fallback",
    },
    meta: base.meta,
  };
}

function routeApis() {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input), "http://localhost");
    if (url.pathname === "/api/v1/skills") {
      return jsonResponse(200, {
        data: {
          skills: [
            { code: "java", name_en: "Java", name_vi: "Java", aliases: [] },
            { code: "sql", name_en: "SQL", name_vi: "SQL", aliases: [] },
            { code: "git", name_en: "Git", name_vi: "Git", aliases: [] },
            { code: "docker", name_en: "Docker", name_vi: "Docker", aliases: [] },
          ],
        },
        meta: PATHS.backend.meta,
      });
    }
    if (url.pathname === "/api/v1/learning-path") {
      const level = url.searchParams.get("level") ?? "entry";
      const have = (url.searchParams.get("have") ?? "").split(",").filter(Boolean);
      const res = pathWithHave("backend", have);
      res.data.level = level;
      return jsonResponse(200, res);
    }
    if (url.pathname === ADVISOR_ROADMAP_URL) {
      const form = init?.body as FormData;
      return jsonResponse(200, envelope(String(form.get("level") ?? "entry")));
    }
    throw new Error(`URL lạ: ${url.pathname}`);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

async function openPage() {
  const view = render(await AdvisoryPage({ searchParams: Promise.resolve({ role: "backend", level: "entry" }) }));
  await screen.findByRole("list", { name: "Các chặng của lộ trình học" });
  return view;
}

async function uploadCv(user: ReturnType<typeof userEvent.setup>) {
  await user.upload(
    screen.getByLabelText(/Tệp CV/i) as HTMLInputElement,
    new File([CV_TEXT], CV_NAME, { type: "application/pdf" }),
  );
  const consent = screen.getByRole("checkbox", { name: /Tôi đồng ý gửi nội dung CV/i }) as HTMLInputElement;
  if (!consent.checked) await user.click(consent);
  await user.click(screen.getByRole("button", { name: "Tạo lộ trình từ CV" }));
  await screen.findByRole("heading", { name: "Phân tích CV theo yêu cầu tuyển dụng" });
}

function decisionGroup(name: string) {
  return screen.getByRole("group", { name: `Trạng thái ${name}` });
}

beforeEach(() => {
  window.localStorage.clear();
  writeProfile({ v: 1, role: "backend", level: "entry", skills: [] });
  window.history.replaceState(null, "", "/co-van");
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("US-B1 #119 (#200-#202) — trả lời từng kỹ năng thiếu, danh sách bổ sung CV", () => {
  it("mọi kỹ năng thiếu đều có ba lựa chọn và chưa có lựa chọn nào được chọn sẵn (#200)", async () => {
    const user = userEvent.setup();
    routeApis();
    await openPage();
    await uploadCv(user);

    const groups = screen.getAllByRole("group", { name: /^Trạng thái / });
    expect(groups).toHaveLength(MISSING_CORE.length + MISSING_COMMON.length);
    for (const group of groups) {
      const buttons = within(group).getAllByRole("button");
      expect(buttons.map((b) => b.textContent)).toEqual([
        "Đã biết, CV chưa ghi",
        "Chưa biết",
        "Không liên quan",
      ]);
      expect(buttons.every((b) => b.getAttribute("aria-pressed") === "false")).toBe(true);
    }
  });

  it("câu trả lời đổi được về sau và còn sau khi mở lại trang (#200, #201, #202)", async () => {
    const user = userEvent.setup();
    routeApis();
    const first = await openPage();
    await uploadCv(user);

    await user.click(within(decisionGroup("Java")).getByRole("button", { name: "Đã biết, CV chưa ghi" }));
    await user.click(within(decisionGroup("Docker")).getByRole("button", { name: "Không liên quan" }));
    expect(readProfile().skills).toContain("java");
    expect(screen.getByRole("heading", { name: /Nên bổ sung ngay vào CV/ })).toBeTruthy();

    first.unmount();
    await openPage();
    // Lần mở sau: CV không còn, danh sách bổ sung CV và kỹ năng đã xác nhận vẫn còn.
    const addList = screen.getByRole("region", { name: /Nên bổ sung ngay vào CV/ });
    expect(addList.textContent).toContain("Java");
    expect(readProfile().skills).toContain("java");

    await uploadCv(user);
    expect(within(decisionGroup("Docker")).getByRole("button", { name: "Không liên quan" }).getAttribute("aria-pressed")).toBe("true");

    // Đổi ý: Java thành "Chưa biết" thì rời danh sách và rời hồ sơ.
    await user.click(within(decisionGroup("Java")).getByRole("button", { name: "Chưa biết" }));
    expect(screen.queryByRole("region", { name: /Nên bổ sung ngay vào CV/ })).toBeNull();
    expect(readProfile().skills).not.toContain("java");
  });

  it("không chép được danh sách thì không báo đã chép, hiện danh sách để tự chép (#201)", async () => {
    const user = userEvent.setup();
    routeApis();
    await openPage();
    await uploadCv(user);
    await user.click(within(decisionGroup("Java")).getByRole("button", { name: "Đã biết, CV chưa ghi" }));

    Object.defineProperty(navigator, "clipboard", { value: undefined, configurable: true });
    Object.defineProperty(document, "execCommand", { value: () => false, configurable: true, writable: true });
    await user.click(screen.getByRole("button", { name: "Sao chép danh sách" }));

    expect(screen.queryByRole("button", { name: "Đã sao chép" })).toBeNull();
    const box = screen.getByRole("textbox", { name: "Danh sách bổ sung CV" }) as HTMLInputElement;
    expect(box.value).toBe("Java");
    expect(screen.getByText(/Trình duyệt không cho sao chép tự động/)).toBeTruthy();
    Object.defineProperty(document, "execCommand", { value: undefined, configurable: true, writable: true });
  });

  it("tải danh sách bổ sung CV kèm lộ trình học (#201)", async () => {
    const user = userEvent.setup();
    routeApis();
    const createObjectURL = vi.fn((_blob: Blob) => "blob:haido-test");
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL, revokeObjectURL: vi.fn() }));
    await openPage();
    await uploadCv(user);
    await user.click(within(decisionGroup("Java")).getByRole("button", { name: "Đã biết, CV chưa ghi" }));

    await user.click(screen.getByRole("button", { name: "Tải danh sách kèm lộ trình" }));
    expect(createObjectURL).toHaveBeenCalledTimes(1);
    const blob = createObjectURL.mock.calls[0][0];
    const text = await blob.text();
    expect(text).toContain("Nên bổ sung vào CV");
    expect(text).toContain("- Java");
    expect(text).toContain("Lộ trình học");
    expect(text).toContain("Công cụ làm việc");
    expect(text).not.toContain(CV_TEXT);
  });

  it("không giữ văn bản hay tên tệp CV trong trình duyệt (#202)", async () => {
    const user = userEvent.setup();
    routeApis();
    await openPage();
    await uploadCv(user);
    await user.click(within(decisionGroup("Java")).getByRole("button", { name: "Đã biết, CV chưa ghi" }));

    // Đọc toàn bộ bộ nhớ của trang (theo thuộc tính của Storage, không gọi API đọc khóa: cổng AD-23).
    const stored = Object.entries({ ...window.localStorage })
      .map(([key, value]) => `${key}=${String(value)}`)
      .join("\n");
    expect(stored).toContain("haido:cv-gaps");
    expect(stored).not.toContain("Nguyen Van A");
    expect(stored).not.toContain(CV_NAME);
    expect(document.cookie).not.toContain("Nguyen");
  });

  it("FR-14 AD-23: xóa dữ liệu đã lưu thì xóa cả câu trả lời và danh sách bổ sung CV (#209)", async () => {
    const user = userEvent.setup();
    routeApis();
    await openPage();
    await uploadCv(user);
    await user.click(within(decisionGroup("Java")).getByRole("button", { name: "Đã biết, CV chưa ghi" }));

    await user.click(screen.getByRole("button", { name: "Xóa dữ liệu đã lưu" }));
    await user.click(screen.getByRole("button", { name: "Xác nhận xóa" }));
    await waitFor(() => expect(screen.queryByRole("region", { name: /Nên bổ sung ngay vào CV/ })).toBeNull());
    expect(window.localStorage.length).toBe(0);
  });
});
