import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MarketComparison } from "@/app/components/soi-tin/market-comparison";
import { buildMarketComparison, PAY_NOTE } from "@/lib/market-comparison-view";
import { buildWarningView } from "@/lib/posting-signals";
import { isPostingCheckEnvelope, type PostingCheckEnvelope, type PostingReadData } from "@/lib/posting";

import internMarket from "./fixtures/posting-check-backend.intern-market.json";
import readBackendJson from "./fixtures/posting-read-backend.json";
import readyFull from "./fixtures/posting-check-ready-full.json";
import junior from "./fixtures/posting-check-backend.junior.json";
import juniorMarket from "./fixtures/posting-check-backend.junior-market.json";

// #191 (DEC-10 #136) lương ở màn Soi tin (#125): trung vị, số tin ghi lương X, ghi chú "lương đăng tuyển, không phải lương thực nhận".
// Web chỉ in số của API (AD-22): trung vị là `market.salary.median`, X là `meta.cells[cell].n_by_measure.salary`, không trung bình.

const env = (body: unknown) => body as unknown as PostingCheckEnvelope;
const dots = (n: number) => n.toLocaleString("vi-VN");
const SOI_TIN_PAY_NOTE =
  "Lương đăng tuyển (VND mỗi tháng) từ các nguồn có công bố, không phải lương thực nhận. Khoảng giữa chưa gồm tin ghi lương bằng USD.";

type Salary = Extract<PostingCheckEnvelope["data"]["market"], { status: "ready" }>["salary"];
/** Bản sao của fixture `internMarket` (đã so sánh) với lương của tin và giá trị so sánh do "API" đưa. */
function withSalary(converted: { min_vnd_month: number | null; max_vnd_month: number | null }, compared: number): PostingCheckEnvelope {
  const body = structuredClone(internMarket) as unknown as PostingCheckEnvelope;
  if (body.data.market.status !== "ready") throw new Error("fixture phải ready");
  const salary = body.data.market.salary as Salary;
  salary.converted = { ...converted, fx: null };
  salary.compared_vnd_month = compared;
  return body;
}
const salaryDetail = (body: PostingCheckEnvelope) => buildMarketComparison(body).rows.find((r) => r.key === "salary");

