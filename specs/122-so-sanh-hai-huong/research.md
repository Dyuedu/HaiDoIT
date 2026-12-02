# Research: #122

### TanStack/query — `QueryClient.fetchQuery` / `prefetchQuery`

- **Link**: https://github.com/TanStack/query/blob/89bb0820d8cf4b0ffd4819af6534c8c4057607db/packages/query-core/src/queryClient.ts
- **Cách làm**: Cache khóa theo query key; `fetchQuery` trả ngay dữ liệu còn tươi trong cache, chỉ gọi mạng khi cũ; `prefetchQuery` gọi trước và bỏ qua kết quả để màn sau đọc từ cache.
- **Lấy gì**: Khóa theo URL của API, tải trước khi người dùng chọn vai trò đối chiếu, màn đổi vai trò đọc thẳng từ cache.
- **Không lấy**: Cả thư viện (thêm dependency, đổi cách mọi màn tải số); staleTime/GC: cache chỉ sống trong một lần mở trang, số chỉ đổi theo snapshot mỗi đêm. Chỉ giữ kết quả `ok`.
