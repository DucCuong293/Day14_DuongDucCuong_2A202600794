# Individual Reflection - Bùi Như Kiệt (2A202600895)

## Engineering Contribution
- Phụ trách failure analysis, root-cause analysis và action plan trong `analysis/failure_analysis.md`.
- Phân cụm lỗi V1 theo prompt injection, deprecated source, boundary condition, evidence handling và faithfulness wording.
- Viết 5 Whys cho ba lỗi đại diện: TC-035, TC-044 và TC-030.

## Technical Depth
- Hiểu hallucination không chỉ đến từ LLM generation mà còn từ retrieval, ranking, chunk metadata và prompt guardrail.
- Phân biệt lỗi retrieval miss, answer relevancy thấp, faithfulness thấp và judge disagreement.
- Nhìn release gate như một cơ chế DevOps: không chỉ hỏi "có hay hơn không" mà còn hỏi "có đáng release không".

## Problem Solving
- Dùng failure reasons từ `benchmark_results.json` để truy vết lỗi thay vì đánh giá cảm tính.
- Đề xuất fix có thể kiểm chứng: status-aware reranking, guardrail routing, threshold-specific generation rules.
- Sau khi áp dụng fix, V2 đạt 100% pass rate và hard-case pass rate 100%.
