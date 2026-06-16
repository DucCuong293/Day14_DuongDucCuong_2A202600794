# Individual Reflection - Dương Đức Cường (2A202600794)

## Engineering Contribution
- Thiết kế kiến trúc end-to-end cho evaluation factory: dataset, runner, evaluator, judge, regression gate và report artifacts.
- Tích hợp `main.py` để chạy baseline V1 và candidate V2, sinh `reports/summary.json` và `reports/benchmark_results.json`.
- Xây release gate tự động dựa trên avg score, pass rate, retrieval hit rate, agreement rate, latency và cost growth.

## Technical Depth
- Hiểu MRR là chỉ số đo vị trí của relevant chunk đầu tiên, quan trọng hơn hit rate khi nhiều chunk cùng xuất hiện.
- Dùng agreement rate và Cohen's Kappa proxy để kiểm tra reliability giữa hai judge độc lập.
- Phân biệt quality regression và cost regression: V2 được approve vì tăng score +0.3109, pass rate đạt 100%, P95 latency giảm, và cost growth vẫn nằm trong gate.

## Problem Solving
- Khi V2 ban đầu chỉ đạt 93.3% pass, đã phân tích từng failure reason thay vì nới threshold.
- Sửa các lỗi routing giữa top-3 docs, guardrail cho evidence-tampering và conflict handling cho deprecated FAQ.
- Kết quả cuối: 60/60 pass, hit rate 100%, agreement rate 94.89%, release gate approve.
