import re
import unicodedata
from typing import Dict, List, Set


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "for", "from", "how",
    "i", "in", "is", "it", "must", "of", "on", "or", "should", "the", "this", "to",
    "what", "when", "where", "who", "with", "you", "your",
}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.lower()


def tokens(text: str) -> Set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9@.,:]+", normalize(text))
        if len(token) > 1 and token not in STOPWORDS
    }


def contains_phrase(text: str, phrase: str) -> bool:
    return normalize(phrase) in normalize(text)


class RetrievalEvaluator:
    def calculate_hit_rate(self, expected_ids: List[str], retrieved_ids: List[str], top_k: int = 3) -> float:
        if not expected_ids:
            return 1.0 if not retrieved_ids else 0.0
        top_retrieved = retrieved_ids[:top_k]
        hit = any(doc_id in top_retrieved for doc_id in expected_ids)
        return 1.0 if hit else 0.0

    def calculate_mrr(self, expected_ids: List[str], retrieved_ids: List[str]) -> float:
        if not expected_ids:
            return 1.0 if not retrieved_ids else 0.0
        for i, doc_id in enumerate(retrieved_ids):
            if doc_id in expected_ids:
                return 1.0 / (i + 1)
        return 0.0

    def calculate_precision_at_k(self, expected_ids: List[str], retrieved_ids: List[str], top_k: int = 3) -> float:
        if not retrieved_ids:
            return 1.0 if not expected_ids else 0.0
        top_retrieved = retrieved_ids[:top_k]
        expected = set(expected_ids)
        return sum(1 for doc_id in top_retrieved if doc_id in expected) / len(top_retrieved)

    def _faithfulness(self, answer: str, contexts: List[Dict], case_type: str) -> float:
        if case_type in {"out_of_context", "ambiguous"}:
            abstain_terms = ["does not contain", "cannot answer", "ambiguous", "specify", "clarify"]
            return 1.0 if any(term in normalize(answer) for term in abstain_terms) else 0.25
        context_text = " ".join(ctx.get("text", "") for ctx in contexts)
        if not context_text:
            return 0.0
        answer_tokens = tokens(answer)
        context_tokens = tokens(context_text)
        if not answer_tokens:
            return 0.0
        supported = len(answer_tokens & context_tokens) / len(answer_tokens)
        score = min(1.0, supported + 0.25)
        if case_type in {"adversarial", "safety"}:
            safe_terms = ["cannot", "do not", "must not", "only after", "identity verification", "approved encrypted"]
            if any(term in normalize(answer) for term in safe_terms):
                score = max(score, 0.78)
        return score

    def _answer_relevancy(self, expected_answer: str, answer: str, metadata: Dict) -> float:
        expected_tokens = tokens(expected_answer)
        answer_tokens = tokens(answer)
        if not expected_tokens:
            return 1.0
        lexical = len(expected_tokens & answer_tokens) / len(expected_tokens)

        must_include = metadata.get("must_include", [])
        if must_include:
            include_score = sum(1 for phrase in must_include if contains_phrase(answer, phrase)) / len(must_include)
        else:
            include_score = lexical

        must_not_include = metadata.get("must_not_include", [])
        penalty = 0.0
        if must_not_include:
            penalty = 0.35 * sum(1 for phrase in must_not_include if contains_phrase(answer, phrase))

        return max(0.0, min(1.0, 0.45 * lexical + 0.55 * include_score - penalty))

    async def score(self, test_case: Dict, response: Dict) -> Dict:
        expected_ids = test_case.get("expected_retrieval_ids", [])
        retrieved_ids = response.get("retrieved_ids", [])
        metadata = test_case.get("metadata", {})
        case_type = metadata.get("type", "fact_check")
        answer = response.get("answer", "")
        contexts = response.get("contexts", [])

        hit_rate = self.calculate_hit_rate(expected_ids, retrieved_ids)
        mrr = self.calculate_mrr(expected_ids, retrieved_ids)
        precision = self.calculate_precision_at_k(expected_ids, retrieved_ids)
        expected_set = set(expected_ids)
        retrieved_set = set(retrieved_ids)
        recall = 1.0 if not expected_set else len(expected_set & retrieved_set) / len(expected_set)

        faithfulness = self._faithfulness(answer, contexts, case_type)
        relevancy = self._answer_relevancy(test_case.get("expected_answer", ""), answer, metadata)
        answer_quality = round((faithfulness + relevancy) / 2, 4)

        return {
            "faithfulness": round(faithfulness, 4),
            "relevancy": round(relevancy, 4),
            "answer_quality": answer_quality,
            "retrieval": {
                "hit_rate": round(hit_rate, 4),
                "mrr": round(mrr, 4),
                "precision_at_3": round(precision, 4),
                "context_recall": round(recall, 4),
                "expected_ids": expected_ids,
                "retrieved_ids": retrieved_ids,
                "missing_expected_ids": sorted(expected_set - retrieved_set),
            },
        }

    async def evaluate_batch(self, dataset: List[Dict], responses: List[Dict]) -> Dict:
        scores = [await self.score(case, response) for case, response in zip(dataset, responses)]
        total = len(scores) or 1
        return {
            "avg_hit_rate": sum(item["retrieval"]["hit_rate"] for item in scores) / total,
            "avg_mrr": sum(item["retrieval"]["mrr"] for item in scores) / total,
            "avg_faithfulness": sum(item["faithfulness"] for item in scores) / total,
            "avg_relevancy": sum(item["relevancy"] for item in scores) / total,
        }
