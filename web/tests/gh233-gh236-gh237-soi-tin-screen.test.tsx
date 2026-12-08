import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { SoiTinScreen } from "@/app/components/soi-tin/soi-tin-screen";
import type { PostingCheckEnvelope } from "@/lib/posting";
import { PROFILE_VERSION } from "@/lib/haido-keys";
import { clearAllProfileData, saveProfile } from "@/lib/profile-store";

import checkJuniorHave from "./fixtures/posting-check-backend.junior-have.json";
import checkJunior from "./fixtures/posting-check-backend.junior.json";
import readBackend from "./fixtures/posting-read-backend.json";
import readNotIt from "./fixtures/posting-read-not-it.json";
import readNotPosting from "./fixtures/posting-read-not-posting.json";
import readTooShort from "./fixtures/posting-read-too-short.json";
import { deferred, jsonResponse } from "./helpers/fetch";

// #233 (thanh vai trò và cấp), #236 (tin không phải tin tuyển dụng), #237 (màn Soi tin) của story #124.
// Chạy màn thật với response của API giả (#230); `fetch` được giả để đếm từng lời gọi.

const errorBody = (code: string, message = "lỗi") => ({ error: { code, message, snapshot_date: null } });

interface Routes {
  read?: () => Response | Promise<Response>;
  check?: () => Response | Promise<Response>;
}

function routeFetch(routes: Routes) {
  const mock = vi.fn(async (input: RequestInfo | URL, _init?: RequestInit) => {
    const url = new URL(String(input), "http://localhost");
    if (url.pathname === "/api/v1/posting-reads") return routes.read ? routes.read() : jsonResponse(200, readBackend);
    if (url.pathname === "/api/v1/posting-check") return routes.check ? routes.check() : jsonResponse(200, checkJunior);
    throw new Error(`URL lạ: ${String(input)}`);
  });
  vi.stubGlobal("fetch", mock);
  return mock;
}

const calls = (mock: ReturnType<typeof routeFetch>, path: string) =>
  mock.mock.calls.filter(([input]) => String(input).startsWith(path));

async function paste(text = "Tuyển Backend Java Junior") {
  const user = userEvent.setup();
  render(<SoiTinScreen />);
  fireEvent.change(screen.getByLabelText("Dán nội dung tin tuyển dụng"), { target: { value: text } });
  await user.click(screen.getByRole("button", { name: "Soi tin" }));
  return user;
}

beforeEach(() => clearAllProfileData());
afterEach(() => {
  vi.unstubAllGlobals();
  clearAllProfileData();
});