describe("gh191 Soi tin: lương theo DEC-10", () => {
  it("fixture có median và qua bộ kiểm", () => {
    for (const body of [internMarket, juniorMarket, junior]) expect(isPostingCheckEnvelope(body)).toBe(true);
    expect((internMarket.data.market.salary as { median?: unknown }).median).toBeTruthy();
  });

  it("đủ mẫu: in trung vị và số tin ghi lương của API, không có trung bình", () => {
    const body = env(internMarket);
    const row = buildMarketComparison(body).rows.find((r) => r.key === "salary");
    const market = body.data.market;
    if (market.status !== "ready") throw new Error("fixture phải ready");
    const median = market.salary.median?.value as number;
    const n = body.meta.cells[market.cell_id].n_by_measure.salary;
    expect(row?.detail).toContain(`trung vị ${dots(median)} đ/tháng`);
    expect(row?.detail).toContain(`${dots(n)} tin ghi lương`);
    expect(JSON.stringify(buildMarketComparison(body)).toLowerCase()).not.toMatch(/trung bình/);
  });

  it("chưa đủ mẫu: in X/30 tin ghi lương, không có trung vị", () => {
    const row = buildMarketComparison(env(juniorMarket)).rows.find((r) => r.key === "salary");
    expect(row?.value).toBe("chưa đủ dữ liệu (9/30 tin ghi lương)");
    expect(row?.detail ?? "").not.toContain("trung vị");
  });

  it("ghi chú lương đăng tuyển (không phải lương thực nhận) luôn có khi có so sánh, và là phần tử data-pay-note", () => {
    for (const body of [internMarket, juniorMarket, junior]) {
      expect(buildMarketComparison(env(body)).payNote).toBe(SOI_TIN_PAY_NOTE);
      expect(PAY_NOTE).toBe(SOI_TIN_PAY_NOTE);
      const { container, unmount } = render(<MarketComparison envelope={env(body)} />);
      const note = container.querySelector("[data-pay-note]");
      expect(note?.textContent).toBe(SOI_TIN_PAY_NOTE);
      expect(note?.textContent).toMatch(/không phải lương thực nhận/);
      expect(note?.textContent).toMatch(/VND mỗi tháng/);
      unmount();
    }
  });

  it("khoảng: in giá trị so sánh của API (trung điểm) khi khác mức tin ghi, đúng như fixture", () => {
    const body = env(internMarket);
    const market = body.data.market;
    if (market.status !== "ready") throw new Error("fixture phải ready");
    const compared = market.salary.compared_vnd_month as number;
    expect(compared).toBeGreaterThan(0);
    expect(salaryDetail(body)?.detail).toContain(`so ở mức ${dots(compared)} đ/tháng`);
  });

  it("Tới X: tin ghi 40 triệu, API so ở 36 triệu thì dòng in cả hai, không đổi số tin ghi", () => {
    const row = salaryDetail(withSalary({ min_vnd_month: null, max_vnd_month: 40_000_000 }, 36_000_000));
    expect(row?.value).toBe("đến 40.000.000 đ/tháng");
    expect(row?.detail).toContain("so ở mức 36.000.000 đ/tháng");
  });

  it("cận dưới 0 in là đến X, không in 0–X", () => {
    const row = salaryDetail(withSalary({ min_vnd_month: 0, max_vnd_month: 40_000_000 }, 36_000_000));
    expect(row?.value).toBe("đến 40.000.000 đ/tháng");
    expect(row?.value).not.toMatch(/0–/);
  });

  it("Từ A và một số duy nhất: giá trị so sánh trùng mức tin ghi thì không in lại", () => {
    expect(salaryDetail(withSalary({ min_vnd_month: 21_000_000, max_vnd_month: null }, 21_000_000))?.detail).not.toContain("so ở mức");
    expect(salaryDetail(withSalary({ min_vnd_month: 12_000_000, max_vnd_month: 12_000_000 }, 12_000_000))?.detail).not.toContain("so ở mức");
  });

  it("không có số tin ghi lương của ô thì bỏ mệnh đề, không in 0 tin", () => {
    const body = withSalary({ min_vnd_month: 10_000_000, max_vnd_month: 18_000_000 }, 14_000_000);
    const market = body.data.market;
    if (market.status !== "ready") throw new Error("fixture phải ready");
    delete (body.meta.cells[market.cell_id].n_by_measure as { salary?: number }).salary;
    const detail = salaryDetail(body)?.detail ?? "";
    expect(detail).not.toContain("tin ghi lương");
    expect(detail).toContain("so ở mức");
  });

  it("compared_vnd_month phải khớp trạng thái ở bộ kiểm", () => {
    const base = () => structuredClone(internMarket) as unknown as PostingCheckEnvelope;
    for (const bad of [null, 0, -1, 1.5, "14000000"]) {
      const b = base();
      if (b.data.market.status === "ready") (b.data.market.salary as { compared_vnd_month: unknown }).compared_vnd_month = bad;
      expect(isPostingCheckEnvelope(b)).toBe(false);
    }
    const hidden = structuredClone(juniorMarket) as unknown as PostingCheckEnvelope;
    if (hidden.data.market.status === "ready") (hidden.data.market.salary as { compared_vnd_month: unknown }).compared_vnd_month = 14_000_000;
    expect(isPostingCheckEnvelope(hidden)).toBe(false); // not_enough_data thì null
    const stated = structuredClone(junior) as unknown as PostingCheckEnvelope;
    if (stated.data.market.status === "ready") {
      expect((stated.data.market.salary as { compared_vnd_month: unknown }).compared_vnd_month).toBeNull();
      (stated.data.market.salary as { compared_vnd_month: unknown }).compared_vnd_month = 1;
    }
    expect(isPostingCheckEnvelope(stated)).toBe(false);
  });

  it("D3: trần tin ghi và mức dùng để so là hai dòng riêng, không gọi mức so là lương trần", () => {
    const check = (readyFull as unknown as PostingCheckEnvelope).data;
    const read = (readBackendJson as unknown as { data: PostingReadData }).data;
    const v = buildWarningView(check, read);
    const d3 = v?.signs.find((x) => x.code === "d3_high_req_low_pay");
    const labels = d3?.cells.map((c) => c.label) ?? [];
    expect(labels).toEqual(["Số kỹ năng tin yêu cầu", "P75 số kỹ năng của vai trò", "Lương cao nhất tin ghi", "Mức lương dùng để so", "P25 lương của vai trò"]);
    expect(d3?.cells.find((c) => c.label === "Lương cao nhất tin ghi")?.value).toContain("9.000.000");
    expect(d3?.cells.find((c) => c.label === "Mức lương dùng để so")?.value).toContain("8.500.000");
    expect(labels.join("|")).not.toMatch(/trần/);
  });

  it("chưa sẵn sàng thì không có ghi chú lương", () => {
    const notReady = structuredClone(junior) as unknown as PostingCheckEnvelope;
    notReady.data.market = { status: "not_ready", cell_id: null, years: null, skill_count: null, salary: null, note: null };
    expect(buildMarketComparison(notReady).payNote).toBeNull();
    const { container } = render(<MarketComparison envelope={notReady} />);
    expect(container.querySelector("[data-pay-note]")).toBeNull();
  });

  it("dòng lương vẫn trung tính và có đủ số tin ghi lương ở trạng thái chưa đủ", () => {
    render(<MarketComparison envelope={env(juniorMarket)} />);
    expect(within(screen.getByRole("row", { name: /Lương/ })).getByText("chưa đủ dữ liệu (9/30 tin ghi lương)")).toBeTruthy();
  });

  it("envelope có median sai hợp đồng thì không đọc được", () => {
    const bad = structuredClone(internMarket) as unknown as PostingCheckEnvelope;
    if (bad.data.market.status === "ready") (bad.data.market.salary as { median: unknown }).median = null;
    expect(isPostingCheckEnvelope(bad)).toBe(false);
  });
});
