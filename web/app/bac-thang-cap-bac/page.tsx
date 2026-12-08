import { ROLE_OPTIONS } from "@/lib/labels";

import { LevelLadderScreen } from "../components/level-ladder/level-ladder-screen";

type SearchParams = Promise<{ [key: string]: string | string[] | undefined }>;

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Trang `/bac-thang-cap-bac?role=` (#118, #192): số tin theo cấp bậc và kỹ năng tăng ở mỗi bước. Server chỉ đọc tham số; số gọi qua
 * proxy `/api/*` ở `LevelLadderScreen`. Mã vai trò lạ hoặc `all` không được in như một tên và không gọi API.
 */
export default async function LevelLadderPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const roleCode = first(params.role);
  const knownRole = ROLE_OPTIONS.some((option) => option.code === roleCode && option.code !== "all");
  return (
    <section className="py-2">
      <LevelLadderScreen role={knownRole ? (roleCode as string) : null} />
    </section>
  );
}
