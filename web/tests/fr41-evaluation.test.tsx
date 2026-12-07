import { render, screen } from "@testing-library/react";
import { NextRequest } from "next/server";
import { POST } from "@/app/api/[...path]/route";
import { expect, it, vi } from "vitest";

import AdvisoryPage from "@/app/co-van/page";
import SkillProfilePage from "@/app/ho-so-ky-nang/page";

it("FR-41 FR-42 hiện khảo sát trước khi render số trong Cố vấn", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
  try {
    render(await AdvisoryPage({ searchParams: Promise.resolve({ mode: "eval", role: "backend" }) }));
    expect(screen.getByRole("dialog", { name: "Trước khi bắt đầu" })).toBeTruthy();
    expect(screen.getByText("Chế độ thử nghiệm")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Tạo lộ trình từ CV" })).toBeNull();
    expect((screen.getByRole("button", { name: "Bắt đầu thử nghiệm" }) as HTMLButtonElement).disabled).toBe(true);
  } finally {
    vi.unstubAllGlobals();
  }
});

it("FR-43 giữ phản hồi 204 của phiên hoàn tất qua proxy Next", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
  try {
    const request = new NextRequest("http://localhost/api/v1/eval/sessions/test/complete", {
      method: "POST", body: "{}",
    });
    const response = await POST(request, { params: Promise.resolve({ path: ["v1", "eval", "sessions", "test", "complete"] }) });
    expect(response.status).toBe(204);
    expect(await response.text()).toBe("");
  } finally {
    vi.unstubAllGlobals();
  }
});

it("FR-41 mở cùng chế độ trên Hồ sơ kỹ năng và che số liệu trước khảo sát", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
  try {
    render(await SkillProfilePage({ searchParams: Promise.resolve({ mode: "eval", role: "backend" }) }));
    expect(await screen.findByRole("dialog", { name: "Trước khi bắt đầu" })).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Hồ sơ kỹ năng: Backend" })).toBeNull();
  } finally {
    vi.unstubAllGlobals();
  }
});
