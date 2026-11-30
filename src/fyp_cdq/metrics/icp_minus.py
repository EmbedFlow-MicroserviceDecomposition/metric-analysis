"""ICP- (unweighted Inter-partition Communication) decomposition quality metric evaluator."""

import argparse
import json
from pathlib import Path
from typing import Callable, Dict, List, Optional, Set, Tuple

from fyp_cdq.extractors.agent_loader import load_agent_extraction, resolve_agent_extraction_path
from fyp_cdq.metrics.base import BaseMetric
from fyp_cdq.metrics.common import Edge, load_edges_from_dataset, resolve_partition_with_clusters
from fyp_cdq.metrics.sm import build_extraction_edges
from fyp_cdq.models import MetricResult, Partition


def calculate_icp_minus(
    get_cluster: Callable[[str], Optional[str]],
    clusters: Set[str],
    edges: List[Edge],
) -> Tuple[float, Dict[str, float], int, int]:
    """
    ICP- = edges crossing partitions / all edges, over distinct (source, target) pairs.
    Edge weights (call frequencies) are ignored, as are edges with an endpoint outside
    `clusters` and self-edges. Range [0, 1], lower is better.
    Per-service scores are the crossing fraction of the edges leaving that service's classes.
    With no edges at all nothing crosses a boundary, so the score is 0 by convention;
    total_edges = 0 tells this case apart from a measured 0.
    Returns (score, service_scores, crossing_edges, total_edges).
    """
    total = {cid: 0 for cid in clusters}
    crossing = {cid: 0 for cid in clusters}
    for src, dst in {(e.src, e.dst) for e in edges if e.src != e.dst}:
        ci, cj = get_cluster(src), get_cluster(dst)
        if ci not in clusters or cj not in clusters:
            continue
        total[ci] += 1
        if ci != cj:
            crossing[ci] += 1

    all_edges = sum(total.values())
    if not all_edges:
        return 0.0, {}, 0, 0
    service_scores = {cid: crossing[cid] / total[cid] for cid in clusters if total[cid]}
    return sum(crossing.values()) / all_edges, service_scores, sum(crossing.values()), all_edges


class ICPMinusMetric(BaseMetric):
    """
    Evaluator for ICP- over static call edges: references inside each service from source code
    plus inter-service calls from `agent_extraction.json`. Each distinct (caller class,
    callee class) pair counts once; call frequency is not used.
    """

    name: str = "ICP-"
    needs_monolith: bool = False

    def parse_cli_args(self, args: List[str]) -> Dict[str, any]:
        parser = argparse.ArgumentParser(description="ICP- metric options", prog="icp-")
        parser.add_argument("--dataset-path", type=str, default=None, help="Path to directory containing dataset.json")
        parser.add_argument("--extraction-path", type=str, default=None, help="Path to agent_extraction.json")
        parsed, unknown = parser.parse_known_args(args)
        if unknown:
            raise ValueError(f"Unrecognized options for metric 'icp-': {' '.join(unknown)}")
        return {
            "dataset_path": Path(parsed.dataset_path) if parsed.dataset_path else None,
            "extraction_path": Path(parsed.extraction_path) if parsed.extraction_path else None,
        }

    def evaluate(
        self,
        partition: Partition,
        ms_dir: Path,
        mono_dir: Optional[Path] = None,
        output_dir: Optional[Path] = None,
        dataset_path: Optional[Path] = None,
        extraction_path: Optional[Path] = None,
        **kwargs,
    ) -> MetricResult:
        clusters = set(partition.microservices.keys())
        ext_file = resolve_agent_extraction_path(ms_dir=ms_dir, output_dir=output_dir, extraction_path=extraction_path)

        if ext_file:
            extraction = load_agent_extraction(ext_file)
            edges, _, _ = build_extraction_edges(ms_dir, partition, extraction)
            get_cluster = lambda node: node.split("::", 1)[0] if "::" in node else None
            source = "agent_extraction"
        elif dataset_path:
            ds_file = dataset_path if dataset_path.is_file() else dataset_path / "dataset.json"
            edges = load_edges_from_dataset(ds_file)
            dataset_methods = json.loads(ds_file.read_text(encoding="utf-8")).get("methods")
            _, get_cluster = resolve_partition_with_clusters(partition.microservices, dataset_methods)
            source = "dataset_json"
        else:
            raise ValueError("Metric 'ICP-' requires an 'agent_extraction.json' file or --dataset-path.")

        score, service_scores, crossing, total = calculate_icp_minus(get_cluster, clusters, edges)
        result = MetricResult(
            metric="ICP-",
            score=score,
            microservice_scores=service_scores,
            metadata={
                "extraction_source": source,
                "inter_partition_edges": crossing,
                "total_edges": total,
                "services_count": len(clusters),
            },
        )

        if output_dir:
            out_dir = Path(output_dir)
            partition.save_json(out_dir / "output.json")
            result.save_json(out_dir / "icp_minus_score.json")

        return result
