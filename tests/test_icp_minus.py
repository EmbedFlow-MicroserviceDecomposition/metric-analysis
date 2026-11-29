"""Unit tests for the ICP- metric."""

import pytest

from fyp_cdq.metrics.common import Edge
from fyp_cdq.metrics.icp_minus import calculate_icp_minus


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


def test_icp_minus_ignores_unknown_services_and_needs_edges():
    with pytest.raises(ValueError):
        calculate_icp_minus(_cluster, {"a"}, [Edge("a::X", "gone::Y")])
