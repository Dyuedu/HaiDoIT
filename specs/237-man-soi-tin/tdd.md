# TDD: Màn "Soi tin" (#233, #236, #237)

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Lệnh (từ `web/`):

```text
npx vitest run tests/gh237-soi-tin-view.test.ts tests/gh233-gh236-gh237-soi-tin-screen.test.tsx
```

## Các hành vi

1. Bộ đếm "1.240 / 20.000 ký tự"; vượt 20.000 thì `over` và có câu nêu giới hạn.
2. Mỗi lý do `not_posting`, `too_short`, `not_it` có một câu riêng và đều nói không tìm thấy tin; tin thật không bị từ chối.
3. Có hồ sơ: mức khớp, đếm có/tổng theo nhóm, "✓ Có"/"✗ Thiếu", "% tin nhắc", đầu CV. Không hồ sơ: nhóm và tỷ lệ, không mức khớp, không dấu, không đếm có/tổng.
4. `not_enough_data` và `no_skills` có câu riêng; `not_enough_data` vẫn liệt kê kỹ năng không nhóm.
5. `market` và `warnings` `not_ready` thành hai mục "đang hoàn thiện" không số; chân trang có số tin, ngày snapshot, nguồn, câu "không phải lời khuyên".
6. Lỗi: 413 (nêu giới hạn, không Thử lại), 503 và 429 (có Thử lại; 429 dặn đợi), 404 `unknown_cell`, `unreadable`.
7. Màn: form, đang đọc (`aria-live`), đổi cấp hoặc vai trò chỉ gọi lại `posting-check`, tin không phải tin không gọi `posting-check`, ba lối khi không hồ sơ, "Chỉ xem so sánh", không có câu khuyên nộp, ba trạng thái lỗi có Thử lại chạy đúng bước.

## Đợt #237 RED (2026-12-06, chạy thật)

Hai file test (33 test) viết trước, `web/lib/posting-view.ts` và `web/app/components/soi-tin/` chưa có: **2 file failed, 0 test chạy được** (33 test chưa được thu thập). Lý do: `Failed to resolve import "@/lib/posting-view"` và `"@/app/components/soi-tin/soi-tin-screen"` vì module chưa tồn tại. Đây là RED ở mức module, chưa phải từng assertion.

Sau khi có code, lần chạy đầu của hai file: **17 failed** (toàn bộ test của file màn) vì các matcher `toBeInTheDocument`, `toBeDisabled`, `toHaveValue`, `toHaveAttribute`, `toHaveTextContent` của jest-dom không có trong dự án (`Invalid Chai property`). Sửa test sang assertion thuần của Vitest, không sửa code.

## Đợt #237 GREEN (2026-12-06)

- Hai file test: **33 passed** (2 file).
- `npx vitest run` toàn bộ: 49 file, **637 passed**.
- `npx tsc --noEmit`: lần đầu 2 lỗi kiểu trong file test màn (index `meta.cells` và ép kiểu `skills`); sửa bằng cách gõ kiểu fixture là `PostingCheckEnvelope`, sau đó sạch.
- `npm run lint`: sạch. `npm run build`: thành công, có route `/soi-tin`.
- `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24`: 10 pass, 0 skipped, 0 failed.
- Không sửa Python nên không chạy pytest.

## Đợt review fixes RED (2026-12-06, chạy thật)

Lý do: sửa theo review (Thử lại theo `error.retryable`, ngày cập nhật ở lỗi 404, thông báo cho trình đọc màn hình, cấp tiêu đề liền mạch, test chạy đua và test lỗi chặt hơn). Test viết trước, thêm 8 test mới vào hai file (41 test), bỏ assertion tautology `footer.textContent` chứa "Số tin" (thay bằng kiểm ô số tin là số), siết test "đổi cấp" (đếm lời gọi `fetch` thật, đúng 2 rồi đúng 3).

Chạy cùng lệnh: **4 failed, 37 passed**.
- `invalid_query` retryable=false vẫn ra `retry: true` (`errorView` bỏ qua `error.retryable`).
- 404 `unknown_cell` không có "Cập nhật: 03/11/2026" (`FailureNotice` không chuyển `snapshotDate`).
- Không có vùng `role="status"` khi kết quả sẵn sàng.
- Kết quả còn 6 tiêu đề h3 (nhảy cấp h1 sang h3).

Các test mới khác xanh ngay vì code đã đúng: chạy đua check cũ về sau (chặn bằng `run` id), dán khi đang đọc, 429 và lỗi mạng ở bước đọc, 429 ở bước kiểm, 404 không có Thử lại, tiêu đề từ chối là h2.

## Đợt review fixes GREEN (2026-12-06)

Sửa `errorView(error)` (bỏ tham số `_step`, `retry` theo `error.retryable`), `FailureNotice` chuyển `snapshotDate`, thêm `<div role="status" className="sr-only">` một câu ("Đã có kết quả soi tin." hoặc tiêu đề từ chối; bỏ `role="status"` ở khối từ chối), tiêu đề trong `match-result.tsx` từ h3 sang h2.
- Hai file test: **41 passed**.

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `web/tests/gh233-gh236-gh237-soi-tin-screen.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

- Đợt 2026-12-08 (#124 AC4): ghép vào màn Soi tin; `warnings` của `posting-check` dựng bằng `posting_warnings.build_warnings` ở cả nguồn giả và `stat`; mục chờ "đang hoàn thiện" bỏ khỏi `posting-view.ts`. Xem `specs/124-soi-tin-chi-xem-so-sanh/`.

- Đợt 2026-12-08 (#387, #388, #389): `posting-view.ts` thêm `nextSteps` và `learningPathHref` (#387); `match-result.tsx` nhận khối tóm tắt làm khối đầu (#389) và vẽ mục "Kỹ năng còn thiếu"; các test màn cũ không đổi tên và vẫn xanh.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
