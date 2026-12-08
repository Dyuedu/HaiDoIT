import type { PostingCheckData, PostingReadData } from "@/lib/posting";
import { type ChecklistLine, type FactCell, buildWarningView } from "@/lib/posting-signals";

interface WarningChecklistProps {
  /** `envelope.data` của `GET /api/v1/posting-check` (bước hai): `warnings` và `level`. */
  check: PostingCheckData;
  /** `data` của `POST /api/v1/posting-reads` (bước một): trích dẫn và tin khớp, chỉ để hiện. */
  read: PostingReadData;
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-2 rounded-xl border border-border bg-panel p-panel" aria-label={title}>
      <h2 className="m-0 text-ui text-text">{title}</h2>
      {children}
    </section>
  );
}

function Cells({ cells }: { cells: FactCell[] }) {
  if (cells.length === 0) return null;
  return (
    <dl className="m-0 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-caption">
      {cells.map((c) => (
        <div key={c.label} className="contents">
          <dt className="text-text-muted">{c.label}</dt>
          <dd className="m-0 font-mono text-text">{c.value}</dd>
        </div>
      ))}
    </dl>
  );
}

const SUMMARY =
  "min-h-target cursor-pointer py-2 text-body-md text-text-secondary marker:text-text-muted focus-visible:outline-2 focus-visible:outline-selected";

function ChecklistItem({ item }: { item: ChecklistLine }) {
  return (
    <li className="flex flex-col gap-0.5 text-body-md text-text">
      <span className="flex items-baseline gap-2">
        <span className="rounded-md border border-border-chip px-2 py-0.5 text-caption text-text-secondary">{item.markText}</span>
        <span>{item.fact}</span>
      </span>
      <span className="text-caption text-text-muted">{item.check}</span>
    </li>
  );
}

/**
 * Mục "Dấu hiệu cần kiểm" của Soi tin (#126, #388): dấu hiệu đã kích hoạt đứng đầu kèm trích dẫn; dấu hiệu không kích hoạt hoặc chưa
 * đánh giá được gộp một dòng mở ra được; chi tiết thường có mà tin thiếu vẫn liệt kê, chi tiết tin có gộp một dòng; tin đã thu thập; câu
 * cố định của FR-31. Chỉ vẽ bản nhìn của `buildWarningView`; `warnings` còn `not_ready` thì không vẽ gì.
 */
export function WarningChecklist({ check, read }: WarningChecklistProps) {
  const view = buildWarningView(check, read);
  if (view === null) return null;
  return (
    <div className="flex flex-col gap-4">
      <Section title="Dấu hiệu cần tự kiểm">
        {view.noSignsText && <p className="m-0 text-body-md text-text-secondary">{view.noSignsText}</p>}
        {view.signs.map((sign) => (
          <article
            key={sign.code}
            aria-label={sign.title}
            className="flex flex-col gap-2 rounded-lg border border-amber-edge bg-panel p-3"
          >
            <h3 className="m-0 flex items-baseline gap-2 text-body-md text-text">
              <span className="rounded border border-amber-deep px-1.5 font-mono text-caption text-amber">{sign.label}</span>
              {sign.title}
            </h3>
            <Cells cells={sign.cells} />
            {sign.quotes.length > 0 && (
              <ul className="m-0 flex list-none flex-col gap-1 p-0" aria-label="Điều đã tìm thấy trong tin">
                {sign.quotes.map((q) => (
                  <li key={q}>
                    <q className="text-caption text-text-secondary">{q}</q>
                  </li>
                ))}
              </ul>
            )}
            <p className="m-0 text-caption text-text-secondary">{sign.action}</p>
          </article>
        ))}
        {view.others && (
          <details className="rounded-lg border border-border-row px-3">
            <summary className={SUMMARY}>{view.others.text}</summary>
            <ul className="m-0 flex list-none flex-col gap-1 p-0 pb-2 text-caption text-text-muted">
              {view.others.items.map((o) => (
                <li key={o.code} data-status={o.status}>
                  <span className="font-mono">{o.label}</span> {o.title}. {o.text}
                </li>
              ))}
            </ul>
          </details>
        )}
        <p className="m-0 text-caption text-text-secondary">{view.disclaimer}</p>
      </Section>

      <Section title="Chi tiết thường có">
        {view.missing.length > 0 && (
          <ul className="m-0 flex list-none flex-col gap-2 p-0">
            {view.missing.map((item) => (
              <ChecklistItem key={item.code} item={item} />
            ))}
          </ul>
        )}
        {view.present && (
          <details className="rounded-lg border border-border-row px-3">
            <summary className={SUMMARY}>{view.present.text}</summary>
            <ul className="m-0 flex list-none flex-col gap-2 p-0 pb-2">
              {view.present.items.map((item) => (
                <ChecklistItem key={item.code} item={item} />
              ))}
            </ul>
          </details>
        )}
        {view.salaryNote && <p className="m-0 text-caption text-text-secondary">{view.salaryNote}</p>}
      </Section>

      <Section title="Tin đã thu thập">
        <p className="m-0 text-body-md text-text-secondary">{view.collected.text}</p>
        {view.collected.kind === "match" && (
          <>
            <Cells cells={view.collected.cells} />
            {view.collected.url && (
              <a href={view.collected.url} target="_blank" rel="noopener noreferrer" className="text-ui text-text-secondary underline">
                Xem tin gốc
              </a>
            )}
          </>
        )}
      </Section>
    </div>
  );
}
