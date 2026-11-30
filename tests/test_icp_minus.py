"""Unit tests for the ICP- metric."""

import json

from fyp_cdq.metrics.common import Edge
from fyp_cdq.metrics.icp_minus import ICPMinusMetric, calculate_icp_minus
from fyp_cdq.models import Partition


def _cluster(node):
    return node.split("::")[0]


def test_icp_minus_fraction_of_crossing_edges():
    edges = [Edge("a::X", "a::Y"), Edge("a::X", "b::Z"), Edge("b::Z", "b::W"), Edge("b::Z", "b::V")]
    score, services, crossing, total = calculate_icp_minus(_cluster, {"a", "b"}, edges)
    assert (score, crossing, total) == (0.25, 1, 4)
    assert services == {"a": 0.5, "b": 0.0}


def test_icp_minus_ignores_frequency():
    edges = [
        Edge("a::X", "a::Y", weight=1.0),
        Edge("a::X", "b::Z", weight=50.0),
        Edge("a::X", "b::Z", weight=7.0),
    ]
    assert calculate_icp_minus(_cluster, {"a", "b"}, edges)[0] == 0.5


def test_icp_minus_ignores_unknown_services():
    edges = [Edge("a::X", "a::Y"), Edge("a::X", "gone::Y")]
    assert calculate_icp_minus(_cluster, {"a"}, edges) == (0.0, {"a": 0.0}, 0, 1)


def test_icp_minus_is_zero_without_edges():
    assert calculate_icp_minus(_cluster, {"a", "b"}, []) == (0.0, {}, 0, 0)


def test_icp_minus_dataset_resolves_simple_class_names(tmp_path):
    dataset = tmp_path / "dataset.json"
    dataset.write_text(json.dumps({"edges": [{"src": "X", "dst": "Y"}, {"src": "X", "dst": "Z"}]}), encoding="utf-8")
    partition = Partition(microservices={"a": ["com.a.X", "com.a.Y"], "b": ["com.b.Z"]}, system_name="Test")
    result = ICPMinusMetric().evaluate(partition, ms_dir=tmp_path, dataset_path=dataset)
    assert result.score == 0.5
