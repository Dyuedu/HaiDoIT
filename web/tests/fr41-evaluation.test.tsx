import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import AdvisoryPage from "@/app/co-van/page";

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
