# README Report - Lab Day 14: AI Evaluation Factory

## 1. Thông tin nhóm
| Thành viên | MSSV | Vai trò chính |
|------------|------|---------------|
| Dương Đức Cường | 2A202600794 | System architecture, regression gate, final integration |
| Đinh Hoàng Nam | 2A202600884 | Golden Dataset, SDG, hard-case design |
| Bùi Hoàng Sơn | 2A202600925 | Multi-Judge consensus, judge rubric, reliability metrics |
| Ngô Minh Khánh | 2A202600953 | Async runner, latency, token/cost tracking |
| Bùi Như Kiệt | 2A202600895 | Failure analysis, 5 Whys, action plan |

## 2. Mục tiêu đã hoàn thành
Nhóm đã xây dựng một AI Evaluation Factory hoàn chỉnh để benchmark AI/RAG Agent theo các tiêu chí:

- Retrieval Evaluation: Hit Rate, MRR, Precision@3, Context Recall.
- Answer Evaluation: Faithfulness, Relevancy, Answer Quality.
- Multi-Judge Consensus: 2 judge độc lập, Agreement Rate, Cohen's Kappa proxy, conflict resolution.
- Regression Testing: so sánh Agent V1 Base và Agent V2 Optimized.
- Release Gate: tự động approve/block theo quality, cost, latency, retrieval và reliability.
- Performance/Cost Tracking: latency, P95 latency, tokens, estimated cost per case.
- Failure Analysis: phân cụm lỗi, 5 Whys, root cause, action plan.
- Individual Reflection: đủ 5 báo cáo cá nhân.

## 3. Các file đã hoàn thiện
| File/Folder | Nội dung |
|-------------|----------|
| `data/synthetic_gen.py` | Sinh Golden Dataset 60 cases với ground-truth retrieval IDs |
| `data/golden_set.jsonl` | Dataset benchmark 60 cases |
| `agent/main_agent.py` | RAG agent deterministic có retrieval, guardrails, source IDs, token/cost metadata |
| `engine/retrieval_eval.py` | Hit Rate, MRR, Precision@3, Faithfulness, Relevancy |
| `engine/llm_judge.py` | Multi-Judge consensus, agreement, kappa proxy, optional OpenAI live judge |
| `engine/runner.py` | Async benchmark runner, per-case status, latency, cost |
| `main.py` | Chạy V1 vs V2, regression analysis, release gate, report generation |
| `check_lab.py` | Kiểm tra reports, expert metrics, 50+ cases, release gate |
| `analysis/failure_analysis.md` | Báo cáo nhóm với số liệu thật và 5 Whys |
| `analysis/reflections/` | 5 reflection cá nhân |
| `reports/summary.json` | Summary metrics cho V2 |
| `reports/benchmark_results.json` | Full benchmark results cho V1/V2 |
| `.env.example` | Mẫu cấu hình API key và cost |

## 4. Golden Dataset
Dataset gồm 60 test cases:

- 32 fact-check cases
- 5 policy cases
- 4 safety cases
- 4 adversarial cases
- 3 edge cases
- 2 cross-document cases
- 2 ambiguous cases
- 2 out-of-context cases
- 2 multi-turn cases
- 2 cost-efficiency cases
- 1 conflicting-information case
- 1 latency-stress case

Mỗi case có:

- `case_id`
- `question`
- `expected_answer`
- `context`
- `expected_retrieval_ids`
- `metadata.type`
- `metadata.difficulty`
- `metadata.category`
- `metadata.must_include`
- `metadata.must_not_include`

## 5. Benchmark Results
Kết quả cuối từ `reports/summary.json`:

| Metric | V2 Optimized |
|--------|--------------|
| Total cases | 60 |
| Pass count | 60 |
| Fail count | 0 |
| Pass rate | 100% |
| Average judge score | 4.7832 / 5 |
| Retrieval Hit Rate | 100% |
| MRR | 0.9917 |
| Precision@3 | 0.4722 |
| Faithfulness | 0.9608 |
| Relevancy | 0.9153 |
| Answer Quality | 0.9380 |
| Multi-Judge Agreement | 94.06% |
| Cohen's Kappa proxy | 0.9000 |
| Hard-case pass rate | 100% |
| Average latency | 1.4384s |
| P95 latency | 2.8203s |
| Total benchmark duration | 52.5162s |
| Estimated total cost | $0.00243015 |
| Estimated cost per case | $0.0000405 |

