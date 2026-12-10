import type { PostingCheckEnvelope } from "@/lib/posting";
import { buildMarketComparison } from "@/lib/market-comparison-view";

interface MarketComparisonProps {
  /** Envelope của `GET /api/v1/posting-check` (bước hai). Mục dùng `data.market` và `meta`. */
  envelope: PostingCheckEnvelope;
}

/**
 * Mục "So với tin tương tự" (#125): số năm, số kỹ năng và lương của tin so với tin cùng vai trò và cấp bậc. Chỉ in số của API (AD-22).
 * Mọi dòng trung tính (`data-tone="neutral"`), không có `role="alert"`: tin không ghi lương là sự thật, không phải cảnh báo.
 */
export function MarketComparison({ envelope }: MarketComparisonProps) {
  const view = buildMarketComparison(envelope);
  return (
    <section className="flex flex-col gap-2 rounded-xl border border-border bg-panel p-panel" aria-labelledby="market-comparison-title">
      <h2 id="market-comparison-title" className="m-0 text-ui text-text">
        {view.title}
      </h2>
      {view.ready ? (
        <>
          <table className="w-full border-collapse text-body-md">
            <caption className="sr-only">{view.title}</caption>
            <thead className="sr-only">
              <tr>
                <th scope="col">Thước đo</th>
                <th scope="col">So sánh</th>
                <th scope="col">Chi tiết</th>
              </tr>
            </thead>
            <tbody>
              {view.rows.map((row) => (
                <tr key={row.key} data-tone={row.tone} className="border-t border-border first:border-t-0">
                  <th scope="row" className="py-1.5 pr-3 text-left font-normal text-text">
                    {row.label}
                  </th>
                  <td className="py-1.5 pr-3 font-mono text-text">{row.value}</td>
                  <td className="py-1.5 text-caption text-text-muted">{row.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {view.explain && <p className="m-0 text-caption text-text-secondary">{view.explain}</p>}
          {view.payNote && (
            <p data-testid="market-pay-note" data-pay-note className="m-0 text-caption text-text-secondary">
              {view.payNote}
            </p>
          )}
          {view.verdictNote && <p className="m-0 text-body-md text-text-secondary">{view.verdictNote}</p>}
        </>
      ) : (
        <p className="m-0 text-body-md text-text-secondary">{view.pendingText}</p>
      )}
    </section>
  );
}
