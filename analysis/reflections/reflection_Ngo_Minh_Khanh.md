# Individual Reflection - Ngô Minh Khánh (2A202600953)

## Engineering Contribution
- Phụ trách async benchmark runner, latency measurement, token accounting và cost estimation.
- `BenchmarkRunner` chạy theo batch để giảm tổng thời gian nhưng vẫn tránh spike request nếu dùng live judge.
- Mỗi result lưu latency, prompt tokens, completion tokens, total tokens và estimated cost.

## Technical Depth
- Hiểu trade-off giữa speed và reliability: batch size lớn giúp nhanh hơn nhưng dễ đụng rate limit khi gọi LLM thật.
- P95 latency quan trọng hơn average latency vì phản ánh worst-user-experience trong tail cases.
- Cost per case giúp quyết định khi nào dùng full live judge và khi nào dùng heuristic pre-filter.

## Problem Solving
- Tối ưu runner để 60 cases chạy trong dưới 1 giây ở offline mode.
- Báo cáo V2: avg latency 0.0575s, P95 latency 0.0677s, cost per case khoảng $0.0000405.
- Đề xuất giảm 30% chi phí bằng stratified smoke suite và chỉ gọi live judge cho uncertainty cases.
