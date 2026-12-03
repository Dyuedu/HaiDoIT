/**
 * Chép chữ vào clipboard, trả `true` chỉ khi chép được thật.
 *
 * Clipboard API chỉ có trong ngữ cảnh an toàn (HTTPS, localhost) và có thể bị từ chối (trình duyệt nhúng của
 * Zalo/Facebook, quyền trang). Khi đó thử cách cũ: chọn chữ trong một textarea ẩn rồi `execCommand("copy")`.
 * Cả hai cách đều hỏng thì trả `false` để màn hình hiện chữ cho người dùng tự chép, không báo "đã chép" sai.
 */
export async function copyText(text: string): Promise<boolean> {
  const api = typeof navigator === "undefined" ? undefined : navigator.clipboard;
  if (api && typeof api.writeText === "function") {
    try {
      await api.writeText(text);
      return true;
    } catch {
      // Bị từ chối: thử cách vùng chọn bên dưới.
    }
  }
  return copyViaSelection(text);
}

function copyViaSelection(text: string): boolean {
  if (typeof document === "undefined" || typeof document.execCommand !== "function") return false;
  const area = document.createElement("textarea");
  area.value = text;
  area.setAttribute("readonly", "");
  area.style.position = "fixed";
  area.style.top = "0";
  area.style.left = "0";
  area.style.opacity = "0";
  const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  document.body.appendChild(area);
  area.focus();
  area.select();
  try {
    return document.execCommand("copy") === true;
  } catch {
    return false;
  } finally {
    area.remove();
    previous?.focus();
  }
}
