import { ROLE_OPTIONS } from "@/lib/labels";

import { SkillPairsScreen } from "../components/skill-pairs/skill-pairs-screen";

type SearchParams = Promise<{ [key: string]: string | string[] | undefined }>;

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Trang `/ky-nang-di-cung?role=&skill=` (#117, #186): các cặp kỹ năng hay có chung trong một tin của nhóm mới vào nghề. Server chỉ đọc
 * tham số; số gọi qua proxy `/api/*` ở `SkillPairsScreen`. Mã vai trò lạ không được in như một tên và không gọi API.
 */
export default async function SkillPairsPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const roleCode = first(params.role);
  const skillCode = first(params.skill);
  const knownRole = ROLE_OPTIONS.some((option) => option.code === roleCode && option.code !== "all");
  return (
    <section className="py-2">
      <SkillPairsScreen
        role={knownRole ? (roleCode as string) : null}
        skill={knownRole && skillCode ? skillCode : null}
      />
    </section>
  );
}
