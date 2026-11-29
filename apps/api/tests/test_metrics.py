from archsentinel.services.metrics import citation_validity, classification_metrics


def test_classification_metrics_include_denominators() -> None:
    result = classification_metrics({"a", "b"}, {"a", "c"})
    assert result.true_positives == 1
    assert result.false_positives == 1
    assert result.false_negatives == 1
    assert result.precision == result.recall == result.f1 == 0.5


def test_citation_validity_rejects_unknown_ids() -> None:
    assert citation_validity(["known", "invented"], {"known"}) == 0.5
