import { describe, expect, it } from "vitest";

import { type MarketOverviewEnvelope } from "@/lib/market-overview";
import { buildMarketOverviewView } from "@/lib/market-overview-view";

import fixtureJson from "./fixtures/market-overview.json";

// #338 — Nhận định hành động ở phần toàn cảnh. Mở rộng takeaways với câu hướng dẫn hành động.

const fixture = fixtureJson as unknown as MarketOverviewEnvelope;

function takeaways(patch?: (env: MarketOverviewEnvelope) => void): string[] {
  const env = structuredClone(fixture);
  patch?.(env);
  return buildMarketOverviewView(env).takeaways;
}

describe("#338 — nhận định hành động ở phần toàn cảnh", () => {
  it("có câu gợi ý vai trò cho người chưa chọn hướng, dựa trên roles_by_entry_share", () => {
    const lines = takeaways();
    const text = lines.join(" ");
    // roles_by_entry_share[0] trong fixture là qa
    expect(text).toMatch(/chưa chọn hướng|bắt đầu/i);
  });

  it("AD-22 #326: câu khuyến khích theo cờ experience_open = true của máy chủ", () => {
    const text = takeaways((env) => {
      env.data.experience_open = true;
    }).join(" ");
    expect(text).toMatch(/không phải rào cản/i);
  });

  it("AD-22 #326: câu lưu ý theo cờ experience_open = false; null thì không có câu nào về kinh nghiệm", () => {
    expect(takeaways((env) => {
      env.data.experience_open = false;
    }).join(" ")).toMatch(/Phần lớn tin yêu cầu kinh nghiệm/);
    const none = takeaways((env) => {
      env.data.experience_open = null;
    }).join(" ");
    expect(none).not.toMatch(/rào cản|yêu cầu kinh nghiệm/);
  });

  it("AD-22 #326: đổi số tin các mốc năm không đổi câu, vì web không tự chia", () => {
    const base = takeaways();
    const moved = takeaways((env) => {
      const y0 = env.data.years.find((y) => y.code === "0")!;
      env.meta.cells[y0.share.cell_id].n = env.meta.cells[env.data.total_cell_id].n;
    });
    expect(moved).toEqual(base);
  });

  it("AD-22 #326: câu Hà Nội / TP.HCM gọi tên theo city_lead của máy chủ", () => {
    const text = takeaways((env) => {
      env.data.city_lead = { more: "ho_chi_minh", less: "ha_noi", roles_leaning_less: ["qa"], roles_leaning_more: ["backend"] };
    }).join(" ");
    expect(text).toContain("TP.HCM có nhiều tin IT hơn Hà Nội, nhưng Hà Nội dẫn ở Kiểm thử (QA)");
    expect(text).toContain("Sinh viên ở miền Nam nên lưu ý Backend — TP.HCM có lợi thế hơn ở những vai trò này.");
  });

  it("AD-22 #326: city_lead null thì không có câu nào về hai thành phố", () => {
    const text = takeaways((env) => {
      env.data.city_lead = null;
    }).join(" ");
    expect(text).not.toMatch(/Hà Nội|TP\.HCM/);
  });

  it("câu nhận định không chứa chữ số (DEC-6)", () => {
    const lines = takeaways();
    for (const line of lines) expect(line).not.toMatch(/\d/);
  });
});
