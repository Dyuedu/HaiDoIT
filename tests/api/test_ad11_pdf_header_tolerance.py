"""AD-11 — dung sai tiêu đề PDF theo ISO 32000 §7.5.2 (fix/pdf-header-tolerance).

PDF spec cho phép tiêu đề %PDF- xuất hiện trong 1024 byte đầu (không nhất thiết tại byte 0).
Nhiều công cụ thực tế (Adobe Acrobat, Canva, Word export) thêm BOM UTF-8 hoặc comment trước
tiêu đề. Các test này đảm bảo:
  - BOM + %PDF-  → được nhận (200)
  - newline + %PDF-  → được nhận (200)
  - header đúng byte 0 → vẫn được nhận (200, hành vi cũ không đổi)
  - header SAU 1024 byte → bị từ chối (415 cv_unsupported_type)
  - file hoàn toàn không có %PDF- → bị từ chối (415)
"""

import hashlib

from test_ad11_tai_cv_khong_file_tam import (
    _app,
    _assert_error,
    _body,
    _call,
    _chunks,
    _file,
)

from haido_core.config import CV_SIGNATURES

_SIG = CV_SIGNATURES["application/pdf"]  # b"%PDF-"
_FILLER = b"x" * 100  # nội dung giả sau header


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def _pdf_bom(text: bytes = b"") -> bytes:
    """PDF với BOM UTF-8 trước %PDF- (Canva, một số tool xuất Word → PDF)."""
    return b"\xef\xbb\xbf" + _SIG + b"1.7\n" + text + _FILLER


def _pdf_leading_newlines(text: bytes = b"") -> bytes:
    """PDF với newline(s) trước %PDF- (một số trình tạo PDF Linux)."""
    return b"\n\n" + _SIG + b"1.4\n" + text + _FILLER


def _pdf_comment_before(text: bytes = b"") -> bytes:
    """PDF với comment % trước %PDF- (hợp lệ theo ISO 32000 §7.5.2)."""
    return b"% created by ExportTool\n" + _SIG + b"1.7\n" + text + _FILLER


def _pdf_header_at_byte0() -> bytes:
    """PDF chuẩn, %PDF- đúng tại byte 0."""
    return _SIG + b"1.7\n" + _FILLER


def _pdf_header_after_1024() -> bytes:
    """PDF với %PDF- sau 1024 byte đầu — phải bị từ chối."""
    return b"z" * 1025 + _SIG + b"1.4\n" + _FILLER


def _pdf_no_signature() -> bytes:
    """Bytes tự nhận là PDF nhưng không có %PDF- ở đâu cả."""
    return b"garbage data, no pdf header here " + _FILLER


# ---------------------------------------------------------------------------
# RED → GREEN: BOM trước header
# ---------------------------------------------------------------------------


def test_ad11_pdf_co_bom_utf8_truoc_header_duoc_chap_nhan() -> None:
    """PDF với BOM UTF-8 (\\xef\\xbb\\xbf) trước %PDF- phải được nhận (200)."""
    app = _app()
    data = _pdf_bom()
    ex = _call(app, _chunks(_body(_file(data))))
    assert ex.status == 200, ex.raw
    assert ex.json["sha256"] == hashlib.sha256(data).hexdigest()


def test_ad11_pdf_co_newline_truoc_header_duoc_chap_nhan() -> None:
    """PDF với newline(s) trước %PDF- phải được nhận (200)."""
    app = _app()
    data = _pdf_leading_newlines()
    ex = _call(app, _chunks(_body(_file(data))))
    assert ex.status == 200, ex.raw


def test_ad11_pdf_co_comment_truoc_header_duoc_chap_nhan() -> None:
    """PDF với comment % trước %PDF- (ISO 32000 §7.5.2) phải được nhận (200)."""
    app = _app()
    data = _pdf_comment_before()
    ex = _call(app, _chunks(_body(_file(data))))
    assert ex.status == 200, ex.raw


# ---------------------------------------------------------------------------
# Hành vi cũ không đổi
# ---------------------------------------------------------------------------


def test_ad11_pdf_header_tai_byte0_van_duoc_chap_nhan() -> None:
    """PDF chuẩn với %PDF- tại byte 0 vẫn được nhận bình thường."""
    app = _app()
    data = _pdf_header_at_byte0()
    ex = _call(app, _chunks(_body(_file(data))))
    assert ex.status == 200, ex.raw


# ---------------------------------------------------------------------------
# Từ chối đúng: header quá xa hoặc không tồn tại
# ---------------------------------------------------------------------------


def test_ad11_pdf_header_sau_1024_byte_bi_tu_choi() -> None:
    """PDF với %PDF- xuất hiện SAU byte 1024 phải bị từ chối (415)."""
    app = _app()
    ex = _call(app, _chunks(_body(_file(_pdf_header_after_1024()))))
    _assert_error(ex, 415, "cv_unsupported_type")


def test_ad11_pdf_khong_co_chu_ky_bi_tu_choi() -> None:
    """File khai là PDF nhưng không có %PDF- ở đâu cả → phải bị từ chối (415)."""
    app = _app()
    ex = _call(app, _chunks(_body(_file(_pdf_no_signature()))))
    _assert_error(ex, 415, "cv_unsupported_type")
