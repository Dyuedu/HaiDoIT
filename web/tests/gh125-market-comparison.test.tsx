import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MarketComparison } from "@/app/components/soi-tin/market-comparison";
import { isPostingCheckEnvelope, type PostingCheckEnvelope } from "@/lib/posting";
import { VERDICT_NOTE, buildMarketComparison } from "@/lib/market-comparison-view";

import internMarket from "./fixtures/posting-check-backend.intern-market.json";
import junior from "./fixtures/posting-check-backend.junior.json";
import juniorMarket from "./fixtures/posting-check-backend.junior-market.json";
import dataEngineer from "./fixtures/posting-check-data_engineer.entry-have.json";

// #125 (US-D2) so với tin tương tự: #240 số năm và số kỹ năng, #241 lương, #242 câu "không phải kết luận", #243 test.
// Fixture là response của API giả (tests/api/test_ad17_web_fixtures.py giữ chúng khớp). Web chỉ in: mọi số, trạng thái và X/30 do máy chủ đưa (AD-22).

const env = (body: unknown) => body as unknown as PostingCheckEnvelope;
const rowOf = (name: RegExp) => screen.getByRole("row", { name });

describe("FR-30 #125 so với tin tương tự", () => {
  it("fixture mới của API giả qua bộ kiểm của web", () => {
    for (const body of [internMarket, juniorMarket, junior, dataEngineer]) expect(isPostingCheckEnvelope(body)).toBe(true);
  });

  it("AC1: từ 30 tin, số năm và số kỹ năng in phân vị máy chủ đưa, kèm khoảng tin cậy khi có", () => {
    render(<MarketComparison envelope={env(internMarket)} />);
    expect(within(rowOf(/Số năm kinh nghiệm/)).getByText("Phân vị 59")).toBeTruthy();
    expect(within(rowOf(/Số kỹ năng/)).getByText("Phân vị 71")).toBeTruthy();
    render(<MarketComparison envelope={env(juniorMarket)} />);
    const view = buildMarketComparison(env(juniorMarket));
    expect(view.rows.find((r) => r.key === "skill_count")).toMatchObject({ value: "Phân vị 72", detail: "khoảng tin cậy 56–86" });
  });

  it("AC2: dưới 30 tin, so sánh ghi chưa đủ dữ liệu (X/30) với X của meta", () => {
    render(<MarketComparison envelope={env(juniorMarket)} />);
    expect(within(rowOf(/Số năm kinh nghiệm/)).getByText("chưa đủ dữ liệu (24/30)")).toBeTruthy();
    const de = buildMarketComparison(env(dataEngineer));
    expect(de.rows.find((r) => r.key === "skill_count")?.value).toBe("chưa đủ dữ liệu (22/30)");
  });

  it("AC3: lương so với khoảng giữa khi đủ mẫu; không thì chưa đủ dữ liệu (X/30 tin ghi lương)", () => {
    const shown = buildMarketComparison(env(internMarket)).rows.find((r) => r.key === "salary");
    expect(shown?.value).toBe("25.000.000–37.500.000 đ/tháng");
    expect(shown?.detail).toBe("so ở mức 31.250.000 đ/tháng; cao hơn khoảng giữa 12.000.000–18.000.000 đ/tháng; trung vị 15.000.000 đ/tháng; 35 tin ghi lương; quy đổi theo 25.000 đ/USD");
    render(<MarketComparison envelope={env(juniorMarket)} />);
    const row = rowOf(/Lương/);
    expect(within(row).getByText("chưa đủ dữ liệu (9/30 tin ghi lương)")).toBeTruthy();
    expect(within(row).getByText("10.000.000–18.000.000 đ/tháng")).toBeTruthy();
  });

  it("AC4: tin không ghi lương là sự thật trung tính, không phải cảnh báo", () => {
    const { container } = render(<MarketComparison envelope={env(junior)} />);
    const row = rowOf(/Lương/);
    expect(within(row).getByText("Tin này không ghi lương")).toBeTruthy();
    expect(row.getAttribute("data-tone")).toBe("neutral");
    expect(container.querySelector('[role="alert"]')).toBeNull();
    expect(row.textContent ?? "").not.toMatch(/cảnh báo|dấu hiệu/i);
  });

  it("AC5: câu không phải kết luận hiện mỗi khi có so sánh; mục chưa sẵn sàng thì không có so sánh nào", () => {
    for (const body of [internMarket, juniorMarket, junior, dataEngineer]) {
      const { unmount } = render(<MarketComparison envelope={env(body)} />);
      expect(screen.getByText(VERDICT_NOTE)).toBeTruthy();
      unmount();
    }
    expect(VERDICT_NOTE).toBe("Đây là so sánh để bạn tự kiểm, không phải kết luận về tin.");
    const notReady = structuredClone(junior) as unknown as PostingCheckEnvelope;
    notReady.data.market = { status: "not_ready", cell_id: null, years: null, skill_count: null, salary: null, note: null };
    render(<MarketComparison envelope={notReady} />);
    expect(screen.queryByText(VERDICT_NOTE)).toBeNull();
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.getByText(/đang hoàn thiện/)).toBeTruthy();
  });

  it("DEC-6 và FR-47: câu ngoài ô dữ liệu không có chữ số, không có từ cấm", () => {
    for (const body of [internMarket, juniorMarket, junior, dataEngineer]) {
      const view = buildMarketComparison(env(body));
      for (const sentence of [view.explain, view.verdictNote, view.payNote, view.pendingText]) {
        if (sentence) expect(sentence).not.toMatch(/\d/);
      }
      const all = JSON.stringify(view).toLowerCase();
      for (const banned of ["lừa đảo", "tin giả", "tin ma"]) expect(all).not.toContain(banned);
    }
  });
});
