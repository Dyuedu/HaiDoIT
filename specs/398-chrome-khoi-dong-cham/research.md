# Research: #398

| Nguồn | Lấy gì | Không lấy gì, vì sao |
|---|---|---|
| [ultrafunkamsterdam/nodriver @ 0233da5](https://github.com/ultrafunkamsterdam/nodriver/blob/0233da5bfbe98dc58341f0863526b6315a97e646/nodriver/core/browser.py) (`Browser.start`, bản 0.50.99 trên PyPI) | Xác nhận thời gian chờ cứng: `sleep(0.25)` rồi `for _ in range(5)` × `sleep(0.5)`; khi hỏng, Chrome vẫn chạy và instance đã nằm trong `util.get_registered_instances()`; `stop()` chỉ `terminate()` không chờ | Không vá thư viện (monkeypatch `Browser.start` dễ gãy khi lên bản) |
| [cdpdriver/zendriver @ a0fb978](https://github.com/cdpdriver/zendriver/blob/a0fb978bafbe790d381c061211d449cb55a2ebc8/zendriver/core/browser.py) (fork, bản 0.20.1) | Ý tưởng: `browser_connection_timeout`, `browser_connection_max_tries` cấu hình được, và `await self.stop()` khi kết nối hỏng | Không đổi sang zendriver: đổi thư viện chống bot của hai nguồn đang chạy ổn là rủi ro riêng; giữ nodriver ghim 0.50.99 |

Số đo tự làm trên VPS (10/12/2026), thời gian tới khi `/json/version` trả lời, cùng cờ nodriver: Chrome 158 profile mới lần đầu 2,07 s, profile ITviec cũ lần đầu 3,32 s, lần sau 1,0–1,2 s; Chrome 157 profile mới lần đầu 3,86 s.
