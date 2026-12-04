# Implementation Plan: Test màn chi tiết thành phố theo AC của #116

**Branch**: `gh-182-man-chi-tiet-thanh-pho` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Không thêm code sản phẩm. Hai file test và một helper, viết cùng đợt với #182 (xem `specs/182-man-chi-tiet-thanh-pho/plan.md`, `research.md`).

## Technical Context

**Testing**: `cd web && npx vitest run tests/fr34-city-detail-view.test.ts tests/fr34-city-detail-screen.test.tsx`; `npx vitest run`.

## Project Structure

```text
web/tests/fr34-city-detail-view.test.ts           # mới
web/tests/fr34-city-detail-screen.test.tsx        # mới
web/tests/helpers/city-detail.ts                  # mới
```
