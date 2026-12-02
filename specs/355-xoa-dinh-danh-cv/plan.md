# Implementation Plan: #355

**Date**: 2026-12-02 | **Spec**: [spec.md](spec.md)

```text
haido_core/extract/redact.py                        # Mới: redact_cv_text
haido_core/extract/advisor.py                       # Gọi redact_cv_text trước _build_prompt; log số lượng
web/app/components/advisor/cv-advisor-form.tsx      # Câu đồng ý
tests/core/test_gh355_redact_cv.py                  # Mới
web/tests/advisor-cv-roadmap.test.tsx               # Thêm test câu đồng ý
```

Spec cũ có file bị đụng: `cv-advisor-roadmap`, #350 (`advisor.py`), #119 (`cv-advisor-form.tsx`).
