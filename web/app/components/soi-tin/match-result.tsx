import Link from "next/link";

import type { CheckView } from "@/lib/posting-view";

const CHIP = "rounded-md border border-border-chip bg-panel px-2.5 py-1 text-caption text-text-secondary";
const BUTTON =
  "inline-flex min-h-target items-center justify-center rounded-md border border-border-chip px-4 text-ui text-text-secondary transition-colors hover:border-selected hover:text-text";

interface MatchResultProps {
  view: CheckView;
  /** Đã bấm "Chỉ xem so sánh" ở khung không có hồ sơ. */
  dismissedPanel: boolean;
  onDismissPanel: () => void;
  /** So với thị trường (#125) và dấu hiệu cần kiểm (#126): hiện khi có hồ sơ hoặc đã bấm "Chỉ xem so sánh" (#124 AC4). */
  extra?: React.ReactNode;
  /** Khối tóm tắt (#389): khối đầu tiên của kết quả, hiện cùng lúc với `extra` (nó tóm tắt cả so sánh và dấu hiệu). */
  summary?: React.ReactNode;
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-2 rounded-xl border border-border bg-panel p-panel">
      <h2 className="m-0 text-ui text-text">{title}</h2>
      {children}
    </section>
  );
}

/** Kết quả khớp (#237): mức khớp và đếm theo nhóm, từng kỹ năng, đầu CV, hai mục đang hoàn thiện, chân trang. */
export function MatchResult({ view, dismissedPanel, onDismissPanel, extra, summary }: MatchResultProps) {
  const showPanel = !view.hasProfile && !dismissedPanel;
  const showPending = view.hasProfile || dismissedPanel;
  return (
    <div className="flex flex-col gap-4">
      {showPending && summary}

      {view.notice && <p className="m-0 text-body-md text-text-secondary">{view.notice}</p>}

      {view.level !== null && (
        <p className="m-0 text-body-md text-text">
          Mức khớp: <strong className="font-mono">{view.level}</strong>
        </p>
      )}
      {view.groups.length > 0 && (
        <ul className="m-0 flex list-none flex-wrap gap-2 p-0" aria-label="Số kỹ năng theo nhóm">
          {view.groups.map((g) => (
            <li key={g.group} className={CHIP}>
              {g.label}: <span className="font-mono">{g.countText}</span>
            </li>
          ))}
        </ul>
      )}

      {view.sections.map((section) => (
        <Section key={section.group ?? "all"} title={section.label}>
          <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
            {section.skills.map((skill) => (
              <li key={skill.code} className="flex flex-wrap items-baseline justify-between gap-x-3 text-body-md text-text">
                <span>{skill.name}</span>
                <span className="flex items-baseline gap-3 text-caption text-text-muted">
                  {skill.mark && <span className="text-text-secondary">{skill.mark}</span>}
                  <span className="font-mono text-footer">{skill.rateText}</span>
                </span>
              </li>
            ))}
          </ul>
        </Section>
      ))}

      {view.cvFirst.length > 0 && (
        <section className="flex flex-col gap-2">
          <h2 className="m-0 text-ui text-text">Nên đưa lên đầu CV</h2>
          <ul className="m-0 flex list-none flex-wrap gap-2 p-0">
            {view.cvFirst.map((name) => (
              <li key={name} className={CHIP}>
                {name}
              </li>
            ))}
          </ul>
        </section>
      )}

      {view.nextSteps.length > 0 && (
        <section aria-labelledby="next-steps-title" className="flex flex-col gap-2 rounded-xl border border-border bg-panel p-panel">
          <h2 id="next-steps-title" className="m-0 text-ui text-text">
            Kỹ năng còn thiếu
          </h2>
          <p className="m-0 text-caption text-text-secondary">
            Xếp theo mức thị trường cần: cốt lõi trước, rồi phổ biến, rồi riêng công ty. Mỗi kỹ năng mở lộ trình học của vai trò và cấp bậc này.
          </p>
          <ol className="m-0 flex list-none flex-col gap-1.5 p-0">
            {view.nextSteps.map((step) => (
              <li
                key={step.code}
                className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 rounded-lg border border-border-row px-3 py-2 text-body-md text-text"
              >
                <span className="flex flex-wrap items-baseline gap-2">
                  <span>{step.name}</span>
                  {step.groupLabel && <span className={CHIP}>{step.groupLabel}</span>}
                  <span className="font-mono text-footer text-text-muted">{step.rateText}</span>
                </span>
                <Link
                  href={step.href}
                  aria-label={`Lộ trình học ${step.name}`}
                  className="inline-flex min-h-target items-center text-ui text-text-secondary underline underline-offset-2 hover:text-link-hover"
                >
                  Lộ trình học
                </Link>
              </li>
            ))}
          </ol>
        </section>
      )}

      {showPanel && (
        <section className="flex flex-col gap-3 rounded-xl border border-border-chip bg-panel p-panel">
          <h2 className="m-0 text-ui text-text">Chưa có kỹ năng nào của bạn để so</h2>
          <p className="m-0 text-body-md text-text-secondary">
            Hãy cho Hải Đồ IT biết bạn đã có kỹ năng nào để thấy mức khớp và kỹ năng còn thiếu.
          </p>
          <div className="flex flex-wrap gap-3">
            <Link href="/ho-so-ky-nang" className={BUTTON}>
              Đánh dấu kỹ năng
            </Link>
            <Link href="/co-van" className={BUTTON}>
              Tải CV
            </Link>
            <button type="button" onClick={onDismissPanel} className={BUTTON}>
              Chỉ xem so sánh
            </button>
          </div>
        </section>
      )}

      {showPending &&
        view.pending.map((p) => (
          <Section key={p.title} title={p.title}>
            <p className="m-0 text-body-md text-text-secondary">{p.text}</p>
          </Section>
        ))}

      {showPending && extra}

      <footer className="flex flex-col gap-2 border-t border-border pt-3 text-caption text-text-muted">
        <dl className="m-0 grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 gap-y-1">
          <dt>Số tin</dt>
          <dd className="m-0 font-mono text-footer text-text-secondary">{view.footer.nText}</dd>
          <dt>Cập nhật</dt>
          <dd className="m-0 font-mono text-footer text-text-secondary">{view.footer.snapshotDate}</dd>
          <dt>Nguồn</dt>
          <dd className="m-0 break-words text-text-secondary">{view.footer.sources}</dd>
        </dl>
        <p className="m-0 text-text-secondary">{view.footer.disclaimer}</p>
      </footer>
    </div>
  );
}
