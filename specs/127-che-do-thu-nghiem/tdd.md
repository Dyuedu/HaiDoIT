# Red–Green

## RED 2026-12-06

pytest tests/api/test_fr41_evaluation.py: lỗi thu thập vì chưa có tầng lưu và xuất phiên.

Vitest tests/fr41-evaluation.test.tsx: 1 failed do màn Cố vấn mở trước khảo sát.

## GREEN cục bộ 2026-12-07

Test khảo sát đầu trước mount Cố vấn và API qua PostgreSQL đã qua. Cần nghiệm thu đường dùng thật và phạm vi các màn ngoài Cố vấn.

## RED điều hướng thử nghiệm 2026-12-07

Vitest xác nhận Hồ sơ kỹ năng trước đó render trực tiếp ngay cả khi có mode=eval.

## GREEN điều hướng thử nghiệm 2026-12-07

Chrome 360×640 mở phiên tại Cố vấn, sang Hồ sơ mà không lặp khảo sát đầu, trở lại Cố vấn và hoàn tất cùng phiên. Soi tin nhận lớp thử nghiệm khi URL chứa mode=eval.
