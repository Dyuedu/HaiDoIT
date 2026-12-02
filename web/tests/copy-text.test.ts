import { afterEach, describe, expect, it, vi } from "vitest";

import { copyText } from "@/lib/clipboard";

function setClipboard(value: unknown) {
  Object.defineProperty(navigator, "clipboard", { value, configurable: true });
}

function setExecCommand(impl: ((cmd: string) => boolean) | undefined) {
  Object.defineProperty(document, "execCommand", { value: impl, configurable: true, writable: true });
}

afterEach(() => {
  setClipboard(undefined);
  setExecCommand(undefined);
});

describe("copyText: chỉ báo đã chép khi chép thật", () => {
  it("dùng Clipboard API khi có", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    setClipboard({ writeText });
    await expect(copyText("abc")).resolves.toBe(true);
    expect(writeText).toHaveBeenCalledWith("abc");
  });

  it("không có Clipboard API (http, trình duyệt nhúng) thì chép qua vùng chọn", async () => {
    setClipboard(undefined);
    let selected = "";
    const exec = vi.fn((cmd: string) => {
      selected = String(document.getSelection?.() ?? "") || (document.activeElement as HTMLTextAreaElement | null)?.value || "";
      return cmd === "copy";
    });
    setExecCommand(exec);
    await expect(copyText("https://haidoit.io.vn/co-van?role=backend")).resolves.toBe(true);
    expect(exec).toHaveBeenCalledWith("copy");
    expect(selected).toBe("https://haidoit.io.vn/co-van?role=backend");
    expect(document.querySelector("textarea")).toBeNull();
  });

  it("Clipboard API từ chối thì thử cách vùng chọn", async () => {
    setClipboard({ writeText: vi.fn().mockRejectedValue(new DOMException("denied", "NotAllowedError")) });
    const exec = vi.fn(() => true);
    setExecCommand(exec);
    await expect(copyText("abc")).resolves.toBe(true);
    expect(exec).toHaveBeenCalledWith("copy");
  });

  it("cả hai cách đều hỏng thì trả false", async () => {
    setClipboard(undefined);
    setExecCommand(() => false);
    await expect(copyText("abc")).resolves.toBe(false);
    setExecCommand(() => {
      throw new Error("not supported");
    });
    await expect(copyText("abc")).resolves.toBe(false);
  });
});
