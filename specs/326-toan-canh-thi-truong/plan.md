# Implementation Plan: #326 sửa sau khi mở lại

**Branch**: `feat/final-1112` | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

## Tóm tắt

Chuyển hai phép tính của câu nhận định (#338) về máy chủ thành hai trường mới của `market-overview`; thêm ngày vào ba chỉ số còn lại; ghi số tin cho mọi nhóm dưới ngưỡng ở cột và biểu đồ hai phía.

## File sửa

| File | Thay đổi |
|---|---|
| `haido_api/schemas/market.py` | Thêm `OverviewCityLead`; `MarketOverviewData.experience_open`, `city_lead` |
| `haido_api/market_overview.py` | `EXPERIENCE_OPEN_SHARE`, `LEANING_NAMES`, `_city_lead`; tính `experience_open` |
| `docs/api/openapi.json` | Sinh lại (`HAIDO_UPDATE_OPENAPI=1`) |
| `web/tests/fixtures/market-overview.json` | Sinh lại từ bản giả |
| `web/lib/market-overview.ts` | Kiểu và bộ kiểm hợp đồng cho hai trường mới |
| `web/lib/market-overview-view.ts` | Ngày ở mọi chỉ số; ghi chú số tin cho cột `null_data`; biểu đồ hai phía giữ vai trò dưới ngưỡng, có `dim`/`note`; câu nhận định đọc `experience_open`, `city_lead` |
| `web/app/components/insights/overview/charts.tsx` | Biểu đồ hai phía hiện ghi chú số tin, mờ dòng dưới ngưỡng |
| `web/app/components/insights/overview/market-overview-screen.tsx` | Bảng số của cột năm và hai phía có ghi chú |

## Test

| File | Thay đổi |
|---|---|
| `tests/api/test_ad22_market_overview.py` | 4 test mới cho `experience_open`, `city_lead` |
| `web/tests/fr338-market-overview-takeaways.test.tsx` | Thay 3 test tự tính bằng 5 test đọc cờ máy chủ |
| `web/tests/us-a11-ad22-toan-canh.test.tsx` | AC1 kiểm ngày ở mọi chỉ số; AC3 đếm vai trò có tin; 2 test AC5 mới |
