# Data model: cặp kỹ năng (#117)

## Migration `0017_haido_skill_pairs` (nối `0016_merge_user_data_language`, head duy nhất)

### `haido.stat_skill_pairs` (bảng mới)

| Cột | Kiểu | Ghi chú |
|---|---|---|
| snapshot_id | FK `snapshots`, khóa chính | |
| role | text, khóa chính | mã vai trò, không có `all` |
| skill_a | text, khóa chính | mã kỹ năng, `skill_a < skill_b` |
| skill_b | text, khóa chính | |
| n_both | integer | số cụm đã quét có cả hai; CHECK `n_both >= 1` và `n_both <= n_scanned` |
| n_scanned | integer | số cụm đã quét của ô entry toàn quốc (mẫu số), bằng `n_scanned` của `stat_skill_rates` ở cùng ô |
| vocab_version | text | phiên bản từ vựng khi đếm |

CHECK: `ck_stat_skill_pairs_order` (`skill_a COLLATE "C" < skill_b COLLATE "C"`: thứ tự điểm mã như `sorted()` của Python; so theo locale của DB làm `ab_testing` đứng sau `abap` và chặn nhầm hàng đúng, lỗi này đã gặp ở `tests/tools/test_gh342_loadtest_seed.py`), `ck_stat_skill_pairs_sparse` (`n_both >= 1`), `ck_stat_skill_pairs_scanned` (`n_both <= n_scanned`).

Chỉ ô entry toàn quốc, số năm `any`; thưa; vai trò có `n_scanned` dưới `min_sample` không có hàng. Không có khóa ngoại tới `stat_cells` (như `stat_language_shares`); `replace_stats` kiểm `n_scanned` không vượt `n` của ô entry. `replace_stats` xóa rồi ghi bảng này trong cùng giao dịch với các bảng `stat_*` khác (cùng chỗ với `stat_language_shares`).

Hạ cấp bỏ bảng. Không đổi bảng nào khác, không đổi cấu hình (`rules.toml`, `classify.toml`), không đổi `REGISTRY.md`.

## Đợt 2026-12-09 (#191)

`haido.job_posting_facts` thêm hai cột `salary_vnd_month` (integer, NULL được) và `salary_version` (text, NULL được), revision `0019_haido_fact_salary`. Không đổi bảng hay cột nào khác của issue này. Xem `specs/191-luong-theo-cap/data-model.md`.
