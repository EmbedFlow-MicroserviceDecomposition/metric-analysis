"""Unit tests for NED metric evaluator."""

import pytest
from fyp_cdq.metrics.ned import NEDMetric, calculate_ned
from fyp_cdq.models import Partition


def test_calculate_ned_balanced():
    # 3 clusters of sizes 10, 10, 10 (all within [5, 20])
    partition = {f"svc{k}": [f"c{k}_{i}" for i in range(10)] for k in (1, 2, 3)}

    score, ms_scores = calculate_ned(partition, lo=5, hi=20)
    # 3/3 non-extreme -> NED = 1 - 3/3 = 0.0 (lower is better)
    assert score == 0.0
    assert ms_scores == {"svc1": 0.0, "svc2": 0.0, "svc3": 0.0}


def test_calculate_ned_all_extreme():
    # 2 singletons (size 1 < 5) and 1 god service (size 30 > 20)
    partition = {"svc1": ["s1"], "svc2": ["s2"], "svc3": [f"g_{i}" for i in range(30)]}

    score, ms_scores = calculate_ned(partition, lo=5, hi=20)
    # Total = 3 partitions, 0 non-extreme -> NED = 1 - 0/3 = 1.0
    assert score == 1.0
    assert ms_scores == {"svc1": 1.0, "svc2": 1.0, "svc3": 1.0}


def test_calculate_ned_empty():
    score, ms_scores = calculate_ned({}, lo=5, hi=20)
    assert score == 0.0
    assert ms_scores == {}


def test_ned_metric_evaluate(tmp_path):
    metric = NEDMetric(lo=5, hi=20)
    partition = Partition(
        microservices={
            "svc1": [f"ClassA_{i}" for i in range(10)], # non-extreme (10)
            "svc2": ["ClassB_0"]                         # extreme (1)
        },
        system_name="TestSystem"
    )
    result = metric.evaluate(partition, ms_dir=tmp_path, output_dir=tmp_path)
    # Total partitions = 2, non-extreme count = 1 -> fixed NED = 1 - 1/2 = 0.5
    assert pytest.approx(result.score, 0.0001) == 0.5
    assert result.microservice_scores["svc1"] == 0.0
    assert result.microservice_scores["svc2"] == 1.0

    # Verify JSON files saved
    assert (tmp_path / "output.json").exists()
    assert (tmp_path / "ned_score.json").exists()


def test_ned_counts_same_class_name_in_each_service(tmp_path):
    shared = [f"Class_{i}" for i in range(10)]
    partition = Partition(
        microservices={"svc1": shared, "svc2": list(shared), "svc3": ["server.js"]},
        system_name="TestSystem",
    )
    result = NEDMetric(lo=5, hi=20).evaluate(partition, ms_dir=tmp_path)
    assert result.microservice_scores == {"svc1": 0.0, "svc2": 0.0, "svc3": 1.0}
    assert pytest.approx(result.score) == 1 / 3
