import { render, screen, within } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { WarningChecklist } from "@/app/components/soi-tin/warning-checklist";
import type { PostingCheckData, PostingCheckEnvelope, PostingReadData } from "@/lib/posting";
import {
  CHECK_YOURSELF,
  NO_MATCH_TEXT,
  SALARY_NOTE_TEXT,
  SIGNS_DISCLAIMER,
  buildWarningView,
  type WarningView,
} from "@/lib/posting-signals";

import checkNotReady from "./fixtures/posting-check-backend.junior-have.json";
import readyFull from "./fixtures/posting-check-ready-full.json";
import readySparse from "./fixtures/posting-check-ready-sparse.json";
import readBackendJson from "./fixtures/posting-read-backend.json";
import readCloudJson from "./fixtures/posting-read-cloud.json";
import readFeeJson from "./fixtures/posting-read-fee.json";

// FR-31, FR-32, AD-22, DEC-6 — dấu hiệu cần kiểm của tin dán (#126; #244, #245, #246, #247). Máy chủ đã quyết mọi trạng thái
// (`haido_api/posting_warnings.py`, test ở `tests/api/test_fr31_gh126_posting_warnings.py`); ở đây kiểm màn chỉ đặt câu và in số.

/** Ba cụm FR-31 cấm. Chỉ nằm ở test: cổng FR-25/31/47 quét mã sản phẩm và không cho cụm này xuất hiện ở đó. */
const BANNED_PHRASES: readonly string[] = ["lừa đảo", "tin giả", "tin ma"];

function findBannedPhrases(text: string): string[] {
  const folded = text.normalize("NFC").toLocaleLowerCase("vi");
  return BANNED_PHRASES.filter((p) => folded.includes(p));
}

const full = (readyFull as unknown as PostingCheckEnvelope).data;
const sparse = (readySparse as unknown as PostingCheckEnvelope).data;
const notReady = (checkNotReady as unknown as PostingCheckEnvelope).data;
const readBackend = (readBackendJson as unknown as { data: PostingReadData }).data;
const readFee = (readFeeJson as unknown as { data: PostingReadData }).data;
const readCloud = (readCloudJson as unknown as { data: PostingReadData }).data;
// `full` có cả phí, Zalo/Telegram và tin khớp: bước một tương ứng là tin có phí cộng phần `collected` của tin Cloud.
const readFullFee: PostingReadData = { ...readFee, collected: readCloud.collected };

function view(check: PostingCheckData, read: PostingReadData): WarningView {
  const v = buildWarningView(check, read);
  if (v === null) throw new Error("view null");
  return v;
}

/** Mọi câu của bản nhìn (không gồm ô dữ liệu và trích dẫn nguyên văn). */
function sentences(v: WarningView): string[] {
  return [
    ...v.checklist.flatMap((c) => [c.fact, c.check]),
    ...v.signs.flatMap((s) => [s.title, s.action]),
    ...(v.others?.items.map((u) => u.text) ?? []), // #388: `unrated` thành dòng gộp `others`
    v.others?.text ?? "",
    v.present?.text ?? "",
    v.collected.text,
    v.noSignsText ?? "",
    v.salaryNote ?? "",
    v.disclaimer,
  ].filter((s) => s !== "");
}

describe("FR-31 #244 AC1: bốn chi tiết thường có", () => {
  it("đủ bốn mục theo thứ tự của máy chủ, mỗi mục Có, Không có hoặc Chưa rõ", () => {
    const v = view(full, readFullFee);
    expect(v.checklist.map((c) => c.code)).toEqual(["company_named", "salary_stated", "duties_described", "title_matches_level"]);
    expect(v.checklist.map((c) => c.markText)).toEqual(["Không có", "Có", "Có", "Có"]);
    const unknownTitle = structuredClone(sparse);
    unknownTitle.warnings.checklist[3].present = null;
    expect(view(unknownTitle, readBackend).checklist[3].markText).toBe("Chưa rõ");
  });

  it("chức danh khớp hay khác cấp bậc: màn chỉ in nhãn, không tự so", () => {
    const mismatch = structuredClone(sparse);
    mismatch.warnings.checklist[3].present = false;
    const read = { ...readBackend, title_level: "senior" };
    const fact = view(mismatch, read).checklist[3].fact;
    expect(fact).toContain("Senior");
    expect(fact).toContain("Junior");
  });
});

describe("FR-31 #244, #245 AC5: sự kiện kèm Tự kiểm lại, không cụm cấm, câu không có chữ số", () => {
  it("mỗi mục checklist nêu sự kiện và Tự kiểm lại", () => {
    for (const c of view(full, readFullFee).checklist) {
      expect(c.fact.length).toBeGreaterThan(0);
      expect(c.check).toBe(CHECK_YOURSELF);
    }
    expect(CHECK_YOURSELF).toBe("Tự kiểm lại.");
  });

  it("không câu nào chứa lừa đảo, tin giả, tin ma; câu (không phải ô dữ liệu) không có chữ số (DEC-6)", () => {
    for (const [check, read] of [
      [full, readFullFee],
      [sparse, readBackend],
    ] as const) {
      const v = view(check, read);
      const all = sentences(v);
      expect(findBannedPhrases(all.join("\n"))).toEqual([]);
      for (const s of all) expect(s).not.toMatch(/\d/);
      const { container } = render(<WarningChecklist check={check} read={read} />);
      expect(findBannedPhrases(container.textContent ?? "")).toEqual([]);
      container.remove();
    }
  });

  it("bộ quét bắt được cả ba cụm cấm, kể cả viết hoa", () => {
    expect(findBannedPhrases("Tin này là LỪA ĐẢO")).toEqual(["lừa đảo"]);
    expect(findBannedPhrases("tin giả, tin ma")).toEqual(["tin giả", "tin ma"]);
  });
});

