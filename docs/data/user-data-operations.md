# Vận hành CV, dữ liệu công khai và thử nghiệm

[#361](https://github.com/Dyuedu/HaiDoIT/issues/361) ưu tiên CV và hồ sơ. Áp dụng migration trước khi chạy API.
Workflow deploy build hai image scraper từ cùng SHA với API, web và warehouse. Sau khi API và web khỏe, deploy ghi tag
vào `.scraper-tag` để lượt đêm dùng đúng hai image đã kéo. Có thể build cục bộ từ gốc repo bằng Compose. Hai Dockerfile dùng
cùng thư mục cấu hình chính sách và crawler trong core. Lệnh crawler cũ có bộ chuyển tiếp.

## Chính sách và gỡ tin

Trang chính sách đọc nhóm, ngày và email trong `scraper/data_policy.json`. Danh sách nguồn lấy từ rules kho. User-Agent của
crawler đọc cùng file. Sau khi xác minh URL đúng với nguồn, người theo dõi hộp thư ghi thời điểm nhận, có múi giờ.

    python -m haido_core.cli record-removal --source itnavi --url https://itnavi.example/job/abc --received-at 2026-12-07T08:00:00+07:00
    python -m haido_core.cli reply-removal --id 1 --responded-at 2026-12-07T09:00:00+07:00

Lệnh thứ hai ghi thời điểm phản hồi mà người vận hành đã gửi. Nếu có yêu cầu gỡ mới sau lần aggregate, publish từ chối.
Chạy lại aggregate của snapshot đang mở rồi publish. Trang vai trò render HTML từ API tỷ trọng của snapshot đang được phục vụ.

## Nạp corpus lịch sử

Chạy migration head, chọn ngày ghi nhận và provenance đã đối chiếu. Trường `text_provenance` trong từng dòng có quyền ưu tiên.
Ghi checksum và số dòng CLI in vào bằng chứng nghiệm thu #92. Lệnh không sửa bảng quan sát hằng ngày.

    python -m haido_core.cli import-seed --input <corpus.jsonl> --snapshot <YYYY-MM-DD> --default-provenance <raw-or-rewritten_en>

## Ngân sách và thử nghiệm

Đặt `HAIDO_EXTRACT_BUDGET_DATABASE_URL` ở cả API và scraper, bằng DSN riêng có quyền ghi `haido.extract_usage`.
`HAIDO_EXTRACT_BUDGET_REQUIRED=1` yêu cầu kết nối ledger trước khi gửi request. Trần và đơn giá nằm trong
`config/extract_budget.json`. Rà đơn giá khi đổi model, rồi đo usage thật với bộ CV mẫu trước khi mở cho người dùng.

Phiên thử nghiệm dùng `HAIDO_EVAL_DATABASE_URL` với quyền đọc ghi hai bảng `haido.eval_*`.
Với DB ngoài VPS, API cần `HAIDO_ALLOW_EVAL_REMOTE_WRITE=1`. Vào bằng `/co-van?mode=eval&role=backend`.
Link Hồ sơ kỹ năng và Soi tin có thể tiếp tục cùng phiên trong tab đang dùng. Bộ so sánh là nội dung mẫu tĩnh, nhóm cần rà soát trước khi thu dữ liệu thật. Xuất nội bộ bằng DSN chỉ đọc.

    python -m haido_core.steps.evaluation > evaluation.csv

## Backup ngoài VPS

Cấp bucket S3 riêng tư và quyền list, head/get, put, delete giới hạn dưới prefix `haidoit/`. Cài AWS CLI và PostgreSQL client
ít nhất bằng major version server. Đặt `backup.env` cạnh `daily.sh`, theo `deploy/backup.env.example`. Sau migration eval,
đặt `HAIDO_BACKUP_EVAL=1` để lịch kiểm ngày có thử nghiệm.

    python3 backup.py run --category warehouse --day 2026-12-07
    python3 backup.py verify --category warehouse --day 2026-12-07

Tải đúng object đã xác minh, phục hồi bằng pg_restore vào database thử nghiệm riêng rồi đối chiếu snapshot và số dòng.
Ghi ngày, checksum và kết quả vào issue. Giữ thông tin kết nối trong biến môi trường.

## Bằng chứng ITnavi

Lấy ba đêm liên tiếp sau deploy từ log và bảng quan sát. Ghi ngày, listed, complete, số tin mất so với lượt hoàn chỉnh trước
và tỷ lệ mất. Cả ba lượt phải hoàn chỉnh, số tin lệch trong phạm vi 10% và tỷ lệ mất mỗi đêm dưới 10%.

    python -m haido_core.steps.itnavi_evidence --through <YYYY-MM-DD>
