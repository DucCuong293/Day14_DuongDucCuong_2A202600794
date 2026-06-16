# Individual Reflection - Bùi Hoàng Sơn (2A202600925)

## Engineering Contribution
- Phụ trách Multi-Judge Consensus trong `engine/llm_judge.py`.
- Xây hai judge độc lập: accuracy-rubric judge và faithfulness-safety-rubric judge.
- Thêm conflict resolution: nếu hai judge lệch hơn 1 điểm, hệ thống dùng conservative weighted resolution thay vì trung bình đơn giản.

## Technical Depth
- Hiểu rủi ro khi chỉ dùng một judge: model bias, position bias, rubric drift và over-trust.
- Agreement rate đo mức đồng thuận trực tiếp giữa hai judge; Cohen's Kappa proxy giúp biểu diễn agreement sau khi quy về nhãn điểm.
- Position bias được kiểm tra bằng swap-style similarity hook để phát hiện khi judge ưu tiên response theo thứ tự thay vì nội dung.

## Problem Solving
- Thiết kế offline calibrated judge để benchmark vẫn chạy được khi chưa có API key.
- Vẫn hỗ trợ live judge nếu bật `EVAL_USE_LIVE_JUDGES=true` và điền `OPENAI_API_KEY`.
- Kết quả V2 đạt agreement rate 94.89%, đủ vượt release gate 70%.