describe("gh237 form dán", () => {
  it("AC1: có ô dán, bộ đếm, dòng không được lưu và nút Soi tin", () => {
    routeFetch({});
    render(<SoiTinScreen />);
    expect(screen.getByLabelText("Dán nội dung tin tuyển dụng")).toBeTruthy();
    expect(screen.getByText("0 / 20.000 ký tự")).toBeTruthy();
    expect(screen.getByText("Nội dung bạn dán không được lưu.")).toBeTruthy();
    expect((screen.getByRole("button", { name: "Soi tin" }) as HTMLButtonElement).disabled).toBe(true);
  });

  it("AC: vượt 20.000 ký tự thì khóa nút và nêu giới hạn, không gọi API", () => {
    const mock = routeFetch({});
    render(<SoiTinScreen />);
    fireEvent.change(screen.getByLabelText("Dán nội dung tin tuyển dụng"), { target: { value: "a".repeat(20001) } });
    expect(screen.getByText("20.001 / 20.000 ký tự")).toBeTruthy();
    expect((screen.getByRole("button", { name: "Soi tin" }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByText(/giới hạn 20\.000 ký tự/)).toBeTruthy();
    expect(mock).not.toHaveBeenCalled();
  });

  it("AC: đang đọc hiện Đang đọc tin trong vùng aria-live và khóa nút", async () => {
    const gate = deferred<Response>();
    routeFetch({ read: () => gate.promise });
    await paste();
    const status = await screen.findByText("Đang đọc tin…");
    expect(status.closest("[aria-live]")).not.toBeNull();
    expect((screen.getByRole("button", { name: "Soi tin" }) as HTMLButtonElement).disabled).toBe(true);
    gate.resolve(jsonResponse(200, readBackend));
    await screen.findByRole("region", { name: "Kết quả soi tin" });
  });
});

describe("gh233 thanh vai trò và cấp", () => {
  it("AC1: vai trò và cấp đọc từ tin hiện ở đầu kết quả, kèm nhãn quay về ô nếu có", async () => {
    const withLabel = structuredClone(checkJunior) as unknown as PostingCheckEnvelope;
    withLabel.meta.cells[withLabel.data.cell_id].fallback_label = "Mọi cấp bậc của Backend";
    routeFetch({ check: () => jsonResponse(200, withLabel) });
    await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    expect((within(result).getByLabelText("Vai trò") as HTMLSelectElement).value).toBe("backend");
    expect((within(result).getByLabelText("Cấp bậc") as HTMLSelectElement).value).toBe("junior");
    expect(within(result).getByText(/Mọi cấp bậc của Backend/)).toBeTruthy();
  });

  it("AC2: đổi cấp gọi đúng một lần posting-check nữa, không đọc lại tin", async () => {
    const mock = routeFetch({});
    const user = await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    expect(calls(mock, "/api/v1/posting-reads")).toHaveLength(1);
    expect(calls(mock, "/api/v1/posting-check")).toHaveLength(1);
    await user.selectOptions(within(result).getByLabelText("Cấp bậc"), "mid");
    await waitFor(() => expect(calls(mock, "/api/v1/posting-check")).toHaveLength(2));
    await screen.findAllByText(/% tin nhắc/);
    expect(calls(mock, "/api/v1/posting-check")).toHaveLength(2);
    expect(new URL(String(calls(mock, "/api/v1/posting-check")[1][0]), "http://x").searchParams.get("level")).toBe("mid");
    expect(calls(mock, "/api/v1/posting-reads")).toHaveLength(1);
    await user.selectOptions(within(result).getByLabelText("Vai trò"), "frontend");
    await waitFor(() => expect(calls(mock, "/api/v1/posting-check")).toHaveLength(3));
    await screen.findAllByText(/% tin nhắc/);
    expect(calls(mock, "/api/v1/posting-check")).toHaveLength(3);
    expect(calls(mock, "/api/v1/posting-reads")).toHaveLength(1);
  });
});

describe("gh236 tin không phải tin tuyển dụng", () => {
  it.each([
    ["not_posting", readNotPosting],
    ["too_short", readTooShort],
    ["not_it", readNotIt],
  ])("AC %s: nói không tìm thấy tin, không gọi posting-check, không đánh dấu kỹ năng", async (_reason, body) => {
    const mock = routeFetch({ read: () => jsonResponse(200, body) });
    await paste();
    expect(await screen.findByText("Không tìm thấy tin tuyển dụng")).toBeTruthy();
    expect(calls(mock, "/api/v1/posting-check")).toHaveLength(0);
    expect(screen.queryByText("✓ Có")).toBeNull();
    expect(screen.queryByText("✗ Thiếu")).toBeNull();
    expect(screen.queryByRole("region", { name: "Kết quả soi tin" })).toBeNull();
  });

  it("AC: dán tin mới thay kết quả cũ", async () => {
    let n = 0;
    routeFetch({ read: () => jsonResponse(200, n++ === 0 ? readBackend : readNotPosting) });
    const user = await paste();
    await screen.findByRole("region", { name: "Kết quả soi tin" });
    await user.click(screen.getByRole("button", { name: "Soi tin" }));
    expect(await screen.findByText("Không tìm thấy tin tuyển dụng")).toBeTruthy();
    expect(screen.queryByRole("region", { name: "Kết quả soi tin" })).toBeNull();
  });
});

describe("gh237 kết quả", () => {
  it("FR-14 AC2 có hồ sơ: mức khớp, đếm theo nhóm, Có/Thiếu, tỷ lệ, Nên đưa lên đầu CV, hai mục đang hoàn thiện, chân trang", async () => {
    saveProfile({ v: PROFILE_VERSION, role: "backend", level: "junior", skills: ["java", "sql"] });
    const mock = routeFetch({ check: () => jsonResponse(200, checkJuniorHave) });
    await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    expect(new URL(String(calls(mock, "/api/v1/posting-check")[0][0]), "http://x").searchParams.get("have")).toBe("java,sql");
    expect(within(result).getByText(/Mức khớp/)).toBeTruthy();
    for (const name of ["Cốt lõi", "Phổ biến", "Riêng công ty"]) {
      expect(within(result).getAllByText(name).length).toBeGreaterThan(0);
    }
    expect(within(result).getAllByText("✓ Có").length).toBeGreaterThan(0);
    expect(within(result).getAllByText("✗ Thiếu").length).toBeGreaterThan(0);
    expect(within(result).getAllByText(/% tin nhắc/).length).toBeGreaterThan(0);
    expect(within(result).getByRole("heading", { name: "Nên đưa lên đầu CV" })).toBeTruthy();
    expect(within(result).getByRole("heading", { name: "So với thị trường" })).toBeTruthy();
    expect(within(result).getByRole("heading", { name: "Dấu hiệu cần kiểm" })).toBeTruthy();
    expect(within(result).getAllByText(/đang hoàn thiện/)).toHaveLength(2);
    const footer = within(result).getByText("Số tin").closest("footer")!;
    expect((footer).textContent).toContain("03/11/2026");
    expect((footer).textContent).toContain("ITviec");
    expect(within(footer).getByText("Số tin").nextElementSibling?.textContent).toMatch(/^\d[\d.]*$/);
    expect((footer).textContent).toContain("Đây là so sánh với thị trường, không phải lời khuyên nộp hay không nộp.");
  });

  it("FR-14 AC3 không hồ sơ: nhóm và tỷ lệ nhưng không mức khớp, không Có/Thiếu; ba lối đi; Chỉ xem so sánh mở hai mục", async () => {
    routeFetch({});
    const user = await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    expect(within(result).getAllByText("Cốt lõi").length).toBeGreaterThan(0);
    expect(within(result).getAllByText(/% tin nhắc/).length).toBeGreaterThan(0);
    expect(within(result).queryByText(/Mức khớp/)).toBeNull();
    expect(within(result).queryByText("✓ Có")).toBeNull();
    expect(within(result).queryByText("✗ Thiếu")).toBeNull();
    expect((within(result).getByRole("link", { name: "Đánh dấu kỹ năng" })).getAttribute("href")).toBe("/ho-so-ky-nang");
    expect((within(result).getByRole("link", { name: "Tải CV" })).getAttribute("href")).toBe("/co-van");
    expect(within(result).queryByText(/đang hoàn thiện/)).toBeNull();
    await user.click(within(result).getByRole("button", { name: "Chỉ xem so sánh" }));
    expect(within(result).getByRole("heading", { name: "So với thị trường" })).toBeTruthy();
    expect(within(result).getByRole("heading", { name: "Dấu hiệu cần kiểm" })).toBeTruthy();
    expect(within(result).getAllByText(/đang hoàn thiện/)).toHaveLength(2);
    expect(within(result).queryByRole("link", { name: "Đánh dấu kỹ năng" })).toBeNull();
  });

  it("AC4: không có câu khuyên nộp hay không nộp trong bất kỳ chữ nào của màn", async () => {
    saveProfile({ v: PROFILE_VERSION, role: "backend", level: "junior", skills: ["java"] });
    routeFetch({ check: () => jsonResponse(200, checkJuniorHave) });
    await paste();
    await screen.findByRole("region", { name: "Kết quả soi tin" });
    const text = document.body.textContent ?? "";
    for (const advice of ["nên nộp", "đừng nộp", "hãy nộp", "không nên nộp"]) {
      expect(text.toLowerCase()).not.toContain(advice);
    }
  });

  it("not_enough_data: nói chưa đủ tin để chia nhóm nhưng vẫn liệt kê kỹ năng", async () => {
    const body = structuredClone(checkJunior) as unknown as PostingCheckEnvelope;
    body.data.match.status = "not_enough_data";
    body.data.match.groups = [];
    body.data.match.level = null;
    body.data.match.skills = body.data.match.skills.map((s) => ({
      ...s,
      group: null,
      rate: { ...s.rate, value: null, display: "null_data" as const },
    }));
    routeFetch({ check: () => jsonResponse(200, body) });
    await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    expect(within(result).getByText(/chưa đủ tin/)).toBeTruthy();
    expect(within(result).getByText("Java")).toBeTruthy();
    expect(within(result).queryByText("Cốt lõi")).toBeNull();
  });
});

describe("gh237 lỗi", () => {
  it("413 text_too_long: nêu giới hạn, không có Thử lại", async () => {
    routeFetch({ read: () => jsonResponse(413, errorBody("text_too_long")) });
    await paste();
    expect((await screen.findByRole("alert")).textContent).toContain("20.000");
    expect(screen.queryByRole("button", { name: "Thử lại" })).toBeNull();
  });

  it("503 read_unavailable: lỗi tạm thời, Thử lại gọi đọc lại và ra kết quả", async () => {
    let n = 0;
    const mock = routeFetch({
      read: () => (n++ === 0 ? jsonResponse(503, errorBody("read_unavailable")) : jsonResponse(200, readBackend)),
    });
    const user = await paste();
    expect((await screen.findByRole("alert")).textContent).toContain("tạm thời");
    await user.click(screen.getByRole("button", { name: "Thử lại" }));
    await screen.findByRole("region", { name: "Kết quả soi tin" });
    expect(calls(mock, "/api/v1/posting-reads")).toHaveLength(2);
  });

  it("503 check_unavailable: Thử lại chỉ gọi lại posting-check", async () => {
    let n = 0;
    const mock = routeFetch({
      check: () => (n++ === 0 ? jsonResponse(503, errorBody("check_unavailable")) : jsonResponse(200, checkJunior)),
    });
    const user = await paste();
    expect((await screen.findByRole("alert")).textContent).toContain("tạm thời");
    await user.click(screen.getByRole("button", { name: "Thử lại" }));
    await screen.findAllByText(/% tin nhắc/);
    expect(calls(mock, "/api/v1/posting-reads")).toHaveLength(1);
    expect(calls(mock, "/api/v1/posting-check")).toHaveLength(2);
  });

  it("429 rate_limited ở bước đọc: dặn đợi, Thử lại gọi đọc lại", async () => {
    let n = 0;
    const mock = routeFetch({
      read: () => (n++ === 0 ? jsonResponse(429, errorBody("rate_limited")) : jsonResponse(200, readBackend)),
    });
    const user = await paste();
    expect((await screen.findByRole("alert")).textContent).toContain("đợi");
    await user.click(screen.getByRole("button", { name: "Thử lại" }));
    await screen.findByRole("region", { name: "Kết quả soi tin" });
    expect(calls(mock, "/api/v1/posting-reads")).toHaveLength(2);
  });

  it("429 rate_limited ở bước kiểm: Thử lại chỉ gọi lại posting-check", async () => {
    let n = 0;
    const mock = routeFetch({
      check: () => (n++ === 0 ? jsonResponse(429, errorBody("rate_limited")) : jsonResponse(200, checkJunior)),
    });
    const user = await paste();
    expect((await screen.findByRole("alert")).textContent).toContain("đợi");
    await user.click(screen.getByRole("button", { name: "Thử lại" }));
    await screen.findAllByText(/% tin nhắc/);
    expect(calls(mock, "/api/v1/posting-reads")).toHaveLength(1);
    expect(calls(mock, "/api/v1/posting-check")).toHaveLength(2);
  });

  it("404 unknown_cell: chưa có số, ghi ngày cập nhật, không có Thử lại, vẫn đổi được cấp", async () => {
    routeFetch({
      check: () => jsonResponse(404, { error: { code: "unknown_cell", message: "x", snapshot_date: "2026-11-03" } }),
    });
    await paste();
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("chưa có số");
    expect(alert.textContent).toContain("Cập nhật: 03/11/2026");
    expect(screen.queryByRole("button", { name: "Thử lại" })).toBeNull();
    expect(screen.getByLabelText("Cấp bậc")).toBeTruthy();
  });

  it("lỗi mạng ở bước đọc: lỗi chung, Thử lại gọi đọc lại", async () => {
    let n = 0;
    const mock = vi.fn(async (input: RequestInfo | URL) => {
      if (String(input).startsWith("/api/v1/posting-reads") && n++ === 0) throw new TypeError("network");
      return String(input).startsWith("/api/v1/posting-reads") ? jsonResponse(200, readBackend) : jsonResponse(200, checkJunior);
    });
    vi.stubGlobal("fetch", mock);
    const user = await paste();
    expect(await screen.findByRole("alert")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Thử lại" }));
    await screen.findByRole("region", { name: "Kết quả soi tin" });
    expect(calls(mock as unknown as ReturnType<typeof routeFetch>, "/api/v1/posting-reads")).toHaveLength(2);
  });
});

describe("gh237 chạy đua và trợ năng", () => {
  it("đổi cấp hai lần liên tiếp, check cũ về sau check mới: chỉ hiện kết quả mới", async () => {
    const older = deferred<Response>();
    const newer = deferred<Response>();
    let n = 0;
    const mock = routeFetch({
      check: () => {
        n += 1;
        if (n === 1) return jsonResponse(200, checkJunior);
        return n === 2 ? older.promise : newer.promise;
      },
    });
    const user = await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    await screen.findAllByText(/% tin nhắc/);
    await user.selectOptions(within(result).getByLabelText("Cấp bậc"), "mid");
    await user.selectOptions(within(result).getByLabelText("Cấp bậc"), "senior");
    await waitFor(() => expect(calls(mock, "/api/v1/posting-check")).toHaveLength(3));
    const newerBody = structuredClone(checkJunior) as unknown as PostingCheckEnvelope;
    newerBody.data.match.skills = newerBody.data.match.skills.map((s) => ({ ...s, skill: { ...s.skill, name_vi: `Mới ${s.skill.name_vi}` } }));
    const olderBody = structuredClone(checkJunior) as unknown as PostingCheckEnvelope;
    olderBody.data.match.skills = olderBody.data.match.skills.map((s) => ({ ...s, skill: { ...s.skill, name_vi: `Cũ ${s.skill.name_vi}` } }));
    newer.resolve(jsonResponse(200, newerBody));
    await screen.findAllByText(/^Mới /);
    older.resolve(jsonResponse(200, olderBody));
    await older.promise;
    await new Promise((done) => setTimeout(done, 0));
    expect(screen.queryAllByText(/^Cũ /)).toHaveLength(0);
    expect(screen.getAllByText(/^Mới /).length).toBeGreaterThan(0);
    expect((within(result).getByLabelText("Cấp bậc") as HTMLSelectElement).value).toBe("senior");
  });

  it("dán chữ mới khi đang đọc: lần đọc đang chạy vẫn xong với chữ cũ, chữ mới giữ nguyên và gửi ở lần soi sau", async () => {
    const gate = deferred<Response>();
    let n = 0;
    const mock = routeFetch({ read: () => (n++ === 0 ? gate.promise : jsonResponse(200, readBackend)) });
    const user = await paste("Tin thứ nhất");
    await screen.findByText("Đang đọc tin…");
    const box = screen.getByLabelText("Dán nội dung tin tuyển dụng") as HTMLTextAreaElement;
    fireEvent.change(box, { target: { value: "Tin thứ hai" } });
    expect((screen.getByRole("button", { name: "Soi tin" }) as HTMLButtonElement).disabled).toBe(true);
    gate.resolve(jsonResponse(200, readBackend));
    await screen.findByRole("region", { name: "Kết quả soi tin" });
    expect(box.value).toBe("Tin thứ hai");
    expect(calls(mock, "/api/v1/posting-reads")).toHaveLength(1);
    expect(JSON.parse(String(mock.mock.calls[0][1]?.body))).toEqual({ text: "Tin thứ nhất" });
    await user.click(screen.getByRole("button", { name: "Soi tin" }));
    await waitFor(() => expect(calls(mock, "/api/v1/posting-reads")).toHaveLength(2));
    expect(JSON.parse(String(calls(mock, "/api/v1/posting-reads")[1][1]?.body))).toEqual({ text: "Tin thứ hai" });
  });

  it("có kết quả thì một vùng role=status nói một câu ngắn; ban đầu và khi đang đọc thì trống", async () => {
    const gate = deferred<Response>();
    routeFetch({ read: () => gate.promise });
    await paste();
    const status = screen.getByRole("status");
    expect(status.textContent).toBe("");
    gate.resolve(jsonResponse(200, readBackend));
    await screen.findByRole("region", { name: "Kết quả soi tin" });
    await screen.findAllByText(/% tin nhắc/);
    expect(screen.getByRole("status").textContent).toBe("Đã có kết quả soi tin.");
    expect(screen.getByRole("region", { name: "Kết quả soi tin" }).closest("[aria-live]")).toBeNull();
  });

  it("tin bị từ chối cũng được nói qua vùng role=status", async () => {
    routeFetch({ read: () => jsonResponse(200, readNotPosting) });
    await paste();
    await screen.findByText("Không tìm thấy tin tuyển dụng");
    expect(screen.getByRole("status").textContent).toContain("Không tìm thấy tin tuyển dụng");
  });

  it("cấp tiêu đề liền mạch: h1 (trang) rồi h2, không có h3 lẻ", async () => {
    saveProfile({ v: PROFILE_VERSION, role: "backend", level: "junior", skills: ["java"] });
    routeFetch({ check: () => jsonResponse(200, checkJuniorHave) });
    await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    await screen.findAllByText(/% tin nhắc/);
    expect(within(result).queryAllByRole("heading", { level: 3 })).toHaveLength(0);
    expect(within(result).getAllByRole("heading", { level: 2 }).length).toBeGreaterThan(2);
  });

  it("tiêu đề khối từ chối là h2", async () => {
    routeFetch({ read: () => jsonResponse(200, readNotPosting) });
    await paste();
    expect((await screen.findByRole("heading", { name: "Không tìm thấy tin tuyển dụng" })).tagName).toBe("H2");
  });
});
