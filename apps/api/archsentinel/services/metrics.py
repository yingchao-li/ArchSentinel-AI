from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ClassificationMetrics:
    precision: float
    recall: float
    f1: float
    true_positives: int
    false_positives: int
    false_negatives: int


def classification_metrics(expected: set[str], predicted: set[str]) -> ClassificationMetrics:
    true_positives = len(expected & predicted)
    false_positives = len(predicted - expected)
    false_negatives = len(expected - predicted)
    precision = true_positives / (true_positives + false_positives) if predicted else 0.0
    recall = true_positives / (true_positives + false_negatives) if expected else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return ClassificationMetrics(precision, recall, f1, true_positives, false_positives, false_negatives)


def citation_validity(citations: list[str], available_evidence_ids: set[str]) -> float:
    if not citations:
        return 0.0
    return len(set(citations) & available_evidence_ids) / len(set(citations))
