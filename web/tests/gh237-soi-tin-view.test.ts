import { describe, expect, it } from "vitest";

import type { PostingCheckEnvelope, PostingReadResponse } from "@/lib/posting";
import {
  MAX_TEXT_CHARS,
  buildCheckView,
  buildReadRefusal,
  errorView,
  textCounter,
} from "@/lib/posting-view";

import checkJuniorHave from "./fixtures/posting-check-backend.junior-have.json";
import checkJunior from "./fixtures/posting-check-backend.junior.json";
import checkNotEnough from "./fixtures/posting-check-data_engineer.entry-have.json";
import readBackend from "./fixtures/posting-read-backend.json";
import readNotIt from "./fixtures/posting-read-not-it.json";
import readNotPosting from "./fixtures/posting-read-not-posting.json";
import readTooShort from "./fixtures/posting-read-too-short.json";

// #233, #236, #237: hàm thuần của màn "Soi tin". Mọi số (phần trăm, đếm, tỷ lệ) là giá trị của API, chỉ định dạng (AD-22).
const have = checkJuniorHave as unknown as PostingCheckEnvelope;
const noProfile = checkJunior as unknown as PostingCheckEnvelope;
const notEnough = checkNotEnough as unknown as PostingCheckEnvelope;
const read = (body: unknown) => (body as PostingReadResponse).data;

describe("gh237 bộ đếm ký tự", () => {
  it("trần là 20.000 và số đếm viết kiểu Việt Nam", () => {
    expect(MAX_TEXT_CHARS).toBe(20000);
    expect(textCounter(1240).text).toBe("1.240 / 20.000 ký tự");
    expect(textCounter(1240).over).toBe(false);
  });

  it("vượt trần thì over và có câu nêu giới hạn", () => {
    const counter = textCounter(20001);
    expect(counter.over).toBe(true);
    expect(counter.limitNote).toContain("20.000");
    expect(textCounter(20000).over).toBe(false);
  });
});

describe("gh236 tin dán không phải tin tuyển dụng", () => {
  it("mỗi lý do có một câu riêng và đều nói không tìm thấy tin", () => {
    const texts = [readNotPosting, readTooShort, readNotIt].map((body) => buildReadRefusal(read(body)));
    for (const refusal of texts) {
      expect(refusal).not.toBeNull();
      expect(refusal!.title).toContain("Không tìm thấy tin tuyển dụng");
    }
    expect(new Set(texts.map((t) => t!.text)).size).toBe(3);
  });

  it("tin thật thì không có lời từ chối", () => {
    expect(buildReadRefusal(read(readBackend))).toBeNull();
  });
});

