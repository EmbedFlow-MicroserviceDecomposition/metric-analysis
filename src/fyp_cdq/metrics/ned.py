"""Non-Extreme Distribution (NED) metric evaluator."""

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from fyp_cdq.config import DEFAULT_NED_HI, DEFAULT_NED_LO
from fyp_cdq.metrics.base import BaseMetric
from fyp_cdq.models import MetricResult, Partition


def calculate_ned(
    partition: Dict[str, str],
    lo: int = DEFAULT_NED_LO,
    hi: int = DEFAULT_NED_HI,
) -> Tuple[float, Dict[str, float]]:
    """
    Non-Extreme Distribution (NED):
        1 - (#non-extreme-sized partitions / total partitions)
    where a partition is non-extreme if lo <= size <= hi (size = number of classes).

    Lower is better. Range: [0.0, 1.0].
    (0.0 = every partition is non-extreme, 1.0 = every partition is extreme).
    """
    clusters: Dict[str, set] = {}
    for cls, cid in partition.items():
        clusters.setdefault(cid, set()).add(cls)

    if not clusters:
        return 0.0, {}

    # Microservice level binary indicator (0.0 if non-extreme, 1.0 if extreme)
    microservice_scores = {
        cid: 0.0 if lo <= len(members) <= hi else 1.0 for cid, members in clusters.items()
    }
    return sum(microservice_scores.values()) / len(clusters), microservice_scores


class NEDMetric(BaseMetric):
    """
    Evaluator for Non-Extreme Distribution (NED).
    Only requires the microservice codebase.
    """

    name: str = "NED"
    needs_monolith: bool = False

    def __init__(
        self,
        lo: int = DEFAULT_NED_LO,
        hi: int = DEFAULT_NED_HI,
    ):
        self.lo = lo
        self.hi = hi

    def parse_cli_args(self, args: List[str]) -> Dict[str, any]:
        import argparse
        parser = argparse.ArgumentParser(description="NED metric options", prog="ned")
        parser.add_argument("--lo", type=int, default=self.lo, help=f"NED lower non-extreme bound (default: {self.lo})")
        parser.add_argument("--hi", type=int, default=self.hi, help=f"NED upper non-extreme bound (default: {self.hi})")
        parsed, unknown = parser.parse_known_args(args)
        if unknown:
            raise ValueError(f"Unrecognized options for metric 'ned': {' '.join(unknown)}")
        return {"lo": parsed.lo, "hi": parsed.hi}

    def evaluate(
        self,
        partition: Partition,
        ms_dir: Path,
        mono_dir: Optional[Path] = None,
        output_dir: Optional[Path] = None,
        lo: Optional[int] = None,
        hi: Optional[int] = None,
        **kwargs,
    ) -> MetricResult:
        bound_lo = lo if lo is not None else self.lo
        bound_hi = hi if hi is not None else self.hi

        # Flatten microservices dict {service_name: [classes]} to {class: service_name}
        flat_partition = {}
        for cid, members in partition.microservices.items():
            for m in members:
                flat_partition[m] = cid

        score, ms_scores = calculate_ned(flat_partition, lo=bound_lo, hi=bound_hi)

        result = MetricResult(
            metric="NED",
            score=score,
            bounds={"lo": bound_lo, "hi": bound_hi},
            microservice_scores=ms_scores,
            metadata={
                "total_classes": partition.total_classes,
                "service_count": partition.service_count,
                "service_sizes": partition.sizes,
            },
        )

        if output_dir:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            partition.save_json(output_dir / "output.json")
            result.save_json(output_dir / "ned_score.json")

        return result
