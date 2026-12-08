import { render, screen, within, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { SoiTinScreen } from "@/app/components/soi-tin/soi-tin-screen";
import { PROFILE_VERSION } from "@/lib/haido-keys";
import { clearAllProfileData, saveProfile } from "@/lib/profile-store";

import checkFullHave from "./fixtures/posting-check-backend.junior-full-have.json";
import checkFull from "./fixtures/posting-check-backend.junior-full.json";
import readBackend from "./fixtures/posting-read-backend.json";
import { jsonResponse } from "./helpers/fetch";

// #124 AC4: không hồ sơ thì vẫn chọn "Chỉ xem so sánh" để thấy so với thị trường (#125) và dấu hiệu cần kiểm (#126) thật,
// không còn mục "đang hoàn thiện". Có hồ sơ thì hai mục hiện ngay dưới phần khớp.

function routeFetch(hasProfile = false) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      const url = new URL(String(input), "http://localhost");
      if (url.pathname === "/api/v1/posting-reads") return jsonResponse(200, readBackend);
      if (url.pathname === "/api/v1/posting-check") return jsonResponse(200, hasProfile ? checkFullHave : checkFull);
      throw new Error(`URL lạ: ${String(input)}`);
    }),
  );
}

async function paste() {
  const user = userEvent.setup();
  render(<SoiTinScreen />);
  fireEvent.change(screen.getByLabelText("Dán nội dung tin tuyển dụng"), { target: { value: "Tuyển Backend Java Junior" } });
  await user.click(screen.getByRole("button", { name: "Soi tin" }));
  return user;
}

function expectBothSections(result: HTMLElement) {
  expect(within(result).getByRole("heading", { name: "So với tin tương tự" })).toBeTruthy();
  expect(within(result).getByText("Đây là so sánh để bạn tự kiểm, không phải kết luận về tin.")).toBeTruthy();
  expect(within(result).getByRole("heading", { name: "Dấu hiệu cần tự kiểm" })).toBeTruthy();
  expect(within(result).getAllByText(/Tự kiểm lại/i).length).toBeGreaterThan(0);
  expect(within(result).queryByText(/đang hoàn thiện/)).toBeNull();
}

beforeEach(() => clearAllProfileData());
afterEach(() => {
  vi.unstubAllGlobals();
  clearAllProfileData();
});

describe("FR-30 FR-31 #124 AC4 so sánh và dấu hiệu trên màn Soi tin", () => {
  it("AC4 không hồ sơ: Chỉ xem so sánh mở so với thị trường và dấu hiệu cần kiểm thật", async () => {
    routeFetch();
    const user = await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    expect(within(result).queryByRole("heading", { name: "So với tin tương tự" })).toBeNull();
    await user.click(within(result).getByRole("button", { name: "Chỉ xem so sánh" }));
    expectBothSections(result);
  });

  it("AC4 có hồ sơ: hai mục hiện ngay, không cần bấm", async () => {
    saveProfile({ v: PROFILE_VERSION, role: "backend", level: "junior", skills: ["java"] });
    routeFetch(true);
    await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    await screen.findByRole("heading", { name: "So với tin tương tự" });
    expectBothSections(result);
  });
});
