import type { LanguageSharesView } from "@/lib/language-shares-view";
import { LANGUAGE_NOTE } from "@/lib/language-shares-view";

const SEGMENT_COLORS: Readonly<Record<string, string>> = {
  required: "bg-selected",
  plus: "bg-amber",
  absent: "bg-border-chip",
};

/**
 * Mục "Ngoại ngữ" (#178): với tiếng Anh và tiếng Nhật, một thanh ba phần (Bắt buộc, Điểm cộng, Không nhắc), một bảng cùng số, số tin và
 * ngày snapshot. Mọi con số đến từ API (AD-22): độ rộng đoạn thanh là `flex-grow` bằng chính tỷ trọng. Dưới ngưỡng mẫu chỉ có dòng
 * "Chưa đủ dữ liệu (X/30)". Thanh là hình mô tả bằng `aria-label`; bảng là bản đọc được bằng bàn phím và trình đọc màn hình. Không cuộn ngang
 * ở 360 px: bảng `table-fixed` ba cột, chữ tự xuống dòng.
 */
export function LanguageSharesSection({ view }: { view: LanguageSharesView }) {
  return (
    <div className="flex flex-col gap-4">
      {view.notEnoughText ? (
        <p role="status" data-testid="language-not-enough" className="m-0 min-h-target text-body-md text-amber">
          {view.notEnoughText}
        </p>
      ) : (
        <ul aria-label="Ngoại ngữ theo mức yêu cầu" className="m-0 flex list-none flex-col gap-4 p-0">
          {view.lines.map((line) => (
            <li
              key={line.language}
              data-testid={`language-${line.language}`}
              className="flex min-w-0 flex-col gap-3 rounded-xl border border-border bg-panel px-4 py-3"
            >
              <h3 className="m-0 text-body-md font-semibold text-text">{line.name}</h3>
              <div
                role="img"
                aria-label={line.summary}
                className="flex h-4 w-full min-w-0 overflow-hidden rounded-md border border-border"
              >
                {line.parts.map((part) => (
                  <span
                    key={part.key}
                    data-part={part.key}
                    className={`block h-full min-w-0 ${SEGMENT_COLORS[part.key]}`}
                    style={{ flexGrow: part.grow, flexShrink: 1, flexBasis: 0 }}
                  />
                ))}
              </div>
              <table className="w-full table-fixed border-collapse text-caption">
                <caption className="sr-only">{`${line.name}: số tin và tỷ trọng theo mức`}</caption>
                <thead>
                  <tr className="text-left text-text-muted">
                    <th scope="col" className="min-h-target py-1 pr-2 font-normal">
                      Mức
                    </th>
                    <th scope="col" className="min-h-target py-1 pr-2 text-right font-normal">
                      Số tin
                    </th>
                    <th scope="col" className="min-h-target py-1 text-right font-normal">
                      Tỷ trọng
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {line.parts.map((part) => (
                    <tr key={part.key} className="border-t border-border">
                      <th scope="row" className="min-h-target break-words py-2 pr-2 text-left font-normal text-text-secondary">
                        <span aria-hidden="true" className={`mr-2 inline-block size-3 rounded-sm align-middle ${SEGMENT_COLORS[part.key]}`} />
                        {part.label}
                      </th>
                      <td className="min-h-target py-2 pr-2 text-right font-mono text-mono text-text">{part.countText}</td>
                      <td className="min-h-target py-2 text-right font-mono text-mono text-text">{part.percentText}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </li>
          ))}
        </ul>
      )}
      {view.readText && (
        <p data-testid="language-read" className="m-0 break-words font-mono text-footer text-text-muted">
          {view.readText}
        </p>
      )}
      <p className="m-0 max-w-[68ch] text-caption text-text-quiet">{LANGUAGE_NOTE}</p>
      <p data-testid="language-sample" className="m-0 break-words font-mono text-footer text-text-muted">
        {view.nText} · Cập nhật {view.dateText} · {view.sourcesText}
      </p>
    </div>
  );
}
