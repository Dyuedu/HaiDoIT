# Data model: Bronze giữ được file raw bị ghi lại

Không đổi bảng, cột hay revision Alembic của Postgres. Không đổi layout hay schema Parquet trên lake.

Đổi nghĩa:

- `bronze/postings/.../part-<k>.parquet` chỉ chứa dòng mà nội dung chưa từng có cho nguồn đó. Một ngày có thể có 0 dòng postings dù crawler chạy, khi mọi tin không đổi nội dung; sự có mặt của tin trong ngày nằm ở `listings`.
- `line_no`: vị trí dòng trong file redacted của lượt ghi, không còn là khóa liên tục toàn nguồn. Khóa logic của một dòng postings là `source` + SHA-256 của `payload`.
