# Research: Dấu hiệu cần kiểm (#126)

| Repo (commit) | Lấy | Không lấy, vì sao |
|---|---|---|
| [KatalystSoftware/job-posting-red-flags@792af1d](https://github.com/KatalystSoftware/job-posting-red-flags/tree/792af1d892ed4d737f3c5ff5cf6ee59e97f532b2) (extension đánh dấu chỗ đáng chú ý trong tin LinkedIn) | Ý tưởng trích đúng đoạn chữ đã tìm thấy cạnh dấu hiệu (highlight theo đoạn), thay vì một nhãn chung. Ở đây là `fee_mentions`, `contact_quotes`. | Gửi cả HTML của tin lên một worker bên ngoài và nhận lại HTML đã chèn nhãn: trái AD-11 (chữ dán không rời đường đọc một lần) và đưa phán xét cho model. |
| [Erfaniaa/fake-job-posting-detection@3cac8a5](https://github.com/Erfaniaa/fake-job-posting-detection/tree/3cac8a592650423d728312d62eac69dec4a00fd4) (phân loại tin "fake" bằng học sâu) | Không lấy gì về cách làm. | Ra một nhãn kết luận về tin: trái FR-31 ("dấu hiệu là gợi ý để tự kiểm tra", cấm "tin giả"), và không tất định (AD-26, #247). |

Kết luận: danh sách cố định, luật tất định trên sự kiện đóng, mỗi dấu hiệu nêu sự kiện và để người dùng tự kiểm.
