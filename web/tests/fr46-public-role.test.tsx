import { render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import PublicRolePage from "@/app/vai-tro/[role]/page";

import { jsonResponse } from "./helpers/fetch";
import { SKILLS, SKILL_RATES } from "./helpers/skill-profile";
import type { SkillRatesEnvelope } from "@/lib/skill-rates";

afterEach(() => vi.unstubAllGlobals());

function source(count: number, fallback = false) {
  const env = structuredClone(SKILL_RATES["backend|entry"]) as unknown as SkillRatesEnvelope;
  env.meta.cells[env.data.cell_id].n = count;
  env.meta.cells[env.data.cell_id].n_by_measure.skill_count = count;
  if (fallback) {
    env.meta.cells[env.data.cell_id].fallback_label = "Dùng một ô rộng hơn.";
  }
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => String(input).includes("skill-rates")
    ? jsonResponse(200, env)
    : jsonResponse(200, SKILLS)));
  return env;
}

async function openPage() {
  return render(await PublicRolePage({ params: Promise.resolve({ role: "backend" }) }));
}

it("FR-46 có HTML tỷ trọng, nguồn và ngày với đúng 30 tin", async () => {
  source(30);
  await openPage();
  const rows = within(screen.getByRole("table")).getAllByRole("row");
  expect(rows.length).toBeGreaterThanOrEqual(4);
  expect(within(rows[1]).getByText("65,4%")).toBeTruthy();
  expect(screen.getByText(/Tính trên 30 tin/)).toBeTruthy();
  expect(screen.getByRole("link", { name: "Xem hồ sơ kỹ năng" }).getAttribute("href"))
    .toBe("/ho-so-ky-nang?role=backend&level=entry");
});

it.each([[29, false], [300, true]])("FR-46 không dùng tỷ trọng khi mẫu=%s và quay về=%s", async (count, fallback) => {
  source(count, fallback);
  await openPage();
  expect(screen.getByText(/chưa đủ dữ liệu/i)).toBeTruthy();
  expect(screen.queryByRole("table")).toBeNull();
  expect(screen.queryByText("65,4%")).toBeNull();
});

it("FR-46 #257 dùng snapshot mới ở cùng URL", async () => {
  const doc = source(40);
  const previous = await openPage();
  expect(within(screen.getByRole("table")).getByText("65,4%")).toBeTruthy();
  previous.unmount();
  doc.meta.snapshot_date = "2026-12-07";
  doc.data.rows[0].rate.value = 0.7;
  await openPage();
  expect(screen.getByText("07/12/2026")).toBeTruthy();
  expect(within(screen.getByRole("table")).getByText("70,0%")).toBeTruthy();
});
