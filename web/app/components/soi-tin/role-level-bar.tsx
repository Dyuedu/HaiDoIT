import { FilterSelect } from "@/app/components/map/filter-select";
import { LEVEL_OPTIONS, ROLE_OPTIONS, roleLabel } from "@/lib/labels";

interface RoleLevelBarProps {
  role: string;
  level: string;
  onRoleChange: (role: string) => void;
  onLevelChange: (level: string) => void;
  /** Nhãn quay về ô rộng hơn của `meta`, hoặc `null`. */
  fallbackLabel: string | null;
}

/** Vai trò mà tin có thể mang, không có "Tất cả" (một tin luôn thuộc một vai trò). */
const POSTING_ROLES = ROLE_OPTIONS.filter((option) => option.code !== "all");

/** Thanh vai trò và cấp bậc (#233): điền sẵn từ bước một; đổi thì chỉ gọi lại bước hai, không dán lại. */
export function RoleLevelBar({ role, level, onRoleChange, onLevelChange, fallbackLabel }: RoleLevelBarProps) {
  const roles = POSTING_ROLES.some((option) => option.code === role)
    ? POSTING_ROLES
    : [...POSTING_ROLES, { code: role, label: roleLabel(role) }];
  return (
    <div className="flex flex-col gap-2">
      <div className="grid grid-cols-1 gap-3 min-[480px]:grid-cols-2">
        <FilterSelect label="Vai trò" value={role} options={roles} onChange={onRoleChange} />
        <FilterSelect label="Cấp bậc" value={level} options={LEVEL_OPTIONS} onChange={onLevelChange} />
      </div>
      {fallbackLabel && <p className="m-0 text-caption text-text-secondary">Số liệu lấy từ: {fallbackLabel}</p>}
    </div>
  );
}
