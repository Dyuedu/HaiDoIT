/** Mở chi tiết một nơi (#182): `trigger` là chính nút, để đóng chi tiết thì trả focus về đó. */
export type OpenDetail = (city: string, trigger: HTMLElement) => void;

interface DetailButtonProps {
  city: string;
  label: string;
  onOpen: OpenDetail;
  /** Chữ hiện trên nút; tên đọc được luôn là "Xem chi tiết <nơi>". */
  text?: string;
  /** `true`: dưới 640px chỉ còn biểu tượng, chữ thành `sr-only` (bảng ở 360px). */
  compact?: boolean;
}

function DetailIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M9 6l6 6-6 6" />
    </svg>
  );
}

/** Nút "Xem chi tiết": cao tối thiểu 44px, có vòng focus của `globals.css`, tên đọc được nói rõ nơi nào. */
export function DetailButton({ city, label, onOpen, text = "Chi tiết", compact = false }: DetailButtonProps) {
  return (
    <button
      type="button"
      aria-label={`Xem chi tiết ${label}`}
      onClick={(event) => onOpen(city, event.currentTarget)}
      className={`inline-flex min-h-target shrink-0 items-center justify-center gap-1 rounded-md border border-border-chip px-3 text-ui text-text-secondary transition-colors hover:border-selected hover:text-text ${compact ? "min-w-target sm:min-w-0" : "whitespace-nowrap"}`}
    >
      {compact ? (
        <>
          <DetailIcon />
          <span className="sr-only sm:not-sr-only">{text}</span>
        </>
      ) : (
        text
      )}
    </button>
  );
}
