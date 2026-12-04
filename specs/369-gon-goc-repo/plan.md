# Implementation Plan: Gọn gốc repo

**Branch**: `feat/362-363-minio-bronze` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Dời, xóa thư mục bằng `git mv` và `git rm`, rồi sửa các chỗ trỏ tới. Không dời package code nào: `haido_core`, `haido_api`, `web`, `scraper` giữ nguyên, nên import, Dockerfile, image không đổi.

## Project Structure

```text
_bmad-output/planning-artifacts/DOD.md                     -> docs/DOD.md
_bmad-output/.../ux-HaiDoIT-2026-11-03/DESIGN.md           -> docs/design/DESIGN.md
_bmad-output/.../ux-HaiDoIT-2026-11-03/EXPERIENCE.md       -> docs/design/EXPERIENCE.md
_bmad-output/                                              xóa (tag archive/bmad)
haido_pipeline/                                            xóa
prototype/, reports/, research/                            -> docs/prototype/, docs/reports/, docs/research/
loadtest/                                                  -> tools/loadtest/
.github/pull_request_template.md, .github/workflows/deploy.yml, .dockerignore, .cursor/rules/sdd-tdd.mdc
CLAUDE.md, pyproject.toml, docs/templates/README.md, docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md
deploy/compose.loadtest.yml, tools/gates/check_gates.py, tools/loadtest/README.md, tools/loadtest/k6/baseline.js
web/app/globals.css, web/app/components/map/map-3d.module.css
tests/deploy/test_gh342_do_tai_baseline.py                  # K6 = tools/loadtest/k6
tests/tools/test_gh369_goc_repo.py                          # mới
```
