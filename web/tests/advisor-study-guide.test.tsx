import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";

import { StudyGuide } from "../app/components/advisor/study-guide";
import { ROLE_OPTIONS } from "../lib/labels";

afterEach(cleanup);

it("shows an actionable guide with course links for every specific role", () => {
  for (const { code } of ROLE_OPTIONS.filter(({ code }) => code !== "all" && code !== "other")) {
    const { unmount } = render(<StudyGuide role={code} />);
    const region = screen.getByRole("region", { name: "Kế hoạch học và thực hành" });
    const phases = within(region).getAllByText("Mục tiêu");
    expect(phases.length).toBeGreaterThanOrEqual(3);
    expect(within(region).getAllByText("Bài thực hành")).toHaveLength(phases.length);
    expect(within(region).getAllByText("Tự kiểm tra")).toHaveLength(phases.length);
    const links = within(region).getAllByRole("link", { hidden: true });
    expect(links.length).toBeGreaterThanOrEqual(phases.length);
    expect(links.every((link) => link.getAttribute("href")?.startsWith("https://"))).toBe(true);
    unmount();
  }
});

it("does not invent a guide for the catch-all role", () => {
  render(<StudyGuide role="other" />);
  expect(screen.queryByRole("region")).toBeNull();
});