describe("gh233 gh237 bản nhìn của kết quả khớp", () => {
  it("có hồ sơ: mức khớp, đếm theo nhóm có/tổng, từng kỹ năng Có hoặc Thiếu kèm tỷ lệ", () => {
    const view = buildCheckView(have);
    expect(view.hasProfile).toBe(true);
    expect(view.level).toBe(`${have.data.match.level!.percent}%`);
    expect(view.groups.map((g) => g.label)).toEqual(["Cốt lõi", "Phổ biến", "Riêng công ty"]);
    expect(view.groups[0].countText).toMatch(/^\d+\/\d+$/);
    const core = view.sections.find((s) => s.group === "core")!;
    expect(core.skills[0]).toMatchObject({ name: "Java", mark: "✓ Có", rateText: "65,6% tin nhắc" });
    const marks = view.sections.flatMap((s) => s.skills.map((k) => k.mark));
    expect(marks).toContain("✗ Thiếu");
    expect(view.cvFirst.length).toBe(have.data.match.cv_first.length);
  });

  it("gh235 danh sách Nên đưa lên đầu CV: tên kỹ năng theo thứ tự cv_first của API, chỉ kỹ năng đã có", () => {
    const view = buildCheckView(have);
    const names = view.sections.flatMap((s) => s.skills);
    const owned = names.filter((k) => k.mark === "✓ Có").map((k) => k.name);
    expect(view.cvFirst.length).toBeGreaterThan(0);
    expect(view.cvFirst.length).toBe(have.data.match.cv_first.length);
    expect(view.cvFirst.every((name) => owned.includes(name))).toBe(true);
    expect(view.cvFirst[0]).toBe("Java");
    expect(buildCheckView(noProfile).cvFirst).toEqual([]);
  });

  it("không hồ sơ: có nhóm và tỷ lệ, không mức khớp, không dấu Có/Thiếu, không đếm có/tổng", () => {
    const view = buildCheckView(noProfile);
    expect(view.hasProfile).toBe(false);
    expect(view.level).toBeNull();
    expect(view.sections.flatMap((s) => s.skills.map((k) => k.mark))).toEqual(
      view.sections.flatMap((s) => s.skills.map(() => null)),
    );
    expect(view.sections[0].skills[0].rateText).toContain("tin nhắc");
    expect(view.groups.every((g) => !g.countText.includes("/"))).toBe(true);
    expect(view.cvFirst).toEqual([]);
  });

  it("not_enough_data: nói chưa đủ tin để chia nhóm, vẫn liệt kê kỹ năng không chia nhóm", () => {
    const view = buildCheckView(notEnough);
    expect(view.notice).toContain("chưa đủ tin");
    expect(view.groups).toEqual([]);
    expect(view.sections).toHaveLength(1);
    expect(view.sections[0].skills.length).toBe(notEnough.data.match.skills.length);
  });

  it("no_skills: nói tin không nêu kỹ năng nào đã biết", () => {
    const body = structuredClone(noProfile);
    body.data.match = { ...body.data.match, status: "no_skills", skills: [], groups: [], level: null, cv_first: [] };
    const view = buildCheckView(body);
    expect(view.notice).toContain("không nêu kỹ năng nào");
    expect(view.sections).toEqual([]);
  });

  it("market và warnings not_ready là hai mục đang hoàn thiện, không có số", () => {
    const view = buildCheckView(have);
    expect(view.pending.map((p) => p.title)).toEqual(["So với thị trường", "Dấu hiệu cần kiểm"]);
    for (const p of view.pending) expect(p.text).toContain("đang hoàn thiện");
  });

  it("chân trang: số tin của ô, ngày snapshot, nguồn tách riêng; nhãn quay về ô khi có", () => {
    const view = buildCheckView(have);
    expect(view.footer.nText).toBe(String(have.meta.cells[have.data.cell_id].n));
    expect(view.footer.snapshotDate).toBe("03/11/2026");
    expect(view.footer.sources).toContain("ITviec");
    expect(view.footer.disclaimer).toBe(
      "Đây là so sánh với thị trường, không phải lời khuyên nộp hay không nộp.",
    );
    expect(view.fallbackLabel).toBeNull();
    const withLabel = structuredClone(have);
    withLabel.meta.cells[withLabel.data.cell_id].fallback_label = "Mọi cấp bậc của Backend";
    expect(buildCheckView(withLabel).fallbackLabel).toBe("Mọi cấp bậc của Backend");
  });
});

describe("gh237 bản nhìn của lỗi", () => {
  const err = (code: string, retryable = true) => ({ kind: "error" as const, code, message: "", snapshotDate: null, retryable });

  it("413 text_too_long: nêu giới hạn, không có Thử lại", () => {
    const view = errorView(err("text_too_long", false));
    expect(view.text).toContain("20.000");
    expect(view.retry).toBe(false);
  });

  it("503 và 429: lỗi tạm thời có Thử lại; 429 dặn đợi", () => {
    for (const code of ["read_unavailable", "check_unavailable"]) {
      const view = errorView(err(code));
      expect(view.retry).toBe(true);
      expect(view.text).toContain("tạm thời");
    }
    expect(errorView(err("rate_limited")).text).toContain("đợi");
  });

  it("404 unknown_cell: chưa có số cho vai trò và cấp này, đổi được nên không cần Thử lại", () => {
    const view = errorView(err("unknown_cell", false));
    expect(view.text).toContain("chưa có số");
    expect(view.retry).toBe(false);
  });

  it("400 invalid_query: thử lại không bao giờ ra khác nên không có Thử lại; retry theo error.retryable", () => {
    expect(errorView(err("invalid_query", false)).retry).toBe(false);
    expect(errorView(err("zzz", false)).retry).toBe(false);
    expect(errorView(err("rate_limited", false)).retry).toBe(false);
    expect(errorView(err("read_unavailable", false)).retry).toBe(false);
  });

  it("unreadable và mã lạ: lỗi chung có Thử lại", () => {
    expect(errorView({ kind: "unreadable" }).retry).toBe(true);
    expect(errorView(err("zzz")).retry).toBe(true);
  });
});
