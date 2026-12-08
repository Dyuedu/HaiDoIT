import { describe, expect, it } from "vitest";

import { type MarketOverviewEnvelope } from "@/lib/market-overview";
import { buildMarketOverviewView } from "@/lib/market-overview-view";
import { type NewcomerRolesEnvelope } from "@/lib/newcomer-roles";
import { buildNewcomerView } from "@/lib/newcomer-roles-view";
import type { SkillRolesEnvelope } from "@/lib/skill-roles";
import { buildSkillRolesView } from "@/lib/skill-roles-view";

import overviewJson from "./fixtures/market-overview.json";
import newcomerJson from "./fixtures/newcomer-roles.json";
import figmaJson from "./fixtures/skill-roles-figma.json";
import pythonJson from "./fixtures/skill-roles-python.json";

// #139 AC2 — cùng đầu vào thì cùng câu nhận định. Mỗi view được dựng hai lần từ cùng envelope, và từ envelope tương đương
// nhưng xáo: thứ tự khóa của mọi object (meta.cells, data...) và, với toàn cảnh, thứ tự các mảng web chỉ tra theo mã.
// Thứ tự các mảng máy chủ đã xếp (roles, rows, roles_by_entry_share...) là dữ liệu, không xáo (AD-22).
// Cổng FR-22 (tools/gates/check_gates.py) đòi file này có mặt.
// Phủ thêm một câu nhận định: thêm một mục vào CASES.

type Envelope = MarketOverviewEnvelope | NewcomerRolesEnvelope | SkillRolesEnvelope;
const SEEDS = Array.from({ length: 10 }, (_, i) => i + 1);

function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function shuffle<T>(items: T[], next: () => number): T[] {
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** Bản sao sâu với thứ tự khóa của mọi object bị xáo; mảng giữ nguyên thứ tự. */
function shuffleKeys<T>(value: T, next: () => number): T {
  if (Array.isArray(value)) return value.map((v) => shuffleKeys(v, next)) as T;
  if (value !== null && typeof value === "object") {
    const entries = shuffle(Object.entries(value as Record<string, unknown>), next);
    return Object.fromEntries(entries.map(([k, v]) => [k, shuffleKeys(v, next)])) as T;
  }
  return value;
}

/** Toàn cảnh: xáo thêm các mảng mà câu nhận định không đọc theo thứ tự (web tra theo `code`). */
function shuffleOverviewLookups(env: MarketOverviewEnvelope, next: () => number): MarketOverviewEnvelope {
  const out = structuredClone(env);
  out.data.places = shuffle(out.data.places, next);
  out.data.years = shuffle(out.data.years, next);
  out.data.level_mix = shuffle(out.data.level_mix, next);
  for (const role of out.data.roles) {
    role.places = shuffle(role.places, next);
    role.level_mix = shuffle(role.level_mix, next);
  }
  return out;
}

interface Case {
  envelope: Envelope;
  /** Câu nhận định của view: phải giống hệt giữa các lần dựng. */
  sentences: (env: Envelope) => (string | null)[];
  /** Toàn bộ view: phải giống hệt khi chỉ thứ tự khóa đổi. */
  view: (env: Envelope) => unknown;
  /** Xáo thêm (ngoài thứ tự khóa) mà câu nhận định không được đổi theo. */
  lookups?: (env: Envelope, next: () => number) => Envelope;
}

const CASES: Record<string, Case> = {
  "toàn cảnh thị trường": {
    envelope: overviewJson as unknown as MarketOverviewEnvelope,
    sentences: (env) => buildMarketOverviewView(env as MarketOverviewEnvelope).takeaways,
    view: (env) => buildMarketOverviewView(env as MarketOverviewEnvelope),
    lookups: (env, next) => shuffleOverviewLookups(env as MarketOverviewEnvelope, next),
  },
  "vai trò cho người mới": {
    envelope: newcomerJson as unknown as NewcomerRolesEnvelope,
    sentences: (env) => buildNewcomerView(env as NewcomerRolesEnvelope).takeaways,
    view: (env) => buildNewcomerView(env as NewcomerRolesEnvelope),
  },
  "kỹ năng theo vai trò (Python)": {
    envelope: pythonJson as unknown as SkillRolesEnvelope,
    sentences: (env) => [buildSkillRolesView(env as SkillRolesEnvelope).insight],
    view: (env) => buildSkillRolesView(env as SkillRolesEnvelope),
  },
  "kỹ năng theo vai trò (Figma)": {
    envelope: figmaJson as unknown as SkillRolesEnvelope,
    sentences: (env) => [buildSkillRolesView(env as SkillRolesEnvelope).insight],
    view: (env) => buildSkillRolesView(env as SkillRolesEnvelope),
  },
};

describe("#139 AC2 — câu nhận định tất định", () => {
  for (const [name, c] of Object.entries(CASES)) {
    describe(name, () => {
      it("có ít nhất một câu nhận định để so", () => {
        expect(c.sentences(structuredClone(c.envelope)).filter((s) => s).length).toBeGreaterThan(0);
      });

      it("dựng hai lần từ cùng envelope ra cùng câu và cùng view, không đổi envelope", () => {
        const env = structuredClone(c.envelope);
        const before = structuredClone(env);
        const first = c.view(env);
        expect(c.view(env)).toEqual(first);
        expect(c.sentences(env)).toEqual(c.sentences(env));
        expect(env).toEqual(before);
      });

      it("xáo thứ tự khóa của envelope không đổi câu lẫn view", () => {
        const base = structuredClone(c.envelope);
        for (const seed of SEEDS) {
          const shuffled = shuffleKeys(structuredClone(c.envelope), rng(seed));
          expect(c.sentences(shuffled)).toStrictEqual(c.sentences(base));
          expect(c.view(shuffled)).toEqual(c.view(base));
        }
      });

      if (c.lookups) {
        const lookups = c.lookups;
        it("xáo các mảng chỉ được tra theo mã không đổi câu nhận định", () => {
          const base = c.sentences(structuredClone(c.envelope));
          for (const seed of SEEDS) {
            const next = rng(seed);
            expect(c.sentences(shuffleKeys(lookups(structuredClone(c.envelope), next), next))).toStrictEqual(base);
          }
        });
      }
    });
  }
});
