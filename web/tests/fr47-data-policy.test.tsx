import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import DataPolicyPage from "@/app/chinh-sach-du-lieu/page";
import { CvAdvisorForm } from "@/app/components/advisor/cv-advisor-form";
import { PasteForm } from "@/app/components/soi-tin/paste-form";

afterEach(() => vi.unstubAllGlobals());

describe("FR-47 #129 và FR-12 #195 — chính sách dữ liệu", () => {
  it("hiện cấu hình nguồn, email, nhóm, ngày cập nhật và quyền riêng tư", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({
      team: "Nhóm thử nghiệm",
      contact_email: "team@example.org",
      updated_on: "2026-12-06",
      sources: ["itnavi", "momo"],
    })));
    render(await DataPolicyPage());
    expect(screen.getByRole("heading", { name: "Chính sách dữ liệu" })).toBeTruthy();
    expect(screen.getByText(/ITnavi, MoMo Careers/)).toBeTruthy();
    expect(screen.getByText(/Nhóm thử nghiệm/)).toBeTruthy();
    expect(screen.getByText("06/12/2026")).toBeTruthy();
    expect(screen.getByRole("link", { name: "team@example.org" }).getAttribute("href")).toBe("mailto:team@example.org");
    expect(screen.getByText(/nghiên cứu sinh viên phi thương mại/)).toBeTruthy();
    expect(screen.getByText(/chỉ công bố số liệu tổng hợp/i)).toBeTruthy();
  });

  it("nối ghi chú CV và tin dán tới cùng một trang chính sách", () => {
    render(<>
      <CvAdvisorForm role="backend" level="entry" haveSkills={[]} skillName={(code) => code}
        advisorData={null} ownedSkills={new Set()} onSuccess={vi.fn()} onSetSkillOwned={vi.fn()} />
      <PasteForm text="" onTextChange={vi.fn()} onSubmit={vi.fn()} reading={false} />
    </>);
    const links = screen.getAllByRole("link", { name: "Chính sách dữ liệu" });
    expect(links).toHaveLength(2);
    for (const link of links) expect(link.getAttribute("href")).toBe("/chinh-sach-du-lieu");
  });
});
