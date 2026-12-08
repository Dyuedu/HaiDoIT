import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ResultSummary } from "@/app/components/soi-tin/result-summary";
import { SoiTinScreen } from "@/app/components/soi-tin/soi-tin-screen";
import { WarningChecklist } from "@/app/components/soi-tin/warning-checklist";
import { PROFILE_VERSION } from "@/lib/haido-keys";
import type { PostingCheckEnvelope, PostingReadData } from "@/lib/posting";
import { buildWarningView } from "@/lib/posting-signals";
import { buildSummaryView } from "@/lib/posting-summary-view";
import { buildCheckView } from "@/lib/posting-view";
import { clearAllProfileData, saveProfile } from "@/lib/profile-store";

import checkFullHaveJson from "./fixtures/posting-check-backend.junior-full-have.json";
import checkFullJson from "./fixtures/posting-check-backend.junior-full.json";
import checkJuniorJson from "./fixtures/posting-check-backend.junior.json";
import readyFullJson from "./fixtures/posting-check-ready-full.json";
import readySparseJson from "./fixtures/posting-check-ready-sparse.json";
import readBackendJson from "./fixtures/posting-read-backend.json";
import readCloudJson from "./fixtures/posting-read-cloud.json";
import readFeeJson from "./fixtures/posting-read-fee.json";
import { jsonResponse } from "./helpers/fetch";

// #387, #388, #389 (story #124) — màn kết quả Soi tin: kỹ năng còn thiếu thành việc tiếp theo, dấu hiệu đã tìm thấy đứng đầu, tóm tắt ở
// đầu. Máy chủ quyết thứ tự và mọi phán đoán (`data.next_steps`, `data.summary`; test ở tests/api/test_gh387_gh389_posting_summary.py).
// Ở đây kiểm web chỉ in: không sắp lại, không tự so phân vị, câu không có chữ số ngoài ô dữ liệu (DEC-6), không cụm cấm.

const BANNED_PHRASES: readonly string[] = ["lừa đảo", "tin giả", "tin ma"];
const ADVICE: readonly string[] = ["nên nộp", "đừng nộp", "hãy nộp", "không nên nộp", "nên ứng tuyển"];

const fullHave = checkFullHaveJson as unknown as PostingCheckEnvelope;
const full = checkFullJson as unknown as PostingCheckEnvelope;
const junior = checkJuniorJson as unknown as PostingCheckEnvelope;
const readyFull = (readyFullJson as unknown as PostingCheckEnvelope).data;
const readySparse = (readySparseJson as unknown as PostingCheckEnvelope).data;
const readBackend = (readBackendJson as unknown as { data: PostingReadData }).data;
const readFullFee: PostingReadData = {
  ...(readFeeJson as unknown as { data: PostingReadData }).data,
  collected: (readCloudJson as unknown as { data: PostingReadData }).data.collected,
};

function routeFetch(check: PostingCheckEnvelope) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      const url = new URL(String(input), "http://localhost");
      if (url.pathname === "/api/v1/posting-reads") return jsonResponse(200, readBackendJson);
      if (url.pathname === "/api/v1/posting-check") return jsonResponse(200, check);
      throw new Error(`URL lạ: ${String(input)}`);
    }),
  );
}

async function paste() {
  const user = userEvent.setup();
  render(<SoiTinScreen />);
  fireEvent.change(screen.getByLabelText("Dán nội dung tin tuyển dụng"), { target: { value: "Tuyển Backend Java Junior" } });
  await user.click(screen.getByRole("button", { name: "Soi tin" }));
  return user;
}

beforeEach(() => clearAllProfileData());
afterEach(() => {
  vi.unstubAllGlobals();
  clearAllProfileData();
});

