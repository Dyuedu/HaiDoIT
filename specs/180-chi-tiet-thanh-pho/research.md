# Research: hình response chi tiết thành phố (#180)

Ngày 03/12/2026.

## lukebarousse/Python_Data_Analytics_Course

- Link: https://github.com/lukebarousse/Python_Data_Analytics_Course/blob/efeea590e6eb00b57690d3320ddbc3e354117870/3_Project/1_EDA_Intro.ipynb
- Lấy: cách tách phần "có ghi" khỏi phần "không ghi" khi tính tỷ lệ remote (cột `job_work_from_home` có giá trị thiếu, giá trị thiếu không bị gộp vào "không remote"), và tỷ lệ nhóm vai trò trong một lát cắt địa lý. Ở đây tin không ghi kiểu làm việc là `unstated`, không phải `onsite`, và ngưỡng chỉ đếm tin có ghi.
- Không lấy: tính tỷ lệ bằng `groupby` lúc đọc (AD-7 cấm; số đã do `aggregate` ghi); gộp thiếu vào một nhóm; không có ngưỡng mẫu (notebook tính cả nhóm vài tin, còn ta ẩn dưới 30).

## Trong repo

- `city-shares` (#93, #163, #280): cách chọn snapshot (`_latest_readable`), quy ước mã ô, `low_sample_shown` theo `n` của ô.
- `newcomer-roles` (#144): `level_share` trên ô nhóm `entry` chia ô mọi cấp.
- `skill-roles` (#166): cỡ mẫu của phép đo khác `n` của ô nằm ở `meta.cells[...].n_by_measure` (`skill_count`); `work_model_stated` làm tương tự.