describe("FR-31 #245 AC2: phí và kênh chat cá nhân là dấu hiệu, kèm trích dẫn nguyên văn", () => {
  it("D5 trích contact_quotes của kênh cá nhân, D6 trích fee_mentions", () => {
    const v = view(full, readFullFee);
    const d5 = v.signs.find((s) => s.code === "d5_unusual_contact");
    const d6 = v.signs.find((s) => s.code === "d6_fee_first");
    expect(d5?.quotes).toEqual(["Liên hệ Zalo để nhận việc ngay", "nhắn Telegram để giữ chỗ"]);
    expect(d5?.cells).toEqual([{ label: "Kênh tìm thấy", value: "Zalo, Telegram" }]);
    expect(d6?.quotes).toEqual(["đặt cọc 500.000đ phí hồ sơ để giữ chỗ"]);
    expect(d6?.action).toContain("Tự kiểm lại");
  });

  it("màn hiện trích dẫn trong thẻ dấu hiệu", () => {
    render(<WarningChecklist check={full} read={readFullFee} />);
    const card = screen.getByRole("article", { name: /phí hoặc đặt cọc/ });
    expect(within(card).getByText(/đặt cọc 500\.000đ/)).toBeTruthy();
    expect(screen.getByText(SIGNS_DISCLAIMER)).toBeTruthy();
  });

  it("dấu hiệu không kích hoạt không hiện thẻ; không đánh giá được có dòng riêng", () => {
    const v = view(sparse, readBackend);
    expect(v.signs.map((s) => s.code)).toEqual(["d2_specific_heavy"]);
    // Đợt 2026-12-08 (#388): dấu hiệu không kích hoạt và không đánh giá được gộp vào một dòng mở ra được, mỗi cái một câu riêng;
    // D4 `not_in_data` nay cũng nằm trong dòng gộp (vẫn có câu trung tính ở mục tin đã thu thập).
    const unrated = v.others?.items.filter((u) => u.status === "not_evaluable").map((u) => u.code);
    expect(unrated).toEqual(["d3_high_req_low_pay", "d4_reposted"]);
    expect(v.salaryNote).toBe(SALARY_NOTE_TEXT);
  });
});

describe("FR-32 #246 AC3, AC4: tin đã thu thập", () => {
  it("khớp: trang đăng, ngày thấy đầu, số lần đăng lại, link tin gốc", () => {
    const v = view(full, readFullFee);
    expect(v.collected.kind).toBe("match");
    if (v.collected.kind !== "match") return;
    expect(v.collected.cells).toEqual([
      { label: "Trang đăng", value: "ITviec" },
      { label: "Thấy lần đầu", value: "14/09/2026" },
      { label: "Số lần đăng lại", value: "3" },
      { label: "Số snapshot có tin", value: "41" },
    ]);
    expect(v.collected.url).toBe("https://example.com/jobs/devops-engineer-beta-cloud");
    render(<WarningChecklist check={full} read={readFullFee} />);
    expect(screen.getByRole("link", { name: /tin gốc/ }).getAttribute("href")).toBe(v.collected.url);
  });

  it("không khớp: đúng câu trung tính, không nói gì về tin", () => {
    const v = view(sparse, readBackend);
    expect(v.collected).toEqual({ kind: "none", text: NO_MATCH_TEXT });
    expect(NO_MATCH_TEXT).toBe("Chưa thấy tin này trong dữ liệu đã thu thập — điều này không nói gì về tin.");
    render(<WarningChecklist check={sparse} read={readBackend} />);
    expect(screen.getByText(NO_MATCH_TEXT)).toBeTruthy();
  });
});

describe("FR-31 #247 AC6: cùng tin dán hai lần, cùng một danh sách", () => {
  it("bản nhìn và HTML giống hệt nhau qua hai lần dựng từ hai bản sao", () => {
    const a = buildWarningView(structuredClone(full), structuredClone(readFullFee));
    const b = buildWarningView(structuredClone(full), structuredClone(readFullFee));
    expect(a).toEqual(b);
    const html1 = renderToStaticMarkup(<WarningChecklist check={full} read={readFullFee} />);
    const html2 = renderToStaticMarkup(<WarningChecklist check={structuredClone(full)} read={structuredClone(readFullFee)} />);
    expect(html1).toBe(html2);
  });
});

describe("not_ready", () => {
  it("không dựng bản nhìn và component không vẽ gì", () => {
    expect(buildWarningView(notReady, readBackend)).toBeNull();
    const { container } = render(<WarningChecklist check={notReady} read={readBackend} />);
    expect(container.textContent).toBe("");
  });
});
