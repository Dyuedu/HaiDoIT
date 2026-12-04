import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

// #359: Next.js 16.0.0–16.4.4 có 7 advisory (GHSA-pc58-hwjq-p385 chạm đúng cách web
// tự host và chuyển tiếp /api/*). Bản sửa là 16.5.0. Test này chặn việc lùi về bản cũ
// và giữ `next` cùng `eslint-config-next` đi cùng một phiên bản.
const MIN_NEXT = [16, 5, 0] as const;

function readJson(rel: string): Record<string, unknown> {
  const url = new URL(rel, import.meta.url);
  return JSON.parse(readFileSync(fileURLToPath(url), "utf8")) as Record<string, unknown>;
}

function parse(version: string): number[] {
  const m = /^(\d+)\.(\d+)\.(\d+)$/.exec(version);
  if (!m) throw new Error(`phiên bản không ghim chính xác: ${version}`);
  return [Number(m[1]), Number(m[2]), Number(m[3])];
}

function atLeast(v: number[], min: readonly number[]): boolean {
  for (let i = 0; i < min.length; i++) {
    if (v[i] !== min[i]) return v[i] > min[i];
  }
  return true;
}

const pkg = readJson("../package.json") as {
  dependencies: Record<string, string>;
  devDependencies: Record<string, string>;
};

describe("gh359 Next.js không nằm trong dải có advisory", () => {
  it("gh359_ac1 package.json ghim next >= 16.5.0", () => {
    expect(atLeast(parse(pkg.dependencies.next), MIN_NEXT)).toBe(true);
  });

  it("gh359_ac1 eslint-config-next cùng phiên bản với next", () => {
    expect(pkg.devDependencies["eslint-config-next"]).toBe(pkg.dependencies.next);
  });

  it("gh359_ac1 bản next thật sự cài (lockfile) >= 16.5.0", () => {
    const installed = readJson("../node_modules/next/package.json") as { version: string };
    expect(atLeast(parse(installed.version), MIN_NEXT)).toBe(true);
  });
});