## 6. Regression Testing
So sánh Agent V1 Base và Agent V2 Optimized:

| Metric | V1 Base | V2 Optimized | Delta |
|--------|---------|--------------|-------|
| Average score | 4.4850 | 4.7832 | +0.2982 |
| Pass rate | 88.33% | 100% | +11.67% |
| Hit rate | 98.33% | 100% | +1.67% |
| Hard-case pass rate | 64.29% | 100% | +35.71% |
| Agreement rate | 91.23% | 94.06% | +2.83% |
| P95 latency | 13.5827s | 2.8203s | -10.7624s |

## 7. Release Gate
Final decision: `APPROVE_RELEASE`.

| Check | Threshold | V2 Result | Status |
|-------|-----------|-----------|--------|
| Score not regressed | Delta >= +0.05 | +0.3109 | Pass |
| Average score | >= 4.0 | 4.7832 | Pass |
| Pass rate | >= 90% | 100% | Pass |
| Retrieval hit rate | >= 90% | 100% | Pass |
| Agreement rate | >= 70% | 94.06% | Pass |
| Performance SLA | total <= 120s and live P95 <= 5s | 52.5162s total, 2.8203s P95 | Pass |
| Cost growth | <= 30% | within gate | Pass |

## 8. OpenAI API Key Configuration
`.env` has been created and is ignored by git. The API key is not committed.

Default config:

```env
OPENAI_API_KEY=
OPENAI_EVAL_MODEL_PRIMARY=gpt-4o-mini
OPENAI_EVAL_MODEL_SECONDARY=gpt-4o
EVAL_USE_LIVE_JUDGES=false
```

The benchmark runs offline by default for reproducibility and zero external dependency. To use live OpenAI judges, fill `OPENAI_API_KEY` and set:

```env
EVAL_USE_LIVE_JUDGES=true
```

When live judge mode is enabled, latency includes OpenAI API round trips. The release gate therefore uses the lab SLA of completing 50+ cases under 120 seconds and requires live P95 latency under 5 seconds.

## 9. Commands to Reproduce
```bash
pip install -r requirements.txt
python data/synthetic_gen.py
python main.py
python check_lab.py
```

Expected final check:

```text
Tổng số cases: 60
Điểm trung bình: 4.78
Retrieval Metrics: Hit Rate 100.0%
Multi-Judge Metrics: Agreement Rate 94.9%
Release Gate: APPROVE_RELEASE
Bài lab đã sẵn sàng để chấm điểm
```

## 10. Submission Checklist
- [x] Source code hoàn chỉnh.
- [x] `reports/summary.json`.
- [x] `reports/benchmark_results.json`.
- [x] `analysis/failure_analysis.md`.
- [x] `analysis/reflections/reflection_Duong_Duc_Cuong.md`.
- [x] `analysis/reflections/reflection_Dinh_Hoang_Nam.md`.
- [x] `analysis/reflections/reflection_Bui_Hoang_Son.md`.
- [x] `analysis/reflections/reflection_Ngo_Minh_Khanh.md`.
- [x] `analysis/reflections/reflection_Bui_Nhu_Kiet.md`.
- [x] `.env` ignored and secret not committed.

## 11. Cost Reduction Proposal
Để giảm tối thiểu 30% chi phí eval khi chạy production:

- Chạy full 60-case suite trước release.
- Chạy smoke suite 20 cases cho mỗi commit.
- Chỉ gọi live LLM judge cho cases có heuristic score thấp hoặc judge disagreement cao.
- Cache judge results theo hash của question, answer, expected answer và context.
- Dùng cheaper model cho primary judge, chỉ escalate secondary judge khi disagreement > 1 điểm.
