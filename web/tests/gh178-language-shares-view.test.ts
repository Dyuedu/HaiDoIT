import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

import { formatPercent } from "@/lib/city-shares-view";
import { fetchLanguageShares, type LanguageSharesEnvelope } from "@/lib/language-shares";
import { LEVEL_LABELS, buildLanguageSharesView, notEnoughLanguageText } from "@/lib/language-shares-view";
import { vi } from "vitest";

import { LANGUAGE_SHARES, UNKNOWN_CELL } from "./helpers/skill-profile";
import { jsonResponse } from "./helpers/fetch";

// #178 — dựng chữ của mục "Ngoại ngữ" từ response của API giả (#175). Web chỉ in số của API (AD-22).

function envelope(key: keyof typeof LANGUAGE_SHARES): LanguageSharesEnvelope {
  return structuredClone(LANGUAGE_SHARES[key]) as unknown as LanguageSharesEnvelope;
}

describe("ad22 gh178 — dựng chữ từ envelope", () => {
  it("ad22 gh178: đủ mẫu thì mỗi ngôn ngữ có ba mức Bắt buộc, Điểm cộng, Không nhắc với phần trăm do API chia", () => {
    const body = envelope("backend");
    const view = buildLanguageSharesView(body);
    expect(view.notEnoughText).toBeNull();
    expect(view.lines.map((l) => l.name)).toEqual(["Tiếng Anh", "Tiếng Nhật"]);
    for (const [i, line] of view.lines.entries()) {
      expect(line.parts.map((p) => p.label)).toEqual(["Bắt buộc", "Điểm cộng", "Không nhắc"]);
      const lang = body.data.languages[i];
      expect(line.parts.map((p) => p.percentText)).toEqual(
        [lang.required, lang.plus, lang.absent].map((b) => formatPercent(b.share.value as number)),
      );
      expect(line.parts.map((p) => p.grow)).toEqual([lang.required, lang.plus, lang.absent].map((b) => b.share.value));
      expect(line.summary).toContain(`${line.name}: Bắt buộc `);
    }
  });

  it("ad22 gh178: ba phần trăm của mỗi ngôn ngữ cộng đúng 100% khi đọc ra chữ", () => {
    for (const key of ["backend", "mobile"] as const) {
      for (const line of buildLanguageSharesView(envelope(key)).lines) {
        const total = line.parts.map((p) => Number(p.percentText.replace("%", "").replace(",", "."))).reduce((a, b) => a + b, 0);
        expect(total).toBeCloseTo(100, 6);
      }
    }
  });

  it("ad22 gh178: dưới 30 thì chỉ có dòng 'Chưa đủ dữ liệu (X/30)', không có phần trăm nào", () => {
    const view = buildLanguageSharesView(envelope("frontend"));
    expect(view.notEnoughText).toBe("Chưa đủ dữ liệu (20/30)");
    expect(view.lines).toEqual([]);
    expect(notEnoughLanguageText(0, 30)).toBe("Chưa đủ dữ liệu (0/30)");
  });

  it("ad22 gh178: đúng 30 là đủ mẫu", () => {
    expect(buildLanguageSharesView(envelope("mobile")).notEnoughText).toBeNull();
  });

  it("fr36: ghi số tin và ngày snapshot theo dd/mm/yyyy", () => {
    const view = buildLanguageSharesView(envelope("backend"));
    expect(view.nText).toBe("Tính trên 52 tin");
    expect(view.dateText).toBe("03/11/2026");
    expect(view.sourcesText.length).toBeGreaterThan(0);
  });

  it("ad22 gh178: tin đọc ít hơn tin entry thì có dòng 'Đọc được X/Y tin entry', cả khi đủ mẫu lẫn khi chưa đủ", () => {
    expect(buildLanguageSharesView(envelope("backend")).readText).toBeNull(); // 52 đọc trên 52
    expect(buildLanguageSharesView(envelope("frontend")).readText).toBe("Đọc được 20/140 tin entry");
    const partial = envelope("backend");
    partial.data.n_entry = 80;
    partial.meta.cells[partial.data.cell_id].n = 80;
    expect(buildLanguageSharesView(partial).readText).toBe("Đọc được 52/80 tin entry");
  });

  it("ad22: nhãn mức cố định và mã nguồn của web không có phép tính trên số của API", () => {
    expect(LEVEL_LABELS).toEqual({ required: "Bắt buộc", plus: "Điểm cộng", absent: "Không nhắc" });
    for (const file of ["lib/language-shares-view.ts", "lib/language-shares.ts", "app/components/skill-profile/language-shares-section.tsx"]) {
      const code = readFileSync(resolve(__dirname, "..", file), "utf8")
        .split("\n")
        .filter((line) => !/^\s*(\/\/|\*|\/\*)/.test(line))
        .join("\n");
      expect(code, file).not.toMatch(/Math\.|\.reduce\(|\bvalue\s*[*/+-]|\*\s*100|\/\s*100/);
    }
  });
});

describe("ad17 ad22 #178 — đọc envelope", () => {
  async function fetchWith(reply: Response, role = "backend") {
    vi.stubGlobal("fetch", vi.fn(async () => reply));
    try {
      return await fetchLanguageShares({ role });
    } finally {
      vi.unstubAllGlobals();
    }
  }

  it("đủ mẫu, không đủ mẫu và đúng 30 đều đọc được", async () => {
    expect((await fetchWith(jsonResponse(200, LANGUAGE_SHARES.backend))).kind).toBe("ok");
    expect((await fetchWith(jsonResponse(200, LANGUAGE_SHARES.frontend), "frontend")).kind).toBe("ok");
    expect((await fetchWith(jsonResponse(200, LANGUAGE_SHARES.mobile), "mobile")).kind).toBe("ok");
  });

  it("lỗi chuẩn của API: unknown_cell không có nút thử lại", async () => {
    const result = await fetchWith(jsonResponse(404, UNKNOWN_CELL));
    expect(result).toMatchObject({ kind: "error", code: "unknown_cell", retryable: false });
  });

  it("body sai hợp đồng là 'không đọc được', không vá số", async () => {
    const wrongCell = structuredClone(LANGUAGE_SHARES.backend) as unknown as LanguageSharesEnvelope;
    wrongCell.data.languages[0].required.share.cell_id = "vn.qa.entry";
    expect((await fetchWith(jsonResponse(200, wrongCell))).kind).toBe("unreadable");

    const hidden = structuredClone(LANGUAGE_SHARES.backend) as unknown as LanguageSharesEnvelope;
    (hidden.data.languages[1].plus.share as { value: number | null }).value = null;
    expect((await fetchWith(jsonResponse(200, hidden))).kind).toBe("unreadable");

    const wrongN = structuredClone(LANGUAGE_SHARES.backend) as unknown as LanguageSharesEnvelope;
    wrongN.data.n = 51;
    expect((await fetchWith(jsonResponse(200, wrongN))).kind).toBe("unreadable");

    const noEntry = structuredClone(LANGUAGE_SHARES.backend) as unknown as Record<string, Record<string, unknown>>;
    delete noEntry.data.n_entry;
    expect((await fetchWith(jsonResponse(200, noEntry))).kind).toBe("unreadable");

    const smallerEntry = structuredClone(LANGUAGE_SHARES.backend) as unknown as LanguageSharesEnvelope;
    smallerEntry.data.n_entry = 40; // ít hơn số tin đã đọc (52)
    expect((await fetchWith(jsonResponse(200, smallerEntry))).kind).toBe("unreadable");

    const otherCell = structuredClone(LANGUAGE_SHARES.backend) as unknown as LanguageSharesEnvelope;
    otherCell.data.n_entry = 60; // khác n của ô trong meta
    expect((await fetchWith(jsonResponse(200, otherCell))).kind).toBe("unreadable");

    const shownBelow = structuredClone(LANGUAGE_SHARES.frontend) as unknown as LanguageSharesEnvelope;
    shownBelow.data.status = "ok";
    expect((await fetchWith(jsonResponse(200, shownBelow), "frontend")).kind).toBe("unreadable");

    expect((await fetchWith(jsonResponse(200, LANGUAGE_SHARES.backend), "qa")).kind).toBe("unreadable"); // vai trò lệch với yêu cầu
    expect((await fetchWith(new Response("khong phai json", { status: 200 }))).kind).toBe("unreadable");
  });
});
