import { describe, expect, it } from "vitest";

import type { CityDetailEnvelope } from "@/lib/city-detail";
import { buildCityDetailView, NOT_MEASURED_TEXT, WORK_MODEL_CAVEAT } from "@/lib/city-detail-view";
import { formatPercent } from "@/lib/city-shares-view";

import danang from "./fixtures/city-detail-da_nang.entry.json";
import hanoi from "./fixtures/city-detail-ha_noi.entry.json";
import haiphong from "./fixtures/city-detail-hai_phong.entry.json";

// #182, #183 — view-model của màn chi tiết thành phố (story #116). Không tính số nào (AD-22): chỉ định dạng giá trị của API.

const env = (fixture: unknown): CityDetailEnvelope => structuredClone(fixture) as CityDetailEnvelope;

describe("fr34 city-detail-view — vai trò, entry, kiểu làm việc", () => {
  it("AC1 FR-34: dòng vai trò giữ nguyên thứ tự của API, tỷ trọng định dạng bằng formatPercent, n lấy ở ô vai trò", () => {
    const view = buildCityDetailView(env(hanoi));
    expect(view.roles.map((r) => r.role)).toEqual(["backend", "frontend", "ai_ml", "qa"]);
    expect(view.roles[0].percent).toBe(formatPercent(0.4745762711864407));
    expect(view.roles[0].nText).toBe("140");
    expect(view.roles[3].nText).toBe("20");
  });

  it("AC1 FR-34: tỷ lệ entry-level định dạng một lần, n là số tin của ô mọi cấp", () => {
    const view = buildCityDetailView(env(hanoi));
    expect(view.entry.text).toBe(`${formatPercent(0.5673076923076923)} tin là Intern, Fresher, Junior`);
    expect(view.entry.nText).toBe("520");
  });

  it("AC1 FR-34: tỷ lệ entry-level null_data ghi chưa đủ dữ liệu, không có phần trăm", () => {
    const body = env(hanoi);
    body.data.entry_share.share = {
      value: null,
      kind: "level_share",
      display: "null_data",
      cell_id: body.data.entry_share.entry_cell_id,
    };
    const view = buildCityDetailView(body);
    expect(view.entry.shown).toBe(false);
    expect(view.entry.text).toBe("Chưa đủ dữ liệu về tỷ lệ tin Intern, Fresher, Junior");
  });

  it("AC1 FR-34: kiểu làm việc đủ mẫu có bốn dòng remote, hybrid, onsite, không ghi, đúng giá trị API", () => {
    const view = buildCityDetailView(env(hanoi));
    expect(view.workModel.measured).toBe(true);
    expect(view.workModel.rows.map((r) => r.key)).toEqual(["remote", "hybrid", "onsite", "unstated"]);
    expect(view.workModel.rows.map((r) => r.text)).toEqual(
      [0.13559322033898305, 0.2711864406779661, 0.3728813559322034, 0.22033898305084745].map(formatPercent),
    );
    expect(view.workModel.rows.every((r) => r.shown)).toBe(true);
  });

  it("AC2 FR-34: tin không ghi kiểu làm việc là dòng 'Không ghi' riêng, không cộng vào onsite", () => {
    const view = buildCityDetailView(env(hanoi));
    const onsite = view.workModel.rows.find((r) => r.key === "onsite")!;
    const unstated = view.workModel.rows.find((r) => r.key === "unstated")!;
    expect(unstated.label).toBe("Không ghi");
    expect(onsite.value).toBe(0.3728813559322034);
    expect(unstated.value).toBe(0.22033898305084745);
    expect(view.workModel.caveat).toBe(WORK_MODEL_CAVEAT);
    expect(view.workModel.mostlyUnstated).toBeNull();
  });

  it("AC2 FR-34: dưới ngưỡng, ba kiểu ghi 'chưa đủ dữ liệu (X/30 ...)' với X ở n_by_measure, 'Không ghi' vẫn hiện", () => {
    const view = buildCityDetailView(env(danang));
    const [remote, hybrid, onsite, unstated] = view.workModel.rows;
    for (const row of [remote, hybrid, onsite]) {
      expect(row.shown).toBe(false);
      expect(row.text).toBe("chưa đủ dữ liệu (18/30 tin có ghi kiểu làm việc)");
    }
    expect(unstated.shown).toBe(true);
    expect(unstated.text).toBe(formatPercent(0.775));
    expect(view.workModel.mostlyUnstated).toBe("Phần lớn tin ở đây không ghi kiểu làm việc.");
    expect(view.workModel.caveat).toBe(WORK_MODEL_CAVEAT);
  });

  it("AC2 FR-34: snapshot chưa đo kiểu làm việc chỉ có câu 'Chưa đo', không có dòng số", () => {
    const view = buildCityDetailView(env(haiphong));
    expect(view.workModel.measured).toBe(false);
    expect(view.workModel.rows).toEqual([]);
    expect(view.workModel.notMeasured).toBe(NOT_MEASURED_TEXT);
  });
});

describe("fr34 city-detail-view — mẫu nhỏ, hồ sơ, nguồn", () => {
  it("AC3 FR-33: vai trò low_sample_shown mờ, nhãn đúng câu của bản đồ với n của ô vai trò", () => {
    const view = buildCityDetailView(env(hanoi));
    const qa = view.roles.find((r) => r.role === "qa")!;
    expect(qa.lowSample).toBe(true);
    expect(qa.lowSampleNote).toBe("Mới có 20 tin, chưa đủ 30 để so sánh chắc chắn");
    expect(view.roles.filter((r) => r.lowSample).map((r) => r.role)).toEqual(["qa"]);
    expect(view.roles[0].lowSampleNote).toBeNull();
  });

  it("AC3 FR-33: mờ theo share.display của API, không tự so n với ngưỡng", () => {
    const body = env(hanoi);
    body.data.roles[0].share.display = "low_sample_shown";
    const view = buildCityDetailView(body);
    expect(view.roles[0].lowSample).toBe(true);
    expect(view.roles[0].lowSampleNote).toBe("Mới có 140 tin, chưa đủ 30 để so sánh chắc chắn");
  });

  it("AC4 FR-18: mỗi dòng vai trò trỏ hồ sơ kỹ năng #111 của vai trò đó, kèm cấp bậc đang lọc", () => {
    const view = buildCityDetailView(env(hanoi));
    expect(view.roles[0].href).toBe("/ho-so-ky-nang?role=backend&level=entry");
    expect(view.roles[2].href).toBe("/ho-so-ky-nang?role=ai_ml&level=entry");
    const all = env(hanoi);
    all.data.level = "all";
    expect(buildCityDetailView(all).roles[0].href).toBe("/ho-so-ky-nang?role=backend&level=all");
  });

  it("AC1 FR-34: chú thích snapshot có ngày, nguồn và bộ lọc của envelope", () => {
    const view = buildCityDetailView(env(hanoi));
    expect(view.caption.snapshotDate).toBe("03/11/2026");
    expect(view.caption.sources).toContain("itviec");
    expect(view.caption.filters).toBe("Mọi vai trò, mới vào nghề, mọi số năm kinh nghiệm");
    expect(view.heading).toBe("Chi tiết Hà Nội");
  });
});
