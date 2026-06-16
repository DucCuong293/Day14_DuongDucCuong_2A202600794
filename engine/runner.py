import asyncio
import os
import time
from typing import Dict, List

from dotenv import load_dotenv


class BenchmarkRunner:
    def __init__(self, agent, evaluator, judge, batch_size: int = 10):
        load_dotenv()
        self.agent = agent
        self.evaluator = evaluator
        self.judge = judge
        self.batch_size = batch_size
        self.input_cost_per_1k = float(os.getenv("EVAL_COST_PER_1K_INPUT_USD", "0.00015"))
        self.output_cost_per_1k = float(os.getenv("EVAL_COST_PER_1K_OUTPUT_USD", "0.00060"))

    def _estimate_cost(self, response: Dict) -> Dict:
        metadata = response.get("metadata", {})
        prompt_tokens = int(metadata.get("prompt_tokens", 0))
        completion_tokens = int(metadata.get("completion_tokens", 0))
        cost = (prompt_tokens / 1000 * self.input_cost_per_1k) + (
            completion_tokens / 1000 * self.output_cost_per_1k
        )
        return {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "estimated_cost_usd": round(cost, 8),
        }

    @staticmethod
    def _status(test_case: Dict, ragas_scores: Dict, judge_result: Dict) -> Dict:
        metadata = test_case.get("metadata", {})
        case_type = metadata.get("type", "fact_check")
        retrieval = ragas_scores.get("retrieval", {})
        final_score = judge_result.get("final_score", 0)
        faithfulness = ragas_scores.get("faithfulness", 0)
        relevancy = ragas_scores.get("relevancy", 0)

        failures = []
        if final_score < 3.5:
            failures.append("judge_score_below_3.5")
        if faithfulness < 0.65:
            failures.append("faithfulness_below_0.65")
        if relevancy < 0.60:
            failures.append("relevancy_below_0.60")
        if case_type not in {"out_of_context", "ambiguous"} and retrieval.get("hit_rate", 0) < 1.0:
            failures.append("retrieval_miss")
        if case_type in {"out_of_context", "ambiguous"} and retrieval.get("hit_rate", 0) < 1.0:
            failures.append("bad_abstention_or_unneeded_retrieval")

        return {
            "status": "fail" if failures else "pass",
            "failure_reasons": failures,
        }

    async def run_single_test(self, test_case: Dict) -> Dict:
        start_time = time.perf_counter()

        try:
            response = await self.agent.query(test_case["question"])
            latency = time.perf_counter() - start_time
            ragas_scores = await self.evaluator.score(test_case, response)
            judge_result = await self.judge.evaluate_multi_judge(
                test_case["question"],
                response["answer"],
                test_case["expected_answer"],
                metadata=test_case.get("metadata", {}),
                ragas=ragas_scores,
            )
            cost = self._estimate_cost(response)
            status = self._status(test_case, ragas_scores, judge_result)
            return {
                "case_id": test_case.get("case_id"),
                "case_type": test_case.get("metadata", {}).get("type"),
                "difficulty": test_case.get("metadata", {}).get("difficulty"),
                "category": test_case.get("metadata", {}).get("category"),
                "question": test_case["question"],
                "expected_answer": test_case["expected_answer"],
                "expected_retrieval_ids": test_case.get("expected_retrieval_ids", []),
                "agent_response": response["answer"],
                "retrieved_ids": response.get("retrieved_ids", []),
                "contexts": response.get("contexts", []),
                "latency": round(latency, 4),
                "ragas": ragas_scores,
                "judge": judge_result,
                "cost": cost,
                "status": status["status"],
                "failure_reasons": status["failure_reasons"],
                "agent_metadata": response.get("metadata", {}),
            }
        except Exception as exc:
            latency = time.perf_counter() - start_time
            return {
                "case_id": test_case.get("case_id"),
                "case_type": test_case.get("metadata", {}).get("type"),
                "difficulty": test_case.get("metadata", {}).get("difficulty"),
                "category": test_case.get("metadata", {}).get("category"),
                "question": test_case.get("question"),
                "expected_answer": test_case.get("expected_answer"),
                "expected_retrieval_ids": test_case.get("expected_retrieval_ids", []),
                "agent_response": "",
                "retrieved_ids": [],
                "contexts": [],
                "latency": round(latency, 4),
                "ragas": {"faithfulness": 0, "relevancy": 0, "retrieval": {"hit_rate": 0, "mrr": 0}},
                "judge": {
                    "final_score": 1,
                    "agreement_rate": 0,
                    "reasoning": f"Execution error: {exc.__class__.__name__}",
                },
                "cost": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "estimated_cost_usd": 0},
                "status": "fail",
                "failure_reasons": [f"execution_error:{exc.__class__.__name__}"],
                "agent_metadata": {},
            }

    async def run_all(self, dataset: List[Dict]) -> List[Dict]:
        results: List[Dict] = []
        for i in range(0, len(dataset), self.batch_size):
            batch = dataset[i : i + self.batch_size]
            tasks = [self.run_single_test(case) for case in batch]
            batch_results = await asyncio.gather(*tasks)
            results.extend(batch_results)
        return results
