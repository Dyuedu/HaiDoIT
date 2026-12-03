# Research: cách các bộ cào tin nhận ra remote, hybrid (#164)

## speedyapply/JobSpy, commit `c1be997b61d6acefec8328f5f56c968ceef7e28a`

Repo công khai gom tin từ Indeed, ZipRecruiter, Naukri, Bayt, HelloWork…

- `jobspy/indeed/util.py`, hàm `is_job_remote`: remote chỉ khi nguồn gắn thuộc tính remote **và không** gắn hybrid. Không đọc chữ mô tả. Lấy: trường có cấu trúc của nguồn đi trước, và hybrid thắng remote khi cả hai có. Khớp thứ tự (a) của ta (ITviec `jobs.work_model`) và luật "vừa remote vừa onsite thì hybrid".
- `jobspy/hellowork/__init__.py`: `is_remote="Télétravail complet" in label`; chỉ "remote hoàn toàn" mới tính, "télétravail partiel" (kết hợp) thì không. Lấy: remote một phần không được đếm là remote; cụm "fully remote" và "hybrid" phải tách nhau.
- `jobspy/naukri/__init__.py`: khi không có tín hiệu thì gán `"Work from office"` (`work_from_home_type=work_mode or "Work from office"`). Không lấy: đây đúng là lỗi AC 2 cấm (tin không nêu bị đếm là onsite). Ta dùng `unstated`.
- `jobspy/ziprecruiter/__init__.py`: `is_remote=any("REMOTE" in t.name for t in job.locationTypes)` gộp REMOTE và REMOTE_OPTIONAL. Không lấy: gộp "tùy chọn" vào remote làm dòng "hỗ trợ làm việc từ xa khi cần" thành remote; ta dùng danh sách hedge.

## Kết luận

JobSpy dựa vào trường cấu trúc của từng nguồn và không có luật chữ cho mô tả tiếng Việt, nên cụm hybrid, onsite, hedge và che cụm kỹ thuật là của ta, dựng trên bộ cụm đo từ dữ liệu thật (danh sách người dùng đã duyệt) và kiểm bằng test dương tính giả (`tests/domain/test_gh164_work_model.py`). Không có mã nào được chép từ JobSpy.

## Đợt review (2026-12-01): độ chính xác của cụm chữ

Chạy luật đầu (cụm trơn) trên 1.942 JD thật: khoảng một nửa trong 35 lượt khớp là sai (hybrid lakehouse, on-site deployment, tên công ty Remote...). Không có repo công khai nào đáng lấy thêm cho tiếng Việt (xem trên); luật mới đòi ngữ cảnh làm việc, đo lại ở `tdd.md`.
