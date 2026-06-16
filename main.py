import asyncio
import json
import os
import time
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Dict, List

from dotenv import load_dotenv

from agent.main_agent import MainAgent
from data.synthetic_gen import build_golden_dataset
from engine.llm_judge import LLMJudge
from engine.retrieval_eval import RetrievalEvaluator
from engine.runner import BenchmarkRunner


DATA_PATH = Path("data/golden_set.jsonl")
REPORT_DIR = Path("reports")


def load_dataset() -> List[Dict]:
    if not DATA_PATH.exists():
        print("data/golden_set.jsonl not found. Generating deterministic golden set now...")
        DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        with DATA_PATH.open("w", encoding="utf-8") as f:
            for case in build_golden_dataset():
                f.write(json.dumps(case, ensure_ascii=False) + "\n")

    with DATA_PATH.open("r", encoding="utf-8") as f:
        dataset = [json.loads(line) for line in f if line.strip()]

    if len(dataset) < 50:
        raise ValueError(f"Golden dataset must contain at least 50 cases; found {len(dataset)}.")
    return dataset


def percentile(values: List[float], p: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    idx = min(len(values) - 1, max(0, round((len(values) - 1) * p)))
    return values[idx]


def summarize_results(version: str, results: List[Dict], duration_seconds: float) -> Dict:
    total = len(results) or 1
    pass_count = sum(1 for row in results if row["status"] == "pass")
    fail_count = total - pass_count

    by_type = defaultdict(list)
    by_difficulty = defaultdict(list)
    failure_reasons = Counter()
    for row in results:
        by_type[row.get("case_type", "unknown")].append(row)
        by_difficulty[row.get("difficulty", "unknown")].append(row)
        failure_reasons.update(row.get("failure_reasons", []))

    def avg(path_fn, rows=results):
        return mean(path_fn(row) for row in rows) if rows else 0.0

    type_breakdown = {
        case_type: {
            "count": len(rows),
            "pass_rate": round(sum(1 for row in rows if row["status"] == "pass") / len(rows), 4),
            "avg_score": round(avg(lambda row: row["judge"]["final_score"], rows), 4),
            "hit_rate": round(avg(lambda row: row["ragas"]["retrieval"]["hit_rate"], rows), 4),
        }
        for case_type, rows in sorted(by_type.items())
    }
    difficulty_breakdown = {
        difficulty: {
            "count": len(rows),
            "pass_rate": round(sum(1 for row in rows if row["status"] == "pass") / len(rows), 4),
            "avg_score": round(avg(lambda row: row["judge"]["final_score"], rows), 4),
        }
        for difficulty, rows in sorted(by_difficulty.items())
    }

    hard_rows = [row for row in results if row.get("difficulty") == "hard"]
    latencies = [row["latency"] for row in results]
    total_tokens = sum(row["cost"]["total_tokens"] for row in results)
    total_cost = sum(row["cost"]["estimated_cost_usd"] for row in results)

    summary = {
        "metadata": {
            "version": version,
            "total": total,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_seconds": round(duration_seconds, 4),
            "pass_count": pass_count,
            "fail_count": fail_count,
        },
        "metrics": {
            "avg_score": round(avg(lambda row: row["judge"]["final_score"]), 4),
            "pass_rate": round(pass_count / total, 4),
            "hit_rate": round(avg(lambda row: row["ragas"]["retrieval"]["hit_rate"]), 4),
            "mrr": round(avg(lambda row: row["ragas"]["retrieval"]["mrr"]), 4),
            "precision_at_3": round(avg(lambda row: row["ragas"]["retrieval"]["precision_at_3"]), 4),
            "faithfulness": round(avg(lambda row: row["ragas"]["faithfulness"]), 4),
            "relevancy": round(avg(lambda row: row["ragas"]["relevancy"]), 4),
            "answer_quality": round(avg(lambda row: row["ragas"]["answer_quality"]), 4),
            "agreement_rate": round(avg(lambda row: row["judge"]["agreement_rate"]), 4),
            "cohens_kappa_proxy": round(avg(lambda row: row["judge"].get("cohens_kappa_proxy", 0)), 4),
            "avg_latency_seconds": round(mean(latencies), 4),
            "p95_latency_seconds": round(percentile(latencies, 0.95), 4),
            "cases_per_second": round(total / duration_seconds, 4) if duration_seconds else 0,
            "total_tokens": total_tokens,
            "avg_tokens_per_case": round(total_tokens / total, 2),
            "estimated_cost_usd": round(total_cost, 8),
            "cost_per_case_usd": round(total_cost / total, 8),
            "hard_case_pass_rate": round(
                sum(1 for row in hard_rows if row["status"] == "pass") / len(hard_rows), 4
            )
            if hard_rows
            else 0.0,
        },
        "breakdowns": {
            "by_type": type_breakdown,
            "by_difficulty": difficulty_breakdown,
            "failure_reasons": dict(failure_reasons),
        },
    }
    return summary


def release_gate(baseline: Dict, candidate: Dict) -> Dict:
    base = baseline["metrics"]
    cand = candidate["metrics"]
    delta_score = cand["avg_score"] - base["avg_score"]
    delta_cost = cand["cost_per_case_usd"] - base["cost_per_case_usd"]
    duration_seconds = candidate["metadata"].get("duration_seconds", 0)
    checks = {
        "score_not_regressed": delta_score >= 0.05,
        "candidate_avg_score_at_least_4": cand["avg_score"] >= 4.0,
        "pass_rate_at_least_90_percent": cand["pass_rate"] >= 0.90,
        "retrieval_hit_rate_at_least_90_percent": cand["hit_rate"] >= 0.90,
        "agreement_rate_at_least_70_percent": cand["agreement_rate"] >= 0.70,
        "performance_within_lab_sla": duration_seconds <= 120 and cand["p95_latency_seconds"] <= 5.0,
        "cost_growth_under_30_percent": delta_cost <= max(base["cost_per_case_usd"] * 0.30, 0.00001),
    }
    decision = "APPROVE_RELEASE" if all(checks.values()) else "BLOCK_RELEASE"
    return {
        "decision": decision,
        "delta": {
            "avg_score": round(delta_score, 4),
            "pass_rate": round(cand["pass_rate"] - base["pass_rate"], 4),
            "hit_rate": round(cand["hit_rate"] - base["hit_rate"], 4),
            "cost_per_case_usd": round(delta_cost, 8),
            "p95_latency_seconds": round(cand["p95_latency_seconds"] - base["p95_latency_seconds"], 4),
        },
        "checks": checks,
        "policy": {
            "quality": "Candidate must improve avg judge score by >= 0.05 and keep avg score >= 4.0.",
            "retrieval": "Hit rate must be at least 90%.",
            "reliability": "Multi-judge agreement must be at least 70%.",
            "performance": "For 50+ cases, total benchmark time must stay under 120 seconds; live-judge P95 latency must stay under 5 seconds.",
            "cost": "Estimated cost per case may not grow by more than 30%.",
        },
    }


async def run_benchmark_with_results(agent_version: str, dataset: List[Dict]) -> tuple[List[Dict], Dict]:
    print(f"Running benchmark for {agent_version} on {len(dataset)} cases...")
    start = time.perf_counter()
    runner = BenchmarkRunner(
        MainAgent(version=agent_version),
        RetrievalEvaluator(),
        LLMJudge(),
        batch_size=10,
    )
    results = await runner.run_all(dataset)
    duration_seconds = time.perf_counter() - start
    summary = summarize_results(agent_version, results, duration_seconds)
    return results, summary


async def main() -> None:
    load_dotenv()
    dataset = load_dataset()

    baseline_results, baseline_summary = await run_benchmark_with_results("Agent_V1_Base", dataset)
    candidate_results, candidate_summary = await run_benchmark_with_results("Agent_V2_Optimized", dataset)
    gate = release_gate(baseline_summary, candidate_summary)
    candidate_summary["regression"] = {
        "baseline_version": baseline_summary["metadata"]["version"],
        "candidate_version": candidate_summary["metadata"]["version"],
        **gate,
    }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    with (REPORT_DIR / "summary.json").open("w", encoding="utf-8") as f:
        json.dump(candidate_summary, f, ensure_ascii=False, indent=2)
    with (REPORT_DIR / "benchmark_results.json").open("w", encoding="utf-8") as f:
        json.dump(
            {
                "baseline": {"summary": baseline_summary, "results": baseline_results},
                "candidate": {"summary": candidate_summary, "results": candidate_results},
                "release_gate": gate,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print("\n--- Regression Summary ---")
    print(f"V1 avg score: {baseline_summary['metrics']['avg_score']:.2f}")
    print(f"V2 avg score: {candidate_summary['metrics']['avg_score']:.2f}")
    print(f"Delta score: {gate['delta']['avg_score']:+.2f}")
    print(f"V2 pass rate: {candidate_summary['metrics']['pass_rate'] * 100:.1f}%")
    print(f"V2 hit rate: {candidate_summary['metrics']['hit_rate'] * 100:.1f}%")
    print(f"V2 agreement rate: {candidate_summary['metrics']['agreement_rate'] * 100:.1f}%")
    print(f"Decision: {gate['decision']}")
    print("Saved reports/summary.json and reports/benchmark_results.json")


if __name__ == "__main__":
    asyncio.run(main())
