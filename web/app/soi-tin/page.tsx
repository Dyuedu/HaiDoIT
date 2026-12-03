import Link from "next/link";

export default function JobScanPage() {
  return (
    <section className="flex flex-col gap-4 py-8">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="m-0 text-title text-text">Soi tin</h1>
        <span className="rounded-md border border-border-chip bg-panel px-2.5 py-0.5 font-mono text-caption text-text-muted">
          Đang phát triển
        </span>
      </div>
      <p className="m-0 max-w-[65ch] text-body-md leading-relaxed text-text-secondary">
        Soi tin tuyển dụng, đối chiếu yêu cầu kỹ năng và các dấu hiệu bất thường. Tính năng này đang được hoàn thiện;
        trong lúc chờ, bạn có thể đối chiếu kỹ năng hoặc tạo lộ trình từ CV ngay bên dưới.
      </p>
      <div className="flex flex-wrap gap-3 pt-2">
        <Link
          href="/co-van"
          className="inline-flex min-h-target items-center justify-center rounded-md border border-primary bg-primary px-4 text-ui font-medium text-primary-ink transition-opacity hover:opacity-90 active:translate-y-px"
        >
          Mở Cố vấn lộ trình
        </Link>
      </div>
    </section>
  );
}