describe("#387 kỹ năng còn thiếu thành việc tiếp theo", () => {
  it("AC1 AC4: kỹ năng thiếu theo đúng thứ tự next_steps của máy chủ, web không sắp lại", () => {
    expect(fullHave.data.next_steps).toEqual(["spring_boot", "git", "docker", "mysql", "kafka", "linux"]);
    const view = buildCheckView(fullHave);
    expect(view.nextSteps.map((s) => s.code)).toEqual(fullHave.data.next_steps);
    expect(view.nextSteps.map((s) => s.groupLabel)).toEqual(["Cốt lõi", "Cốt lõi", "Phổ biến", "Phổ biến", "Riêng công ty", "Riêng công ty"]);
    const reversed = structuredClone(fullHave);
    reversed.data.next_steps = [...(fullHave.data.next_steps ?? [])].reverse();
    expect(buildCheckView(reversed).nextSteps.map((s) => s.code)).toEqual(reversed.data.next_steps);
  });

  it("AC2: mỗi kỹ năng thiếu dẫn tới lộ trình học của vai trò và cấp của tin", async () => {
    const step = buildCheckView(fullHave).nextSteps[0];
    expect(step.href).toBe("/co-van?role=backend&level=junior&skill=spring_boot");
    saveProfile({ v: PROFILE_VERSION, role: "backend", level: "junior", skills: ["java", "sql"] });
    routeFetch(fullHave);
    await paste();
    const section = await screen.findByRole("region", { name: "Kỹ năng còn thiếu" });
    const links = within(section).getAllByRole("link");
    expect(links).toHaveLength(6);
    expect(links[0].getAttribute("href")).toBe("/co-van?role=backend&level=junior&skill=spring_boot");
    expect(links.at(-1)?.getAttribute("href")).toBe("/co-van?role=backend&level=junior&skill=linux");
  });

  it("AC3: không có kỹ năng đã lưu thì không có mục kỹ năng còn thiếu", async () => {
    expect(buildCheckView(junior).nextSteps).toEqual([]);
    routeFetch(full);
    const user = await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    await user.click(within(result).getByRole("button", { name: "Chỉ xem so sánh" }));
    expect(within(result).queryByRole("region", { name: "Kỹ năng còn thiếu" })).toBeNull();
  });
});

