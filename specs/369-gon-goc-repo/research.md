# Research: Gọn gốc repo

## Quyết định

- Không dời code vào `src/`. Bố cục `src/` có lợi khi đóng gói thư viện (tránh import nhầm bản ở thư mục làm việc), nhưng Hải Đồ không phát hành package. Dời thì phải sửa Dockerfile, `alembic.ini`, CI, mọi lệnh `python -m haido_core...` mà không được gì.
- Giữ tài liệu ở `docs/`, công cụ ở `tools/`, theo bố cục quen thuộc của repo Python có app web.

## Các repo công khai đã đọc

- [fastapi/full-stack-fastapi-template @ c2a128a](https://github.com/fastapi/full-stack-fastapi-template/tree/c2a128a5298df9f0a86732a056139196b57d8942) (MIT): gốc có 6 thư mục không chấm (`backend/`, `frontend/`, `hooks/`, `img/`, `packages/`, `scripts/`), còn lại là file cấu hình, compose và tài liệu `.md`. **Lấy ý**: gốc chỉ có app và vài thư mục phụ. **Không lấy**: gộp code Python vào `backend/` (phải dời package, xem quyết định trên).
- [pypa/sampleproject @ 621e4974](https://github.com/pypa/sampleproject/tree/621e4974ca25ce531773def586ba3ed8e736b3fc) (MIT): bố cục `src/` cho package phát hành lên PyPI. **Không lấy**: Hải Đồ không phát hành package.
