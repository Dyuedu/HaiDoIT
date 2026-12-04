import { vi } from "vitest";

import { fakeEnvelope } from "../fixtures/envelopes";
import abroad from "../fixtures/city-detail-abroad.entry.json";
import danang from "../fixtures/city-detail-da_nang.entry.json";
import hanoi from "../fixtures/city-detail-ha_noi.entry.json";
import hanoiBackend from "../fixtures/city-detail-ha_noi.entry.backend.json";
import haiphong from "../fixtures/city-detail-hai_phong.entry.json";
import hcm from "../fixtures/city-detail-ho_chi_minh.entry.json";
import remote from "../fixtures/city-detail-remote.entry.json";
import unknown from "../fixtures/city-detail-unknown.entry.json";
import { jsonResponse, routeCityShares } from "./fetch";

type Reply = Response | Promise<Response>;

const DETAIL: Record<string, unknown> = {
  ha_noi: hanoi,
  "ha_noi|backend": hanoiBackend,
  ho_chi_minh: hcm,
  da_nang: danang,
  hai_phong: haiphong,
  remote,
  abroad,
  unknown,
};

/** Body của `city-detail` cho thành phố (và vai trò) đó, theo fixture cùng snapshot với `city-shares-*.json`. Mỗi lần là bản sao mới. */
export function detailBody(city: string, role: string | null, level: string, years: string): Record<string, any> {
  const source = DETAIL[`${city}|${role ?? ""}`] ?? DETAIL[city];
  if (!source) throw new Error(`Không có fixture city-detail cho ${city}`);
  const body = structuredClone(source) as { data: Record<string, unknown> };
  body.data.role = role;
  body.data.level = level;
  body.data.years = years;
  return body;
}

interface Options {
  /** Thay reply của `city-detail`; trả `undefined` thì dùng fixture. */
  detail?: (url: URL) => Reply | undefined;
}

/**
 * Thay `fetch`: `city-shares` đi qua `routeCityShares` (fixture thật), `city-detail` trả fixture cùng snapshot, dội lại
 * cấp, số năm và vai trò đã hỏi như API thật. `detailUrls()` là các URL `city-detail` đã gọi.
 */
export function routeMapAndDetail(options: Options = {}) {
  routeCityShares({
    all: [() => jsonResponse(200, fakeEnvelope("all", "entry"))],
    backend: [() => jsonResponse(200, fakeEnvelope("backend", "entry"))],
    ai_ml: [() => jsonResponse(200, fakeEnvelope("ai_ml", "entry"))],
  });
  const shares = globalThis.fetch;
  const detailCalls: string[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input), "http://localhost");
    if (url.pathname !== "/api/v1/city-detail") return shares(input, init);
    detailCalls.push(`${url.pathname}${url.search}`);
    const custom = options.detail?.(url);
    if (custom) return custom;
    const city = url.searchParams.get("city") ?? "";
    return jsonResponse(
      200,
      detailBody(city, url.searchParams.get("role"), url.searchParams.get("level") ?? "entry", url.searchParams.get("years") ?? "any"),
    );
  });
  vi.stubGlobal("fetch", fetchMock);
  return { fetchMock, detailUrls: () => [...detailCalls] };
}
