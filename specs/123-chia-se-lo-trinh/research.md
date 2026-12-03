# Research: #123

Không research repo ngoài: sửa lỗi trong luồng đã có. Cách nhận link khi hồ sơ trống đọc hồ sơ mới nhất từ `getProfileSnapshot()` trong callback sau khi tải bộ từ vựng (không trong effect của lần hydrate đầu, khi store còn trả hồ sơ rỗng của server), để không ghi đè hồ sơ thật.