describe("#388 chỉ dấu hiệu đã tìm thấy đứng đầu", () => {
  it("AC1: dấu hiệu đã kích hoạt đứng đầu, kèm trích dẫn", () => {
    render(<WarningChecklist check={readyFull} read={readFullFee} />);
    const headings = screen.getAllByRole("heading", { level: 2 }).map((h) => h.textContent);
    expect(headings[0]).toBe("Dấu hiệu cần tự kiểm");
    const card = screen.getByRole("article", { name: /phí hoặc đặt cọc/ });
    expect(within(card).getByText(/đặt cọc 500\.000đ/)).toBeTruthy();
    const checklist = screen.getByRole("region", { name: "Chi tiết thường có" });
    expect(card.compareDocumentPosition(checklist) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("AC2: chi tiết có gộp một dòng, chi tiết thiếu vẫn liệt kê", () => {
    const view = buildWarningView(readyFull, readFullFee)!;
    expect(view.missing.map((c) => c.code)).toEqual(["company_named"]);
    expect(view.present?.items.map((c) => c.code)).toEqual(["salary_stated", "duties_described", "title_matches_level"]);
    render(<WarningChecklist check={readyFull} read={readFullFee} />);
    const checklist = screen.getByRole("region", { name: "Chi tiết thường có" });
    expect(within(checklist).getByText("Tin không nêu tên công ty.")).toBeTruthy();
    const summaries = checklist.querySelectorAll("details > summary");
    expect(summaries).toHaveLength(1);
    expect(summaries[0].textContent).toBe(view.present?.text);
    expect(view.present?.text).toContain("lương");
  });

  it("AC3: dấu hiệu không kích hoạt hoặc không đánh giá được gộp một dòng mở ra được", () => {
    const view = buildWarningView(readySparse, readBackend)!;
    expect(view.signs.map((s) => s.code)).toEqual(["d2_specific_heavy"]);
    expect(view.others?.items.map((s) => s.code)).toEqual([
      "d1_wide_skills",
      "d3_high_req_low_pay",
      "d4_reposted",
      "d5_unusual_contact",
      "d6_fee_first",
      "d7_no_company",
    ]);
    expect(view.others?.items.find((s) => s.code === "d4_reposted")?.status).toBe("not_evaluable");
    render(<WarningChecklist check={readySparse} read={readBackend} />);
    const signs = screen.getByRole("region", { name: "Dấu hiệu cần tự kiểm" });
    const details = signs.querySelector("details")!;
    expect(details.open).toBe(false);
    expect(details.querySelector("summary")?.textContent).toBe(view.others?.text);
    fireEvent.click(details.querySelector("summary")!);
    expect(details.open).toBe(true);
  });

  it("AC4: không cụm cấm, câu không có chữ số, cùng tin cùng bản nhìn", () => {
    for (const [check, read] of [
      [readyFull, readFullFee],
      [readySparse, readBackend],
    ] as const) {
      const v = buildWarningView(check, read)!;
      const sentences = [v.present?.text ?? "", v.others?.text ?? "", ...(v.others?.items.map((o) => o.text) ?? [])].filter(Boolean);
      for (const s of sentences) expect(s).not.toMatch(/\d/);
      const html = renderToStaticMarkup(<WarningChecklist check={check} read={read} />).toLocaleLowerCase("vi");
      for (const p of BANNED_PHRASES) expect(html).not.toContain(p);
      expect(buildWarningView(structuredClone(check), structuredClone(read))).toEqual(v);
      expect(renderToStaticMarkup(<WarningChecklist check={structuredClone(check)} read={structuredClone(read)} />)).toBe(
        renderToStaticMarkup(<WarningChecklist check={check} read={read} />),
      );
    }
  });
});

describe("#389 tóm tắt ở đầu kết quả", () => {
  it("AC1: tóm tắt nêu cốt lõi có trên tổng, mức đòi hỏi, vị trí lương và số dấu hiệu", () => {
    const view = buildSummaryView(fullHave)!;
    expect(view.rows.map((r) => [r.key, r.value])).toEqual([
      ["skills", "2/4"],
      ["demand", "Tương đương tin tương tự"],
      ["pay", "Chưa đủ dữ liệu để so"],
      ["signs", "1"],
    ]);
    expect(buildSummaryView(full)!.rows[0].value).toBe("Chưa có hồ sơ kỹ năng");
  });

  it("AC1: tóm tắt là khối đầu tiên của kết quả", async () => {
    saveProfile({ v: PROFILE_VERSION, role: "backend", level: "junior", skills: ["java", "sql"] });
    routeFetch(fullHave);
    await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    await screen.findByRole("heading", { name: "Tóm tắt" });
    const headings = within(result).getAllByRole("heading", { level: 2 });
    expect(headings[0].textContent).toBe("Tóm tắt");
    const summary = within(result).getByRole("region", { name: "Tóm tắt" });
    const level = within(result).getByText(/Mức khớp/);
    expect(summary.compareDocumentPosition(level) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("AC2: phán đoán là cờ của máy chủ, web không so lại phân vị hay lương", () => {
    const moved = structuredClone(fullHave);
    if (moved.data.market.status !== "ready") throw new Error("market phải ready");
    moved.data.market.skill_count.percentile = { ...moved.data.market.skill_count.percentile!, value: 99 };
    expect(buildSummaryView(moved)!.rows[1].value).toBe("Tương đương tin tương tự");
    const flagged = structuredClone(fullHave);
    flagged.data.summary = { ...flagged.data.summary!, demand: "higher", pay: "below" };
    const rows = buildSummaryView(flagged)!.rows;
    expect(rows[1].value).toBe("Cao hơn tin tương tự");
    expect(rows[2].value).toBe("Thấp hơn khoảng giữa của tin tương tự");
  });

  it("AC3: phần chưa đủ dữ liệu nói rõ thay vì đoán", () => {
    const thin = structuredClone(fullHave);
    thin.data.summary = {
      ...thin.data.summary!,
      skills: "not_enough_data",
      core_had: null,
      core_total: null,
      demand: "not_enough_data",
      pay: "not_ready",
      signs: "not_ready",
      signs_triggered: null,
    };
    expect(buildSummaryView(thin)!.rows.map((r) => r.value)).toEqual([
      "Chưa đủ dữ liệu để so",
      "Chưa đủ dữ liệu để so",
      "Chưa có số để so",
      "Chưa có số",
    ]);
  });

  it("AC4: câu không có chữ số ngoài ô dữ liệu, không nói có nên nộp hay không", async () => {
    const view = buildSummaryView(fullHave)!;
    for (const row of view.rows) expect(row.label).not.toMatch(/\d/);
    for (const row of view.rows.filter((r) => r.key === "demand" || r.key === "pay")) expect(row.value).not.toMatch(/\d/);
    expect(view.title).not.toMatch(/\d/);
    const html = renderToStaticMarkup(<ResultSummary envelope={fullHave} />).toLocaleLowerCase("vi");
    for (const p of [...ADVICE, ...BANNED_PHRASES]) expect(html).not.toContain(p);
  });

  it("#124 AC4 giữ nguyên: không hồ sơ thì tóm tắt hiện cùng phần so sánh sau khi bấm Chỉ xem so sánh", async () => {
    routeFetch(full);
    const user = await paste();
    const result = await screen.findByRole("region", { name: "Kết quả soi tin" });
    expect(within(result).getByRole("button", { name: "Chỉ xem so sánh" })).toBeTruthy();
    expect(within(result).queryByRole("region", { name: "Tóm tắt" })).toBeNull();
    await user.click(within(result).getByRole("button", { name: "Chỉ xem so sánh" }));
    const summary = within(result).getByRole("region", { name: "Tóm tắt" });
    expect(within(summary).getByText("Chưa có hồ sơ kỹ năng")).toBeTruthy();
  });
});
