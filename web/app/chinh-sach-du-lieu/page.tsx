import type { Metadata } from "next";

import { sourcesText } from "@/lib/source-labels";

export const metadata: Metadata = { title: "Chính sách dữ liệu | Hải Đồ IT" };

interface DataPolicy {
  team: string;
  contact_email: string;
  updated_on: string;
  sources: string[];
}

async function readDataPolicy(): Promise<DataPolicy | null> {
  const api = process.env.API_BASE_URL ?? "http://localhost:8000";
  try {
    const response = await fetch(new URL("/api/v1/data-policy", api), {
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });
    return response.ok ? await response.json() as DataPolicy : null;
  } catch {
    return null;
  }
}

export default async function DataPolicyPage() {
  const policy = await readDataPolicy();
  return (
    <article className="mx-auto flex max-w-[70ch] flex-col gap-6 py-2 text-body-md text-text-secondary">
      <header className="flex flex-col gap-2">
        <h1 className="m-0 text-title text-text">Chính sách dữ liệu</h1>
        {policy && (
          <p className="m-0 text-caption text-text-muted">
            {policy.team} · Cập nhật <time dateTime={policy.updated_on}>{policy.updated_on.split("-").reverse().join("/")}</time>
          </p>
        )}
      </header>
      <section className="flex flex-col gap-2">
        <h2 className="m-0 text-section text-text">Nguồn và mục đích</h2>
        <p className="m-0">Hải Đồ IT là dự án nghiên cứu sinh viên phi thương mại về nhu cầu kỹ năng trong tuyển dụng IT.</p>
        {policy && <p className="m-0">Nguồn đang theo dõi gồm {sourcesText(policy.sources)}.</p>}
        <p className="m-0">Trang chỉ công bố số liệu tổng hợp từ tin tuyển dụng.</p>
      </section>
      <section className="flex flex-col gap-2">
        <h2 className="m-0 text-section text-text">CV và tin bạn dán</h2>
        <p className="m-0">
          Khi bạn đồng ý phân tích CV, máy chủ đọc tệp trong bộ nhớ, xóa thông tin định danh rồi gửi phần văn bản còn lại
          cho Anthropic tại Mỹ để phân tích. Hải Đồ IT không lưu CV hoặc nội dung tin bạn dán. Hồ sơ kỹ năng lưu trên trình
          duyệt của bạn và có thể xóa trong Cố vấn.
        </p>
      </section>
      <section className="flex flex-col gap-2">
        <h2 className="m-0 text-section text-text">Yêu cầu gỡ tin</h2>
        {policy ? (
          <p className="m-0">
            Gửi đường dẫn tin và nội dung yêu cầu tới{" "}
            <a href={"mailto:" + policy.contact_email} className="break-words underline underline-offset-4">
              {policy.contact_email}
            </a>.
          </p>
        ) : (
          <p className="m-0" role="status">Thông tin liên hệ đang tạm thời không tải được. Hãy thử lại sau.</p>
        )}
      </section>
    </article>
  );
}
