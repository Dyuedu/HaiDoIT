# Research: Gom thứ tự topo thành các phần có thứ tự

Ngày xem: 2026-12-01.

- [networkx/networkx @ ada19dd](https://github.com/networkx/networkx/blob/ada19dd8000ec550fd45cf72841c416319dc568d/networkx/algorithms/dag.py): `lexicographical_topological_sort(G, key)` cho thứ tự topo theo khóa; `topological_generations` gom nút thành lớp theo độ sâu. Lấy: một thứ tự topo toàn cục theo khóa rồi tách thành phần (ở đây phần là chủ đề), không sắp lại trong từng phần. Không lấy: chia lớp theo độ sâu của đồ thị, vì chặng của lộ trình là chủ đề khai báo sẵn (đã kiểm cạnh luôn sang chủ đề sau); và không thêm thư viện (AD-1). Phép 8 đã có sẵn (#139) nên không viết thuật toán mới.
