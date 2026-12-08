import type { PostingCheckEnvelope } from "@/lib/posting";
import { type SummaryRow, buildSummaryView } from "@/lib/posting-summary-view";

interface ResultSummaryProps {
  /** Envelope của `GET /api/v1/posting-check`; khối dùng `data.summary`. */
  envelope: PostingCheckEnvelope;
}

const VALUE_TONE: Readonly<Record<SummaryRow["tone"], string>> = {
  neutral: "text-text",
  attention: "text-amber",
  muted: "text-text-muted",
};

const DOT_TONE: Readonly<Record<SummaryRow["tone"], string>> = {
  neutral: "bg-selected",
  attention: "bg-amber",
  muted: "bg-border-strong",
};

/**
 * Khối "Tóm tắt" đầu kết quả Soi tin (#389): bốn dòng ngắn, mỗi dòng một nhãn và một ô dữ liệu. Chỉ in `buildSummaryView`; mọi phán
 * đoán là cờ của máy chủ (AD-22). Không có `summary` thì không vẽ gì.
 */
export function ResultSummary({ envelope }: ResultSummaryProps) {
  const view = buildSummaryView(envelope);
  if (view === null) return null;
  return (
    <section
      aria-labelledby="result-summary-title"
      className="flex flex-col gap-3 rounded-xl border border-border-strong bg-panel p-panel shadow-sm"
    >
      <h2 id="result-summary-title" className="m-0 text-ui text-text">
        {view.title}
      </h2>
      <dl className="m-0 grid grid-cols-1 gap-2 min-[560px]:grid-cols-2">
        {view.rows.map((row) => (
          <div
            key={row.key}
            data-key={row.key}
            data-tone={row.tone}
            className="flex flex-col gap-0.5 rounded-lg border border-border-row bg-inset px-3 py-2"
          >
            <dt className="flex items-center gap-2 text-caption text-text-muted">
              <span aria-hidden="true" className={`inline-block size-1.5 rounded-full ${DOT_TONE[row.tone]}`} />
              {row.label}
            </dt>
            <dd className={`m-0 text-body-md font-semibold ${VALUE_TONE[row.tone]}`}>
              {/\d/.test(row.value) ? <span className="font-mono">{row.value}</span> : row.value}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
