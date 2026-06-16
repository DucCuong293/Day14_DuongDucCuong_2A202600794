# Individual Reflection - Đinh Hoàng Nam (2A202600884)

## Engineering Contribution
- Phụ trách Golden Dataset và SDG design với 60 test cases có `expected_retrieval_ids`.
- Thiết kế hard cases cho prompt injection, out-of-context, ambiguous questions, conflicting information, multi-turn, latency stress và cost efficiency.
- Đảm bảo mỗi case có metadata `type`, `difficulty`, `category`, `must_include`, `must_not_include` để evaluator có thể chấm định lượng.

## Technical Depth
- Hiểu retrieval evaluation cần tách khỏi generation evaluation: nếu chunk sai thì answer đúng chỉ là may mắn.
- Hit Rate cho biết có lấy được ít nhất một tài liệu đúng trong top-k; MRR cho biết tài liệu đúng xuất hiện sớm hay muộn.
- Hard cases giúp phát hiện lỗi mà fact-check đơn giản không bắt được, ví dụ deprecated source và boundary condition.

## Problem Solving
- Tạo bộ case cân bằng giữa easy, medium và hard để benchmark không bị thiên lệch.
- Thêm conflict case TC-035 để kiểm tra khả năng ưu tiên current policy thay vì deprecated FAQ.
- Thêm abstention cases TC-051 và TC-052 để bắt lỗi hallucination khi context không có thông tin.
