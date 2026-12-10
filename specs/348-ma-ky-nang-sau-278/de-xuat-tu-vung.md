# Đề xuất từ vựng cho #348 (đã duyệt 2026-12-10)

Nguồn: `tools/vocab/skill_gaps.py` trên prod, snapshot 2026-12-10 (`gaps-2026-12-10.json`): 6.261 tin IT trong cửa sổ 60 ngày, 1.065 khóa kỹ năng từ 20 tin, 581 khóa đã có mã trước đợt này. Quyết định đã duyệt nằm ở `quyet-dinh-2026-12-10.json`.

Tóm tắt: 326 dòng quyết định: 8 mã mới (thẻ của site làm bí danh), 56 thẻ thành cách viết của mã có sẵn, 262 thẻ loại trừ có lý do, 0 thẻ ghép; `scan_skip` thêm 10 khóa (kể cả `lanh dao`, #340); `leadership` thêm 6 bí danh nói đúng kỹ năng.

## 1. Mã mới (8)

| Mã | Tên (en / vi) | Thẻ gắn vào |
|---|---|---|
| `maven` | Maven / Maven | maven |
| `juniper` | Juniper / Juniper | juniper |
| `wordpress` | WordPress / WordPress | wordpress |
| `testrail` | TestRail / TestRail | testrail |
| `notion` | Notion / Notion | notion |
| `sharepoint` | SharePoint / SharePoint | sharepoint |
| `power_apps` | Power Apps / Power Apps | power apps |
| `wireframing` | Wireframing / Thiết kế wireframe | miro, balsamiq, axure |

`miro`, `balsamiq`, `axure` cùng vào `wireframing`: ba công cụ vẽ khung giao diện, JD nhắc chúng để nói về việc vẽ wireframe.

## 2. Thẻ thành cách viết của mã có sẵn (56): 15 thẻ nhiều tin nhất

| Thẻ | Tin | Mã |
|---|---:|---|
| Japanese IT Communication | 41 | `japanese` |
| UI-UX | 37 | `ui_design` |
| mạng | 30 | `networking` |
| Tiếng Anh giao tiếp | 28 | `english` |
| Bash Shell | 27 | `bash` |
| English communication skills | 27 | `english` |
| Make | 27 | `workflow_automation` |
| Product Design | 27 | `ui_design` |
| hệ điều hành Windows | 26 | `windows` |
| LINQ | 26 | `csharp` |
| máy in | 26 | `helpdesk` |
| Vulnerability Assessment | 26 | `penetration_testing` |
| Gemini | 25 | `llm` |
| Linux Server | 25 | `linux` |
| OCR | 25 | `computer_vision` |

## 3. Thẻ loại trừ (262): lý do và 15 thẻ nhiều tin nhất

| Lý do | Số thẻ |
|---|---:|
| địa điểm, không phải kỹ năng | 223 |
| thẻ danh mục của TopCV ("Việc làm … tại …"), không phải kỹ năng | 15 |
| chức danh, không phải kỹ năng | 8 |
| từ chung, không chỉ ra kỹ năng cụ thể | 4 |
| thẻ ngành nghề của site, không phải kỹ năng | 2 |
| thẻ lĩnh vực, không phải kỹ năng | 2 |
| thẻ lĩnh vực, mơ hồ giữa Android và iOS | 1 |
| thiết bị, không phải kỹ năng | 1 |
| kỹ năng chung, không chỉ ra ngôn ngữ | 1 |
| tên tổ chức, mơ hồ (Apache HTTP, Kafka, Spark…) | 1 |
| tên vai trò, không phải kỹ năng | 1 |
| lĩnh vực nghiệp vụ (phần mềm nhân sự), không phải kỹ năng | 1 |
| công việc presales chung, không phải kỹ năng cụ thể | 1 |
| thẻ ngành nghề, không phải kỹ năng | 1 |

| Thẻ | Tin | Lý do |
|---|---:|---|
| Bridge Engineer | 41 | chức danh, không phải kỹ năng |
| Phường Bồ Đề - Hà Nội | 39 | địa điểm, không phải kỹ năng |
| Phường Hồng Hà - Hà Nội | 35 | địa điểm, không phải kỹ năng |
| Xã Thanh Trì - Hà Nội | 35 | địa điểm, không phải kỹ năng |
| Phường Văn Miếu - Quốc Tử Giám - Hà Nội | 34 | địa điểm, không phải kỹ năng |
| Điện/Tự động hoá | 33 | thẻ ngành nghề của site, không phải kỹ năng |
| Phường Phú Thượng - Hà Nội | 33 | địa điểm, không phải kỹ năng |
| Phường Phúc Lợi - Hà Nội | 33 | địa điểm, không phải kỹ năng |
| Phường Thanh Liệt - Hà Nội | 33 | địa điểm, không phải kỹ năng |
| Phường Việt Hưng - Hà Nội | 33 | địa điểm, không phải kỹ năng |
| Phường Yên Sở - Hà Nội | 33 | địa điểm, không phải kỹ năng |
| Xã An Khánh - Hà Nội | 33 | địa điểm, không phải kỹ năng |
| Xã Dương Hòa - Hà Nội | 33 | địa điểm, không phải kỹ năng |
| Xã Thiên Lộc - Hà Nội | 33 | địa điểm, không phải kỹ năng |
| Phường Tây Tựu - Hà Nội | 32 | địa điểm, không phải kỹ năng |

## 4. `scan_skip` (10 khóa)

`lanh dao`, `mang`, `make`, `ad`, `index`, `dashboards`, `scalability`, `ung dung ai`, `bao mat du lieu`, `theo doi tien do`.

Các khóa này vẫn tra được thẻ của site nhưng không được quét trong văn bản JD vì quá chung (`mang`, `make`, `ad`, `index`) hoặc là cụm câu chữ của JD (`bao mat du lieu`, `theo doi tien do`). `lanh dao` thuộc #340: đứng riêng nó là "ban lãnh đạo", "chuyên gia, lãnh đạo nội bộ".

## 5. `leadership` (#340)

Thêm bí danh: `tu duy lanh dao`, `kinh nghiem lanh dao`, `vai tro lanh dao`, `lanh dao nhom`, `lanh dao doi`, `dan dat nhom`. Bí danh cũ giữ nguyên.
