/** #180: kiểu, bộ kiểm hợp đồng và đường dẫn hồ sơ kỹ năng của `GET /api/v1/city-detail` (web/lib/city-detail.ts). */
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  type CityDetailEnvelope,
  cityDetailUrl,
  fetchCityDetail,
  roleProfileHref,
  workModelStated,
} from "../lib/city-detail";
import hanoi from "./fixtures/city-detail-ha_noi.entry.json";
import danang from "./fixtures/city-detail-da_nang.entry.json";
import haiphong from "./fixtures/city-detail-hai_phong.entry.json";
import hcm from "./fixtures/city-detail-ho_chi_minh.entry.json";
import remote from "./fixtures/city-detail-remote.entry.json";
import abroad from "./fixtures/city-detail-abroad.entry.json";
import unknown from "./fixtures/city-detail-unknown.entry.json";

afterEach(() => vi.unstubAllGlobals());

function stub(status: number, body: unknown): void {
  vi.stubGlobal("fetch", vi.fn(async () => ({ ok: status >= 200 && status < 300, status, json: async () => body })));
}
const clone = (x: unknown) => JSON.parse(JSON.stringify(x));

describe("city-detail client", () => {
  it("builds the url with level, years and role", () => {
    expect(cityDetailUrl({ city: "ha_noi" })).toBe("/api/v1/city-detail?city=ha_noi");
    expect(cityDetailUrl({ city: "ha_noi", level: "entry", years: "1", role: "backend" })).toBe(
      "/api/v1/city-detail?city=ha_noi&level=entry&years=1&role=backend",
    );
  });

  it("accepts the fake responses of every clickable place", async () => {
    for (const body of [hanoi, danang, haiphong, hcm, remote, abroad, unknown]) {
      stub(200, body);
      const result = await fetchCityDetail({ city: body.data.city });
      expect(result.kind).toBe("ok");
    }
  });

  it("reads X of the work-model threshold from meta, not from a bare number in data", async () => {
    stub(200, danang);
    const result = await fetchCityDetail({ city: "da_nang" });
    if (result.kind !== "ok") throw new Error("expected ok");
    expect(workModelStated(result.envelope)).toBe(18);
    stub(200, haiphong);
    const none = await fetchCityDetail({ city: "hai_phong" });
    if (none.kind !== "ok") throw new Error("expected ok");
    expect(workModelStated(none.envelope as CityDetailEnvelope)).toBeNull();
  });

  it("rejects an envelope for another city than the one asked", async () => {
    stub(200, danang);
    expect(await fetchCityDetail({ city: "ha_noi" })).toEqual({ kind: "unreadable" });
  });

  it("treats a broken contract as unreadable", async () => {
    const noMeta = clone(hanoi);
    delete noMeta.meta.cells["ha_noi.backend.entry"];
    const dupRole = clone(hanoi);
    dupRole.data.roles[1].role = dupRole.data.roles[0].role;
    const measuredNoStats = clone(hanoi);
    measuredNoStats.data.work_model.remote = null;
    const wrongOrder = clone(hanoi);
    wrongOrder.data.roles.reverse();
    const wrongStatus = clone(hanoi);
    wrongStatus.data.work_model.status = "maybe";
    for (const bad of [noMeta, dupRole, measuredNoStats, wrongOrder, wrongStatus, {}, null]) {
      stub(200, bad);
      expect(await fetchCityDetail({ city: "ha_noi" })).toEqual({ kind: "unreadable" });
    }
  });

  it("rejects a measured work model whose cell has no work_model_stated in meta", async () => {
    const noStated = clone(hanoi);
    delete noStated.meta.cells[noStated.data.work_model.cell_id].n_by_measure.work_model_stated;
    const noMeasure = clone(hanoi);
    delete noMeasure.meta.cells[noMeasure.data.work_model.cell_id].n_by_measure;
    for (const bad of [noStated, noMeasure]) {
      stub(200, bad);
      expect(await fetchCityDetail({ city: "ha_noi" })).toEqual({ kind: "unreadable" });
    }
  });

  it("rejects work shares that do not sum to 1 when all four are shown, within 1e-9", async () => {
    const off = clone(hanoi);
    off.data.work_model.remote.value += 0.01;
    const slightlyOff = clone(hanoi);
    slightlyOff.data.work_model.remote.value += 1e-6;
    for (const bad of [off, slightlyOff]) {
      stub(200, bad);
      expect(await fetchCityDetail({ city: "ha_noi" })).toEqual({ kind: "unreadable" });
    }
    const tiny = clone(hanoi);
    tiny.data.work_model.remote.value += 1e-12;
    stub(200, tiny);
    expect((await fetchCityDetail({ city: "ha_noi" })).kind).toBe("ok");
    // đã ẩn ba kiểu có ghi (null_data) thì không có tổng để kiểm
    stub(200, danang);
    expect((await fetchCityDetail({ city: "da_nang" })).kind).toBe("ok");
  });

  it("rejects a role share above 1", async () => {
    const big = clone(hanoi);
    big.data.roles[0].share.value = 1.2;
    stub(200, big);
    expect(await fetchCityDetail({ city: "ha_noi" })).toEqual({ kind: "unreadable" });
  });

  it("requires the fixed caveat and a mostly_unstated that matches unstated > 1/2", async () => {
    const noNote = clone(hanoi);
    noNote.data.work_model.note = null;
    const oldNote = clone(hanoi);
    oldNote.data.work_model.note = "most_postings_do_not_state";
    const wrongFlag = clone(hanoi);
    wrongFlag.data.work_model.mostly_unstated = true;
    const missingFlag = clone(hanoi);
    delete missingFlag.data.work_model.mostly_unstated;
    const notMeasuredFlag = clone(haiphong);
    notMeasuredFlag.data.work_model.mostly_unstated = false;
    for (const [bad, city] of [[noNote, "ha_noi"], [oldNote, "ha_noi"], [wrongFlag, "ha_noi"], [missingFlag, "ha_noi"], [notMeasuredFlag, "hai_phong"]] as const) {
      stub(200, bad);
      expect(await fetchCityDetail({ city })).toEqual({ kind: "unreadable" });
    }
    expect(hanoi.data.work_model.note).toBe("unstated_not_onsite");
    expect(danang.data.work_model.mostly_unstated).toBe(true);
    expect(hanoi.data.work_model.mostly_unstated).toBe(false);
  });

  it("accepts an entry share that is null_data because the entry cell is missing", async () => {
    const missing = clone(hanoi);
    const es = missing.data.entry_share;
    es.share = { value: null, kind: "level_share", display: "null_data", cell_id: es.entry_cell_id };
    stub(200, missing);
    expect((await fetchCityDetail({ city: "ha_noi" })).kind).toBe("ok");
  });

  it("returns standard errors; unknown_cell and invalid_query are not retryable", async () => {
    stub(404, { error: { code: "unknown_cell", message: "x", snapshot_date: "2026-11-03" } });
    expect(await fetchCityDetail({ city: "quang_ninh" })).toEqual({
      kind: "error", code: "unknown_cell", message: "x", snapshotDate: "2026-11-03", retryable: false,
    });
    stub(422, { error: { code: "invalid_query", message: "x", snapshot_date: null } });
    expect(await fetchCityDetail({ city: "x" })).toMatchObject({ kind: "error", retryable: false });
    stub(500, { error: { code: "internal_error", message: "x", snapshot_date: null } });
    expect(await fetchCityDetail({ city: "ha_noi" })).toMatchObject({ kind: "error", retryable: true });
  });

  it("is unreadable when the network fails", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => { throw new Error("down"); }));
    expect(await fetchCityDetail({ city: "ha_noi" })).toEqual({ kind: "unreadable" });
  });

  it("opens the skill profile of a role row at the filtered level (#111)", () => {
    expect(roleProfileHref("backend", "entry")).toBe("/ho-so-ky-nang?role=backend&level=entry");
    expect(roleProfileHref("ai_ml")).toBe("/ho-so-ky-nang?role=ai_ml&level=entry");
  });
});
