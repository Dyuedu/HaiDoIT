import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { AppHeader } from "@/app/components/app-header";

const pathname = vi.hoisted(() => ({ value: "/" }));
vi.mock("next/navigation", () => ({
  usePathname: () => pathname.value,
}));

// Khớp bước "Verify web runtime and proxy" của CI: nav có 4 link, /soi-tin là trang hiện tại khi mở nó.
describe("Thanh điều hướng chính", () => {
  it("có đủ 4 mục, gồm Soi tin", () => {
    pathname.value = "/";
    render(<AppHeader />);
    const nav = screen.getByRole("navigation", { name: "Điều hướng chính" });
    const links = within(nav).getAllByRole("link");
    expect(links.map((a) => a.getAttribute("href"))).toEqual(["/", "/insights", "/co-van", "/soi-tin"]);
  });

  it("đánh dấu Soi tin là trang hiện tại khi ở /soi-tin", () => {
    pathname.value = "/soi-tin";
    render(<AppHeader />);
    const nav = screen.getByRole("navigation", { name: "Điều hướng chính" });
    const current = within(nav)
      .getAllByRole("link")
      .filter((a) => a.getAttribute("aria-current") === "page");
    expect(current.map((a) => a.getAttribute("href"))).toEqual(["/soi-tin"]);
  });
});
