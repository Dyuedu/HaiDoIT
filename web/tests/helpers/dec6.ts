/**
 * DEC-6 (#132): câu trên màn không có chữ số; số nằm trong ô số riêng.
 * Ô số: bảng, phần tử `data-number-cell` (vd. "Tính trên 52 tin", dòng số của từng cặp), khung "Nguồn và lưu ý",
 * và dòng "Chưa đủ dữ liệu (X/30)" mà AC bắt in số (`data-testid` kết thúc bằng `not-enough`).
 * Mọi `h1`, `h2`, `h3`, `p` còn lại là câu, kể cả câu nằm trong danh sách.
 */
function isSourceNotes(node: Element): boolean {
  const section = node.closest("section[aria-labelledby]");
  const id = section?.getAttribute("aria-labelledby");
  return Boolean(id && section?.ownerDocument.getElementById(id)?.textContent?.trim() === "Nguồn và lưu ý");
}

export function sentencesWithDigits(root: ParentNode): string[] {
  const hits: string[] = [];
  for (const node of root.querySelectorAll("h1, h2, h3, p")) {
    if (node.closest("table, [data-number-cell], [data-testid$='not-enough']") || isSourceNotes(node)) continue;
    const text = node.textContent ?? "";
    if (/\d/.test(text)) hits.push(text);
  }
  return hits;
}
