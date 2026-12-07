import Link from "next/link";
import { useId } from "react";

import { NOT_STORED_NOTE, textCounter } from "@/lib/posting-view";

interface PasteFormProps {
  text: string;
  onTextChange: (text: string) => void;
  onSubmit: () => void;
  /** Đang đọc tin: khóa nút. */
  reading: boolean;
}

/** Ô dán tin (#237): nhãn, bộ đếm ký tự, dòng "không được lưu" và nút Soi tin. Quá trần thì khóa nút và nêu giới hạn. */
export function PasteForm({ text, onTextChange, onSubmit, reading }: PasteFormProps) {
  const id = useId();
  const counter = textCounter(Array.from(text).length);
  const empty = text.trim().length === 0;
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (!reading && !counter.over && !empty) onSubmit();
      }}
      className="flex flex-col gap-3"
    >
      <label htmlFor={id} className="text-ui text-text">
        Dán nội dung tin tuyển dụng
      </label>
      <textarea
        id={id}
        value={text}
        onChange={(event) => onTextChange(event.target.value)}
        rows={8}
        aria-describedby={`${id}-note`}
        className="min-h-40 w-full min-w-0 rounded-lg border border-border-chip bg-inset p-3 text-body-md text-text"
      />
      <div id={`${id}-note`} className="flex flex-col gap-1 text-caption text-text-muted">
        <span className="font-mono text-footer">{counter.text}</span>
        {counter.limitNote && <span className="text-amber">{counter.limitNote}</span>}
        <span>{NOT_STORED_NOTE}</span>
        <Link href="/chinh-sach-du-lieu" className="w-fit underline underline-offset-4">
          Chính sách dữ liệu
        </Link>
      </div>
      <div>
        <button
          type="submit"
          disabled={reading || counter.over || empty}
          className="inline-flex min-h-target items-center justify-center rounded-md border border-primary bg-primary px-4 text-ui font-medium text-primary-ink transition-opacity hover:opacity-90 active:translate-y-px disabled:cursor-not-allowed disabled:opacity-50"
        >
          Soi tin
        </button>
      </div>
    </form>
  );
}
