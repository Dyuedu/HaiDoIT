import guides from "../../../lib/study-guides.json";

interface StudyStage {
  title: string;
  goal: string;
  learn: string;
  lab: string;
  done: string;
  resources: { title: string; url: string }[];
}

const guidesByRole: Readonly<Partial<Record<string, StudyStage[]>>> = guides;

export function StudyGuide({ role }: { role: string }) {
  const stages = guidesByRole[role];
  if (!stages?.length) return null;

  return (
    <section aria-labelledby="study-guide" className="flex flex-col gap-3 rounded-xl border border-border bg-panel p-panel">
      <h2 id="study-guide" className="m-0 text-section text-text">Kế hoạch học và thực hành</h2>
      <p className="m-0 text-body-md text-text-secondary">
        Mở từng chặng để xem nội dung học, tài liệu miễn phí và cách tự kiểm tra.
      </p>
      <ol className="m-0 flex list-none flex-col gap-2 p-0">
        {stages.map((stage) => (
          <li key={stage.title}>
            <details className="rounded-lg border border-border-row px-3">
              <summary className="min-h-target cursor-pointer py-3 text-body-md font-semibold text-text">{stage.title}</summary>
              <div className="flex flex-col gap-3 border-t border-border-row py-3 text-body-md text-text-secondary">
                <dl className="m-0 grid gap-3">
                  <div><dt className="font-semibold text-text">Mục tiêu</dt><dd className="m-0">{stage.goal}.</dd></div>
                  <div><dt className="font-semibold text-text">Nội dung học</dt><dd className="m-0">{stage.learn}.</dd></div>
                  <div><dt className="font-semibold text-text">Bài thực hành</dt><dd className="m-0">{stage.lab}.</dd></div>
                  <div><dt className="font-semibold text-text">Tự kiểm tra</dt><dd className="m-0">{stage.done}.</dd></div>
                </dl>
                <ul aria-label="Tài liệu cho chặng" className="m-0 flex list-none flex-col gap-2 p-0">
                  {stage.resources.map(({ title, url }) => (
                    <li key={url}><a href={url} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-target items-center text-primary underline underline-offset-4 hover:text-link-hover">{title}</a></li>
                  ))}
                </ul>
              </div>
            </details>
          </li>
        ))}
      </ol>
    </section>
  );
}
