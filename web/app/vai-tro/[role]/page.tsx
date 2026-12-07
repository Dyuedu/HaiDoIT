import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { formatDate, formatPercent, NOT_ENOUGH_DATA } from "@/lib/city-shares-view";
import { ROLE_OPTIONS } from "@/lib/labels";
import { skillProfileHref } from "@/lib/newcomer-roles-view";
import { fetchSkillRates } from "@/lib/skill-rates";
import { sourcesText } from "@/lib/source-labels";
import { fetchSkills, skillDisplayName } from "@/lib/vocab";

type PageProps = { params: Promise<{ role: string }> };

function getRole(code: string) {
  const current = ROLE_OPTIONS.find((entry) => entry.code === code && code !== "all");
  if (!current) notFound();
  return current;
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const role = getRole((await params).role);
  return {
    title: role.label + " · Kỹ năng tuyển dụng | Hải Đồ IT",
    alternates: { canonical: "/vai-tro/" + role.code },
  };
}

export default async function PublicRolePage({ params }: PageProps) {
  const role = getRole((await params).role);
  const baseUrl = process.env.API_BASE_URL ?? "http://localhost:8000";
  const signal = AbortSignal.timeout(5000);
  // skill-rates đọc trực tiếp snapshot công bố đang hoạt động và không giữ cache HTML giữa hai lần publish.
  const [rates, vocab] = await Promise.all([
    fetchSkillRates({ role: role.code, level: "entry", have: [], baseUrl, signal }),
    fetchSkills({ baseUrl, signal }),
  ]);
  const snapshot = rates.kind === "ok" ? rates.envelope : null;
  const cell = snapshot?.meta.cells[snapshot.data.cell_id];
  const sample = cell?.n_by_measure.skill_count ?? cell?.n;
  const enough = snapshot && cell && !cell.fallback_label
    && snapshot.data.cell_id === "vn." + role.code + ".entry"
    && sample !== undefined && sample >= snapshot.meta.thresholds.min_sample;
  const names = new Map(vocab.kind === "ok" ? vocab.skills.map((row) => [row.code, skillDisplayName(row)]) : []);
  const rows = enough ? snapshot.data.rows.filter((row) => row.rate.display === "shown").slice(0, 10) : [];

  return (
    <article className="mx-auto flex max-w-[70ch] flex-col gap-5 py-2">
      <h1 className="m-0 text-title text-text">Kỹ năng tuyển dụng {role.label}</h1>
      <p className="m-0 text-body-md text-text-secondary">
        Kỹ năng xuất hiện trong tin tuyển dụng ở cấp mới vào nghề.
      </p>
      {snapshot && (
        <p className="m-0 text-caption text-text-muted">
          {enough && <>Tính trên {sample} tin · </>}
          <time dateTime={snapshot.meta.snapshot_date}>{formatDate(snapshot.meta.snapshot_date)}</time>
          {" · "}{sourcesText(snapshot.meta.sources)}
        </p>
      )}
      {rows.length > 0 ? (
        <table className="w-full table-fixed border-collapse text-body-md text-text">
          <thead>
            <tr className="border-b border-border-row text-caption text-text-muted">
              <th scope="col" className="py-2 text-left">Kỹ năng</th>
              <th scope="col" className="py-2 text-right">Tỷ trọng tin</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ skill, rate }) => (
              <tr key={skill} className="border-b border-border-row">
                <th scope="row" className="break-words py-2 pr-2 text-left font-medium">{names.get(skill) ?? skill}</th>
                <td className="py-2 text-right">{rate.value === null ? NOT_ENOUGH_DATA : formatPercent(rate.value)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : <p className="m-0 text-body-md text-text-secondary">{NOT_ENOUGH_DATA}</p>}
      <Link href={skillProfileHref(role.code, "entry")} className="inline-flex min-h-target w-fit items-center text-ui text-text underline underline-offset-4">
        Xem hồ sơ kỹ năng
      </Link>
    </article>
  );
}
