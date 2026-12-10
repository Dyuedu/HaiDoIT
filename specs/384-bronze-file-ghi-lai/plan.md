# Implementation Plan: Bronze giữ được file raw bị ghi lại

**Branch**: `fix/384-bronze-file-ghi-lai` | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

## Summary

Đổi cách chọn dòng mới trong `scraper/bronze.py` từ watermark đếm dòng sang so hash nội dung với `payload` đã lưu. Không đổi layout, schema hay `daily.sh`.

## Technical Context

**Language/Version**: Python 3.13 (image scraper). **Dependencies**: không thêm (`hashlib` có sẵn, `pyarrow` đã có).

**Testing**: `cd scraper && python -m pytest tests/test_bronze.py -q`; `uv run pytest -q tests/deploy/test_gh363_bronze_daily.py`.

## Project Structure

```text
scraper/bronze.py                  # stored_hashes, export_postings, Result.skipped, main
scraper/tests/test_bronze.py       # test file ghi lại, đổi thứ tự, trùng dòng, part cũ, main
specs/363-bronze-parquet/          # cập nhật spec, data-model, tdd theo CLAUDE.md
```
